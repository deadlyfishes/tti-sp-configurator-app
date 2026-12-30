import math
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tti.carrier_slots import disable_ships, index_decks
from tti.carrier_types import CVN, traffic_note
from tti.core import Mission, fields, patches, quote
from tti.identity import current_era, era_field
from tti.map_plan import MapPlan, delta


FIXTURE = next(Path(__file__).with_name('fixtures').glob('*.miz'))


def set_era(m, era):
    source, field = era_field(m)
    m.changes.setdefault(source, {})[field.line] = quote(era)


def relative(deck, record):
    x, y = delta(record.xy(), deck.xy())
    h = float(deck.data['heading'])
    return x*math.cos(h)+y*math.sin(h), y*math.cos(h)-x*math.sin(h)


class CarrierEra(unittest.TestCase):
    def setUp(self):
        self.m = Mission(FIXTURE)

    def test_opt_in_only_and_inactive_eras(self):
        m = self.m
        original = m.us_carrier.original
        set_era(m, 'cold_war')
        self.assertEqual(m.us_carrier.selected, original)
        m.us_carrier = m.us_carrier.following(True)
        self.assertEqual(m.us_carrier.selected, 'Forrestal')
        for era in ('ww2', 'korean_war', 'modern'):
            set_era(m, era)
            self.assertEqual(m.us_carrier.selected, original)
        set_era(m, 'cold_war')
        m.us_carrier = m.us_carrier.choose('CVN_71')
        self.assertFalse(m.us_carrier.follow)
        self.assertEqual(m.us_carrier.selected, 'CVN_71')
        m.us_carrier = m.us_carrier.reset().following(True)
        disable_ships(m, [CVN])
        self.assertEqual(m.us_carrier.selected, original)
        self.assertFalse(traffic_note(m))

    def test_effective_era_from_preset_and_invalid_preset_rollback(self):
        m = self.m
        legacy = m.preset()
        m.us_carrier = m.us_carrier.choose('CVN_71').following(True)
        set_era(m, 'cold_war')
        preset = m.preset()
        self.assertEqual(preset['us_carrier']['modern'], 'CVN_71')
        target = Mission(FIXTURE)
        target.us_carrier = target.us_carrier.ownership(False)
        target.load_preset(preset)
        self.assertEqual(current_era(target), 'cold_war')
        self.assertEqual(target.us_carrier.selected, 'Forrestal')
        set_era(target, 'modern')
        self.assertEqual(target.us_carrier.selected, 'Stennis')
        target.us_carrier = target.us_carrier.ownership(True)
        self.assertEqual(target.us_carrier.selected, 'CVN_71')
        before = target.pending_state()
        for bad in ('Unknown', [], None):
            invalid = dict(preset, us_carrier=dict(preset['us_carrier'], modern=bad))
            with self.assertRaisesRegex(ValueError, 'carrier preset'):
                target.load_preset(invalid)
            self.assertEqual(target.pending_state(), before)
        target.load_preset(legacy)
        self.assertFalse(target.us_carrier.follow)
        self.assertEqual(target.us_carrier.selected, 'CVN_71')
        target.us_carrier = replace(target.us_carrier, manual='invalid', follow=True)
        set_era(target, 'cold_war')
        self.assertTrue(any('US carrier' in err for err in target.validate()))

    def test_follow_preset_respects_terrain_variants_and_disabled_deck(self):
        m = self.m
        set_era(m, 'cold_war')
        m.us_carrier = m.us_carrier.choose('CVN_71').following(True)
        preset = m.preset()
        for theatre, variant, expected in (
                ('GermanyCW', 'Hannover', 'Forrestal'),
                ('GermanyCW', 'Ramstein', None),
                ('MarianaIslandsWWII', '', 'CVN_73')):
            with self.subTest(variant=variant, theatre=theatre):
                m.weather.theatre = theatre
                with patch('tti.kneeboard.map_flags', return_value={'germanycw_map_type': variant}):
                    index_decks(m)
                m.load_preset(preset)
                self.assertEqual(m.us_carrier and m.us_carrier.selected, expected)
        target = Mission(FIXTURE)
        disable_ships(target, [CVN])
        disabled = target.preset()
        disabled['us_carrier'] = preset['us_carrier']
        disabled['settings'].update(preset['settings'])
        target.load_preset(disabled)
        self.assertEqual(target.us_carrier.selected, target.us_carrier.original)
        self.assertFalse(target.us_carrier.follow)

    def test_deck_and_move_once_no_drift(self):
        m = self.m
        # The historical fixture has the same CVN geometry. Keep legacy manual exports unchanged.
        m.compatibility = replace(m.compatibility, version='2.9.2a')
        m.us_carrier = m.us_carrier.following(True)
        set_era(m, 'cold_war')
        without_map = m.render()
        m.map_plan = plan = MapPlan(m)
        self.assertEqual(without_map, m.render())
        x, y = plan.route(CVN, 1)
        plan.move((CVN, 1), (x+100, y-300))
        self.assertFalse(m.validate())
        with TemporaryDirectory() as folder:
            path = Path(folder)/'cold.miz'
            m.export(path)
            copy = Mission(path)
            self.assertEqual(copy.us_carrier.original, 'Forrestal')
            self.assertFalse(copy.us_carrier.follow)
            self.assertEqual(copy.deck_slots, m.deck_slots)
            self.assertEqual(copy.render(), copy.m)
            self.assertEqual(copy.m, m.render())
            moved = MapPlan(copy)
            self.assertEqual(moved.route(CVN, 1), (x+100, y-300))
            deck = moved.carriers[CVN].units[1]
            for gid, name in m.deck_slots.items():
                if name != CVN:
                    continue
                g = moved.groups[gid]
                self.assertEqual(g.link, deck.data['unitId'])
                self.assertEqual(g.units[1].data['heading'], plan.groups[gid].units[1].data['heading'])
                for record in (g, g.first, g.units[1]):
                    self.assertLess(math.dist(relative(deck, record), (82.414, 13.907)), 0.001)
            copy.compatibility = m.compatibility
            copy.us_carrier = copy.us_carrier.choose('Stennis')
            copy.export(Path(folder)/'back.miz')
            back = MapPlan(Mission(Path(folder)/'back.miz'))
            local = relative(back.carriers[CVN].units[1], back.groups[469].first)
            self.assertLess(math.dist(local, (59.954, 18.020)), 0.001)

    def test_custom_parking_untouched(self):
        m = self.m
        m.compatibility = replace(m.compatibility, version='2.9.2a')
        plan = MapPlan(m)
        group = plan.groups[469]
        records = (group, group.first, group.units[1])
        # Keep source offsets valid by changing just the parking ID.
        m.m = patches(m.m, list(group.units[1].changes(parking_id='"2"')))
        m.us_carrier = m.us_carrier.choose('Forrestal')
        changed = {start for start, _, _ in m.carrier_edits()}
        self.assertGreater(len(changed), 1)
        for row in records:
            self.assertNotIn(row.fields['x'].start(1), changed)

    def test_cold_war_stream_does_not_edit_modern_switches(self):
        m = self.m
        source = 'RAT Settings.lua'
        set_era(m, 'cold_war')
        m.cold_war_cvn = True
        indexes = {f.key: f.line for f in fields(m.scripts[source])}
        values = m.changes[source] = {}
        for key in ('enable_f14a', 'enable_f14b', 'enable_f18'):
            values[indexes[key]] = 'false'
        self.assertIn('traffic is off', traffic_note(m))
        values[indexes['enable_f18']] = 'true'
        values[indexes['blue_fighter_rat_f14a_spawns']] = '3'
        values[indexes['ratBlueCvnFightersGroupSize']] = '2'
        original = values.copy()
        note = traffic_note(m)
        for expected in ('3 × 2 F-14A', 'CAP backup', 'A-6E', 'S-3B', 'E-2D'):
            self.assertIn(expected, note)
        set_era(m, 'modern')
        self.assertEqual(traffic_note(m), '')
        self.assertEqual(m.changes[source], original)
