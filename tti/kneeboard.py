"""Build radio cards from the edited TTI settings and embedded DCS tables, without running Lua."""
from dataclasses import dataclass
from pathlib import Path
import re
import zipfile

from tti.core import ASSIGN, TOKEN, fields, script_tokens, unquote
from tti.band_references import CARRIERS
from tti.zones import tables, VALUE
from tti.weather import describe

PAGE = 'KNEEBOARD/IMAGES/INTEL_RADIO_FREQ_SP.jpg'
MODES = ('Mission Settings', 'Standard TTI reference', 'Keep original')
STYLES = {
    'vintage': 'Vintage Military',
    'clean': 'Military Clean',
    'tactical': 'Modern Tactical',
    'spiral': 'Spiral Notebook',
    'night': 'Night Operations',
    'contrast': 'High Contrast',
}
DEFAULT_STYLE = 'vintage'
STYLE_KEY = 'appearance/kneeboardStyle'
ERAS = {'modern':'Modern', 'cold_war':'Cold War', 'korean_war':'Korean War', 'ww2':'WWII'}


def style_key(value):
    return value if value in STYLES else DEFAULT_STYLE


@dataclass(frozen=True)
class Row:
    name: str
    detail: str = ''
    radio: str = ''
    nav: str = ''


@dataclass(frozen=True)
class Card:
    title: str
    sections: tuple
    note: str
    snapshot: tuple = ()


def standard(model=None):
    """Original TTI reference values, with deck services only on carrier maps."""
    support = (
        Row('Focus', 'AWACS', '251.000'),
        Row('Texaco   /   Boom', 'KC-135   ·   19,000 ft   ·   270 kt', '255.000', '41Y  A/A'),
        Row('Arco   /   Boom', 'KC-135   ·   15,000 ft   ·   205 kt', '256.000', '39Y  A/A'),
        Row('Shell   /   Basket', 'KC-135 MPRS   ·   19,000 ft   ·   270 kt', '254.000', '40Y  A/A'))
    carriers = ()
    if model is None or carrier_theatre(model.weather.theatre,map_flags(model)):
        support += (Row('Arco   /   Basket', 'S-3B   ·   AIRBOSS recovery', '253.000', '31Y  A/A'),)
        carriers = (
            Row('LHA-1 Tarawa', '', '126.500', '42X'),
            Row('CVN-7X', '', '225.500', '43X   /   ICLS 5'),
            Row('Admiral Kuznetsov', '', '127.500'))
    airfields = tuple(Row(n, '', f, t) for n, f, t in (
        ('Gudauta','130.000','Caucasus'), ('Nellis AFB','132.550','NTTR'),
        ('Bazenville','118.550','Normandy'), ('Sainte-Croix','118.600','Normandy'),
        ('Bandar Abbas AB','118.100','Persian Gulf'), ('Havadarya AB','123.550','Persian Gulf'),
        ('Al Minhad AB','121.800','Persian Gulf')))
    sections = (('Air support',support), ('Carriers',carriers), ('Airfields',airfields))
    return Card('Standard reference', tuple((title,rows) for title,rows in sections if rows),
                'Standard reference only. Confirm callsigns, speeds and channels in your mission.')


def owns(path):
    return path.replace('\\','/').lower() in {PAGE[:-3].lower()+ext for ext in ('jpg','jpeg','png')}


def literals(text):
    data = {}
    for line in text.splitlines():
        match = ASSIGN.match(line)
        if match:
            data[match[2]] = match[4].strip('"')
    return data


def frequency(value):
    if value and re.fullmatch(r'\d{1,3}(?:\.\d+)?', str(value)):
        return f'{float(value):.3f}'
    return ''


def direct(source):
    depth, data = 0, {}
    for token in TOKEN.finditer(source):
        if token[0] == '{':
            depth += 1
        elif token[0] == '}':
            depth -= 1
        elif depth == 1 and token[0].startswith('"'):
            value = VALUE.match(source, token.end())
            if value:
                data[unquote(token[0])] = value[1].strip('"')
    return data


