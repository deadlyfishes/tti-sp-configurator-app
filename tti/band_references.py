"""The two TTI starting references and the carrier group positions at mission start."""
import math

CARRIERS = {'Cvn': 'CVN-7X', 'Lha': 'LHA-1 Tarawa', 'Kuz': 'CV Kuznetsov', 'Essex': 'Essex CV'}
GROUPS = ('startWithMainAirbaseOnMoving', 'startWithMainAirbaseHeloOnMoving')
INTERVAL = 'carrier_ref_point_update_time'
REFERENCE_KEYS = {prefix + ship for prefix in GROUPS for ship in CARRIERS} | {INTERVAL}


def selection(values, prefix):
    active = [ship for ship in CARRIERS if values.get(prefix + ship) == 'true']
    return active[0] if len(active) == 1 else 'conflict' if active else ''


def ship_positions(model):
    from tti.core import TOKEN, unquote
    from tti.zones import tables, VALUE
    if hasattr(model, '_band_ships'):
        return staged_ships(model, model._band_ships)
    positions = {}
    for path, a, b in tables(model.m):
        if path[-3:-1] != ('ship', 'group'):
            continue
        # Group-level x/y only. Ignore nested units and later route points.
        depth, values = 0, {}
        for token in TOKEN.finditer(model.m, a, b):
            if token[0] == '{':
                depth += 1
            elif token[0] == '}':
                depth -= 1
            elif depth == 1 and token[0] in ('"name"', '"x"', '"y"'):
                value = VALUE.match(model.m, token.end())
                if value:
                    values[token[0][1:-1]] = value[1]
        if not {'name', 'x', 'y'} <= values.keys():
            continue
        name = unquote(values['name'])
        if name in CARRIERS.values():
            try:
                xy = (float(values['x']), float(values['y']))
            except ValueError:
                continue
            if all(map(math.isfinite, xy)):
                positions[name] = xy
    model._band_ships = positions
    return staged_ships(model, positions)


def staged_ships(model, positions):
    plan = getattr(model, 'map_plan', None)
    if plan and plan.routes:
        return {**positions, **{name:xy for (name,i),xy in plan.routes.items() if i==1}}
    return positions
