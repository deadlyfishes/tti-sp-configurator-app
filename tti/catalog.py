"""Presentation metadata; never changes template identifiers or eligibility."""
import re
from tti.player_eras import PLAYER_ERAS
from tti.player_names import PLAYER_NAMES
from collections import defaultdict
from tti.core import fields
from tti.presentation import AIRCRAFT, aircraft
ERAS=('Modern','Cold War','Korean War','WW2')
KNOWN={'BMD-1':('BMD-1','Airborne infantry fighting vehicle','Soviet Union'),'M-1 Abrams':('M1 Abrams','Main battle tank','United States'),'M1A2C_SEP_V3':('M1A2 SEP v3 Abrams','Main battle tank','United States'),'BMP-1':('BMP-1','Infantry fighting vehicle','Soviet Union'),'BMP-2':('BMP-2','Infantry fighting vehicle','Soviet Union'),'Leopard-2':('Leopard 2','Main battle tank','Germany')}
def era_index(model):
    result=defaultdict(set)
    for era in ERAS:
        for domain in ('Air','Ground'):
            for f in fields(model.reference.get(f'{domain} Mission Spawns - {era}.lua','')):
                if f.kind=='pool' and f.value=='true':result[f.key].add(era)
    return result

def recommended(eras):return ' / '.join('WWII' if e=='WW2' else e for e in ERAS if e in eras) or 'Not listed by default'
def origin(typ):
    if re.match(r'^(MiG|Su-|Mi-|Ka-|Yak-|Tu-|Il-|An-|BMD|BMP|BTR|T-\d)',typ):return 'Soviet Union / Russia'
    if re.match(r'^(F[-A/]|A-4E|A-10|AH-|UH-|CH-|OH-|OH58D|P-51|P-47|B-52|M1A)',typ):return 'United States'
    if typ.startswith(('Mirage','M-2000','SA342','Roland','Leclerc','TPZ')):return 'France' if not typ.startswith('TPZ') else 'Germany'
    if re.match(r'^(GAZ|Ural|ZIL|ZiL|UAZ|VAZ|KAMAZ|MAZ|KrAZ|ATMZ|ATZ|TZ-22|SAU |Grad|Smerch|Uragan|ZSU|ZU-23|MTLB|BRDM|PT_76|2B11|2S6|Strela|Tor |Osa |S-300|SA-11|SA-18|SNR_|snr s-|Kub |1L13|55G6|IL-)',typ):return 'Soviet Union / Russia'
    if re.match(r'^(M[ -]?\d|HEMTT|AAV7|LAV-25|Hummer|CCKW|Willys|Vulcan|Patriot|Hawk|E-2C|C-130|C-17|B-1B|A6E|A-20G|B-17G|S-3B|F4U|MQ-9|SH-60|USS_|TICONDEROG|PERRY)',typ):return 'United States'
    if re.match(r'^(CHAP_M|CHAP_Titan)',typ):return 'United States' if not typ.startswith('CHAP_Titan') else 'Not catalogued'
    if re.match(r'^(CHAP_BMD|CHAP_BMP|CHAP_Tor|CHAP_Pantsir|CHAP_TOS|CHAP_9K|CHAP_Project|CHAP_Ural|CHAP_BMPT)',typ):return 'Soviet Union / Russia'
    if re.match(r'^(Type[_ ]|ZTZ|ZBD|CHAP_ZTQ|CHAP_PGZ|PLZ|HQ-7|H-6|KJ-2000|WingLoong|052|054)',typ):return 'China' if not typ.startswith('Type_9') and not typ.startswith('Type_89') else 'Japan'
    if re.match(r'^(Tiger|Pz_|Bf-|FW-|Jagd|Stug|SturmPz|Elefant|Sd_Kfz|Horch|Kubelwagen|Blitz|flak|Flak|Schnellboot|Uboat|Marder|Gepard|Leopard)',typ):return 'Germany'
    if re.match(r'^(Spitfire|Mosquito|Challenger|Centaur|Churchill|Cromwell|Daimler|Tetrarch|Land_Rover|Bedford|MCV-80|rapier|hms_|leander-|CHAP_FV)',typ):return 'United Kingdom'
    if typ.startswith('NASAMS'):return 'Norway / United States'
    if typ.startswith('CHAP_IRIST'):return 'Germany'
    if typ.startswith('T155'):return 'Türkiye'
    if typ.startswith('SpGH'):return 'Czechoslovakia'
    if typ.startswith('Cobra'):return 'Türkiye'
    if typ.startswith('IKARUS'):return 'Hungary'
    return 'Not catalogued'
