"""Archive-backed operations. Read Lua as text only."""
import hashlib
import json
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from tti.core import ROOT, TOKEN, fields, quote, unquote, edit_script
from tti.carrier_settings import WIND, WIND_LABELS

FILES = ROOT / 'assets' / 'tti'
CARRIER = 'Carrier and Airboss Settings.lua'
BOSS = 'AIRBOSS_TTI_SP.lua'
SKINS = 'Aircraft_Liveries_TTI_SP.lua'
LEGACY = 'f72819484f271024d65b322c403f0d179d9b8cc32654523b0e32bff0878a2075'
DEFAULTS = {f.key:f.value for f in fields((FILES/CARRIER).read_text()) if f.key in WIND}


def member(z, name):
    paths = [p for p in z.namelist() if Path(p).name.lower() == name.lower()]
    default = 'l10n/DEFAULT/' + name
    if default in paths:
        return default
    return paths[0] if len(paths)==1 else None


def controller(z):
    path = member(z, BOSS)
    if not path:
        return None, 'missing'
    source = z.read(path).decode('utf-8-sig',errors='replace').replace('\r\n','\n').strip()
    if all(k in source for k in WIND) and 'startWindOverDeck' in source:
        return path, 'native'
    if hashlib.sha256(source.encode()).hexdigest() == LEGACY:
        return path, 'legacy'
    return path, 'custom'


def wind_values(script):
    return {f.key:f.value for f in fields(script) if f.key in WIND_LABELS}


def validate_wind(values):
    if not WIND.keys() <= values.keys() <= WIND_LABELS.keys() or values['carrier_wod_enable'] not in ('true','false'):
        raise ValueError('Incomplete wind settings')
    for key, value in values.items():
        if key != 'carrier_wod_enable' and (not isinstance(value, str) or not re.fullmatch(r'\d+(?:\.\d+)?', value)):
            raise ValueError('Invalid value for '+WIND_LABELS[key])
        if key.endswith('_target_kts') and float(value) <= 0:
            raise ValueError(WIND_LABELS[key]+' must be greater than zero.')
    if float(values['carrier_wod_min_ship_kts']) > float(values['carrier_wod_max_ship_kts']):
        raise ValueError('Minimum ship speed exceeds maximum ship speed.')
    if float(values['carrier_wod_leg_nm']) < 1:
        raise ValueError('Use a travel leg of at least 1 NM.')


def apply_native_wind(script, changes, values):
    """Use one set of edits for the table, Wind over Deck and older presets."""
    controls = {f.key:f for f in fields(script) if f.key in WIND_LABELS}
    if not WIND.keys() <= controls.keys():
        return False
    if not values.keys() <= controls.keys():
        raise ValueError('This mission does not include the selected deck wind targets.')
    edits = changes.setdefault(CARRIER, {})
    for key, value in values.items():
        f = controls[key]
        if f.value == value or (f.kind == 'number' and float(f.value) == float(value)):
            edits.pop(f.line, None)
        else:
            edits[f.line] = value
    if not edits:
        changes.pop(CARRIER, None)
    return True


def add_wind(script, values):
    validate_wind(values)
    old = wind_values(script)
    if values.keys() - WIND.keys() - old.keys():
        raise ValueError('This mission does not include the selected deck wind targets.')
    changes = {f.line:values[f.key] for f in fields(script) if f.key in values}
    script = edit_script(script,changes)
    missing = [k+' = '+values[k] for k in DEFAULTS if k not in old]
    if missing:
        script += '\n\n-- Dynamic carrier wind over deck\n'+'\n'.join(missing)+'\n'
    return script


@dataclass
class Start:
    location: str
    mode: str
    spans: list
    link: str | None = None


def start_of(m, slot):
    if not slot.safe:
        return None
    # Only touch direct fields of route.points[1]. Do not edit nested tasks.
    path = []
    values = {}
    for token in TOKEN.finditer(m, slot.start, slot.end):
        if token[0] == '{':
            key = re.search(r'\[(?:"(\w+)"|(\d+))\]\s*=\s*$',m[max(slot.start,token.start()-100):token.start()])
            path.append((key[1] or key[2]) if key else '')
        elif token[0] == '}':
            if path[1:] == ['route','points','1']:
                break
            path.pop()
        elif path[1:] == ['route','points','1'] and token[0].startswith('"'):
            key = token[0][1:-1]
            if key in ('type','action'):
                match = re.compile(r'\]\s*=\s*"([^"]+)"').match(m,token.end())
                if match:
                    values[key] = (match[1],match.span(1))
            if key in ('linkUnit', 'helipadId'):
                match = re.compile(r'\]\s*=\s*"?(\d+)"?(?=\s*[,;}])').match(m,token.end())
                if match:
                    values[key] = match[1]
    if 'type' not in values or 'action' not in values:
        return None
    for kind,action,location in [('TakeOffGround','From Ground Area','Ground'),
                                 ('TakeOffParking','From Parking Area','Ramp')]:
        for hot in (False,True):
            if (values['type'][0], values['action'][0]) != (kind+('Hot' if hot else ''),action+(' Hot' if hot else '')):
                continue
            return Start(location,'Hot' if hot else 'Cold',
                         [(*values['type'][1],kind,'Hot'),(*values['action'][1],action,' Hot')],
                         values.get('linkUnit') or values.get('helipadId'))
    return None


