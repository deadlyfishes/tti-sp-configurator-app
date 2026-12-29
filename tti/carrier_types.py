"""The US deck is a DCS ship unit. TTI scripts keep using the CVN-7X name."""
from dataclasses import dataclass, field, replace

STENNIS = 'Stennis'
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
    selected: str
    # History restores the filter with a ship change. The filter itself is never a MIZ edit.
    owns: bool = field(default=True, compare=False)
    previous: str | None = field(default=None, compare=False)

    @property
    def changed(self):
        return self.selected != self.original

    def ownership(self, checked):
        if checked == self.owns:
            return self
        if checked:
            return replace(self, owns=True, selected=self.previous or self.selected, previous=None)
        if self.selected in FREE:
            return replace(self, owns=False)
        return replace(self, owns=False, previous=self.selected, selected=STENNIS)

    @property
    def choices(self):
        return tuple(SHIPS) if self.owns else FREE

    def choose(self, key):
        if key not in self.choices:
            raise ValueError('Choose an available US carrier in Carrier Settings.')
        return replace(self, selected=key)

    def reset(self):
        return USCarrier(self.span, self.original, self.original)

    def edit(self, source):
        from tti.core import quote
        start, end = self.span
        if source[start:end] != quote(self.original):
            raise ValueError('The imported US carrier no longer matches the mission.')
        if self.selected not in self.choices:
            raise ValueError('Choose an available US carrier in Carrier Settings.')
        return start, end, quote(self.selected)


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