def unit(model,key,index):
    side,domain,typ=model.database.get(key,('','air' if key.split('_')[1] in ('cap','cas','helo','transport','bombing') else 'ground',unit_type(model,key)))
    mod = getattr(model, 'mod_types', {}).get(typ)
    if mod and key in mod.templates():
        return mod.label + ' • Mod', mod.kind, origin(typ), mod.era, domain
    parts=key.split('_'); family=parts[1] if len(parts)>1 else ''
    role={'cap':'Fighter','cas':'Ground attack aircraft','helo':'Helicopter','transport':'Transport aircraft','bombing':'Strike aircraft','bomber':'Bomber','antiship':'Maritime strike aircraft','ar':'Armored vehicle','arty':'Artillery','ua':'Support vehicle','aa':'Air defense','ship':'Naval vessel'}.get(family,'Unit')
    if '_mbt_' in key:role='Main battle tank'
    if '_sam_' in key:role='Surface-to-air missile system'
    if family=='sub':role='Submarine'
    if family=='inf':role='Infantry'
    if family=='fort':role='Fortification'
    if typ in AIRCRAFT:name,_,role=AIRCRAFT[typ]
    else:name=typ.replace('_',' ')
    name,role,country=KNOWN.get(typ,(name,role,origin(typ)))
    if '_sam_' in key:name=GROUP_NAMES.get(key.split('_sam_',1)[1],name)
    if key not in model.database:role+=' • template unavailable'
    if country=='Not catalogued' and '_sam_' in key:country=origin(typ.split(' / ')[0])
    return name,role,country,recommended(index.get(key,set())),domain

def player_era(model,slot,index):
    if mod := getattr(model, 'mod_types', {}).get(slot.aircraft):
        return mod.era
    if slot.aircraft in PLAYER_ERAS:
        return PLAYER_ERAS[slot.aircraft]
    eras=set().union(*(index.get(k,set()) for k,v in model.database.items() if v[1]=='air' and v[2]==slot.aircraft))
    return recommended(eras) if eras else aircraft(slot)[1]+' (general estimate)'

# Friendly names for compound groups; actual constituent types remain in the database.
GROUP_NAMES={'sa10':'S-300PS (SA-10)','sa11':'Buk (SA-11)','sa2':'S-75 (SA-2)','sa3':'S-125 (SA-3)','sa6':'Kub (SA-6)','hawk':'MIM-23 Hawk','patriot':'MIM-104 Patriot','nasams':'NASAMS','roland':'Roland','rapier':'Rapier','hq7':'HQ-7','ch_irist':'IRIS-T SLM','igla_manpads':'Igla MANPADS','stinger_manpads':'Stinger MANPADS','tac_manpads':'MANPADS team','tac_ch_sa22':'Pantsir-S1','tac_ch_torm2':'Tor-M2','tac_sa13':'Strela-10','tac_sa15':'Tor','tac_sa19':'Tunguska','tac_sa8':'Osa','tac_sa9':'Strela-1','tac_avenger':'Avenger','tac_chaparral':'Chaparral','tac_linebacker':'M6 Linebacker'}
ABSENT={'blue_cap_mf1_bd':'Mirage F1BD','blue_cas_mf1_bd':'Mirage F1BD','blue_cas_su24m':'Su-24M','blue_cas_su34':'Su-34','blue_cas_wingloong':'Wing Loong I','blue_helo_ah64a':'Apache (commented-out group)','red_helo_ah64a':'Apache (commented-out group)','red_cap_la7':'La-7','red_transport_il76':'Il-76MD'}
def unit_type(model,key):
    return model.database.get(key,('','',ABSENT.get(key,key.split('_',2)[-1].replace('_',' '))))[2]

