"""Optional aircraft definitions. Only generated data goes into a new mission."""
from dataclasses import asdict, dataclass
import json
import math
import re
from zipfile import ZipFile

from tti.core import Slot, patches, quote
from tti.zones import tables, zone_span, ZoneList

FILENAME = 'TTI_Mod_Aircraft.lua'
PREFIX = 'l10n/DEFAULT/'
SCRIPT = PREFIX + FILENAME
RESOURCE = PREFIX + 'mapResource'
HEADER = '-- TTI mod aircraft v1 '
ERAS = ('Modern', 'Cold War', 'Cold War / Modern', 'Korean War', 'World War II')
ROLES = {'Fighter': 'CAP', 'Attacker': 'CAS', 'Helicopter': 'Helo', 'Transport': 'Transport'}
TYPE = re.compile(r'[A-Za-z0-9][A-Za-z0-9_. +()/-]{0,79}')


def validate_stores(stores):
    seen = set()
    for station, clsid in stores:
        if (type(station) is not int or not 1 <= station <= 64 or station in seen
                or not isinstance(clsid, str) or not re.fullmatch(r'[ -~]{1,180}', clsid)):
            raise ValueError('Unsupported pylon or store in this loadout.')
        seen.add(station)


def clean_text(value, limit=180):
    return isinstance(value, str) and len(value) <= limit and value.isprintable()


def portable_property(key):
    # DCS assigns these per aircraft. Never copy a second unit's identity.
    return (clean_text(key, 96) and bool(key) and not key.isdigit() and
            key.casefold() not in {'stn_l16', 'sadl_tn', 'tn_idm_lb', 'persistentaircraftkey',
                                   'unitid', 'groupid', 'onboard_num'} and 'callsign' not in key.casefold())


@dataclass(frozen=True, kw_only=True)
class Equipment:
    stores: tuple = ()
    chaff: int | None = None
    flare: int | None = None
    gun: int | float = 100
    ammo_type: int | None = None
    livery: str = ''
    properties: tuple = ()

    def check_equipment(self, fuel):
        if type(fuel) not in (int, float) or not 0 < fuel <= 250000:
            raise ValueError('Enter internal fuel in kilograms.')
        if type(self.gun) not in (int, float) or not 0 <= self.gun <= 100:
            raise ValueError('Invalid gun ammunition percentage.')
        if self.ammo_type is not None and (type(self.ammo_type) is not int or not 0 <= self.ammo_type <= 65535):
            raise ValueError('Invalid ammunition type.')
        for count in (self.chaff, self.flare):
            if count is not None and (type(count) is not int or not 0 <= count <= 10000):
                raise ValueError('Invalid countermeasure count.')
        validate_stores(self.stores)
        if not clean_text(self.livery) or len(self.properties) > 128:
            raise ValueError('Invalid aircraft livery or options.')
        seen = set()
        for key, value in self.properties:
            if (not portable_property(key) or key in seen or
                    not (type(value) is bool or clean_text(value, 256) or
                         (type(value) in (int, float) and abs(value) <= 1e15 and math.isfinite(value)))):
                raise ValueError('Invalid aircraft option.')
            seen.add(key)


@dataclass(frozen=True)
class Loadout(Equipment):
    fuel: int | float

    def __post_init__(self):
        self.check_equipment(self.fuel)


@dataclass(frozen=True)
class Mod(Equipment):
    aircraft: str
    kind: str
    era: str
    fuel: int | float
    player: bool = True
    blue: bool = True
    red: bool = True
    module: str = ''
    blue_loadout: Loadout | None = None
    red_loadout: Loadout | None = None

    def __post_init__(self):
        if not isinstance(self.aircraft, str) or not TYPE.fullmatch(self.aircraft) or self.aircraft != self.aircraft.strip():
            raise ValueError('Enter the exact aircraft type used by DCS.')
        if not isinstance(self.module, str) or (self.module and not TYPE.fullmatch(self.module)):
            raise ValueError('Invalid DCS plugin ID.')
        if self.kind not in ROLES or self.era not in ERAS:
            raise ValueError('Choose an aircraft type and a recommended era.')
        self.check_equipment(self.fuel)
        for override in (self.blue_loadout, self.red_loadout):
            if override is not None and not isinstance(override, Loadout):
                raise ValueError('Invalid AI loadout.')
        flags = self.player, self.blue, self.red
        if not any(flags) or any(type(flag) is not bool for flag in flags):
            raise ValueError('Choose a player slot or at least one coalition.')

    @property
    def label(self):
        return self.aircraft

    @property
    def group_name(self):
        return f'[{ROLES[self.kind]}] {self.label} - TTI Mod'

    @property
    def helicopter(self):
        return self.kind == 'Helicopter'

    def templates(self):
        # Air combat pools use CAP for both fighters and light attack aircraft.
        family = {'Helicopter': 'helo', 'Transport': 'transport'}.get(self.kind, 'cap')
        slug = re.sub('[^a-z0-9]+', '_', self.aircraft.lower()).strip('_')
        return {f'{side}_{family}_mod_{slug}': (side, 'air', self.aircraft)
                for side in ('blue', 'red') if getattr(self, side)}


