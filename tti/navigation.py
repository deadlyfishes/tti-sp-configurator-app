"""Offline DCS Vec2 (X north, Y east) to WGS84 and NATO grids."""
import math
from math import asinh, atan2, atanh, cos, cosh, degrees, hypot, radians, sin, sinh, tan
from tti.core import TOKEN
from tti.zones import VALUE, tables, current
from tti.weather import AIRFIELDS, start_fields
from tti.band_references import GROUPS, CARRIERS, selection, ship_positions

# DCS terrain exports: central meridian, false easting, false northing.
# github.com/pydcs/dcs/tree/c6e16c862faf8063daff190a2495f3d3f60ad11e/dcs/terrain
# Iraq and WWII Marianas: dcs-retribution/pydcs at 4d09061161ab4ad232588a49cc867e3f852b7544
MAPS = {
    'Caucasus': (33, -99517, -4998115), 'Nevada': (-117, -193996.81, -4410028.064),
    'PersianGulf': (57, 75756, -2894933), 'Syria': (39, 282801, -3879866),
    'Normandy': (-3, -195526, -5484813), 'TheChannel': (3, 99376, -5636889),
    'MarianaIslands': (147, 238418, -1491840), 'MarianaIslandsWWII': (147, 238418, -1491840),
    'SinaiMap': (33, 169222, -3325313), 'Falklands': (-57, 147640, 5815417),
    'Kola': (21, -62702, -7543625), 'Afghanistan': (63, -300150, -3759657),
    'GermanyCW': (21, 35427.62, -6061633.128), 'Iraq': (45, 72290, -3680057),
}

# Krüger series through n^4 for transverse Mercator (WGS84, k0 = 0.9996).
f = 1 / 298.257223563
n = f / (2-f)
E = math.sqrt(f*(2-f))
SCALE = 6378137 * .9996 / (1+n) * (1+n*n/4+n**4/64)
ALPHA = (n/2-2*n**2/3+5*n**3/16+41*n**4/180, 13*n**2/48-3*n**3/5+557*n**4/1440,
         61*n**3/240-103*n**4/140, 49561*n**4/161280)
BETA = (n/2-2*n**2/3+37*n**3/96-n**4/360, n**2/48+n**3/15-437*n**4/1440,
        17*n**3/480-37*n**4/840, 4397*n**4/161280)


def series(x, y, coefficients, sign):
    a, b = x, y
    for i, c in enumerate(coefficients, 1):
        a += sign*c*sin(2*i*x)*cosh(2*i*y)
        b += sign*c*cos(2*i*x)*sinh(2*i*y)
    return a, b


def latlon(theatre, xy):
    lon0, east, north = MAPS[theatre]
    x, y = xy
    xi, eta = (x-north)/SCALE, (y-east)/SCALE
    if not (abs(xi) < math.pi/2 and abs(eta) < 0.6):
        raise ValueError('Outside supported projection')
    a, b = series(xi, eta, BETA, -1)
    psi = atanh(sin(a)/cosh(b))
    lat = 0
    for _ in range(7):
        lat = math.atan(sinh(psi + E*atanh(E*sin(lat))))
    lon = lon0 + degrees(atan2(sinh(b), cos(a)))
    return degrees(lat), (lon+180)%360-180


def projected(lat, lon, projection):
    lon0, east, north = projection
    a, b = radians(lat), radians(lon-lon0)
    t = sinh(asinh(tan(a))-E*atanh(E*sin(a)))
    xi, eta = series(atan2(t,cos(b)), asinh(sin(b)/hypot(t,cos(b))), ALPHA, 1)
    return north+xi*SCALE, east+eta*SCALE


