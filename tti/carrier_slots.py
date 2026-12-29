"""Match player starts to TTI carriers by DCS unit ID, independent of slot names."""
from tti.band_references import CARRIERS
from tti.core import fields
from tti.operations import CARRIER


SHIPS = {f'cv_{tag.lower()}_enable': name for tag, name in CARRIERS.items()}


def index_decks(model):
    from tti.carrier_types import read_carrier
    from tti.kneeboard import carrier_theatre, fleet, map_flags
    model.us_carrier = None
    model.deck_slots = {}
    model.deck_fields = {SHIPS[f.key]: f for f in fields(model.scripts.get(CARRIER, ''))
                         if f.kind == 'bool' and f.key in SHIPS}
    if not model.deck_fields:
        return
    if not carrier_theatre(model.weather.theatre, map_flags(model)):
        return
    _, units = fleet(model)
    if CARRIERS['Cvn'] in model.deck_fields:
        model.us_carrier = read_carrier(model.m, model._cvn_groups)
    for gid, start in model.starts.items():
        ship = units.get(start.link)
        if ship in model.deck_fields:
            model.deck_slots[gid] = ship
            start.location = 'Carrier'


def enabled(model, ship):
    field = model.deck_fields[ship]
    return model.changes.get(CARRIER, {}).get(field.line, field.value) == 'true'


def blocked_slots(model):
    return {gid: ship for gid, ship in model.deck_slots.items()
            if not enabled(model, ship) and not (model.map_plan and gid in model.map_plan.aircraft)}


def disable_ships(model, ships):
    for ship in ships:
        field = model.deck_fields[ship]
        changes = model.changes.setdefault(CARRIER, {})
        if field.value == 'false':
            changes.pop(field.line, None)
        else:
            changes[field.line] = 'false'
    model.disabled.update(blocked_slots(model))
