import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import Qt, QSettings
from PySide6.QtWidgets import QApplication, QMessageBox
from app import Window, ROOT
from tti.core import Mission
from tti.carrier_slots import enabled, blocked_slots, SHIPS
from tti.operations import CARRIER
from tti.quickstart import deck_slots


FIXTURE = next((ROOT / 'tests/fixtures').glob('*.miz'))


class CarrierSlots(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        prefs = QSettings(str(self.folder / 'prefs.ini'), QSettings.IniFormat)
        with patch('tti.flightdeck.QSettings', return_value=prefs):
            self.w = Window()
        self.w.import_path(FIXTURE)
        self.m = self.w.model
        self.w.nav.setCurrentRow(2)
        self.ask = self.enterContext(patch.object(QMessageBox, 'question', return_value=QMessageBox.No))
        self.notice = self.enterContext(patch.object(QMessageBox, 'information'))

    def tearDown(self):
        self.w.model = None
        self.w.close()
        self.w.deleteLater()

    def slot(self, gid):
        row = next(i for i,(s,_,_) in enumerate(self.w.rows) if s.group_id == gid)
        return self.w.table.item(row, 0)

    def ship(self, key):
        self.w.nav.setCurrentRow(7)
        row = next(i for i,(f,_,_) in enumerate(self.w.rows) if f.key == key)
        return self.w.table.item(row, 0)

    def test_land_and_no_leave_carrier_available(self):
        self.slot(110).setCheckState(Qt.Unchecked)
        self.ask.assert_not_called()
        self.slot(110).setCheckState(Qt.Checked)
        self.slot(908).setCheckState(Qt.Unchecked)
        self.ask.assert_called_once()
        text = self.ask.call_args.args[2]
        for aircraft in ('F/A-18C', 'CVN-7X', 'F-14A', 'F-14B(U)'):
            self.assertIn(aircraft, text)
        self.assertEqual(self.ask.call_args.args[-1], QMessageBox.No)
        self.assertTrue(enabled(self.m, 'CVN-7X'))
        self.assertEqual(self.m.disabled, {908})

    def test_yes_is_one_edit_and_export_keeps_land_slots(self):
        self.ask.return_value = QMessageBox.Yes
        self.w.search.setText('Hornet')
        self.slot(908).setCheckState(Qt.Unchecked)
        self.assertEqual(self.m.disabled, {908,469,260,948})
        self.assertEqual(len(self.w.session.undo), 1)
        self.assertFalse(self.slot(469).flags() & Qt.ItemIsEnabled)
        self.assertTrue(self.slot(110).flags() & Qt.ItemIsEnabled)
        self.notice.assert_not_called()
        self.w.step_history()
        self.assertTrue(enabled(self.m, 'CVN-7X'))
        self.assertFalse(self.m.disabled)
        self.w.step_history(True)
        self.assertFalse(enabled(self.m, 'CVN-7X'))
        path = self.folder / 'result.miz'
        self.m.export(path)
        result = Mission(path)
        self.assertFalse(enabled(result, 'CVN-7X'))
        self.assertEqual({s.group_id for s in result.slots},
                         {s.group_id for s in self.m.slots} - {908,469,260,948})
        self.assertFalse(result.validate())

    def test_ship_switches_lock_only_linked_groups(self):
        self.assertIn(27, deck_slots(self.m, 'modern'))
        for key, name in SHIPS.items():
            with self.subTest(ship=name):
                ids = {gid for gid, ship in self.m.deck_slots.items() if ship == name}
                self.assertTrue(ids)
                self.ship(key).setCheckState(Qt.Unchecked)
                self.notice.assert_called_once()
                self.assertIn(name, self.notice.call_args.args[2])
                self.assertIn('cannot spawn', self.notice.call_args.args[2])
                self.notice.reset_mock()
                self.assertEqual(self.m.disabled, ids)
                self.w.nav.setCurrentRow(2)
                self.w.bulk_slots(True)
                self.assertEqual(self.m.disabled, ids)
                for gid in ids:
                    self.assertFalse(self.slot(gid).flags() & Qt.ItemIsEnabled)
                    self.assertIn(name, self.slot(gid).toolTip())
                self.w.step_history()
                self.assertFalse(self.m.disabled)
        self.ask.assert_not_called()

    def test_preset_and_reset_cannot_bypass_disabled_ship(self):
        self.ship('cv_lha_enable').setCheckState(Qt.Unchecked)
        preset = self.m.preset()
        preset['disabled'] = []
        self.m.load_preset(preset)
        self.assertIn(913, self.m.disabled)
        self.w.nav.setCurrentRow(2)
        self.ask.return_value = QMessageBox.Yes
        self.w.reset_section()
        self.assertEqual(self.m.disabled, {913})
        self.ship('cv_lha_enable').setCheckState(Qt.Checked)
        self.w.nav.setCurrentRow(2)
        self.assertTrue(self.slot(913).flags() & Qt.ItemIsEnabled)
        self.slot(913).setCheckState(Qt.Checked)
        self.assertFalse(self.m.disabled)

    def test_bulk_is_one_question_and_spawn_timing_is_independent(self):
        self.ship('spawn_cvn_carrier_on_cvn_player_spawn').setCheckState(Qt.Unchecked)
        self.assertFalse(blocked_slots(self.m))
        self.notice.assert_not_called()
        self.w.nav.setCurrentRow(2)
        self.w.search.setText('Carrier')
        self.ask.return_value = QMessageBox.Yes
        self.w.bulk_slots(False)
        self.ask.assert_called_once()
        self.assertEqual(set(blocked_slots(self.m)), set(self.m.deck_slots))
        self.assertFalse(self.m.validate())
        self.assertIn('cv_cvn_enable = false', self.m.edited()[CARRIER])