def ships(source, carrier_units=None, cvn_groups=None):
    results = {}
    for path, a, b in tables(source):
        if path[-3:-1] != ('ship','group'):
            continue
        group = source[a:b]
        name = direct(group).get('name')
        if name not in CARRIERS.values():
            continue
        if (cvn_groups is not None and name == CARRIERS['Cvn']
                and len(path) == 8 and path[1:4] == ('coalition','blue','country')):
            cvn_groups.append((a, b))
        members = [(p,group[s:e]) for p,s,e in tables(group)]
        unit = next((direct(body) for p,body in members if p == ('','units','1')), {})
        # Only the carrier itself is a deck. Exclude the escorts in its group.
        if carrier_units is not None and path[2] == 'blue' and unit.get('unitId'):
            carrier_units[unit['unitId']] = name
        hz = unit.get('frequency','')
        radio = frequency(float(hz)/1e6) if hz.isdigit() and len(hz) <= 9 else ''
        if radio and unit.get('modulation') == '1':
            radio += ' FM'
        tacan = icls = ''
        for p, body in members:
            if p[-1] != 'action':
                continue
            params = next((direct(body[s:e]) for k,s,e in tables(body) if k == ('','params')), {})
            if params.get('unitId') != unit.get('unitId'):
                continue
            channel = params.get('channel','')
            action = direct(body).get('id')
            if action == 'ActivateBeacon' and params.get('modeChannel') in ('X','Y'):
                tacan = channel + params['modeChannel']
            if action == 'ActivateICLS':
                icls = channel
        results[name] = radio, tacan, icls
    return results


CARRIER_SWITCH = re.compile(r'carrier_?ops_?(?:theatre|enabled?)',re.I)


def carrier_literals(source):
    # Normal TTI scripts assign both true and false in different branches.
    # Only take unambiguous switches. Resolve the theatre branch separately.
    values = {}
    for line in source.splitlines():
        match = ASSIGN.match(line.rstrip().removesuffix(';'))
        if match and CARRIER_SWITCH.fullmatch(match[2]):
            values.setdefault(match[2],set()).add(match[4])
    return {key:next(iter(opts)) for key,opts in values.items() if len(opts)==1}


def fleet(model):
    """Reuse one DCS ship scan for radio cards and player deck links."""
    if not hasattr(model, '_fleet'):
        units = {}
        model._cvn_groups = []
        model._fleet = ships(model.m, units, model._cvn_groups), units
    return model._fleet


def inputs(model):
    if not hasattr(model, '_radio_inputs'):
        with zipfile.ZipFile(model.path) as z:
            def read(name):
                path = next((n for n in z.namelist() if Path(n).name.lower()==name.lower()), None)
                return z.read(path).decode('utf-8-sig','replace') if path else ''
            trigger = read('Trigger List SP.lua')
            if not trigger:
                tokens = script_tokens(model.m, ['TexTankerTacanChannel','main_airbase_name'])
                trigger = next((item[2] for group in tokens.values() for item in group), '')
            boss = read('AIRBOSS_TTI_SP.lua')
            air = '\n'.join(model.ai.sources.values())
            def clean(text):
                return re.sub(r'--\[\[.*?\]\]|--[^\n]*', '', text, flags=re.S)
            trigger = clean(trigger)
            flags = carrier_literals(clean(read('TTI Global Functions SP.lua')))
            flags.update(carrier_literals(trigger))
            for token in TOKEN.finditer(model.m):
                raw = token[0]
                if raw.startswith('"') and ('_map_type' in raw or CARRIER_SWITCH.search(raw)):
                    source = clean(unquote(raw))
                    flags.update({k:v for k,v in literals(source).items() if k.endswith('_map_type')})
                    flags.update(carrier_literals(source))
            model._radio_inputs = trigger, clean(boss), clean(air), fleet(model)[0], flags
    return model._radio_inputs