def start_edits(model):
    for gid,mode in model.start_changes.items():
        if getattr(model,'map_plan',None) and gid in model.map_plan.aircraft:
            continue
        if mode not in ('Hot','Cold') or gid not in model.starts:
            raise ValueError('Unsupported player start')
        if gid not in model.disabled:
            for a,b,base,suffix in model.starts[gid].spans:
                yield a,b,base+(suffix if mode=='Hot' else '')


def rat_group(table):
    side = 'Red' if '_Red_' in table else 'Blue'
    era = next((e for e in ('Modern','Cold War','Korean War','WW2') if e.replace(' ','_') in table),'Carrier')
    return side,era


def rat_side(key):
    if 'red' in key.lower():
        return 'Red'
    if key in {'enable_rat_f10_menu','air_traffic_flight_level','max_distance_destination',
               'large_allow_immortal','large_allow_invisible','fighter_jet_combat_mode',
               'fighter_jet_immortal','fighter_jet_invisible'}:
        return 'Shared'
    return 'Blue'


RAT_TYPES = {'f18c':'fa_18c_hornet','f14a':'f_14a_135_gr','f14b':'f_14b',
             'e2d':'e2d_awacs','s3b':'s3b','f4':'f_4e','a6e':'a6e','av8b':'av8b','su33':'su_33'}


def skin_type(key):
    return key.split('_',1)[1].removesuffix('_livery_id').casefold()


CATALOG = json.loads((ROOT/'assets/liveries.json').read_text(encoding='utf8'))
SKIN_TYPES = json.loads((ROOT/'assets/livery-types.json').read_text(encoding='utf8'))


class Liveries:
    def __init__(self,z=None,source_path=None):
        self.types = {}
        self.spawn_links = {}
        self.path = member(z,SKINS) if z else None
        data = z.read(self.path) if self.path else (source_path or FILES/SKINS).read_bytes()
        self.bom = data.startswith(b'\xef\xbb\xbf')
        self.source = data.decode('utf-8-sig')
        self.entries = {f.key:f for f in fields(self.source) if f.kind=='string' and
                        re.fullmatch(r'(blue|red)_\w+_livery_id',f.key)}
        self.changes = {}
        self.blank = {k for k,f in self.entries.items() if f.value=='""' and
                      re.search('needs to be empty|leave blank',f.context+' '+self.source.splitlines()[f.line],re.I)}
        self.options = defaultdict(set)
        for source in (self.source,(FILES/SKINS).read_text(encoding='utf-8-sig')):
            for f in fields(source):
                if f.kind=='string' and re.fullmatch(r'(blue|red)_\w+_livery_id',f.key):
                    self.options[skin_type(f.key)].add(unquote(f.value))
                elif f.kind=='pool' and f.value=='true' and f.table.endswith('_RAT_liveries'):
                    typ=RAT_TYPES.get(f.table.split('_')[0])
                    if typ:
                        self.options[typ].add(f.key)

    def aircraft(self,key):
        if key == 'blue_MF1_livery_id' and key not in self.types:
            return 'Mirage-F1CE'
        return self.types.get(key) or SKIN_TYPES.get(skin_type(key),'')

    def catalogue(self,key):
        return CATALOG.get(self.aircraft(key),{})

    def value(self,key):
        return self.changes.get(key,unquote(self.entries[key].value))

    def set(self,key,value):
        if key not in self.spawn_links and value==unquote(self.entries[key].value):
            self.changes.pop(key,None)
        else:
            self.check(key,value)
            self.changes[key]=value

    def check(self,key,value):
        if key in self.blank:
            raise ValueError('The TTI Lua explicitly requires this livery to stay blank.')
        if key not in self.entries or not isinstance(value,str) or not value.strip() or not value.isprintable():
            raise ValueError('Enter a single printable livery name for an existing AI variable.')

    def render(self):
        for key,value in self.changes.items():
            self.check(key,value)
        result=edit_script(self.source,{self.entries[k].line:quote(v) for k,v in self.changes.items()})
        return result.encode('utf-8-sig' if self.bom else 'utf-8')
