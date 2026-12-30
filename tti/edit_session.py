"""In-memory history for one imported mission. Files on disk are never rolled back."""
from collections import deque
from dataclasses import dataclass
from copy import deepcopy

from tti import native_jtac, tic
from tti.core import fields, unquote
from tti.carrier_settings import AUDIENCES, NOTIFICATIONS
from tti.datapack import setting
from tti.presentation import human, display
from tti.qol import dependencies, location, advanced


@dataclass
class Checkpoint:
    state: object
    map_undo: tuple
    title: str = ''


AREAS = {
    'additions': ('Spawn pools', 0), 'buildables': ('CTLD Buildables', 8),
    'use_saved': ('Settings source', 0), 'options': ('DCS options', 14),
    'weather': ('Weather and time', 11), 'wind': ('Wind over Deck', 7),
    'us_carrier': ('US carrier type', 7),
    'mods': ('Mod aircraft', 2),
    'liveries': ('AI Liveries', 9), 'disabled': ('Player slots', 2),
    'starts': ('Aircraft start types', 2), 'player_options': ('Aircraft Options', 2),
    'loadouts': ('AI loadouts', 9), 'kneeboard': ('Kneeboard', 15),
    'startup_guides': ('Quick aircraft start guides', 15),
    'zones': ('Ground zones', 13), 'bullseye': ('Blue Bullseye', 10),
    'positions': ('Mission Map Editor', 10),
}


def readable(value, key=None):
    if key == native_jtac.FREQUENCY:
        return native_jtac.frequency(value)
    if key == tic.URBAN:
        return value+'%'
    if key == NOTIFICATIONS:
        return AUDIENCES.get(value, value)
    if value in ('true', 'false'):
        return 'On' if value == 'true' else 'Off'
    if value.startswith('"'):
        raw = unquote(value)
        return display(raw) if raw in ('kill', 'time', 'onHeloSpawn', 'onMissionStart') else raw or 'Empty'
    return value


class EditSession:
    def __init__(self, model):
        self.model = model
        self.undo = deque(maxlen=60)
        self.redo = deque(maxlen=60)
        self.recent = []
        self.index = {}
        self.keys = {}
        self.lines = {}
        for source, script in model.scripts.items():
            for field in fields(script):
                if field.kind == 'pool':
                    continue
                ref = (source, field.key)
                self.index[ref] = field
                self.keys[field.key] = ref
                self.lines[source, field.line] = ref
        self.current = self.snapshot()

    def snapshot(self):
        plan = self.model.map_plan
        # MapPlan saves independent dictionaries and only pops or appends entries.
        return Checkpoint(self.model.pending_state(), tuple(plan.undo_stack) if plan else ())

    def value(self, ref):
        field = self.index[ref]
        return self.model.changes.get(ref[0], {}).get(field.line, field.value)

    def describe(self, ref, pack):
        source, key = ref
        return setting(pack, source, key, human(key), self.index[ref].context)

    def requirements(self, ref, pack, blocked_only=False):
        lines = []
        if ref[1] in native_jtac.RADIO and 'mission_era' in self.keys:
            if not blocked_only or self.value(self.keys['mission_era']) not in native_jtac.ERAS:
                lines.append('Modern or Cold War')
        for key, expected in dependencies(ref[1]):
            parent = self.keys.get(key)
            if parent is None:
                continue
            current = self.value(parent)
            if blocked_only and current == expected:
                continue
            name = self.describe(parent, pack)[0]
            lines.append(f'{name} → {readable(expected)} (currently {readable(current)})')
        return lines

    def hidden_advanced(self):
        for ref in self.recent:
            if ref not in self.index or not advanced(ref[1]) or location(*ref)[0] in (8, 13):
                continue
            field = self.index[ref]
            if (ref[0], field.line) in self.current.state.settings:
                yield ref

    def capture(self, pack):
        before = self.current.state
        after = self.model.pending_state(freeze=False)
        if before == after:
            return False
        edited = [self.lines[k] for k in dict.fromkeys((*after.settings, *before.settings))
                  if k in self.lines and before.settings.get(k) != after.settings.get(k)]
        areas = [('', key) for key in AREAS if getattr(before, key) != getattr(after, key)]
        refs = edited + areas
        if not refs:
            refs = [('', 'additions')]
        self.recent = refs + [ref for ref in self.recent if ref not in refs]
        self.undo.append(self.current)
        self.current = self.snapshot()
        self.current.title = (self.describe(edited[0], pack)[0] if edited else AREAS[refs[0][1]][0])
        if len(refs) > 1:
            self.current.title += f' and {len(refs)-1} more'
        self.redo.clear()
        return True

    def step(self, forward=False):
        source, dest = (self.redo, self.undo) if forward else (self.undo, self.redo)
        if not source:
            return None
        title = source[-1].title if forward else self.current.title
        dest.append(self.current)
        self.current = source.pop()
        self.model.restore_state(self.current.state)
        if self.model.map_plan:
            self.model.map_plan.undo_stack = deepcopy(list(self.current.map_undo))
        return title