def airfield(trigger, theatre, settings, model=None, anchor=None, owners=None):
    # TTI 2.9.1a dynamic ATIS: resolve from the current (possibly relocated) mainBlueAirbase.
    if 'local tti_airfield_tower_data = {' in trigger:
        import json
        import math
        from tti.weather import AIRFIELDS
        if model is not None:
            plan = getattr(model, 'map_plan', None)
            if anchor is None:
                if plan is not None and 'mainBlueAirbase' in plan.zones:
                    anchor = plan.position('mainBlueAirbase')
                else:
                    from tti.zones import zone_span, ZoneList
                    a, b = zone_span(model.m)
                    anchor = next((z.xy() for z in ZoneList(model.m[a:b]).all
                                   if z.name == 'mainBlueAirbase'), None)
            if owners is None and plan is not None:
                owners = plan.owners
            if owners is None:
                with zipfile.ZipFile(model.path) as archive:
                    if 'warehouses' not in archive.namelist():
                        return {}
                    raw = archive.read('warehouses').decode('utf-8-sig')
                owners = {}
                for path, a, b in tables(raw):
                    if len(path) == 3 and path[1] == 'airports' and path[2].isdigit():
                        owners[int(path[2])] = direct(raw[a:b]).get('coalition', '')
        if anchor is None or owners is None:
            return {}
        block = re.search(r'(?ms)^    \["' + re.escape(theatre) + r'"\] = \{\s*(.*?)^    \},', trigger)
        if not block:
            return {}
        refs = {}
        for ident, name, plane, freqs in re.findall(
                r'\[(\d+)\] = \{name=("(?:[^"\\]|\\.)*"),plane=(true|false),freqs=\{([^}]*)\}\}', block[1]):
            refs[int(ident)] = (json.loads(name), plane == 'true', freqs.split(',') if freqs else [])
        choices = [(math.dist(anchor, (x, y)), ident, name)
                   for ident, name, x, y, _ in AIRFIELDS.get(theatre, [])
                   if str(owners.get(ident, '')).upper() == 'BLUE'
                   and ident in refs and refs[ident][1]]
        if not choices:
            return {}
        _, ident, name = min(choices)
        result = {'main_airbase_name': name}
        result.update({'main_airbase_tower_freq_' + str(i): freq
                       for i, freq in enumerate(refs[ident][2], 1)})
        return result
    branches = re.split(r'(?:else)?if\s+env\.mission\.theatre\s*==\s*"([^"]+)"([^\n]*?)\bthen', trigger)
    for name, condition, body in zip(branches[1::3], branches[2::3], branches[3::3]):
        if name != theatre:
            continue
        if condition.strip():
            test = re.fullmatch(r'\s*and\s+(\w+)\s*==\s*"([^"]+)"\s*', condition)
            if not test or settings.get(test[1]) != test[2]:
                continue
        result = literals(body.split('\nend',1)[0])
        if 'main_airbase_name' in result:
            return result
    return {}


def altitude(air, settings, weather):
    if settings.get('allow_tanker_alt_override') == 'true':
        meters = settings.get('tankerAlt_override','')
        if 'tankerAlt_override' in air and re.fullmatch(r'\d{1,6}(?:\.\d+)?', meters):
            return f'{float(meters)/0.3048:,.0f} ft'
    else:
        # Only evaluate the known TTI formula. Other releases may use different logic.
        cfg = literals(air)
        base, density = weather.get('clouds.base'), weather.get('clouds.density')
        compact = re.sub(r'\s+', '', air)
        if (base is not None and density is not None and 'tankerAlt=aboveCloudBase' in compact
                and 'aboveCloudBase=cloudBase+cloudDensity+cloudBaseIncrease' in compact
                and 'ifcloudBase<cloudBaseTankerThresholdthenaboveCloudBase=cloudBase+cloudDensity+cloudBaseIncrease+4000' in compact
                and all(cfg.get(k,'').isdigit() for k in ('cloudBaseIncrease','cloudBaseTankerThreshold'))):
            meters = base + density + float(cfg['cloudBaseIncrease'])
            if base < float(cfg['cloudBaseTankerThreshold']):
                meters += 4000
            return f'{meters/0.3048:,.0f} ft'
    return ''


def station(air, key, values):
    # Read the group radio, excluding route beacon frequencies and commented-out actions.
    end = re.search(r'\["name"\]\s*=\s*'+re.escape(key)+r'\s*,\s*\["communication"\][^{}]{0,350}', air)
    if not end:
        return '', ''
    calls = re.findall(r'\["callsign"\]\s*=\s*\{[^{}]*?\["name"\]\s*=\s*"([^"]+)"', air[:end.start()])
    freq = re.search(r'\["frequency"\]\s*=\s*([\w.]+)', end[0])
    radio = frequency(values.get(freq[1],freq[1])) if freq else ''
    return re.sub(r'(\D)(\d)(\d)$',r'\1 \2-\3',calls[-1]) if calls else '', radio