def read_mods(records):
    def equipment(record):
        if not isinstance(record, dict):
            raise ValueError('Expected an aircraft or loadout record.')
        return {**record, 'stores': tuple(tuple(p) for p in record['stores']),
                'properties': tuple(tuple(p) for p in record.get('properties', ()))}

    try:
        if not isinstance(records, list) or len(records) > 64:
            raise ValueError('Expected a list of up to 64 aircraft.')
        result = []
        for record in records:
            values = equipment(record)
            for field in ('blue_loadout', 'red_loadout'):
                if values.get(field) is not None:
                    values[field] = Loadout(**equipment(values[field]))
            result.append(Mod(**values))
        return tuple(result)
    except (TypeError, KeyError, ValueError) as exc:
        raise ValueError(f'Invalid aircraft mod data. {exc}') from exc


def imported(archive):
    if SCRIPT not in archive.namelist():
        return ()
    with archive.open(SCRIPT) as source:
        line = source.readline(2 * 1024**2).decode('utf-8-sig')
    if not line.startswith(HEADER):
        raise ValueError('Unrecognized TTI_Mod_Aircraft.lua. Use a clean TTI mission.')
    return read_mods(json.loads(line[len(HEADER):]))


def payloads(text):
    """Read literal UnitPayloads data, never eval mod Lua or extract ZIP members."""
    from tti.map_plan import Record
    aircraft, presets, stations = '', {}, {}
    for path, a, b in tables(text):
        if len(path) == 1:
            data = Record(text, a, b).data
            aircraft = data.get('unitType') or data.get('name', '')
        elif len(path) == 3 and path[1] == 'payloads':
            name = Record(text, a, b).data.get('name')
            if name and path[2] in stations:
                stores = tuple(sorted(stations[path[2]]))
                # Validate the entire preset, including duplicate stations.
                validate_stores(stores)
                presets[name] = stores
        elif len(path) == 5 and path[1] == 'payloads' and path[3] == 'pylons':
            data = Record(text, a, b).data
            stations.setdefault(path[2], []).append((int(data['num']), data['CLSID']))
    if not TYPE.fullmatch(aircraft):
        raise ValueError('No literal DCS unit type found.')
    return aircraft, presets


def next_id(mission, field):
    return 1 + max((int(v) for v in re.findall(r'\["'+field+r'"\]\s*=\s*(\d+)', mission)), default=0)


def stage(model, mods):
    """Rebuild only our overlay so existing script, map and option offsets stay valid."""
    if len(mods) + len(model.imported_mods) > 64:
        raise ValueError('Up to 64 mod aircraft can be added to a mission.')
    slots = [s for s in model.slots if not s.pending]
    types = {s.aircraft.casefold() for s in slots}
    templates = {k: v for k, v in model.database.items() if k not in model.mod_keys}
    keys = set()
    by_type = {mod.aircraft: mod for mod in model.imported_mods}
    types.update(typ.casefold() for typ in by_type)
    if mods and not model.first_mod_id:
        model.first_mod_id = next_id(model.m, 'groupId')
    for index, mod in enumerate(mods):
        if mod.aircraft.casefold() in types or mod.templates().keys() & templates.keys():
            raise ValueError(f'{mod.aircraft} is already available or conflicts with an existing aircraft.')
        if mod.player:
            slots.append(Slot(model.first_mod_id + index, mod.group_name, mod.aircraft, 1,
                              0, 0, -1, 0, True, '', pending=True))
        types.add(mod.aircraft.casefold())
        keys.update(mod.templates())
        templates.update(mod.templates())
        by_type[mod.aircraft] = mod
    model.mods = tuple(mods)
    model.mod_keys = keys
    model.mod_types = by_type
    model.database = templates
    model.slots = slots


def lua(value, depth=0):
    """DCS data tables with the indentation used by the native mission reader."""
    if isinstance(value, dict):
        pad = '\t' * depth
        items = [f'{pad}\t[{lua(k)}] = {lua(v, depth+1)},\n' for k, v in value.items()]
        return '{\n' + ''.join(items) + pad + '}' if items else '{}'
    if isinstance(value, str):
        return quote(value)
    return json.dumps(value, allow_nan=False)


