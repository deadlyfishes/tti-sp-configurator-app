"""Numeric Mission Editor choices retain their Lua codes and aircraft scope."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtWidgets import QApplication, QComboBox, QLineEdit

from tti.aircraft_choices import numeric_menu
from tti.aircraft_profile import differences, profile
from tti.core import Mission, ROOT
from tti.datapack import load
from tti.player_options import options
from tti.player_ui import PlayerOptions
from tti.recap import snapshot


def module_option(aircraft, key, literal):
    body = '[1] = {["units"] = {[1] = {["AddPropAircraft"] = {["%s"] = %s,},},},}' % (key, literal)
    slot = SimpleNamespace(safe=True, count=1, aircraft=aircraft, start=0, end=len(body))
    return options(SimpleNamespace(m=body), slot)[0]


class AircraftChoiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_choices_are_specific_to_aircraft_and_table(self):
        for aircraft, expected in [('A-10C_2', 'HMCS'), ('F-16C_50', 'JHMCS'), ('MiG-29 Fulcrum', 'HMS')]:
            option = module_option(aircraft, 'HelmetMountedDevice', '1')
            self.assertEqual(option.display('1'), expected)
        self.assertIsNone(module_option('A-10C', 'PilotGender', '0').choices)
        self.assertIsNone(module_option('A-10C_2', 'PilotGender', '"0"').choices)
        self.assertIsNone(module_option('F-16C_50', 'LaserCode1', '8').choices)
        self.assertIsNone(numeric_menu('A-10C_2', ('AddPropAircraft', 'nested'), 'PilotGender'))
        self.assertIsNone(numeric_menu('F-16C_50', ('datalinks', 'Link16', 'settings'), 'missionChannel'))

    def test_datalink_and_ammunition_indices(self):
        link = ('datalinks', 'Link16', 'settings')
        self.assertEqual(numeric_menu('F-16C_50', link, 'transmitPower')[1][3], 'High')
        self.assertEqual(numeric_menu('FA-18C_hornet', link, 'transmitPower')[1][3], 'MIXED')
        preset = ('datalinks', 'IDM', 'settings', 'presets', '10')
        self.assertEqual(numeric_menu('AH-64D_BLK_II', preset, 'primaryFreq')[1][1], 'VHF SC')
        self.assertEqual(numeric_menu('A-10C_2', ('payload',), 'ammo_type')[1][1], 'CM Combat Mix')
        self.assertNotIn(5, numeric_menu('F-14B', ('payload',), 'ammo_type')[1])
        self.assertIn(5, numeric_menu('F-14BU', ('payload',), 'ammo_type')[1])
        self.assertIsNone(numeric_menu('SA342L', ('payload',), 'ammo_type'))

    def test_sparse_negative_fractional_and_unrecognized_codes(self):
        tank = module_option('FW-190A8', 'FW_MW50TankContents', '0')
        self.assertEqual(tank.choices, {'0': 'Empty', '2': 'Additional fuel'})
        with self.assertRaises(ValueError):
            tank.encode('1')
        self.assertEqual(module_option('AH-64D_BLK_II', 'NetCrewControlPriority', '1').encode('-2'), '-2')
        self.assertEqual(module_option('MB-339A', 'DEFA_553_Burst', '1').encode('0.5'), '0.5')
        lights = module_option('MosquitoFBMkVI', 'ResinLights', '0.150')
        self.assertEqual(lights.display(lights.value()), 'Red')
        self.assertEqual(lights.encode(lights.value()), '0.150')
        self.assertEqual(lights.encode('0.05'), '0.05')
        older = module_option('MB-339A', 'RocketRippleTiming', '250')
        self.assertEqual(older.display('250'), 'Imported value (250)')
        self.assertEqual(older.encode('250'), '250')
        self.assertNotIn('250', module_option('MB-339A', 'RocketRippleTiming', '33').choices)

    def test_pilot_menu_and_profile_round_trip(self):
        m = Mission(next((ROOT/'tests/fixtures').glob('*.miz')))
        slot = next(s for s in m.slots if s.aircraft == 'A-10C_2')
        # The older fixture predates PilotGender. Model a newer slot without
        # adding an absent property to any mission opened by the app.
        self.assertFalse(any(o.key == 'PilotGender' for o in options(m, slot)))
        text = m.m[slot.start:slot.end].replace('["HelmetMountedDevice"]', '["PilotGender"] = 0, ["HelmetMountedDevice"]', 1)
        m.m = m.m[:slot.start] + text + m.m[slot.end:]
        slot.end = slot.start + len(text)
        dialog = PlayerOptions(None, m, slot)
        self.addCleanup(dialog.close)
        i = next(i for i, o in enumerate(dialog.options) if o.key == 'PilotGender')
        menu = dialog.widgets[i]
        self.assertIsInstance(menu, QComboBox)
        self.assertFalse(menu.isEditable())
        self.assertEqual(menu.currentText(), 'Male')
        self.assertEqual(menu.currentData(), '0')
        self.assertEqual(dialog.table.item(i, 2).text(), 'Male')
        self.assertIsInstance(next(w for o, w in zip(dialog.options, dialog.widgets) if o.key == 'frequency'), QLineEdit)
        dialog.search.setText('female')
        self.assertFalse(dialog.table.isRowHidden(i))
        before = dialog.validated()
        menu.setCurrentText('Female')
        doc = profile(slot.aircraft, dialog.options, dialog.validated(), edited_only=True)
        self.assertEqual(doc['fields'], [dict(path=list(dialog.options[i].path), kind='number', value='1')])
        with TemporaryDirectory() as tmp:
            file = Path(tmp)/'pilot.json'
            for code, expected in (('1', [(i, '1')]), ('1.0', [(i, '1')]), ('9', [])):
                doc['fields'][0]['value'] = code
                file.write_text(json.dumps(doc))
                changes, skipped = differences(file, slot.aircraft, dialog.options, before)
                self.assertEqual(changes, expected)
                self.assertEqual(len(skipped), int(code == '9'))
        dialog.apply()
        self.assertEqual(len(m.player_options[slot.group_id]), 1)
        self.assertIn('["PilotGender"] = 1,', m.render())
        entries = snapshot(m, load(ROOT/'data'/'TTI-data.json'))[0]
        entry = next(e for e in entries if e.label.endswith(' / Pilot Gender'))
        self.assertEqual((entry.original, entry.current), ('Male', 'Female'))
        dialog.restore()
        self.assertEqual(menu.currentText(), 'Male')