def grids(lat, lon):
    if not -80 <= lat < 84:
        return 'Outside UTM coverage', 'Outside UTM coverage'
    zone = int((lon+180)//6)+1
    if 56 <= lat < 64 and 3 <= lon < 12:
        zone = 32
    elif 72 <= lat and 0 <= lon < 42:
        zone = 31 if lon < 9 else 33 if lon < 21 else 35 if lon < 33 else 37
    north, east = projected(lat, lon, (zone*6-183, 500000, 10000000 if lat<0 else 0))
    # Stabilize exact grid boundaries after inverse/forward floating-point conversion.
    north, east = round(north, 6), round(east, 6)
    band = 'CDEFGHJKLMNPQRSTUVWXX'[int((lat+80)//8)]
    col = 'ABCDEFGHJKLMNPQRSTUVWXYZ'[(zone-1)%3*8 + int(east//100000)-1]
    row = 'ABCDEFGHJKLMNPQRSTUV'[(int(north//100000)+(5 if zone%2==0 else 0))%20]
    return (f'{zone:02}{band}  {col}{row}  {int(east)%100000:05}  {int(north)%100000:05}',
            f'{zone:02}{"S" if lat<0 else "N"}   {east:.0f} E   {north:.0f} N')


def angle(value, longitude, seconds):
    side = ('EW' if longitude else 'NS')[value<0]
    scale = 360000 if seconds else 60000
    deg, rem = divmod(round(abs(value)*scale),scale)
    suffix = f"{rem//6000:02}′ {rem%6000/100:05.2f}″" if seconds else f"{rem/1000:06.3f}′"
    return f'{side} {deg:0{3 if longitude else 2}}° {suffix}'


def formats(theatre, xy, *, include_xy=True):
    if xy is None:
        return [('Position','Unavailable in this mission')]
    x,y = xy
    rows = [('DCS X / Y',f'{x:.1f}   /   {y:.1f} m')] if include_xy else []
    try:
        lat,lon = latlon(theatre,xy)
    except (ValueError, KeyError):
        return [('WGS84','Projection unavailable')] + rows
    mgrs,utm = grids(lat,lon)
    return [('DDM','     '.join(angle(v,i,False) for i,v in enumerate((lat,lon)))),
            ('DMS','     '.join(angle(v,i,True) for i,v in enumerate((lat,lon)))),
            ('DD',f'{lat:.6f}°     {lon:.6f}°'), ('MGRS',mgrs), ('UTM',utm)] + rows


def blue_point(source):
    """Extract only direct numeric fields of one unambiguous Blue Bullseye."""
    points = [(a,b) for path,a,b in tables(source) if path == ('','coalition','blue','bullseye')]
    if len(points) != 1:
        return {}
    a,b = points[0]
    result = {}
    for token in TOKEN.finditer(source,a+1,b-1):
        if token[0] == '{':
            return {}
        if token[0] in ('"x"','"y"'):
            match = VALUE.match(source,token.end())
            if not match or token[0] in result:
                return {}
            try:
                value = float(match[1])
            except ValueError:
                return {}
            if not math.isfinite(value):
                return {}
            result[token[0]] = (*match.span(1),value)
    return result if len(result)==2 else {}


def original(model):
    if not hasattr(model,'_blue'):
        model._blue = blue_point(model.m)
    if model._blue:
        return tuple(model._blue[k][2] for k in ('"x"','"y"'))


def edits(model):
    if model.bullseye is None:
        return []
    xy = model.bullseye
    if (not original(model) or len(xy)!=2 or
            not all(type(v) in (int,float) and abs(v)<=5000000 for v in xy)):
        raise ValueError('Invalid Blue Bullseye. Restore the original position.')
    return [(a,b,repr(float(v))) for (a,b,old),v in zip(
            (model._blue[k] for k in ('"x"','"y"')),xy) if v != old]


def zone_points(model):
    try:
        return {z.name:z.xy() for z in current(model).all if
                (z.number or z.name in ('mainBlueAirbase','mainBlueAirbase_helo')) and
                all(math.isfinite(v) for v in z.xy())}
    except (ValueError,KeyError):
        return {}


def start(model):
    from tti.core import fields
    settings = {f.key:f.value for text in model.edited().values() for f in fields(text) if f.kind!='pool'}
    ship = selection(settings,GROUPS[0])
    if ship in CARRIERS and selection(settings,GROUPS[1]) != 'conflict':
        from tti.kneeboard import carrier_theatre, map_flags
        if carrier_theatre(model.weather.theatre,map_flags(model,settings)):
            return CARRIERS[ship]+' at start', ship_positions(model).get(CARRIERS[ship])
    xy = zone_points(model).get('mainBlueAirbase')
    fields_on_map = AIRFIELDS.get(model.weather.theatre,[])
    if xy:
        name = 'mainBlueAirbase'
        if fields_on_map:
            near = min(fields_on_map,key=lambda f:math.dist(f[2:4],xy))
            if math.dist(near[2:4],xy) < 5000:
                name = near[1]+' / mainBlueAirbase'
        return name,xy
    starts = start_fields(model)
    if len(starts)==1:
        for field in fields_on_map:
            if field[1] in starts:
                return field[1]+' (estimated)', tuple(field[2:4])
    return 'Home reference',None
