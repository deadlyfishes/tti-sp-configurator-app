"""Read-only index of TTI SP F10 marker commands. No mission code is run."""
import re
from dataclasses import dataclass
from zipfile import ZipFile

from tti.catalog import unit
from tti.core import TOKEN, fields
from tti.identity import current_era, ERAS
from tti.rosters import parse


@dataclass(frozen=True)
class Command:
    name: str
    category: str
    text: str
    side: str = ''
    role: str = ''
    note: str = ''
    keywords: str = ''
    blocked: str = ''


def normalize(text):
    return re.sub('[^a-z0-9]', '', text.casefold())


def matches(entry, query):
    haystack = normalize(' '.join((entry.name,entry.category,entry.text,entry.side,
                                  entry.role,entry.keywords,entry.note)))
    return all(normalize(word) in haystack for word in query.split())


def custom_groups(mission):
    # Match direct group names only. Aircraft units often have a numbered suffix.
    stack = []
    for token in TOKEN.finditer(mission):
        if token[0]=='{':
            stack.append({})
        elif token[0]=='}' and stack:
            data = stack.pop()
            name = data.get('name','')
            if 'units' in data and 'groupId' in data and re.fullmatch(
                    r'custom_(?:air|ground|sea|helo)[a-z0-9_ -]*', name):
                yield name
        elif stack and token[0] in ('"name"','"units"','"groupId"'):
            hit = re.match(r'\]\s*=\s*(?:"([^"]*)")?', mission[token.end():token.end()+200])
            if hit:
                stack[-1][token[0][1:-1]] = hit[1]


def inspect_mission(model):
    paid, extra = set(), set()
    with ZipFile(model.path) as archive:
        def script(name):
            path = 'l10n/DEFAULT/'+name
            return archive.read(path).decode('utf-8-sig') if path in archive.namelist() else ''
        zeus = script('zeus_markers.lua')
        categories = re.search(r'function ZeusTemplateCategory.*?ipairs\(\{([^}]+)',zeus,re.S)
        tokens = re.findall(r'"([^"]+)"',categories[1]) if categories else []
        if not tokens or 'S_EVENT_MARK_REMOVED' not in zeus:
            return '',set(),set(),set(),False
        blue = not re.search(r'(?m)^\s*allow_blue_zeus_units\s*=\s*false',script('TTI Global Functions SP.lua'))
        for side in ('Blue','Red'):
            for kind in ('Air','Ground'):
                source = script(f'TTI_DatabaseSpawning_{side}_{kind}_SP.lua')
                for block in re.finditer(r'(?ms)^local (SpawnTemps\w+)\s*=\s*\{(.*?)(?=^local SpawnTemps|^for i, Template|\Z)',source):
                    if 'Paid' in block[1]:
                        paid.update(parse(block[2],side.lower()))
                        paid.update(re.findall(r'(?m)^\s*\[\d+\]\s*=\s*TTI_GroundUnit\("([^"]+)"',block[2]))
                extra.update(re.findall(r'\["name"\]\s*=\s*"(infantry2?|convoy_template_(?:sea|ground)_(?:blue|red))"',source))
    extra.update(custom_groups(model.m))
    keys = {k for k in set(model.database)|extra if k==k.lower() and any(t in k for t in tokens)}
    return zeus,keys,paid,extra,blue


ROLES = dict(cap='CAP',cas='CAS',helo='Helicopter',transport='Transport',bombing='Bomber',
             antiship='Anti-ship',ar='Armor',ua='Support',inf='Infantry',arty='Artillery',
             ship='Ship',sub='Submarine',fort='Fortification',aa='Air defense')


def catalogue(model,pack,metadata):
    script,keys,paid,extra,blue = metadata
    era = ERAS[current_era(model)]
    pools = set()
    settings = {}
    for name,source in model.edited().items():
        active = name in (f'Air Mission Spawns - {era}.lua',f'Ground Mission Spawns - {era}.lua')
        for f in fields(source):
            if f.kind=='pool':
                if active and f.value=='true':
                    pools.add(f.key)
            elif f.kind=='bool':
                settings[f.key] = f.value=='true'
    for key in sorted(keys):
        if key in extra:
            side = key.split('_')[-1] if 'convoy' in key else ''
            category = 'Ships' if 'sea' in key else 'Aircraft' if 'air' in key else 'Helicopters' if 'helo' in key else 'Ground'
            name = key.replace('_',' ').title()
            typ, role = '', 'Mission group'
        else:
            side,domain,typ = model.database[key]
            name = pack.get('units',{}).get(typ,{}).get('name') or unit(model,key,{})[0]
            family = key.split('_')[1]
            role = ROLES.get(family,'CAS' if '_cas_' in key else family.upper())
            category = ('Helicopters' if family=='helo' else 'Aircraft' if domain=='air'
                        else 'Ships' if family in ('ship','sub') else 'Ground')
        blocked = ''
        if key in paid and not settings.get('ww2_asset_pack_enable'):
            blocked = 'WWII asset pack disabled'
        if side=='blue' and not blue:
            blocked = 'Blue Zeus disabled'
        note = 'Era pool' if key in pools else 'Mission group' if key in extra else 'Database'
        yield Command(name,category,'-create '+key,side.title(),role,note,typ,blocked)


