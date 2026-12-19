"""Read and patch individual DCS weather fields without executing mission Lua."""
import json
import math
import re
from zipfile import ZipFile

from tti.core import ROOT, TOKEN, quote, unquote

ARCHIVE = ROOT / 'assets/clouds.zip'
with ZipFile(ARCHIVE) as z:
    CLOUDS = json.loads(z.read('TTI_Cloud_Presets.json'))['presets']
# Briefing Room Database/WeatherPresets/LightRain.ini, ordered as in the editor.
for row, preset in zip(CLOUDS[-4:], ('RainyPreset4','RainyPreset5','RainyPreset6','NEWRAINPRESET4')):
    row.update(lua_id=preset, mapping='Briefing Room LightRain.ini')
NAMES = {x['lua_id']: x['name'] for x in CLOUDS}
BASES = json.loads((ROOT / 'assets/cloud-bases.json').read_text(encoding='utf8'))
AIRFIELDS = json.loads((ROOT / 'assets/airfields.json').read_text(encoding='utf8'))
LIMITS = {
    'start_time': ('Mission time', 0, 86399),
    'clouds.density': ('Legacy cloud density', 0, 10),
    'clouds.iprecptns': ('Legacy precipitation', 0, 4),
    'clouds.base': ('Cloud base (m MSL)', 0, 20000),
    'season.temperature': ('Temperature (°C)', -80, 60),
    'qnh': ('QNH (mmHg)', 600, 850),
    'visibility.distance': ('Visibility (m)', 0, 100000),
    'groundTurbulence': ('Turbulence', 0, 60),
}
for level, label in [('atGround','Surface'),('at2000','2,000 m'),('at8000','8,000 m')]:
    LIMITS['wind.'+level+'.speed'] = (label+' speed (m/s)', 0, 100)
    LIMITS['wind.'+level+'.dir'] = (label+' toward (°)', 0, 360)
PRESET = 'clouds.preset'


def describe(key, value):
    if key == PRESET:
        return NAMES.get(value, value)
    if key == 'start_time':
        seconds = int(value)
        return f'{seconds//3600:02}:{seconds//60%60:02}:{seconds%60:02}'
    return f'{value:g}'


class Weather:
    def __init__(self, source):
        self.changes = {}
        self.original = {}
        self.spans = {}
        self.cloud_pos = None
        self.theatre = ''
        self.ambiguous = set()
        # Restrict matches to direct members. A mission also has many group start_time fields.
        stack = []
        for token in TOKEN.finditer(source):
            if token[0] == '{':
                match = re.search(r'\["(\w+)"\]\s*=\s*$', source[max(0,token.start()-100):token.start()])
                stack.append(match[1] if match else '')
                if stack == ['', 'weather', 'clouds']:
                    self.cloud_pos = token.end()
            elif token[0] == '}':
                stack.pop()
            elif token[0].startswith('"') and stack and (len(stack)==1 or stack[1]=='weather'):
                key = token[0][1:-1]
                if len(stack)==1 and key not in ('start_time','theatre'):
                    continue
                path = '.'.join(stack[2:]+[key])
                if path not in LIMITS and path not in (PRESET, 'theatre'):
                    continue
                v = re.compile(r'\]\s*=\s*("[^"\n]*"|[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)\s*,').match(source,token.end())
                if not v:
                    continue
                if path == 'theatre':
                    self.theatre = unquote(v[1])
                    continue
                if path in self.spans:
                    self.ambiguous.add(path)
                self.original[path] = unquote(v[1]) if path==PRESET else float(v[1])
                self.spans[path] = (v.start(1), v.end(1), token.start()-1, v.end())
        if self.cloud_pos is not None:
            self.original.setdefault(PRESET, None)

    def validate(self, changes):
        for key, value in changes.items():
            if key not in self.original or key in self.ambiguous:
                raise ValueError(f'Unsupported mission field {key}')
            if key == PRESET:
                if value is not None and (not isinstance(value,str) or value not in NAMES):
                    raise ValueError('Unknown cloud preset')
            else:
                _, low, high = LIMITS[key]
                if type(value) not in (int,float) or not low <= value <= high or (
                        key in ('start_time','clouds.density','clouds.iprecptns') and int(value)!=value):
                    raise ValueError(f'Invalid {key} ({low} to {high})')

    def update(self, changes):
        self.validate(changes)
        for key, value in changes.items():
            if value == self.original[key]:
                self.changes.pop(key,None)
            else:
                self.changes[key] = value

    def edits(self):
        self.validate(self.changes)
        for key, value in self.changes.items():
            if key == PRESET and key not in self.spans:
                if value is not None:
                    yield self.cloud_pos,self.cloud_pos,'\n\t\t\t["preset"] = '+quote(value)+','
                continue
            start,end,left,right = self.spans[key]
            if value is None:
                yield left,right,''
            else:
                yield start,end,quote(value) if key==PRESET else (str(int(value)) if value == int(value) else repr(value))