def flight(mod, name, xy, number, client=False, side=None):
    x, y = xy
    alt, speed = (900, 55) if mod.helicopter else (3000, 160)
    point = dict(alt=alt, alt_type='RADIO' if client else 'BARO', speed=speed, x=x, y=y)
    fit = (getattr(mod, side + '_loadout') if side else None) or mod
    payload = dict(fuel=fit.fuel, gun=fit.gun, pylons={n: {'CLSID': v} for n, v in fit.stores})
    for key in ('chaff', 'flare', 'ammo_type'):
        if getattr(fit, key) is not None:
            payload[key] = getattr(fit, key)
    call = number % 9 + 1
    unit = dict(point, skill='Client' if client else 'High', type=mod.aircraft, name=name+'-1',
                heading=0, psi=0, payload=payload, onboard_num=f'{800 + number:03d}',
                callsign={1: 1, 2: call, 3: 1, 'name': f'Enfield{call}1'})
    if fit.livery:
        unit['livery_id'] = fit.livery
    if fit.properties:
        unit['AddPropAircraft'] = dict(fit.properties)
    waypoint = dict(point, type='Turning Point', action='Turning Point', ETA=0, ETA_locked=True,
                    speed_locked=True, task={'id': 'ComboTask', 'params': {'tasks': {}}})
    task = 'CAS' if mod.helicopter or (client and mod.kind == 'Attacker') else (
        'Transport' if mod.kind == 'Transport' else 'CAP')
    return dict(name=name, task=task, tasks={}, units={1: unit}, x=x, y=y, start_time=0,
                route={'points': {1: waypoint}}, communication=True, radioSet=False,
                modulation=0, frequency=251, hidden=not client, lateActivation=not client,
                uncontrolled=False, taskSelected=True)


def database_script(model):
    from tti.core import fields
    from tti.identity import ERAS
    from tti.operations import rat_group
    mods = model.imported_mods + model.mods
    header = HEADER + json.dumps([asdict(mod) for mod in mods], separators=(',', ':'))
    if len(header) + 1 > 2 * 1024**2:
        raise ValueError('These mod aircraft exceed the import size limit. Use fewer templates.')
    entries = {}
    for i, mod in enumerate(mods):
        for key, (side, _, _) in mod.templates().items():
            entries[key] = dict(side=side.upper(), category='HELICOPTER' if mod.helicopter else 'AIRPLANE',
                                group=flight(mod, key, (0, 0), i, side=side))
    # Read the actual table names in this mission. External Lua settings can
    # change pool contents and mission_era at runtime, so don't bake in either.
    pools = {}
    for name, script in model.scripts.items():
        if not name.startswith(('Air Mission Spawns - ', 'RAT')):
            continue
        for table in sorted({f.table for f in fields(script) if f.kind == 'pool'}):
            era = rat_group(table)[1] if name.startswith('RAT') else name.split(' - ')[1].removesuffix('.lua')
            pools[table] = next((k for k, label in ERAS.items() if label == era), 'shared')
    return (header + '\nlocal aircraft = ' + lua(entries) + '\nlocal pools = ' + lua(pools)
            + '\n' + REGISTER).encode('utf-8')


REGISTER = """
-- TTI has loaded the era and RAT lists. Only register aircraft requested by a pool.
local function register(item)
    local group = item.group
    local side = coalition.side[item.side]
    local category = Group.Category[item.category]
    local nation = country.id["CJTF_" .. item.side]
    group.units[1].skill = _G[string.lower(item.side) .. "_ai_aircraft_skill"] or "High"
    coalition.addGroup(nation, category, group)
    GROUP:NewTemplate(group, side, category, nation)
end

local requested = {}
for name, era in pairs(pools) do
    local pool = _G[name]
    if (era == mission_era or era == "shared") and type(pool) == "table" then
        for _, key in pairs(pool) do
            if aircraft[key] then requested[key] = aircraft[key] end
        end
    end
end
for key, item in pairs(requested) do
    local ok, err = pcall(register, item)
    if not ok then env.info("TTI mod aircraft " .. key .. " | " .. tostring(err)) end
end
"""


def resource_plan(model):
    """Allocate one ordinary DO SCRIPT FILE resource on first use, then reuse it."""
    with ZipFile(model.path) as source:
        if RESOURCE not in source.namelist():
            raise ValueError('No DCS mapResource in this mission.')
        mapping = source.read(RESOURCE).decode('utf-8')
    keys = {v: k for k, v in re.findall(r'\["(ResKey_Action_\d+)"\]\s*=\s*"([^"]+)"', mapping)}
    if model.imported_mods:
        if FILENAME not in keys or keys[FILENAME] not in model.m:
            raise ValueError('The existing mod aircraft database has no load trigger.')
        return mapping, None
    if FILENAME in keys:
        raise ValueError('This mission already references a mod database with no matching data.')
    blue = keys.get('TTI_DatabaseSpawning_Blue_Air_SP.lua')
    red = keys.get('TTI_DatabaseSpawning_Red_Air_SP.lua')
    maximum = re.search(r'\["maxDictId"\]\s*=\s*(\d+)', model.m)
    if not (blue and red and maximum) or '}' not in mapping:
        raise ValueError('No supported TTI air template loader found in this mission.')
    number = max(int(maximum[1]), *(int(v) for v in re.findall(r'ResKey_\w+?_(\d+)', mapping))) + 1
    key = f'ResKey_Action_{number}'
    end = mapping.rindex('}')
    mapping = mapping[:end] + '\t["'+key+'"] = "'+FILENAME+'",\n' + mapping[end:]
    return mapping, (blue, red, key, number)


