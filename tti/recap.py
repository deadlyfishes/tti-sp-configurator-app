"""Read-only projection of the currently edited mission, not a runtime simulation."""
from collections import defaultdict
from dataclasses import dataclass
from tti import native_jtac, tic
from tti.carrier_settings import AUDIENCES, WIND_LABELS
from tti.core import fields,unquote
from tti.qol import location,dependencies,different,SECTIONS
from tti.presentation import human,display
from tti.datapack import setting, player_details
from tti.rosters import pool_name
from tti.identity import identity,current_era,ERAS
from tti.bands import BAND_NAMES
PAGE_NAMES={15:'Kneeboard Workshop',2:'Player aircraft',3:'General mission settings',4:'Air-to-air missions',5:'Air-to-ground missions',6:'Random air traffic',7:'Carrier operations',8:'CTLD & CSAR',9:'AI Unit Loadouts & Liveries',10:'Mission Map Editor',11:'Weather & Time',13:'Ground Mission Zones',14:'Standard Mission Options'}
@dataclass
class Entry:
    page:int
    section:str
    label:str
    original:str
    current:str
    note:str=''
    target:tuple=()
    changed:bool=False
def pretty(f,v):
    if f.key==native_jtac.FREQUENCY:return native_jtac.frequency(v)
    if f.kind=='carrier_notice':return AUDIENCES.get(v,v)
    if f.kind=='bool':return 'Enabled' if v=='true' else 'Disabled'
    if f.kind=='string':return display(unquote(v)) if f.key in ('mission_era','voice_lines_audio','respawnA2aConstantMethod','ctld_load_method','csar_load_method','fighter_jet_combat_mode') else unquote(v)
    if f.key in tic.CONTROLS:return v+tic.CONTROLS[f.key][3]
    if f.key=='missionDirectionPreference':return v+'%'
    if '_MissionDist_' in f.key:return v+' NM'
    if f.kind=='number' and ('seconds' in f.context.lower() or 'respawn_time_' in f.key):
        try:
            n=int(float(v));return f'{n//60} min {n%60} sec'
        except ValueError:pass
    return v