def map_flags(model,settings=None):
    flags = inputs(model)[-1].copy()
    if settings is None:
        settings = {f.key:f.value for text in model.edited().values() for f in fields(text)
                    if f.kind != 'pool'}
    flags.update({k:v.strip('"') for k,v in settings.items()
                  if k.endswith('_map_type') or CARRIER_SWITCH.fullmatch(k)})
    return flags


def carrier_theatre(theatre, flags):
    """Mirror carrierOpsTheatre in TTI Global Functions SP.lua."""
    if any(CARRIER_SWITCH.fullmatch(k) and v in ('false',False) for k,v in flags.items()):
        return False
    if theatre in ('Nevada','Afghanistan'):
        return False
    if theatre == 'GermanyCW' and flags.get('germanycw_map_type') != 'Hannover':
        return False
    return flags.get('iraq_map_type') not in ('iraq_baghdad','iraq_kurdistan')


def mission_card(model, saved=None):
    trigger, boss, air, fleet, flags = inputs(model)
    settings = {f.key:f.value.strip('"') for text in model.edited().values()
                for f in fields(text) if f.kind != 'pool'}
    enabled = lambda key: settings.get(key) == 'true'
    weather = {**model.weather.original, **model.weather.changes}
    theatre = model.weather.theatre
    era = settings.get('mission_era')
    modern = era in ('modern','cold_war')
    data, channels = literals(air), literals(trigger)
    if getattr(model,'map_plan',None):
        data.update(model.map_plan.tankers)
    support, carriers, towers = [], [], []
    if modern:
        name, radio = station(air, '"USA AWACS"', data)
        if radio:
            support.append(Row(name or 'AWACS', 'AWACS', radio))
        height = altitude(air, settings, weather)
        for key, prefix, plane, role in (
                ('boom_fast','Tex','kc135_fast','Boom'), ('boom_slow','Arco','kc135_slow','Boom'),
                ('basket','Shell','135mprs','Basket')):
            field = 'tanker_'+key
            if not enabled(field+'_enable'):
                continue
            label = prefix+'TankerTacan'
            name, radio = station(air, 'tanker_'+plane+'_name', data)
            radio = radio or frequency(channels.get(label+'Frequency','').split(' ')[0])
            ch, band = channels.get(label+'Channel'), channels.get(label+'Band')
            nav = ch+band+'  A/A' if ch and band in ('X','Y') else ''
            speed = settings.get(field+'_speed_tas_kts')
            detail = [data.get('tanker_'+plane+'_type'),height,speed and speed+' KTAS']
            if radio or nav:
                support.append(Row((name or channels.get(label+'Callsign',prefix))+'   /   '+role,
                                   '   ·   '.join(filter(None,detail)), radio, nav))

    def call(method):
        m = re.search(r'(?m)^\s*'+method+r'\s*\(\s*([\d.]+)\s*(?:,\s*"([^"]+)")?', boss)
        return m.groups() if m else ('', '')
    carrier_ops = carrier_theatre(theatre,map_flags(model,settings))
    for key, name in CARRIERS.items():
        if (not carrier_ops or name not in fleet or not enabled('cv_'+key.lower()+'_enable')
                or not (era=='ww2' if key=='Essex' else modern)):
            continue
        radio, tacan, icls = fleet[name]
        if key == 'Cvn' and enabled('airboss_enable'):
            ch, band = call('airbossCVN:SetTACAN')
            if ch and band in ('X','Y'):
                tacan = ch + band
            icls = call('airbossCVN:SetICLS')[0] or icls
            if enabled('airboss_enable_tanker'):
                freq = frequency(call('carrierTanker:SetRadio')[0])
                channel, ident = call('carrierTanker:SetTACAN')
                speed = call('carrierTanker:SetSpeed')[0]
                if freq:
                    support.append(Row('Recovery tanker', 'AIRBOSS'+('   ·   '+speed+' KTAS' if speed else ''),
                                       freq, ' '.join(filter(None,(channel,ident)))))
            radios = {}
            for service in ('Marshal','LSO'):
                freq = frequency(call('airbossCVN:Set'+service+'Radio')[0])
                if freq:
                    radios.setdefault(freq,[]).append(service)
            carriers.extend(Row(' / '.join(labels), 'AIRBOSS', freq) for freq,labels in radios.items())
        nav = '   /   '.join(filter(None,(tacan, 'ICLS '+icls if icls else '')))
        carriers.append(Row(name,'',radio,nav))
    base = airfield(trigger,theatre,{**flags,**settings},model=model)
    if base:
        for i in ('1','2'):
            freq = frequency(base.get('main_airbase_tower_freq_'+i))
            if freq:
                towers.append(Row(base['main_airbase_name'],'',freq,'Tower'))
    if enabled('atis_enable') and theatre not in ('Normandy','MarianaIslandsWWII'):
        freq = frequency(settings.get('main_airbase_atis_freq'))
        if freq:
            towers.append(Row(base.get('main_airbase_name','Home airfield'),'',freq,'ATIS'))
    sections = tuple((title,rows) for title,rows in (
        ('Air support',support), ('Carriers',carriers), ('Airfield',towers)) if rows)
    clock = describe('start_time',weather['start_time']) if 'start_time' in weather else 'N/A'
    cloud = f"{weather['clouds.base']/0.3048:,.0f} ft" if 'clouds.base' in weather else 'N/A'
    qnh = f"{weather['qnh']*1.33322:.0f} hPa" if 'qnh' in weather else 'N/A'
    snapshot = (('START',clock), ('ERA',ERAS.get(era,'N/A')), ('CLOUD BASE',cloud), ('QNH',qnh))
    external = model.use_saved if saved is None else saved
    note = ('Saved Games snapshot. Export again if your external settings change.' if external else
            'Export snapshot. Support may only spawn when a compatible aircraft joins.')
    return Card(theatre or 'Mission', sections, note, snapshot)


