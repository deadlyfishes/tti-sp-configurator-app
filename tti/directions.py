"""Grid bearings and proposed CAP positions, in DCS north/east metres."""
from math import atan2, cos, degrees, dist, floor, isfinite, radians, sin
from functools import lru_cache
import re

SECTORS = ('N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW')
STRENGTH = 'missionDirectionPreference'
CPS = tuple(f'CPS-{i}' for i in range(1, 11))
NM = 1852


def direction_key(prefix):
    return prefix + '_MissionDirections'


def parse(text):
    if text.strip().upper() in ('', 'ANY'):
        return ()
    parts = {part.strip().upper() for part in text.split(',')}
    custom = []
    for part in sorted(parts.difference(SECTORS)):
        if not re.fullmatch(r'[0-9]{1,3}(?:\.[0-9]{1,3})?:[0-9]{1,3}(?:\.[0-9]{1,3})?',part):
            raise ValueError('Choose ANY, compass directions or clockwise ranges such as 345:27.5.')
        start, end = map(float, part.split(':'))
        if max(start,end) >= 360 or start == end:
            raise ValueError('Use two different bearings from 0 to below 360 degrees.')
        custom.append(f'{start:g}:{end:g}')
    named = tuple(s for s in SECTORS if s in parts)
    return named + tuple(custom) if len(named) < 8 else ()


@lru_cache(maxsize=256)
def spans(selection):
    """Join touching wedges. Return (clockwise start, width) in degrees."""
    pieces = []
    for s in selection:
        if s in SECTORS:
            a = (45*SECTORS.index(s)-22.5) % 360
            b = (a+45) % 360
        else:
            a,b = map(float,s.split(':'))
        if a < b:
            pieces.append((a,b))
        else:
            pieces.extend(((a,360.),(0.,b)))
    merged = []
    for a,b in sorted(pieces):
        if merged and merged[-1][1] >= a:
            merged[-1] = merged[-1][0],max(merged[-1][1],b)
        else:
            merged.append((a,b))
    if len(merged)>1 and merged[0][0]==0 and merged[-1][1]==360:
        merged[-1] = merged[-1][0],360+merged.pop(0)[1]
    return tuple((a,b-a) for a,b in merged)


def preferred(origin,position,selection):
    x,y = (v-c for v,c in zip(position,origin))
    if not (x or y):
        return False
    heading = degrees(atan2(y,x))
    for start,width in spans(selection):
        delta = (heading-start) % 360
        if delta < width-1e-8 or delta > 360-1e-8:
            return True
    return False


def caption(selection):
    return ', '.join(s.replace(':','°–')+'°' if ':' in s else s for s in selection)


def direction_errors(values, free_angles=True):
    for key, value in values.items():
        if re.fullmatch(r'(?:MR|AG|AGH|INF|SEAD)_MissionDirections', key):
            try:
                if not value.startswith('"'):
                    raise ValueError('Directions must be a string.')
                if ':' in value and not free_angles:
                    raise ValueError('Free angles require the updated v2.9.1c mission. Use a compass direction for this copy.')
                parse(value[1:-1])
            except ValueError as exc:
                yield f'{key} • {exc}'
        elif key == STRENGTH and not 0 <= float(value) <= 100:
            yield 'Direction preference must be between 0 and 100 percent.'


def sector(origin, position):
    x, y = (v - c for v, c in zip(position, origin))
    if x or y:
        return SECTORS[floor((degrees(atan2(y, x)) + 22.5) / 45) % 8]


def cap_unavailable(plan):
    from tti.identity import current_era
    from tti.map_plan import MAIN
    try:
        if current_era(plan.model) == 'ww2':
            return 'WWII fighters use CPS_HELO. Move it under Enemy Helicopters. This also moves the helicopter spawn.'
    except StopIteration:
        return 'Cannot determine the mission era.'
    if MAIN not in plan.zones or not all(key in plan.zones for key in CPS):
        return 'Automatic placement requires Main Blue and CPS-1 through CPS-10.'
    return ''


def cap_layout(plan, selected, limits=None):
    """Spread ten centers over selected sectors, with equal counts where possible."""
    from tti.map_plan import MAIN
    reason = cap_unavailable(plan)
    if reason:
        raise ValueError(reason)
    origin = plan.position(MAIN)
    active = parse(','.join(selected))
    if not active:
        return {key: plan.position(key) for key in CPS}
    if limits and not 0 < limits[0] <= limits[1] <= 1000:
        raise ValueError('Choose an ordered distance range between 1 and 1,000 NM.')
    result = {}
    cuts = spans(active)
    total = sum(width for _,width in cuts)
    for i, key in enumerate(CPS):
        slot = i % len(active)
        n = len(range(slot, len(CPS), len(active)))
        if any(':' in name for name in active):
            along = (i+.5)*total/len(CPS)
            for start,width in cuts:
                if along < width:
                    angle = start+along
                    break
                along -= width
        else:
            angle = SECTORS.index(active[slot])*45 + 45*((i//len(active)+.5)/n-.5)
        if limits:
            # Alternate near and far positions to keep neighboring centers apart.
            fraction = ((i*7) % 10) / 9
            radius = (limits[0] + fraction*(limits[1]-limits[0]))*NM
        else:
            radius = dist(origin, plan.position(key))
        if radius <= 0:
            raise ValueError('One spawn is on Main Blue. Set a distance range first.')
        result[key] = (origin[0]+radius*cos(radians(angle)), origin[1]+radius*sin(radians(angle)))
    return result


def apply_cap(plan, positions):
    """Apply only the numbered fighter zones, as a single reversible map edit."""
    if set(positions) != set(CPS) or cap_unavailable(plan):
        raise ValueError('The numbered CAP spawns are unavailable.')
    updated = plan.positions.copy()
    for key, xy in positions.items():
        if len(xy) != 2 or not all(isfinite(v) and abs(v) <= 5_000_000 for v in xy):
            raise ValueError('CPS position outside the supported DCS coordinate range.')
        if dist(xy,plan.zones[key]) < .00001:
            updated.pop(key,None)
        else:
            updated[key] = xy
    if updated != plan.positions:
        plan.save()
        plan.positions = updated