def start_fields(model):
    fields = AIRFIELDS.get(model.weather.theatre, [])
    result = {}
    for slot in model.slots:
        start = model.starts.get(slot.group_id)
        if not fields or not start or start.location=='Carrier' or slot.group_id in model.disabled:
            continue
        body = model.m[slot.start:slot.end]
        coord = {}
        for k,v in re.findall(r'\["(x|y|airdromeId)"\]\s*=\s*(-?[\d.]+)',body):
            coord.setdefault(k,float(v))
        if 'x' not in coord or 'y' not in coord:
            continue
        def distance(f):
            return math.hypot(coord['x']-f[2], coord['y']-f[3])
        field = next((f for f in fields if f[0]==coord.get('airdromeId')),None)
        if field is None:
            field = min(fields,key=distance)
            if distance(field)>5000:
                continue
        result[field[1]] = field[4]
    return result


def decode(report, elevation=0):
    """Return a partial update. Never import observation time, date or unreported layers."""
    body = re.split(r'\s+(?:RMK|TEMPO|BECMG|NOSIG)\b',report.strip().upper().rstrip('='))[0]
    head = re.match(r'(?:(?:METAR|SPECI)\s+)?(?:COR\s+)?([A-Z][A-Z0-9]{3})\s+(\d{6}Z)\b',body)
    if not head:
        raise ValueError('Include the station and observation time, e.g. KLSV 191755Z.')
    if len(re.findall(r'\b[A-Z][A-Z0-9]{3}\s+\d{6}Z\b',body))!=1:
        raise ValueError('Paste just one station report.')
    changes = {}
    notes = [head[1]+'  ·  '+head[2]]
    def find(expr):
        return re.search(r'(?:^|\s)'+expr+r'(?=\s|$)',body)
    w = find(r'(\d{3}|VRB)(\d{2,3})(?:G(\d{2,3}))?(KT|MPS|KMH)')
    if w:
        if w[1]!='VRB' and int(w[1])>360:
            raise ValueError('Invalid wind direction.')
        changes['wind.atGround.speed'] = round(int(w[2])*{'KT':0.514444,'MPS':1,'KMH':1/3.6}[w[4]],2)
        if w[1]!='VRB' and int(w[2]) and int(w[1])<=360:
            changes['wind.atGround.dir'] = (int(w[1])+180)%360
        if w[1]=='VRB' or w[3]:
            notes.append('Variable direction and gusts omitted')
    t = find(r'(M?\d{2})/(?:M?\d{2}|//)?')
    if t:
        changes['season.temperature'] = int(t[1].replace('M','-'))
    p = find(r'([QA])(\d{4})')
    if p:
        changes['qnh'] = round(int(p[2])*(0.750061683 if p[1]=='Q' else 0.254),2)
    visibility = find(r'(\d{4})(?:NDV)?')
    miles = find(r'([MP]?)(?:(\d+) )?(\d+)(?:/(\d+))?SM')
    if miles:
        if miles[4]=='0':
            raise ValueError('Invalid visibility')
        changes['visibility.distance'] = round((int(miles[2] or 0)+int(miles[3])/int(miles[4] or 1))*1609.344)
    elif visibility or 'CAVOK' in body:
        changes['visibility.distance'] = 10000 if not visibility or visibility[1]=='9999' else int(visibility[1])
    layers = re.findall(r'\b(FEW|SCT|BKN|OVC|VV)(\d{3})(?:CB|TCU)?\b',body)
    rain = find(r'[+-]?(?:SH|TS|FZ)?(?:RA|DZ)')
    if layers or rain:
        if layers:
            changes['clouds.base'] = max(0,round(min(int(n) for _,n in layers)*30.48+elevation))
        if rain:
            candidates = ['RainyPreset4','RainyPreset5','RainyPreset6','NEWRAINPRESET4'] if '-' in rain[0] else ['RainyPreset1','RainyPreset2','RainyPreset3']
        else:
            ranges = {'FEW':(1,4), 'SCT':(5,12), 'BKN':(13,20), 'OVC':(21,27), 'VV':(21,27)}
            first,last = max(ranges[k] for k,_ in layers)
            candidates = [f'Preset{i}' for i in range(first,last+1)]
        def mismatch(preset):
            low,high = BASES[preset]
            base = changes.get('clouds.base',low)
            return max(0,low-base,base-high)
        changes[PRESET] = min(candidates,key=mismatch)
        notes.append('Approximate cloud match')
        if mismatch(changes[PRESET]):
            notes.append('Base outside suggested preset range')
    elif find(r'(?:CAVOK|CLR|SKC|NSC|NCD)'):
        changes[PRESET] = None
        changes['clouds.density'] = changes['clouds.iprecptns'] = 0
        notes.append('Clear sky approximation')
    if find(r'[+-]?(?:TS|SH|FZ)?(?:SN|FG|BR|HZ|GR|GS|PL|TS)'):
        notes.append('Special weather omitted')
    if not changes:
        raise ValueError('No supported observations found.')
    return changes, '  •  '.join(notes)