NAV_PAGE = 'KNEEBOARD/IMAGES/INTEL_RADIO_FREQ_SP_2_WEATHER_NAV.jpg'


def weather_card(model):
    from tti.navigation import start, original, formats
    from tti.weather import PRESET, MPS_PER_KT, WIND_LEVELS
    w = {**model.weather.original, **model.weather.changes}
    terrain = model.weather.theatre
    home, point = start(model)
    blue = model.bullseye or original(model)
    def reading(key, fmt):
        return fmt(w[key]) if w.get(key) is not None else 'N/A'
    pressure = reading('qnh',lambda v:f'{v*1.33322:.0f} hPa    /    {v/25.4:.2f} inHg    /    {v:g} mmHg')
    clouds = reading(PRESET,lambda v:describe(PRESET,v)) if w.get(PRESET) else reading('clouds.density',lambda v:f'Density {v:g}/10')
    winds = []
    for level,name in WIND_LEVELS.items():
        key = 'wind.' + level
        speed, direction = w.get(key+'.speed'), w.get(key+'.dir')
        value = 'N/A'
        if speed is not None:
            bearing = f'{round(direction+180)%360:03}°' if direction is not None else 'N/A'
            value = 'Calm' if not speed else f'{bearing}   /   {speed/MPS_PER_KT:.1f} kt'
        winds.append((name,value))
    snapshot = (('START',reading('start_time',lambda v:describe('start_time',v))),
                ('TEMP',reading('season.temperature',lambda v:f'{v:g} °C')),
                ('VISIBILITY',reading('visibility.distance',lambda v:f'{v/1000:g} km')),
                ('CLOUD BASE',reading('clouds.base',lambda v:f'{v/.3048:,.0f} ft MSL')))
    return Card(terrain or 'Mission', (
        ('Weather', [('QNH',pressure),('Clouds',clouds), *winds]),
        ('Start   /   '+home,formats(terrain,point,include_xy=False)),
        ('Blue Bullseye',formats(terrain,blue,include_xy=False))),
        'Mission start only. Wind is FROM. Coordinates are for DCS simulation.', snapshot)
