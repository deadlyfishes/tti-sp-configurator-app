"""Stable Lua prefixes in display order. Missing bands never shift the map colors."""
BANDS = (
    ('MR', 'A2G Easy', '#89c9b9'),
    ('AG', 'A2G Hard', '#eca076'),
    ('AGH', 'A2G Helo', '#afbbe7'),
    ('INF', 'A2G Infantry Assault', '#e7c37a'),
    ('SEAD', 'A2G SEAD', '#c7b3a0'),
)
BAND_NAMES = [(key, name) for key, name, _ in BANDS]
COLORS = {name: color for _, name, color in BANDS}
HELO_BANDS = {name for key, name, _ in BANDS if key in ('AGH', 'INF')}
FIELD_ORDER = {key: i for i, (prefix, _) in enumerate(BAND_NAMES)
               for key in (prefix+'_MissionDist_Min', prefix+'_MissionDist_Max', 'randomAnyZone_'+prefix, prefix+'_MissionDirections')}