# Exact simulation types and family display metadata.
for typ,name,role,country in [
('M-2 Bradley','M2 Bradley','Infantry fighting vehicle','United States'),('BTR-80','BTR-80','Armored personnel carrier','Soviet Union'),('BTR-70','BTR-70','Armored personnel carrier','Soviet Union'),('BTR-60','BTR-60','Armored personnel carrier','Soviet Union'),('M-113','M113','Armored personnel carrier','United States'),('M1134 Stryker ATGM','M1134 Stryker','Anti-tank missile carrier','United States'),('M-109','M109 Paladin','Self-propelled artillery','United States'),('Gepard','Flakpanzer Gepard','Self-propelled anti-aircraft gun','Germany'),('M-60','M60 Patton','Main battle tank','United States'),('Challenger2','Challenger 2','Main battle tank','United Kingdom'),('Leclerc','AMX Leclerc','Main battle tank','France'),('Merkava_Mk4','Merkava Mk IV','Main battle tank','Israel'),('Leopard1A3','Leopard 1A3','Main battle tank','Germany'),('T-34-85','T-34-85','Medium tank','Soviet Union'),('M4_Sherman','M4 Sherman','Medium tank','United States'),('Tiger_I','Tiger I','Heavy tank','Germany'),('Tiger_II_H','Tiger II','Heavy tank','Germany'),('Pz_IV_H','Panzer IV Ausf. H','Medium tank','Germany'),('Pz_V_Panther_G','Panther Ausf. G','Medium tank','Germany'),('BMP-3','BMP-3','Infantry fighting vehicle','Soviet Union'),('ZTZ96B','Type 96B','Main battle tank','China'),('ZBD04A','ZBD-04A','Infantry fighting vehicle','China'),('Hummer','HMMWV','Utility vehicle','United States'),('MLRS','M270 MLRS','Rocket artillery','United States'),('Vulcan','M163 VADS','Self-propelled anti-aircraft gun','United States'),('ZSU-23-4 Shilka','ZSU-23-4 Shilka','Self-propelled anti-aircraft gun','Soviet Union'),('CHAP_Atlet','Atlet','Armored vehicle','Ukraine'),('CHAP_M1296','M1296 Stryker Dragoon','Infantry carrier','United States'),('CHAP_MATV','M-ATV','Armored tactical vehicle','United States'),('CHAP_ZTQ15','Type 15','Light tank','China'),('CHAP_T64BV','T-64BV','Main battle tank','Soviet Union'),('CHAP_T84OplotM','T-84 Oplot-M','Main battle tank','Ukraine'),('CHAP_T90M','T-90M','Main battle tank','Russia'),('F-100D','F-100D Super Sabre','Fighter-bomber','United States'),('F-5E-3','F-5E Tiger II','Light fighter','United States'),('L-39C','L-39C Albatros','Jet trainer','Czechoslovakia'),('L-39ZA','L-39ZA Albatros','Light attack aircraft','Czechoslovakia'),('MB-339A','MB-339A','Jet trainer','Italy'),('C-101CC','C-101 Aviojet','Light attack aircraft','Spain'),('J-11A','J-11A','Air superiority fighter','China'),('JF-17','JF-17 Thunder','Multirole fighter','China / Pakistan'),('SpitfireLFMkIX','Spitfire LF Mk IX','Fighter','United Kingdom'),('P-51D','P-51D Mustang','Fighter','United States'),('P-51D-30-NA','P-51D Mustang','Fighter','United States'),('P-47D-30','P-47D Thunderbolt','Fighter-bomber','United States'),('Bf-109K-4','Bf 109 K-4','Fighter','Germany'),('FW-190D9','Fw 190 D-9','Fighter','Germany'),('F4U-1D','F4U-1D Corsair','Carrier fighter','United States'),('MosquitoFBMkVI','Mosquito FB Mk VI','Fighter-bomber','United Kingdom'),('La-7','Lavochkin La-7','Fighter','Soviet Union'),('H-6J','H-6J','Maritime bomber','China'),('WingLoong-I','Wing Loong I','Uncrewed aircraft','China'),('MQ-9 Reaper','MQ-9 Reaper','Uncrewed aircraft','United States'),('IL-76MD','Il-76MD','Transport aircraft','Soviet Union'),('AJS37','AJS 37 Viggen','Strike aircraft','Sweden'),('AV8BNA','AV-8B Harrier II','Strike aircraft','United States / United Kingdom'),('Tornado IDS','Panavia Tornado IDS','Strike aircraft','United Kingdom / Germany / Italy')]:
    KNOWN[typ]=(name,role,country)

