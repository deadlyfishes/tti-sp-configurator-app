"""Exclusive, stable mission setting classification by original Lua identifiers."""
import re
from tti import native_jtac

def category(source,key):
    if source=='Mission Settings.lua' and key in native_jtac.KEYS: return 'Ground'
    if source=='Mission Era.lua': return 'General'
    if source=='RAT Settings.lua': return 'Traffic'
    if source=='CTLD and CSAR Settings.lua': return 'Logistics'
    if source=='Carrier and Airboss Settings.lua': return 'Carrier'
    k=key.lower()
    if k.startswith('startwithmainairbase') or k=='carrier_ref_point_update_time': return 'Carrier'
    if 'missiondist_' in k or k.startswith('randomanyzone') or k.endswith('_missiondirections') or k=='missiondirectionpreference': return 'Distance Bands'
    if 'objectivetype' in k or 'objectivesize' in k or k.startswith(('mission_objective','objective_')): return 'Objectives'
    if k.startswith(('a2a','maxactiveenemyair','respawna2a','maxconstantair','constantair','red_ai_aircraft','blue_ai_aircraft','enable_airbase_bombers','enable_bomber_escorts','ground_bomber','spawn_a2a','backup_','enable_blue_cap_backup','ewr')): return 'Air'
    if k.startswith(('troops_in_contact_','a2g','antiship','mrmaxmission','agmaxmission','aghmaxmission','infmaxmission','asmaxmission','seadmaxmission','convoy_','ship_convoy','redgroundconvoy','redseaconvoy','enemy_ship','enable_jtac','enable_sead_jtac','jtac','enablesecondjtac','randomizejtac','sam_','random_sam','blue_ground','blue_battallion','red_veh','red_inf','randomredresupply','redgroundresupply','redresupply','groundmission','shipmission','show_groundmission','iads_','enable_friendly_airbase_aa','mainairbaseantiair','enable_map_markers','enable_drawn_markers','enable_map_info_boxes')): return 'Ground'
    if k.startswith(('enabletransportcargo','transportcargo','enable_ai_transport','transport_helo','allow_troop_transport','transportstartnear','helotransport','lz_','zeus_lz','enable_troops_air_support')): return 'Logistics'
    return 'General'
