import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import Qt, QSettings
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
from app import Window, ROOT
from tti.setting_finder import SettingFinder, favorite_id
from tti.zones import current, apply


class EditingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.fixture = next((ROOT/'tests/fixtures').glob('*.miz'))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.prefs = QSettings(str(self.folder/'options.ini'), QSettings.IniFormat)
        with patch('tti.flightdeck.QSettings', return_value=self.prefs):
            self.w = Window()
        self.w.import_path(self.fixture)
        self.w.show()
        self.w.activateWindow()
        self.app.processEvents()

    def tearDown(self):
        self.w.model = None
        self.w.close()
        self.w.deleteLater()

    def test_search_pins_advanced_and_new_session(self):
        w = self.w
        ref = ('Mission Settings.lua','allow_debug_menu')
        self.assertFalse(w.advanced.isChecked())
        w.open_setting(ref)
        self.assertEqual(w.selected_setting(), ref)
        self.assertTrue(w.advanced.isChecked())
        self.assertFalse(self.prefs.contains('settings/advanced'))
        w.pin_button.click()
        self.assertIn(favorite_id(ref), self.prefs.value('settings/favorites',type=list))
        self.assertFalse(w.has_pending_edits())
        row = w.table.currentRow()
        item = w.table.item(row,0)
        item.setCheckState(Qt.Unchecked if item.checkState()==Qt.Checked else Qt.Checked)
        w.advanced.click()
        self.assertIn('1 hidden', w.advanced.text())
        hidden = SettingFinder(w)
        hidden.tabs.setCurrentIndex(3)
        self.assertEqual(hidden.ref(),ref)
        hidden.reject()
        self.assertFalse(self.prefs.value('settings/advanced', type=bool))
        w.advanced.click()
        self.assertTrue(self.prefs.value('settings/advanced', type=bool))
        d = SettingFinder(w)
        d.tabs.setCurrentIndex(2)
        self.assertEqual(d.ref(),ref)
        d.tabs.setCurrentIndex(1)
        self.assertEqual(d.ref(),ref)
        self.assertIn('Imported',d.help.toPlainText())
        d.reject()
        w.import_path(self.fixture)
        self.assertFalse(w.session.undo)
        self.assertFalse(w.session.recent)
        self.assertIn(favorite_id(ref),w.pins)

    def test_dependency_and_validation_recovery(self):
        w = self.w
        w.nav.setCurrentRow(7)
        rows = {f.key:r for r,(f,_,_) in enumerate(w.rows)}
        with patch.object(QMessageBox,'information') as notice:
            w.table.item(rows['cv_cvn_enable'],0).setCheckState(Qt.Unchecked)
            notice.assert_called_once()
        row = rows['spawn_cvn_carrier_on_cvn_player_spawn']
        self.assertIn('Inactive',w.table.item(row,3).text())
        self.assertFalse(w.table.item(row,0).flags() & Qt.ItemIsEnabled)
        w.step_history()
        self.assertNotIn('Inactive',w.table.item(row,3).text())
        w.nav.setCurrentRow(2)
        with patch.object(QMessageBox, 'question', return_value=QMessageBox.No):
            w.bulk_slots(False)
        w.refresh_validation()
        self.assertIn(2,w.nav.view.validation_pages)
        self.assertIn('slot',w.nav.item(2).toolTip())
        QTest.keyClick(w,Qt.Key_Z,Qt.ControlModifier)
        self.assertFalse(w.model.disabled)
        self.assertFalse(w.nav.view.validation_pages)
        QTest.keyClick(w,Qt.Key_Y,Qt.ControlModifier)
        self.assertTrue(w.model.disabled)
        w.step_history()
        w.bulk_temperature('Hot')
        self.assertFalse(w.session.redo)

    def test_map_zones_and_exports(self):
        w = self.w
        w.open_mission_map()
        plan = w.model.map_plan
        key = 'CPS-1'
        x,y = plan.position(key)
        plan.move(key,(x+1000,y))
        w.capture_edits()
        w.mark_exported('copy.miz')
        self.assertFalse(w.has_pending_edits())
        backup = apply(w.model,current(w.model),1,self.folder)
        w.capture_edits()
        saved = backup.read_bytes()
        self.assertTrue(w.has_pending_edits())
        w.step_history()
        self.assertFalse(w.has_pending_edits())
        self.assertIsNone(w.model.zone_edit)
        w.step_history()
        self.assertEqual(plan.position(key),(x,y))
        self.assertFalse(plan.undo_stack)
        w.step_history(True)
        self.assertEqual(plan.position(key),(x+1000,y))
        self.assertTrue(plan.undo_stack)
        w.step_history(True)
        self.assertTrue(w.model.zone_edit)
        self.assertEqual(backup.read_bytes(),saved)
        before = w.model.pending_state()
        with patch.object(QMessageBox,'question',return_value=QMessageBox.Yes):
            w.reset()
        self.assertEqual(w.model.edit_count(),0)
        w.step_history()
        self.assertEqual(w.model.pending_state(),before)