def player_info(slot):
    name,era,role=aircraft(slot)
    name,role,country=KNOWN.get(slot.aircraft,(name,role,origin(slot.aircraft)))
    return PLAYER_NAMES.get(slot.aircraft, name),role,country

# Additional exact DCS identifiers. Generic scenery and ambiguous commercial
# vehicles intentionally retain an unspecified origin.
for typ,name,role,country in [
    ('A-50','Beriev A-50','Airborne early warning aircraft','Soviet Union'),
    ('I-16','Polikarpov I-16','Fighter','Soviet Union'),
    ('Ju-88A4','Junkers Ju 88 A-4','Bomber','Germany'),
    ('Tornado GR4','Tornado GR4','Strike aircraft','United Kingdom / Germany / Italy'),
    ('T62M','T-62M','Main battle tank','Soviet Union'),
    ('Tigr_233036','GAZ Tigr','Armored utility vehicle','Russia'),
    ('MLRS FDDM','M270 fire direction vehicle','Fire control vehicle','United States'),
    ('Dog Ear radar','Dog Ear radar','Air defense radar','Soviet Union'),
    ('KS-19 / SON_9','KS-19 with SON-9 radar','Anti-aircraft artillery','Soviet Union'),
    ('SON_9','SON-9','Gun fire control radar','Soviet Union'),
    ('p-19 s-125 sr','P-19 radar','Air surveillance radar','Soviet Union'),
    ('Predator GCS','Predator ground control station','Support unit','United States'),
    ('Predator TrojanSpirit','Trojan Spirit','Communications vehicle','United States'),
    ('LAZ Bus','LAZ bus','Transport vehicle','Soviet Union'),
    ('LiAZ Bus','LiAZ bus','Transport vehicle','Soviet Union / Russia'),
    ('KILO','Kilo-class','Submarine','Soviet Union / Russia'),
    ('ALBATROS','Albatros-class','Corvette','Soviet Union'),
    ('BDK-775','Project 775 Ropucha','Landing ship','Poland / Soviet Union'),
    ('MOLNIYA','Molniya-class','Missile boat','Soviet Union'),
    ('MOSCOW','Moskva','Guided missile cruiser','Soviet Union'),
    ('NEUSTRASH','Neustrashimy-class','Frigate','Soviet Union / Russia'),
    ('PIOTR','Pyotr Velikiy','Battlecruiser','Soviet Union / Russia'),
    ('REZKY','Rezky','Frigate','Soviet Union'),
    ('CastleClass_01','Castle-class','Corvette','United Kingdom'),
    ('santafe','ARA Santa Fe','Submarine','United States'),
    ('Higgins_boat','Higgins boat','Landing craft','United States'),
    ('bofors40','Bofors 40 mm','Anti-aircraft gun','Sweden'),
    ('soldier_wwii_br_01','British WWII infantry','Infantry','United Kingdom'),
    ('soldier_wwii_us','US WWII infantry','Infantry','United States'),
    ('soldier_mauser98','Mauser-equipped infantry','Infantry','Germany'),
]:
    KNOWN[typ]=(name,role,country)