STARTS = {
    'a2g_easy':'Easy ground mission','a2g_hard':'Hard ground mission',
    'a2g_inf':'Infantry assault','a2g_helo':'Helicopter ground mission',
    'a2g_sead':'SEAD','a2g_antiship':'Anti-ship','a2g_convoy':'Ground convoy',
    'a2g_shipconvoy':'Ship convoy','a2a_easy':'Easy fighters','a2a_norm':'Normal fighters',
    'a2a_hard':'Hard fighters','a2a_ace':'Ace fighters','a2a_random':'Random air mission',
    'a2a_all':'All air missions (random)','a2a_bomber':'Bombers','a2a_helo':'Enemy helicopters',
}


def actions(model,script,code):
    handler = script.partition('function markRemoved(Event)')[2]
    flags = {f.key:f.value=='true' for s in model.edited().values() for f in fields(s) if f.kind=='bool'}
    def add(category,title,text,note='',blocked=''):
        if '"'+text+'"' in handler:
            yield Command(title,category,text,note=note,blocked=blocked)
    yield from add('Help','Show in-game command help','-show commands','Displays the TTI command list for 40 seconds.')
    for kind,role in [('cap','CAP • fighter patrol'),('cas','CAS • close air support')]:
        for suffix in ('',' here'):
            yield from add('Support','Request '+role,'-request '+kind+suffix,'Requests support at the marker.')
    yield from add('Support','Drop troops here','-drop troops here','Requests a troop transport to the marker.')
    for key in ('tankers','awacs'):
        yield from add('Support','Reset '+key.upper(),'-reset '+key,'Resets support aircraft.')
    if '"-create"' in handler and 'templateName == "jtac"' in script:
        yield Command('Create JTAC drone','JTAC','-create jtac',note='Creates a Zeus JTAC at the marker.')
    yield from add('JTAC','Delete Zeus JTAC','-delete jtac','Removes the current Zeus JTAC.')
    if '"-change_jtac_code"' in handler:
        reason = '' if flags.get('enable_jtac_drones') else 'JTAC drones disabled'
        if not re.fullmatch('[0-9]{4}',code):
            reason = 'Enter four digits'
        yield Command('Change default laser code','JTAC','-change_jtac_code '+code,
                      note='Updates the default and resets enabled drones and markers.',blocked=reason)
    if 'farp_(%a+)' in handler:
        reason = '' if flags.get('allowFarpBuildFromMapMarkerCommands') and flags.get('enable_ctld') else 'Requires CTLD and marker FARP construction'
        for size in ('small','large'):
            yield Command('Build '+size+' FARP','Support','-build farp_'+size,
                          note='Builds a CTLD FARP at the marker.',blocked=reason)
    if '"-start"' in handler:
        reason = '' if flags.get('allowMissionStartFromMapMarkerCommands') else 'Marker mission starts disabled'
        for key,title in STARTS.items():
            if f'text:find("{key}")' in script:
                yield Command(key[:3].upper()+' • '+title,'Missions','-start '+key,
                              note='Starts via the mission menu. Marker location is ignored.',blocked=reason)
    for kind in ('smoke','flare'):
        if '"-'+kind+'"' in handler:
            body = script.partition('function handle'+kind.title()+'Request')[2].partition('\nend')[0]
            for color in re.findall(r'text:find\("(\w+)"\)',body):
                yield Command(color.title()+' '+kind,'Signals','-'+kind+' '+color,note='Marks the selected position.')
    for text in ('-illum','-light'):
        yield from add('Signals','Illuminate area',text,'Fires illumination flares over the marker.')
    for suffix,label in [('', 'Fixed-wing'),('_helo','Helicopter')]:
        for prefix in ('-set_main_airbase','-set_main_blue_airbase'):
            yield from add('Airbases',label+' reference point',prefix+suffix,'Moves the Blue reference point for this session.')
    yield from add('Area effects','Destroy nearby objects','-destroy','250 m radius • includes both sides and static objects.')
    yield from add('Area effects','Clear a large area','-nuke','8,050 m radius • both sides and statics. RQ-1A Predator units are exempt.')
