"""User-facing Troops in Contact settings from Mission Settings.lua."""
import math

PREFIX='troops_in_contact_'
REFERENCES=PREFIX+'allowed_references'
SECTION='Troops in Contact'
URBAN = PREFIX+'urban_preference'
# Category, label, description, unit, minimum.
CONTROLS={}
def add(key,group,label,help_text,unit='',minimum=None):
    CONTROLS[PREFIX+key]=(group,label,help_text,unit,minimum)

add('enable','Starts','Automatic TIC events','Start random events on a timer. Manual starts work independently.')
add('menu_enable','Starts','F10 force start','Show Force Start in F10. Location Intel stays available if either start method is on.')
add('allow_without_ground_missions','Starts','Allow independent timer','Allow timed events even when all ground mission autostarts are off.')
add('max_active','Starts','Maximum active events','Includes both timed and manual starts.','',1)
for ref,desc in [
    ('PLAYER','Use the current position of an active Blue player.'),
    ('POINT','Use the first Blue player’s spawn position.'),
    ('ZONE','Pick a TroopsInContactZone-# trigger zone. Aircraft distance limits do not apply.')]:
    add('allowed_references.'+ref,'Spawn location',ref,desc)
add('urban_preference','Spawn location','Urban search chance',
    'Chance of looking near buildings for a Troops in Contact site. Set 0% for random sites or 100% to always try an urban search. If no suitable site is found, the squads use clear ground.','%',0)

PAIRS=[]
for pattern,group,label,desc,unit,minimum in [
    ('{}_time','Timer','Interval','Applies before the first attempt and between attempts.',' min',1/60),
    ('fixedwing_{}_distance','Distance','Fixed-wing distance','Measured from PLAYER or POINT.',' NM',0),
    ('helo_{}_distance','Distance','Helicopter distance','Measured from PLAYER or POINT.',' NM',0),
    ('{}_enemy_infantry','Infantry','Enemy troops','Number of enemy infantry per event.','',1),
    ('{}_friendly_infantry','Infantry','Friendly troops','Number of friendly infantry per event.','',1),
    ('troop_separation_{}_ft','Infantry','Squad separation','Distance between the centers of the two squads.',' ft',0)]:
    PAIRS.append(tuple(PREFIX+pattern.format(bound) for bound in ('min','max')))
    for bound in ('min','max'):
        add(pattern.format(bound),group,label+' ('+bound+')',desc,unit,minimum)

add('enemy_smoke_enable','Smoke','Orange smoke','Mark enemy troops with orange smoke.')
add('blue_smoke_enable','Smoke','Blue smoke','Mark friendly troops with blue smoke.')
add('smoke_refresh_seconds','Smoke','Smoke refresh interval','Time between smoke marker refreshes.',' sec',1)


def errors(values):
    refs=[v for k,v in values.items() if k.startswith(REFERENCES+'.')]
    if refs and 'true' not in refs:
        yield 'Troops in Contact needs at least one spawn reference. Select PLAYER, POINT or ZONE.'
    for key,(_,label,_,unit,minimum) in CONTROLS.items():
        if minimum is None or key not in values:
            continue
        value=float(values[key])
        if key==URBAN and not 0<=value<=100:
            yield 'Set the Troops in Contact urban search chance between 0% and 100%.'
            continue
        if not math.isfinite(value) or value<minimum or (unit in ('',' ft') and not value.is_integer()):
            yield f'Troops in Contact – invalid {label}.'
    for low,high in PAIRS:
        if low in values and high in values and float(values[low])>float(values[high]):
            yield 'Troops in Contact – '+CONTROLS[low][1]+' exceeds the maximum.'
