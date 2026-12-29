"""UI-only classification and edit tracking; never rewrites Lua identifiers."""
from tti import native_jtac, tic
from tti.categories import category
from tti.band_references import REFERENCE_KEYS
from tti.core import fields
SECTIONS={3:['Mission Settings','Support & Notifications'],4:['Automatic Starts','Mission Settings','Aircraft Spawn Pools'],13:['Distance Bands'],5:['Automatic Starts','Objectives',tic.SECTION,'Home Airfield Defenses','Mission Settings','Convoy Settings & Rosters','Reinforcement Settings','Ground Unit Spawn Pools'],6:['Traffic Settings','Traffic Spawn Pools'],7:['Carrier Settings'],8:['Logistics Settings','CTLD Buildables','FARP, FOB & Repair','CSAR Settings','CSAR Hostile Spawn Pools']}
PAGES={'General':3,'Air':4,'Ground':5,'Distance Bands':13,'Objectives':5,'Traffic':6,'Carrier':7,'Logistics':8}
def location(source,key):
    if source=='CTLD and CSAR Settings.lua':
        if 'csar' in key.lower() or key=='spawnEnemiesAround_DownedPilot':return 8,'CSAR Settings'
        if any(x in key.lower() for x in ('farp','fob','repairvehicle','repaircrates')):return 8,'FARP, FOB & Repair'
    if source=='Mission Settings.lua' and key=='allowFarpBuildFromMapMarkerCommands':return 8,'FARP, FOB & Repair'
    if source=='Mission Settings.lua' and key.startswith(tic.PREFIX):return 5,tic.SECTION
    if source=='Mission Settings.lua' and key in REFERENCE_KEYS:return 13,'Distance Bands'
    c=category(source,key); p=PAGES[c]; k=key.lower()
    if source=='Mission Settings.lua' and 'resupply' in k:p=5
    if source=='Mission Settings.lua' and (k.startswith(('singlerandommission','enablemissionssequence','enableacceptnextmission','requireacceptfirst','a2g_')) and ('autostart' in k or 'smm' in k or k.startswith(('single','enable','require')))):
        p=5
    if p==5 and k.startswith(('enable_friendly_airbase_aa_', 'mainairbaseantiairtype_')):return p,'Home Airfield Defenses'
    if p==5 and 'resupply' in k:return p,'Reinforcement Settings'
    if p==5 and 'convoy' in k and 'smm' not in k and 'autostart' not in k:return p,'Convoy Settings & Rosters'
    if p in (4,5) and ('autostart' in k or 'autospawn' in k or 'smm' in k or k in ('singlerandommissionmodeenabled','enablemissionssequence','enableacceptnextmissionmenu','requireacceptfirstautostartmission')):return p,'Automatic Starts'
    if c in ('Distance Bands','Objectives'):return p,c
    if p==3 and k.startswith(('tanker','atis','auto_start_atis','stop_atis','main_airbase_atis','voice','enable_','enemy_global')):return p,'Support & Notifications'
    return p,{3:'Mission Settings',4:'Mission Settings',5:'Mission Settings',6:'Traffic Settings',7:'Carrier Settings',8:'Logistics Settings'}[p]
def advanced(key):
    if key.startswith(tic.PREFIX):return False
    k=key.lower()
    return any(x in k for x in ('debug','radius','tolerance','separation','laser_code','scan_interval','unknownaircrafttext','displayhelper','reportnamenato','battallion_attack_point','weight','rope','smokecolor','override','cluster_size'))
def different(model,n,f):
    v=model.changes.get(n,{}).get(f.line,f.value)
    return float(v)!=float(f.value) if f.kind=='number' else v!=f.value
def reset_field(model,n,f):
    model.changes.get(n,{}).pop(f.line,None)
def original_roster(model,n,t):
    return {f.key for f in fields(model.scripts[n]) if f.table==t and f.kind=='pool' and f.value=='true'}
def dependencies(key):
    if key in native_jtac.RADIO:
        return [(native_jtac.ENABLE, 'true')]
    if key.startswith('mainAirbaseAntiAirType_'):
        return [('enable_friendly_airbase_aa_'+key.rsplit('_',1)[1], 'true')]
    if '_MissionDist_' in key:return [('randomAnyZone_'+key.split('_')[0],'false')]
    if key in ('rat_blue_fighter_landing_trigger_count','rat_blue_fighter_trigger_group_size'):
        return [('enable_blue_fighters_player_landing', 'true')]
    if key=='constantAirSpawnDelayAfterKilled':return [('respawnA2aConstantMethod','"kill"')]
    if key=='airboss_case_override':return [('force_airboss_case','true')]
    if key=='tankerAlt_override':return [('allow_tanker_alt_override','true')]
    if key=='iads_radio_menu_enable':return [('iads_script_enable','true')]
    if key=='a2aAceKillCountThreshold':return [('spawn_a2a_ace_on_kill_count','true')]
    if key.startswith('spawn_') and '_carrier_on_' in key:return [('cv_'+key.split('_')[1]+'_enable','true')]
    return []
