"""Player-facing text and documented enumerations; raw identifiers remain in core."""
import re, csv, pathlib
from tti import native_jtac
OPTIONS={
native_jtac.MODULATION:native_jtac.MODES,
'mission_era':['modern','cold_war','korean_war','ww2'],
'voice_lines_audio':['enabled','silent','ui_sounds'],
'respawnA2aConstantMethod':['kill','time'],
'red_ai_aircraft_skill':['Average','Good','High','Excellent','Random'],
'blue_ai_aircraft_skill':['Average','Good','High','Excellent','Random'],
'blue_battallion_attack_point':['center','random'],
'ctld_load_method':['onHeloSpawn','onMissionStart'],
'csar_load_method':['onHeloSpawn','onMissionStart'],
'ctld_pickupZonesSmokeColor':['Red','Blue','White','Orange','Green'],
'ctld_buildableFarpSmokeColor':['Red','Blue','White','Orange','Green'],
'fighter_jet_combat_mode':['free','hold','return'],
'cv_takeoff_mode':['hot','cold','runway'],
'airboss_case_override':['1','2','3'],
}
NAMES={
'tti_enableMissionZonePersistence':'Save completed mission zones between sessions',
'mission_era':'Mission era','ww2_asset_pack_enable':'Enable WWII asset pack',
'voice_lines_audio':'Notification audio mode','a2a_autospawn_enable':'Automatically spawn enemy fighters',
'maxActiveEnemyAirGroups':'Maximum active enemy air groups','maxConstantAirGroupsAllowed':'Maximum constant enemy air groups',
'respawnA2aConstantMethod':'Constant enemy air respawn method','constantAirSpawnDelayAfterKilled':'Respawn delay after destruction (seconds)',
'singleRandomMissionModeEnabled':'Single random mission mode','enableMissionsSequence':'Mission sequence mode',
'requireAcceptFirstAutoStartMission':'Require acceptance of first automatic mission',
'enableAcceptNextMissionMenu':'Require acceptance of next mission',
'mission_objective_enable':'Enable structure strike objectives',
'cv_cvn_enable':'Enable aircraft carrier (CVN)','cv_lha_enable':'Enable amphibious assault ship (LHA)',
'cv_kuz_enable':'Enable Admiral Kuznetsov','cv_essex_enable':'Enable Essex-class carrier',
'enable_ctld':'Enable helicopter logistics (CTLD)','enable_csar':'Enable combat search and rescue (CSAR)',
'ctld_load_method':'Load helicopter logistics','csar_load_method':'Load combat search and rescue',
'cv_takeoff_mode':'Carrier AI takeoff mode','fighter_jet_combat_mode':'AI fighter rules of engagement',
'numCsarGroupsMax':'Maximum enemy groups around downed pilot','numCsarGroupsMin':'Minimum enemy groups around downed pilot',
}
WORDS={'a2a':'Air-to-air','a2g':'Air-to-ground','mr':'Easy ground mission','ag':'Hard ground mission','agh':'Helicopter ground mission','inf':'Infantry mission','sead':'SEAD','ctld':'CTLD','csar':'CSAR','ai':'AI','rat':'Air traffic','jtac':'JTAC','ewr':'EWR','cvn':'CVN','lha':'LHA','farp':'FARP','fob':'FOB','sam':'SAM','aa':'Anti-air','ww2':'WWII','nm':'NM','smm':'single mission mode','helo':'helicopter','autostart':'automatic start','autospawn':'automatic spawn'}
def load_labels():
    path=pathlib.Path(__file__).resolve().parent.parent/'reference'/'setting_labels.csv'
    try:
        with path.open(encoding='utf-8-sig',newline='') as f:
            return {r['variable']:r['display_name'] for r in csv.DictReader(f) if r.get('display_name')}
    except (OSError,KeyError):return {}
NAMES.update(load_labels())
def human(k):
    if k in NAMES:return NAMES[k]
    s=re.sub(r'([a-z0-9])([A-Z])',r'\1 \2',k).replace('_',' ')
    words=[WORDS.get(w.lower(),w.lower()) for w in s.split()]
    return (' '.join(words))[:1].upper()+(' '.join(words))[1:]
def choices(k):
    if k.endswith('_ObjectiveType'):return ['vehicle','structure','random']
    if k.endswith('_ObjectiveSize'):return ['small','medium','large','random']
    return OPTIONS.get(k,[])