def snapshot(model,pack):
    vals={}; names={}; scalars=[]
    for n,s in model.scripts.items():
        for f in fields(s):
            if f.kind=='pool':continue
            v=model.changes.get(n,{}).get(f.line,f.value)
            name,desc=setting(pack,n,f.key,human(f.key),f.context)
            vals[f.key]=v; names[f.key]=name; scalars.append((n,f,v,name,desc))
    entries=[]
    from tti.kneeboard import MODES
    if model.kneeboard is not None:
        entries.append(Entry(15,'Kneeboard Workshop','Kneeboard mode',MODES[0],model.kneeboard,
                             'Included in the exported MIZ.',('kneeboard',),model.kneeboard!=MODES[0]))
        if model.startup_guides or model.original_guides:
            from tti.startup import GUIDES
            def guide_names(keys):
                return ', '.join(GUIDES[k].title for k in keys) or 'None'
            entries.append(Entry(15,'Kneeboard Workshop','Quick aircraft start guides',
                                 guide_names(model.original_guides),guide_names(model.startup_guides),
                                 'One DCS cold start page per selection.',('kneeboard',),
                                 model.original_guides != model.startup_guides))
    menu=model.ctld
    for index in range(max(len(menu.rows),len(menu.original))):
        old=menu.original[index].summary() if index<len(menu.original) else 'Empty'
        new=menu.rows[index].summary() if index<len(menu.rows) else 'Empty'
        entries.append(Entry(8,'CTLD Buildables',f'F10 slot {index+1}',old,new,
                             'Blue ground construction menu',('ctld',index),old!=new))
    if model.map_plan:
        for layer,label,old,new,key in model.map_plan.summary():
            entries.append(Entry(10,layer,label,old,new,'MIZ only',('map',layer,key),True))
    if model.bullseye is not None:
        from tti.navigation import original
        def xy(point):
            return f'X {point[0]:.1f} / Y {point[1]:.1f} m'
        entries.append(Entry(10,'Blue Bullseye','Blue Bullseye',xy(original(model)),xy(model.bullseye),
                             'Fixed DCS map position. MIZ only.',('bullseye',),True))
    if model.zone_edit:
        from tti.zones import ZoneList
        a,b,body=model.zone_edit
        initial=ZoneList(model.m[a:b])
        final=ZoneList(body)
        entries.append(Entry(13,'Check and Manage Zones','Numbered zones',str(len(initial.by_number)),
                             str(len(final.by_number)),'MIZ only. Review placement and references in DCS.',('zones',),True))
    modes=('Inside MIZ','Saved Games')
    entries.append(Entry(3,'Mission Settings','Load mission settings from',
                         modes[model.source.original],modes[model.use_saved],
                         model.source.directory if model.use_saved else 'Embedded settings',
                         ('source',),model.use_saved!=model.source.original))
    for key,value in model.liveries.changes.items():
        link = key in model.liveries.spawn_links
        original = 'default' if link else unquote(model.liveries.entries[key].value)
        note = 'Link Blue F-4E CAP to the selected livery' if link else 'Shared AI variable'
        entries.append(Entry(9,'Liveries',key,original,value,note,('livery',key),True))
    from tti.mission_options import NAMES,describe as option_text
    for key,value in model.options.changes.items():
        entries.append(Entry(14,'Standard Mission Options',NAMES[key],option_text(key,model.options.original.get(key)),
                             option_text(key,value),'MIZ only',('options',key),True))
    from tti.weather import LIMITS, describe
    for key,value in model.weather.changes.items():
        entries.append(Entry(11,'Weather & Time',LIMITS.get(key,('Cloud preset',))[0],
                             describe(key,model.weather.original[key]),describe(key,value),
                             'MIZ only',('weather',key),True))
    if model.us_carrier:
        from tti.carrier_types import SHIPS
        ship = model.us_carrier
        detail = 'CVN-7X • MIZ only'
        if ship.follow:
            detail += ' • Follow mission era • Modern ' + SHIPS[ship.manual]
        entries.append(Entry(7,'Carrier Settings','US carrier type',SHIPS[ship.original],
                             SHIPS[ship.selected],detail,('us_carrier',),ship.edited))
    if model.wind:
        for key,value in model.wind.items():
            entries.append(Entry(7,'Wind over Deck',WIND_LABELS[key],'Imported script',value,
                                 'Wind settings',('wind',key),True))
    from tti.ai_loadouts import stations,values
    for k,t in model.ai.templates.items():
        current=model.ai.current(k)
        entries.append(Entry(9,'Blue AI' if '_Blue_' in k[0] else 'Red AI',f'{t.aircraft} ({t.name})',str(len(stations(t.payload)))+' stations',str(len(stations(current)))+' stations',str(values(current))+'; '+str(stations(current)),('ai',*k),k in model.ai.changes))
    for n,f,v,name,desc in scalars:
        p,sec=location(n,f.key)
        inactive=[names.get(k,k) for k,expected in dependencies(f.key) if k in vals and vals[k]!=expected]
        if f.key in native_jtac.KEYS and 'mission_era' in vals and vals['mission_era'] not in native_jtac.ERAS:
            inactive.append('requires Modern or Cold War')
        if f.key==native_jtac.ENABLE:
            desc=native_jtac.status(vals)+'\n'+desc
        note=('Inactive under current configuration: '+', '.join(inactive)+'. ' if inactive else '')+desc
        entries.append(Entry(p,sec,name,pretty(f,f.value),pretty(f,v),note,('setting',n,f.key),different(model,n,f)))
    for mod in model.mods:
        uses = [label for label, active in [('Player', mod.player), ('Blue pools', mod.blue), ('Red pools', mod.red)] if active]
        slot = next((s for s in model.slots if s.pending and s.aircraft == mod.aircraft), None)
        details = [mod.era]
        for label, active, fit in [('Player', mod.player, mod), ('Blue AI', mod.blue, mod.blue_loadout or mod),
                                   ('Red AI', mod.red, mod.red_loadout or mod)]:
            if active:
                details.append(f'{label} {fit.fuel:g} kg' + (f' ({fit.livery})' if fit.livery else ''))
        entries.append(Entry(2, 'Mod aircraft', mod.label, 'Not added', ', '.join(uses),
                             ' • '.join([*details, 'Requires the installed mod']),
                             ('slot', slot.group_id) if slot else ('page', 2), True))
    for s in model.slots:
        if s.group_id not in model.disabled:
            for option,value in model.player_options.get(s.group_id,[]):
                entries.append(Entry(2,'Aircraft Options',s.name+' / '+option.name,option.display(option.value()) or 'Empty',option.display(value) or 'Empty',
                                     option.section,('slot',s.group_id),True))
        if s.group_id in model.start_changes:
            start=model.starts[s.group_id]
            entries.append(Entry(2,'Player starts',s.name,start.mode,model.start_changes[s.group_id],
                                 start.location,('slot',s.group_id),True))
        name=player_details(pack,s)[0]
        if s.group_id in model.deck_slots:
            name += ' · ' + model.deck_slots[s.group_id]
        entries.append(Entry(2,'Aircraft availability',name+f' ({s.count} '+('slot)' if s.count==1 else 'slots)'),'Available','Disabled' if s.group_id in model.disabled else 'Available',f'{s.count} player slot(s)',('slot',s.group_id),s.group_id in model.disabled))
    before=defaultdict(set); after=defaultdict(set)
    for n,s in model.scripts.items():
        for f in fields(s):
            if f.kind=='pool':
                before[n,f.table]
                if f.value=='true':before[n,f.table].add(f.key)
    for n,s in model.edited().items():
        for f in fields(s):
            if f.kind=='pool':
                after[n,f.table]
                if f.value=='true':after[n,f.table].add(f.key)
    era=ERAS.get(current_era(model),'Modern')
    for n,t in sorted(before.keys()|after.keys()):
        old,new=before[n,t],after[n,t]
        p=4 if n.startswith('Air Mission') else 5 if n.startswith('Ground Mission') else 6 if n.startswith('RAT') else 8
        sec='Aircraft Spawn Pools' if p==4 else 'Convoy Settings & Rosters' if p==5 and 'CONVOY' in t.upper() else 'Ground Unit Spawn Pools' if p==5 else 'Traffic Spawn Pools' if p==6 else 'CSAR Hostile Spawn Pools'
        active=('Other era' if 'Mission Spawns' in n and not n.endswith(era+'.lua') else 'Configured roster')
        count=f'{len(new)} templates'
        note=f'{active}; permitted template types, not simultaneous spawned units.\n'+', '.join(sorted(new))
        if old!=new:note+='\nAdded: '+(', '.join(sorted(new-old)) or 'None')+'\nRemoved: '+(', '.join(sorted(old-new)) or 'None')
        entries.append(Entry(p,sec,pool_name(t)+' ('+n.removesuffix('.lua')+')',f'{len(old)} templates',count,note,('pool',n,t),old!=new))
    bands=[]
    for pre,name in BAND_NAMES:
        try:
            lo=float(vals[pre+'_MissionDist_Min']); hi=float(vals[pre+'_MissionDist_Max'])
            bands.append((name,lo,hi,vals.get('randomAnyZone_'+pre)=='true'))
        except (KeyError,ValueError):pass
    warnings=[]
    try:
        maxair=float(vals['maxActiveEnemyAirGroups'])
        if maxair>10:warnings.append('Enemy air group limit exceeds 10, the performance-safe amount recommended in the supplied Mission Settings.lua comment. Actual frame rate depends on hardware and mission activity.')
        if float(vals['maxConstantAirGroupsAllowed'])>maxair:warnings.append('Constant enemy group limit exceeds total active enemy group limit (documented constraint).')
    except (KeyError,ValueError):pass
    for name,lo,hi,ignore in bands:
        if not ignore and (lo<0 or hi<lo):warnings.append(f'{name}: invalid configured distance band.')
    from tti.lua_audit import notices
    warnings.extend(notices(model))
    # The supplied performance suggestions specifically identify these features.
    for k,label in [('convoy_missions_autostart','Ground convoy autostart'),('ship_convoy_missions_autostart','Ship convoy autostart'),('airboss_enable','Airboss'),('atis_enable','ATIS'),('enable_sc_cvn_deck_template_on_start','Carrier deck statics')]:
        if vals.get(k)=='true':warnings.append(label+' enabled; supplied performance guide recommends disabling it when unused.')
    rat=[k for k,v in vals.items() if k.startswith('random_') and 'traffic' in k and v=='true']
    if rat:warnings.append(f'{len(rat)} random traffic categories enabled; supplied performance guide recommends limiting unused traffic.')
    warnings.extend(model.validate())
    entries.sort(key=lambda e:(e.page,SECTIONS.get(e.page,[]).index(e.section) if e.section in SECTIONS.get(e.page,[]) else 99))
    return entries,bands,warnings
def report(model,pack,changed=False):
    entries,bands,warnings=snapshot(model,pack)
    name,version,terrain=identity(model)
    lines=[name+' '+version,'Terrain: '+terrain+' | Era: '+ERAS.get(current_era(model),current_era(model)),'Configured values (not an in-game runtime guarantee).','']
    if warnings:lines+=['REVIEW',*['- '+w for w in warnings],'']
    for p,title in PAGE_NAMES.items():
        rows=[e for e in entries if e.page==p and (not changed or e.changed)]
        if not rows:continue
        lines += [title.upper()]
        last=None
        for e in rows:
            if e.section!=last:lines.append('  '+e.section);last=e.section
            lines.append('    '+e.label+': '+(e.original+' → ' if changed else '')+e.current)
            if e.target[0]=='pool' or e.note.startswith('Inactive'):lines.append('      '+e.note.replace('\n','\n      '))
            elif e.note.startswith(('AXEMAN 1-1', 'Native DCS JTAC')):lines.append('      '+e.note.splitlines()[0])
        lines.append('')
    if changed and not any(e.changed for e in entries):lines.append('No modifications from imported defaults.')
    return '\n'.join(lines)
