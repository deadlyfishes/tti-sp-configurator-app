"""UI-only classification and edit tracking; never rewrites Lua identifiers."""
from tti import tic
from tti.categories import category
from tti.band_references import REFERENCE_KEYS
from tti.core import fields
SECTIONS={3:['Mission settings','Support & notifications','Blue bullseye','Mission map'],4:['Automatic starts','Mission settings','Aircraft spawn pools'],13:['Distance bands'],5:['Automatic starts','Objectives',tic.SECTION,'Home Airfield Defenses','Mission settings','Convoy settings & rosters','Reinforcement settings','Ground unit spawn pools'],6:['Traffic settings','Traffic spawn pools'],7:['Carrier settings'],8:['Logistics settings','CTLD buildables','FARP, FOB & repair','CSAR settings','CSAR hostile spawn pools']}
PAGES={'General':3,'Air':4,'Ground':5,'Distance bands':13,'Objectives':5,'Traffic':6,'Carrier':7,'Logistics':8}
def location(source,key):
    if source=='CTLD and CSAR Settings.lua':
        if 'csar' in key.lower() or key=='spawnEnemiesAround_DownedPilot':return 8,'CSAR settings'
        if any(x in key.lower() for x in ('farp','fob','repairvehicle','repaircrates')):return 8,'FARP, FOB & repair'
    if source=='Mission Settings.lua' and key=='allowFarpBuildFromMapMarkerCommands':return 8,'FARP, FOB & repair'
    if source=='Mission Settings.lua' and key.startswith(tic.PREFIX):return 5,tic.SECTION
    if source=='Mission Settings.lua' and key in REFERENCE_KEYS:return 13,'Distance bands'
    c=category(source,key); p=PAGES[c]; k=key.lower()
    if source=='Mission Settings.lua' and 'resupply' in k:p=5
    if source=='Mission Settings.lua' and (k.startswith(('singlerandommission','enablemissionssequence','enableacceptnextmission','requireacceptfirst','a2g_')) and ('autostart' in k or 'smm' in k or k.startswith(('single','enable','require')))):
        p=5
    if p==5 and k.startswith(('enable_friendly_airbase_aa_', 'mainairbaseantiairtype_')):return p,'Home Airfield Defenses'
    if p==5 and 'resupply' in k:return p,'Reinforcement settings'
    if p==5 and 'convoy' in k and 'smm' not in k and 'autostart' not in k:return p,'Convoy settings & rosters'
    if p in (4,5) and ('autostart' in k or 'autospawn' in k or 'smm' in k or k in ('singlerandommissionmodeenabled','enablemissionssequence','enableacceptnextmissionmenu','requireacceptfirstautostartmission')):return p,'Automatic starts'
    if c in ('Distance bands','Objectives'):return p,c
    if p==3 and k.startswith(('tanker','atis','auto_start_atis','stop_atis','main_airbase_atis','voice','enable_','enemy_global')):return p,'Support & notifications'
    return p,{3:'Mission settings',4:'Mission settings',5:'Mission settings',6:'Traffic settings',7:'Carrier settings',8:'Logistics settings'}[p]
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
