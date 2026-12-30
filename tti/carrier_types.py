"""The US deck is a DCS ship unit. TTI scripts keep using the CVN-7X name."""
from dataclasses import dataclass, field, replace

STENNIS = 'Stennis'
CVN = 'CVN-7X'
FREE = (STENNIS, 'Forrestal')
SHIPS = {
    'Forrestal': 'CV-59 Forrestal',
    'CVN_71': 'CVN-71 Theodore Roosevelt',
    'CVN_72': 'CVN-72 Abraham Lincoln',
    'CVN_73': 'CVN-73 George Washington',
    STENNIS: 'CVN-74 John C. Stennis',
    'CVN_75': 'CVN-75 Harry S. Truman',
}


@dataclass(frozen=True)
class USCarrier:
    span: tuple[int, int]
    original: str
    manual: str
    # History restores the filter with a ship change. The filter itself is never a MIZ edit.
    owns: bool = field(default=True, compare=False)
    previous: str | None = field(default=None, compare=False)
    follow: bool = False
    # A derived view. The choice to restore is never overwritten by an era change.
    automatic: bool = field(default=False, compare=False)

    @property
    def selected(self):
        return 'Forrestal' if self.follow and self.automatic else self.manual

    @property
    def edited(self):
        return self.follow or self.changed

    def following(self, checked):
        return replace(self, follow=checked, automatic=False)

    def effective(self, model):
        if not self.follow:
            return self
        return replace(self, automatic=carrier_era(model) == 'cold_war')

    @property
    def changed(self):
        return self.selected != self.original

    def ownership(self, checked):
        if checked == self.owns:
            return self
        if checked:
            return replace(self, owns=True, manual=self.previous or self.manual, previous=None)
        if self.manual in FREE:
            return replace(self, owns=False)
        return replace(self, owns=False, previous=self.manual, manual=STENNIS)

    @property
    def choices(self):
        return tuple(SHIPS) if self.owns else FREE

    def choose(self, key):
        if key not in self.choices:
            raise ValueError('Choose an available US carrier in Carrier Settings.')
        return replace(self, manual=key, previous=None, follow=False, automatic=False)

    def from_preset(self, data):
        if data is None:
            return self.following(False)
        if (not isinstance(data, dict) or data.get('follow_mission_era') is not True
                or not isinstance(data.get('modern'), str) or data['modern'] not in SHIPS):
            raise ValueError('Invalid US carrier preset. Choose a Modern carrier in Carrier Settings.')
        # Never grant Supercarrier access by importing a preset on another machine.
        return self.reset().choose(data['modern']).ownership(self.owns).following(True)

    def reset(self):
        return USCarrier(self.span, self.original, self.original)

    def edit(self, source):
        from tti.core import quote
        start, end = self.span
        if source[start:end] != quote(self.original):
            raise ValueError('The imported US carrier no longer matches the mission.')
        if self.manual not in self.choices or self.selected not in self.choices:
            raise ValueError('Choose an available US carrier in Carrier Settings.')
        return start, end, quote(self.selected)


def carrier_era(model):
    """Only the live US deck participates. The WWII Marianas also contain a dormant CVN."""
    from tti.carrier_slots import enabled
    from tti.identity import current_era
    if model.weather.theatre == 'MarianaIslandsWWII' or not enabled(model, CVN):
        return None
    try:
        era = current_era(model)
    except StopIteration:
        return None
    return era if era in ('modern', 'cold_war') else None


def traffic_note(model):
    """Describe the mission script's effective stream without rewriting shared Modern switches."""
    from tti.core import fields
    if not model.us_carrier or carrier_era(model) != 'cold_war':
        return ''
    if not model.cold_war_cvn:
        return ('Cold War • This mission does not confirm the updated carrier traffic rules. '
                'Use the updated v2.9.2a MIZ for F-14A-only US carrier fighters and CAP backup.')
    source = 'RAT Settings.lua'
    changes = model.changes.get(source, {})
    values = {f.key: changes.get(f.line, f.value) for f in fields(model.scripts.get(source, '')) if not f.table}
    fighters = any(values.get('enable_' + kind) == 'true' for kind in ('f14a', 'f14b', 'f18'))
    count = values.get('blue_fighter_rat_f14a_spawns', '1')
    size = values.get('ratBlueCvnFightersGroupSize', '1')
    stream = f'{count} × {size} F-14A' if fighters and count != '0' else 'off'
    return (f'Cold War • US carrier fighters and CAP backup use F-14A only. Automatic traffic is {stream}. '
            'Any fighter switch starts one stream using the F-14A count and CVN group size. Turn all three off to stop it. '
            'A-6E, S-3B and E-2D remain available. Random CVN traffic runs separately with eligible aircraft.')


def read_carrier(source, groups):
    """Use only the first unit of a unique Blue CVN-7X group from the fleet scan."""
    from tti.map_plan import fields_at
    from tti.zones import tables
    if len(groups) != 1:
        return None
    start, end = groups[0]
    units = [(start+a, start+b) for path, a, b in tables(source[start:end])
             if path == ('', 'units', '1')]
    if len(units) != 1:
        return None
    try:
        unit = fields_at(source, *units[0])
    except ValueError:
        return None
    if 'type' not in unit or 'unitId' not in unit:
        return None
    key = unit['type'][1].strip('"')
    if key in SHIPS:
        return USCarrier(unit['type'].span(1), key, key)
    return None
