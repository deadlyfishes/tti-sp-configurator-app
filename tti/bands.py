"""Stable Lua prefixes in display order. Missing bands never shift the map colors."""
BANDS = (
    ('MR', 'A2G Easy', '#69efac'),
    ('AG', 'A2G Hard', '#ff853d'),
    ('AGH', 'A2G Helo', '#ce9bff'),
    ('INF', 'A2G Infantry Assault', '#ffbd62'),
    ('SEAD', 'A2G SEAD', '#d5ab86'),
)
BAND_NAMES = [(key, name) for key, name, _ in BANDS]
COLORS = {name: color for _, name, color in BANDS}
HELO_BANDS = {name for key, name, _ in BANDS if key in ('AGH', 'INF')}
FIELD_ORDER = {key: i for i, (prefix, _) in enumerate(BAND_NAMES)
               for key in (prefix+'_MissionDist_Min', prefix+'_MissionDist_Max', 'randomAnyZone_'+prefix)}
