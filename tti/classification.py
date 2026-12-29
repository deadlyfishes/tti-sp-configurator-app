"""Presentation classifications, independent of spawn eligibility."""
from tti.core import ROOT
from tti.player_eras import PLAYER_ERAS
CLASSES=('CAP','Attacker','Bomber','WWII','Transport','Helicopter','Infantry','Unarmed','Armored','MBT','SAM','AAA','Ship','Other')
# Dedicated heavy bombers; fighter-bombers stay in the attack class.
LARGE_BOMBERS={'B-17G','B-1B','B-52H','H-6J','Tu-22M3','Tu-95MS'}
WWII_AIRCRAFT={t for t,era in PLAYER_ERAS.items() if era=='World War II'}|{'A-20G','Ju-88A4','TF-51D','P-51D-25-NA'}
NON_MBT_TANKS={'Centaur_IV','CHAP_FV101','Churchill_VII','Cromwell_IV','Elefant_SdKfz_184','CHAP_FV107','Jagdpanther_G1','JagdPz_IV','M10_GMC','M4A4_Sherman_FF','Stug_IV','SturmPzIV','Type_89_I_Go','Type_98_Ke_Ni','Pz_IV_H','Pz_V_Panther_G','M4_Sherman','T-34-85','Tiger_I','Tiger_II_H','CHAP_ZTQ15'}
def classify(role,domain,key='',override='',typ=''):
    if domain=='air':
        code=typ.lower().replace('-', '').replace('_', '')
        if code=='b17g':return 'Bomber'
        if code=='su24mr':return 'Attacker'
    if override in CLASSES:return override
    r=role.lower(); k=key.lower()
    if domain=='air':
        if 'helicopter' in r or '_helo' in k:return 'Helicopter'
        if any(x in r for x in ('transport','tanker','early warning','surveillance')):return 'Transport'
        if typ in LARGE_BOMBERS or 'strategic bomber' in r or 'heavy bomber' in r or 'maritime bomber' in r:
            return 'Bomber'
        if typ in WWII_AIRCRAFT or 'piston-engine combat aircraft' in r:return 'WWII'
        if any(x in r for x in ('attack','strike','bomber','close air support','fighter-bomber')) or '_cas' in k:return 'Attacker'
        if any(x in r for x in ('fighter','combat aircraft','interceptor')) or '_cap' in k:return 'CAP'
    else:
        if any(x in r for x in ('naval','ship','submarine','frigate','corvette','cruiser','boat','landing craft','battlecruiser')) or '_sea_' in k:return 'Ship'
        if any(x in r for x in ('anti-aircraft gun','anti-aircraft artillery','gun fire control')) or '_aa_aaa' in k:return 'AAA'
        if any(x in r for x in ('surface-to-air','air defense','air surveillance radar')) or '_sam' in k:return 'SAM'
        if typ not in NON_MBT_TANKS and ('main battle tank' in r or '_mbt_' in k):return 'MBT'
        if any(x in r for x in ('armored','tank','artillery','infantry fighting vehicle','infantry carrier')) or '_ar_' in k:return 'Armored'
        if 'infantry' in r or '_inf_' in k:return 'Infantry'
        if any(x in r for x in ('support','transport','communications','fire control','truck')) or '_ua_' in k:return 'Unarmed'
    return 'Other'


# Only artwork varies by type. The default silhouettes are a B-52, C-130 and AH-64.
AIRCRAFT_ICON_ROLES = {
    'b1b': 'Bomber', 'b17g': 'Bomber',
    'c17a': 'Transport', 'il76md': 'Transport', 'an26b': 'Transport',
    'uh60': 'Helicopter', 'ch47': 'Helicopter', 'mi24': 'Helicopter', 'uh1': 'Helicopter',
}
HELICOPTER_ART = {
    'uh60a': 'uh60', 'uh60l': 'uh60', 'uh60m': 'uh60', 'sh60b': 'uh60',
    'ch47d': 'ch47', 'ch47f': 'ch47', 'ch47fbl1': 'ch47',
    'mi24p': 'mi24', 'mi24v': 'mi24', 'uh1h': 'uh1',
}


def artwork_class(cls, typ):
    code = typ.lower().replace('-', '').replace('_', '')
    if cls == 'Helicopter':
        code = HELICOPTER_ART.get(code, code)
    return code if AIRCRAFT_ICON_ROLES.get(code) == cls else cls


def icon_path(cls):
    base = ROOT / 'assets' / 'classes' / cls.lower()
    png = base.with_suffix('.png')
    return png if png.is_file() else base.with_suffix('.svg')


def origin_text(country):
    # Only transform presentation. Data packs and search keep slash-separated values.
    return '\n'.join(part.strip() for part in country.split('/') if part.strip())


COUNTRIES={'United States':'us','United Kingdom':'gb','Soviet Union':'su','Russia':'ru','Germany':'de','China':'cn','France':'fr','Japan':'jp','Czechoslovakia':'czs','Sweden':'se','Türkiye':'tr','Ukraine':'ua','Italy':'it','Norway':'no','Israel':'il','Spain':'es','Pakistan':'pk','Poland':'pl','Hungary':'hu'}
def flag_paths(country):
    return [ROOT/'assets'/'flags'/(COUNTRIES[x.strip()]+'.svg') for x in country.split('/') if x.strip() in COUNTRIES]