DISPLAY={'ww2':'World War II','cold_war':'Cold War','korean_war':'Korean War','modern':'Modern','ui_sounds':'UI sounds only','enabled':'Voice and UI sounds','silent':'Silent','onHeloSpawn':'On helicopter entry','onMissionStart':'At mission start','kill':'When destroyed','time':'Timed respawn','free':'Weapons free','hold':'Weapons hold','return':'Return fire'}
def display(v):return v if v in native_jtac.MODES else DISPLAY.get(v,v.replace('_',' ').capitalize())
AIRCRAFT={
'F-104G':('F-104 Starfighter','Cold War','Supersonic fighter / interceptor'),
'Mi-8MT':('Mi-8MTV-2','Cold War','Utility and transport helicopter'),
'SA342Mistral':('SA 342 Gazelle Mistral','Cold War','Light air-defense helicopter'),
'SA342Minigun':('SA 342 Gazelle Minigun','Cold War','Light armed reconnaissance helicopter'),
'SA342M':('SA 342 Gazelle M','Cold War','Light anti-tank helicopter'),
'SA342L':('SA 342 Gazelle L','Cold War','Light attack helicopter'),
'Mi-24P':('Mi-24P Hind','Cold War','Attack and assault transport helicopter'),
'Ka-50':('Ka-50 Black Shark','Modern','Attack helicopter'),
'Ka-50_3':('Ka-50 Black Shark III','Modern','Attack helicopter'),
'UH-1H':('UH-1H Huey','Cold War','Utility helicopter'),
'AH-64D_BLK_II':('AH-64D Apache Longbow','Modern','Attack helicopter'),
'OH58D':('OH-58D Kiowa Warrior','Modern','Armed reconnaissance helicopter'),
'CH-47Fbl1':('CH-47F Chinook','Modern','Heavy-lift transport helicopter'),
'FA-18C_hornet':('F/A-18C Hornet','Modern','Carrier-capable multirole fighter'),
'F-16C_50':('F-16C Viper','Modern','Multirole fighter'),
'F-14A-135-GR':('F-14A Tomcat','Cold War','Carrier-based fleet defense fighter'),
'F-14B':('F-14B Tomcat','Cold War','Carrier-based fleet defense fighter'),
'F-15C':('F-15C Eagle','Cold War / Modern','Air superiority fighter'),
'F-15ESE':('F-15E Strike Eagle','Modern','Multirole strike fighter'),
'A-10C_2':('A-10C II Thunderbolt II','Modern','Close air support aircraft'),
'A-10C':('A-10C Thunderbolt II','Modern','Close air support aircraft'),
'A-10A':('A-10A Thunderbolt II','Cold War','Close air support aircraft'),
'Su-25T':('Su-25T Frogfoot','Cold War / Modern','Ground attack aircraft'),
'Su-25':('Su-25 Frogfoot','Cold War','Ground attack aircraft'),
'AJS37':('AJS 37 Viggen','Cold War','Strike and reconnaissance aircraft'),
'M-2000C':('Mirage 2000C','Cold War / Modern','Air defense fighter'),
'JF-17':('JF-17 Thunder','Modern','Multirole fighter'),
'AV8BNA':('AV-8B Harrier II','Modern','Short takeoff and vertical landing strike aircraft'),
'F-4E-45MC':('F-4E Phantom II','Cold War','Multirole fighter'),
'MiG-15bis':('MiG-15bis','Korean War','Early jet fighter'),
'F-86F Sabre':('F-86F Sabre','Korean War','Early jet fighter'),
}
def aircraft(s):
    if s.aircraft in AIRCRAFT:return AIRCRAFT[s.aircraft]
    name=re.sub(r'^\[[^]]+\]\s*','',s.name).split(' - ')[0]
    era='World War II' if '[WW2]' in s.name else 'Korean War' if '[Korean War]' in s.name else 'Cold War / Modern'
    role=next((v for k,v in {'[CAP]':'Fighter / air defense','[CAS]':'Strike / close air support','[Transport]':'Transport aircraft','[Helo]':'Helicopter','[WW2]':'Piston-engine combat aircraft','[Korean War]':'Early jet fighter'}.items() if k in s.name),'Combat aircraft')
    return name,era,role
