"""Presentation classifications, independent of spawn eligibility."""
from tti.core import ROOT
CLASSES=('CAP','Attacker','Transport','Helicopter','Infantry','Unarmed','Armored','SAM','AAA','Ship','Other')
def classify(role,domain,key='',override=''):
    if override in CLASSES:return override
    r=role.lower(); k=key.lower()
    if domain=='air':
        if 'helicopter' in r or '_helo' in k:return 'Helicopter'
        if any(x in r for x in ('transport','tanker','early warning','surveillance')):return 'Transport'
        if any(x in r for x in ('attack','strike','bomber','close air support','fighter-bomber')) or '_cas' in k:return 'Attacker'
        if any(x in r for x in ('fighter','combat aircraft','interceptor')) or '_cap' in k:return 'CAP'
    else:
        if any(x in r for x in ('naval','ship','submarine','frigate','corvette','cruiser','boat','landing craft','battlecruiser')) or '_sea_' in k:return 'Ship'
        if any(x in r for x in ('anti-aircraft gun','anti-aircraft artillery','gun fire control')) or '_aa_aaa' in k:return 'AAA'
        if any(x in r for x in ('surface-to-air','air defense','air surveillance radar')) or '_sam' in k:return 'SAM'
        if any(x in r for x in ('armored','tank','artillery','infantry fighting vehicle','infantry carrier')) or '_ar_' in k:return 'Armored'
        if 'infantry' in r or '_inf_' in k:return 'Infantry'
        if any(x in r for x in ('support','transport','communications','fire control','truck')) or '_ua_' in k:return 'Unarmed'
    return 'Other'
def icon_path(cls):return ROOT/'assets'/'classes'/(cls.lower()+'.svg')
COUNTRIES={'United States':'us','United Kingdom':'gb','Soviet Union':'su','Russia':'ru','Germany':'de','China':'cn','France':'fr','Japan':'jp','Czechoslovakia':'czs','Sweden':'se','Türkiye':'tr','Ukraine':'ua','Italy':'it','Norway':'no','Israel':'il','Spain':'es','Pakistan':'pk','Poland':'pl','Hungary':'hu'}
def flag_paths(country):
    return [ROOT/'assets'/'flags'/(COUNTRIES[x.strip()]+'.svg') for x in country.split('/') if x.strip() in COUNTRIES]
