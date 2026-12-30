import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import Qt, QSettings
from PySide6.QtWidgets import QApplication, QMessageBox
from app import Window, ROOT
from tti.core import Mission
from tti.carrier_slots import enabled, blocked_slots, SHIPS
from tti.carrier_types import FREE, SHIPS as US_SHIPS
from tti.map_plan import MapPlan
from tti.recap import snapshot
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

    def test_us_carrier_filter_history_review_and_reset(self):
        w, m = self.w, self.m
        picker = w.us_carrier_picker
        self.assertTrue(picker.isHidden())
        w.nav.setCurrentRow(7)
        self.assertFalse(picker.isHidden())
        self.assertTrue(picker.owns.isChecked())
        self.assertEqual(picker.ship.currentData(), 'CVN_73')
        self.assertEqual(picker.ship.count(), 6)
        self.assertFalse(m.edit_count())
        preset = m.preset()
        picker.owns.click()
        self.assertEqual(tuple(picker.ship.itemData(i) for i in range(picker.ship.count())), FREE)
        self.assertEqual(picker.ship.currentData(), 'Stennis')
        self.assertTrue(w.has_pending_edits())
        picker.ship.setCurrentIndex(picker.ship.findData('Forrestal'))
        self.assertEqual(m.edit_count(), 1)
        self.assertEqual(m.preset(), preset)
        self.assertFalse(m.disabled)
        self.assertFalse(m.changes)
        entry = next(e for e in snapshot(m, w.pack)[0] if e.target == ('us_carrier',))
        self.assertEqual((entry.original, entry.current), (US_SHIPS['CVN_73'], US_SHIPS['Forrestal']))
        w.nav.setCurrentRow(0)
        w.jump_target(entry.target)
        self.assertEqual(w.nav.currentRow(), 7)
        self.assertFalse(picker.owns.isChecked())
        w.step_history()
        self.assertEqual(picker.ship.currentData(), 'Stennis')
        w.step_history()
        self.assertTrue(picker.owns.isChecked())
        self.assertFalse(w.has_pending_edits())
        w.step_history(True)
        self.assertFalse(picker.owns.isChecked())
        picker.owns.click()
        self.assertEqual(picker.ship.currentData(), 'CVN_73')
        self.assertFalse(m.edit_count())
        picker.owns.click()
        picker.reset.click()
        self.assertFalse(m.edit_count())
        picker.owns.click()
        self.ask.return_value = QMessageBox.Yes
        w.reset_section()
        self.assertTrue(picker.owns.isChecked())
        self.assertFalse(m.edit_count())

    def test_only_ship_type_changes_in_miz(self):
        m = Mission(FIXTURE)
        self.assertEqual(m.render(), m.m)
        for key in US_SHIPS:
            with self.subTest(key=key):
                m.us_carrier = m.us_carrier.choose(key)
                self.assertEqual(m.render(), m.m.replace('"CVN_73"', '"'+key+'"', 1))
        m.us_carrier = m.us_carrier.ownership(False).choose('Forrestal')
        with self.assertRaises(ValueError):
            m.us_carrier.choose('CVN_71')
        output = self.folder / 'forrestal.miz'
        m.export(output)
        with ZipFile(FIXTURE) as original, ZipFile(output) as new:
            self.assertEqual(original.namelist(), new.namelist())
            self.assertEqual([n for n in original.namelist() if original.read(n) != new.read(n)], ['mission'])
        reopened = Mission(output)
        self.assertEqual(reopened.us_carrier.original, 'Forrestal')
        self.assertEqual(reopened.deck_slots, m.deck_slots)
        self.assertFalse(reopened.validate())
        reopened.us_carrier = reopened.us_carrier.ownership(False)
        self.assertEqual(reopened.us_carrier.selected, 'Forrestal')
        self.assertFalse(reopened.edit_count())

    def test_follow_era_picker_undo_review_and_reset(self):
        from tti.mission_save import export_summary
        w, m = self.w, self.m
        w.nav.setCurrentRow(7)
        picker = w.us_carrier_picker
        self.assertFalse(picker.follow.isChecked())
        picker.ship.setCurrentIndex(picker.ship.findData('CVN_75'))
        picker.follow.click()
        w.current_era_combo.setCurrentIndex(w.current_era_combo.findData('cold_war'))
        self.assertEqual(picker.ship.currentData(), 'Forrestal')
        self.assertEqual(m.edit_counts()['US carrier'], 1)
        self.assertIn('CV-59 Forrestal', export_summary(m))
        row = next(e for e in snapshot(m, w.pack)[0] if e.target == ('us_carrier',))
        self.assertTrue(row.changed)
        self.assertIn('Follow mission era', row.note)
        self.assertEqual(row.current, US_SHIPS['Forrestal'])
        w.step_history()
        self.assertTrue(picker.follow.isChecked())
        self.assertEqual(picker.ship.currentData(), 'CVN_75')
        w.step_history(True)
        picker.ship.activated.emit(picker.ship.currentIndex())
        self.assertFalse(picker.follow.isChecked())
        w.step_history()
        self.assertTrue(picker.follow.isChecked())
        picker.owns.click()
        self.assertEqual(picker.ship.currentData(), 'Forrestal')
        w.current_era_combo.setCurrentIndex(w.current_era_combo.findData('modern'))
        self.assertEqual(picker.ship.currentData(), 'Stennis')
        picker.owns.click()
        self.assertEqual(picker.ship.currentData(), 'CVN_75')
        picker.reset.click()
        self.assertFalse(picker.follow.isChecked())
        self.assertEqual(picker.ship.currentData(), 'CVN_73')
        self.assertEqual(m.edit_counts()['US carrier'], 0)

    def test_companion_prompt_and_external_hull(self):
        m, w = self.m, self.w
        m.us_carrier = m.us_carrier.following(True)
        w.current_era_combo.setCurrentIndex(w.current_era_combo.findData('cold_war'))
        path = self.folder / 'companion.miz'
        (self.folder/'one').mkdir()
        (self.folder/'two').mkdir()
        with patch('app.QFileDialog.getExistingDirectory', side_effect=[str(self.folder/'one'), str(self.folder/'two')]), \
             patch.object(w, 'run', side_effect=lambda fn: fn()), \
             patch('tti.mission_save.MissionSave.choose', return_value=str(path)) as choose:
            self.assertTrue(w.saved())
            self.assertIn('companion MIZ with CV-59 Forrestal', self.ask.call_args.args[2])
            choose.assert_not_called()
            self.ask.return_value = QMessageBox.Yes
            self.assertTrue(w.saved())
            choose.assert_called_once()
        companion = Mission(path)
        self.assertTrue(companion.use_saved)
        self.assertEqual(companion.us_carrier.original, 'Forrestal')
        self.assertFalse(companion.us_carrier.follow)

    def test_us_carrier_with_map_move(self):
        m = self.m
        m.map_plan = MapPlan(m)
        ship = 'CVN-7X'
        x, y = m.map_plan.route(ship, 1)
        m.map_plan.move((ship, 1), (x+100, y+300))
        m.us_carrier = m.us_carrier.ownership(False)
        output = self.folder / 'stennis.miz'
        m.export(output)
        reopened = Mission(output)
        self.assertEqual(reopened.us_carrier.original, 'Stennis')
        self.assertEqual(MapPlan(reopened).route(ship, 1), (x+100, y+300))
        self.assertEqual(reopened.deck_slots, m.deck_slots)
        self.assertFalse(reopened.validate())

    def test_no_picker_for_inland_or_ambiguous_carrier(self):
        from tti.carrier_types import read_carrier
        from tti.carrier_slots import index_decks
        m = self.m
        self.assertIsNone(read_carrier(m.m, []))
        self.assertIsNone(read_carrier(m.m, m._cvn_groups * 2))
        self.assertIsNone(read_carrier(m.m.replace('"CVN_73"', '"UNKNOWN"'), m._cvn_groups))
        with patch('tti.kneeboard.map_flags', return_value={'carrierOpsTheatre': 'false'}):
            index_decks(m)
        self.w.nav.setCurrentRow(7)
        self.assertIsNone(m.us_carrier)
        self.assertTrue(self.w.us_carrier_picker.isHidden())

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