def attach(mission, trigger, action_tables):
    """Keep DCS's compiled trigger and its Mission Editor representation in sync."""
    blue, red, key, number = trigger
    def calls(k):
        return 'a_do_script_file(getValueResourceByKey(\\"'+k+'\\"));'
    original = calls(blue) + calls(red)
    if mission.count(original) != 1 or len(action_tables) != 1:
        raise ValueError('Expected a single TTI Blue/Red air database trigger. No scripts were changed.')
    index, start, end = action_tables[0]
    if not re.search(r'\['+index+r'\]\s*=\s*"'+re.escape(original)+r'"', mission):
        raise ValueError('DCS air database trigger copies disagree.')
    actions = mission[start:end]
    if (re.findall(r'\["file"\]\s*=\s*"([^"]+)"', actions) != [blue, red]
            or re.findall(r'\["predicate"\]\s*=\s*"([^"]+)"', actions) != ['a_do_script_file']*2):
        raise ValueError('Unsupported air database trigger actions.')
    new = {i: dict(predicate='a_do_script_file', file=v) for i, v in enumerate((key, blue, red), 1)}
    pos = mission.index(original)
    maximum = re.search(r'\["maxDictId"\]\s*=\s*(\d+)', mission)
    return [(pos, pos, calls(key)), (start, end, lua(new, 4)), (*maximum.span(1), str(number))]


def inject(model, mission):
    """Apply last, after compaction and all map changes, including relocated Blue bases."""
    if not model.mods:
        return mission
    _, trigger = resource_plan(model)
    clients = [s for s in model.slots if s.pending and s.group_id not in model.disabled]
    actions, parents, counts = [], {}, {}
    modules = None
    for path, a, b in tables(mission):
        if trigger and len(path) == 4 and path[1] == 'trigrules' and path[-1] == 'actions':
            if trigger[0] in mission[a:b]:
                actions.append((path[2], a, b))
        if path == ('', 'requiredModules'):
            modules = a, b
        if path[1:4] != ('coalition', 'blue', 'country') or len(path) not in (7, 8):
            continue
        if path[5] not in ('plane', 'helicopter') or path[6] != 'group':
            continue
        if len(path) == 8 and path[-1].isdigit():
            counts[path[:-1]] = max(counts.get(path[:-1], 0), int(path[-1]))
        elif len(path) == 7:
            parents.setdefault(path[5], []).append((path, b-1))
    edits = attach(mission, trigger, actions) if trigger else []
    if modules:
        a, b = modules
        required = {model.mod_types[s.aircraft].module for s in clients}
        for name in sorted(required - {''}):
            if '[' + quote(name) + ']' not in mission[a:b]:
                edits.append((a+1, a+1, f'[{quote(name)}] = {quote(name)}, '))
    if clients:
        a, b = zone_span(mission)
        refs = {z.name: z.xy() for z in ZoneList(mission[a:b]).all}
        uid = next_id(mission, 'unitId')
        additions = {}
        for i, slot in enumerate(clients):
            mod = model.mod_types[slot.aircraft]
            kind = 'helicopter' if mod.helicopter else 'plane'
            base = 'mainBlueAirbase_helo' if mod.helicopter else 'mainBlueAirbase'
            choices = parents.get(kind, [])
            if base not in refs or not choices:
                raise ValueError(f'Cannot place {mod.label}. Missing Blue {kind} group table or {base}.')
            path, pos = max(choices, key=lambda pair: counts.get(pair[0], 0))
            counts[path] = counts.get(path, 0) + 1
            x, y = refs[base]
            # Space successive air starts, including those in a previously exported copy.
            number = len(model.imported_mods) + i
            xy = (x - 1200, y + 300 * (number + 1))
            group = flight(mod, slot.name, xy, number, client=True)
            group['groupId'] = slot.group_id
            group['units'][1]['unitId'] = uid + i
            additions.setdefault(pos, []).append(f'\t[{counts[path]}] = {lua(group,7)},\n' + '\t'*6)
        edits.extend((p, p, ''.join(groups)) for p, groups in additions.items())
    return patches(mission, edits)
