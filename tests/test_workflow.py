import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QLineEdit, QMessageBox
from app import Window, ROOT
from tti.kneeboard import MODES
from tti.mission_save import MissionSave, export_summary


class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.fixture = next((ROOT/'tests/fixtures').glob('*.miz'))

    def setUp(self):
        self.w = Window()
        self.w.import_path(self.fixture)
        self.w.resize(1280, 720)
        self.w.show()
        self.app.processEvents()

    def tearDown(self):
        self.w.model = None
        self.w.close()
        self.w.deleteLater()

    def test_menu_history_and_shortcuts(self):
        w = self.w
        bar = w.menu_bar
        self.assertTrue(all(a.isEnabled() for a in bar.mission_actions))
        self.assertFalse(bar.undo.isEnabled() or bar.redo.isEnabled())
        w.nav.setCurrentRow(15)
        w.kneeboard_panel.buttons[2].click()
        QTest.keyClick(w, Qt.Key_Z, Qt.ControlModifier)
        self.assertEqual(w.model.kneeboard, MODES[0])
        self.assertFalse(bar.undo.isEnabled())
        self.assertTrue(bar.redo.isEnabled())
        QTest.keyClick(w, Qt.Key_Y, Qt.ControlModifier)
        self.assertEqual(w.model.kneeboard, MODES[2])
        bar.undo.trigger()
        self.assertEqual(w.model.kneeboard, MODES[0])
        QTest.keyClick(w, Qt.Key_Z, Qt.ControlModifier | Qt.ShiftModifier)
        self.assertEqual(w.model.kneeboard, MODES[2])
        w.nav.setCurrentRow(1)
        QTest.keyClick(w, Qt.Key_R, Qt.ControlModifier | Qt.ShiftModifier)
        self.assertEqual((w.nav.currentRow(), w.overview_tabs.currentIndex()), (0, 2))
        with patch.object(QMessageBox, 'question', return_value=QMessageBox.No) as ask:
            bar.reset_all.trigger()
            ask.assert_called_once()
        self.assertTrue(w.has_pending_edits())
        with patch.object(MissionSave, 'choose', return_value='') as choose:
            w.export_button.click()
            choose.assert_called_once()

    def test_pending_export_and_reset(self):
        w = self.w
        original = w.model
        w.nav.setCurrentRow(15)
        w.kneeboard_panel.buttons[2].click()
        self.assertEqual(original.edit_count(), 1)
        self.assertTrue(w.has_pending_edits())
        with patch.object(QFileDialog, 'getOpenFileName', return_value=(str(self.fixture), '')):
            QTimer.singleShot(0, lambda: self.app.activeModalWidget().reject())
            w.open()
        self.assertIs(w.model, original)
        with patch.object(MissionSave, 'choose', return_value=''):
            QTimer.singleShot(0, lambda: next(b for b in self.app.activeModalWidget().buttons()
                                             if b.text().startswith('Export')).click())
            self.assertFalse(w.close())
        self.assertTrue(w.has_pending_edits())
        with patch.object(QMessageBox, 'question', return_value=QMessageBox.Yes):
            w.reset()
        self.assertFalse(w.has_pending_edits())
        self.assertEqual(original.kneeboard, MODES[0])
        w.kneeboard_panel.buttons[2].click()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)/'copy.miz'
            with patch.object(MissionSave, 'choose', return_value=str(target)), \
                 patch.object(QMessageBox, 'information'), patch.object(QMessageBox, 'question', return_value=QMessageBox.No):
                self.assertTrue(w.export())
                self.assertTrue(target.is_file())
        self.assertFalse(w.has_pending_edits())
        w.kneeboard_panel.buttons[1].click()
        self.assertTrue(w.has_pending_edits())
        w.kneeboard_panel.buttons[2].click()
        self.assertFalse(w.has_pending_edits())

    def test_saved_kneeboard_style_before_opening_workshop(self):
        from PySide6.QtCore import QSettings
        from tti.kneeboard import STYLE_KEY, NAV_PAGE, PAGE
        from zipfile import ZipFile
        with tempfile.TemporaryDirectory() as tmp:
            config = str(Path(tmp)/'styles.ini')
            settings = QSettings(config,QSettings.IniFormat)
            settings.setValue(STYLE_KEY,'contrast')
            settings.sync()
            with patch('tti.flightdeck.QSettings',return_value=QSettings(config,QSettings.IniFormat)):
                window = Window()
            self.addCleanup(window.deleteLater)
            window.import_path(self.fixture)
            self.assertEqual(window.model.kneeboard_style,'contrast')
            self.assertFalse(window.has_pending_edits())
            target = Path(tmp)/'from-overview.miz'
            window.model.export(target)
            window.nav.setCurrentRow(15)
            panel = window.kneeboard_panel
            with ZipFile(target) as archive:
                self.assertEqual(archive.read(PAGE),panel.data)
                panel.pages.setCurrentIndex(1)
                self.assertEqual(archive.read(NAV_PAGE),panel.data)
            panel.styles.setCurrentText('Spiral Notebook')
            self.assertFalse(window.has_pending_edits())
            self.assertEqual(settings.value(STYLE_KEY),'spiral')
            window.import_path(self.fixture)
            self.assertEqual(window.model.kneeboard_style,'spiral')
            window.model = None
            window.close()

    def test_status_and_export_summary(self):
        w = self.w
        m = w.model
        self.assertEqual(w.edit_status.text(), 'Review Changes')
        self.assertFalse(w.edit_status.styleSheet())
        self.assertIn('No changes from the imported mission.', export_summary(m))
        self.assertIn('Requires matching Lua files', export_summary(m, companion=True))
        w.nav.setCurrentRow(15)
        w.kneeboard_panel.buttons[2].click()
        QTest.qWait(550)
        self.assertIn('Pending edits', w.edit_status.text())
        self.assertIn('#ffb052', w.edit_status.styleSheet())
        self.assertEqual(w.menu_bar.review.shortcut().toString(), 'Ctrl+Shift+R')
        self.assertIn('Kneeboard (1)', export_summary(m))
        self.assertIn(MODES[2], export_summary(m))
        w.edit_status.click()
        self.assertEqual(w.overview_tabs.currentIndex(), 2)
        tree = w.recap_trees[1]
        self.assertEqual(tree.currentItem().text(2), MODES[2])
        QTest.keyClick(tree, Qt.Key_Return)
        self.assertEqual(w.nav.currentRow(), 15)
        w.mark_exported('flight.miz')
        self.assertIn('MIZ exported', w.edit_status.text())
        self.assertIn('#71e6a0', w.edit_status.styleSheet())
        self.assertIn('flight.miz', w.edit_status.toolTip())
        self.assertIn('Kneeboard (1)', export_summary(m))
        w.kneeboard_panel.buttons[1].click()
        w.sync_edit_status()
        self.assertIn('Pending edits', w.edit_status.text())
        self.assertIn('#ffb052', w.edit_status.styleSheet())

    def test_navigation_and_zone_preview(self):
        w = self.w
        self.assertEqual(w.export_button.toolTip(), w.menu_bar.export.toolTip())
        w.open_mission_map()
        self.assertIs(w.stack.currentWidget(), w.map_panel)
        self.assertEqual(w.nav.view.currentItem().text(), 'Mission Map Editor')
        self.assertEqual(w.title.text(), 'Mission Map Editor')
        self.assertIn('enemy spawns', w.subtitle.text())
        self.assertIn('Export New MIZ', w.subtitle.text())
        self.assertEqual('convoy starting points' in w.subtitle.text(), w.model.dynamic_convoys)
        self.assertEqual('carrier routes' in w.subtitle.text(), bool(w.map_panel.plan.carrier_names()))
        w.nav.setCurrentRow(3)
        w.menu_bar.view.actions()[1].trigger()
        w.map_panel.layer.setCurrentText('Blue Bullseye')
        self.assertIs(w.stack.currentWidget(), w.map_panel)
        self.assertTrue(w.blue_panel.isVisible())
        self.assertFalse(w.map_panel.editor.isVisible())
        w.nav.setCurrentRow(13)
        w.zone_tabs.setCurrentIndex(1)
        self.app.processEvents()
        w.zone_panel.count.setValue(2)
        for n in sorted(w.zone_panel.zones.by_number)[-2:]:
            self.assertIn('MissionZone-'+str(n), w.zone_panel.deletion.text())
        before = w.size()
        w.nav.setCurrentRow(6)
        self.app.processEvents()
        self.assertEqual(w.size(), before)
        def search():
            dialog = self.app.activeModalWidget()
            field = dialog.findChild(QLineEdit)
            field.setText('backup_cap_autospawn_enable')
            QTest.keyClick(field, Qt.Key_Return)
            if dialog.isVisible():
                dialog.reject()
        QTimer.singleShot(0, search)
        w.global_search()
        self.assertEqual(w.nav.currentRow(), 4)
        self.assertEqual(w.rows[w.table.currentRow()][0].key, 'backup_cap_autospawn_enable')
        self.assertFalse(w.has_pending_edits())

    def test_map_and_ai_workspace_shortcuts(self):
        w = self.w
        self.assertEqual(w.nav.count(),17)
        self.assertEqual(w.nav.order.index(10),w.nav.order.index(3)+1)
        w.nav.setCurrentRow(9)
        self.assertEqual(w.title.text(),'AI Unit Loadouts & Liveries')
        self.assertIs(w.stack.currentWidget(),w.ai_panel)
        w.ai_panel.search.setText('F-16')
        w.ai_tabs.setCurrentIndex(1)
        self.assertIs(w.stack.currentWidget(),w.livery_panel)
        w.livery_panel.search.setText('Hornet')
        w.open_setting(('', 'loadouts'))
        self.assertIs(w.stack.currentWidget(),w.ai_panel)
        self.assertEqual(w.ai_panel.search.text(),'F-16')
        w.open_setting(('', 'liveries'))
        self.assertIs(w.stack.currentWidget(),w.livery_panel)
        self.assertEqual(w.livery_panel.search.text(),'Hornet')
        w.jump_target(('bullseye',))
        self.assertEqual(w.map_panel.layer.currentText(),'Blue Bullseye')
        w.open_setting(('', 'positions'))
        self.assertTrue(w.map_panel.editor.isVisible())
        w.nav.setCurrentRow(2)
        w.open_airbase_map()
        self.assertEqual(w.map_panel.layer.currentText(),'Move Aircraft to Airbase')
        self.assertFalse(w.has_pending_edits())

    def test_recap_opens_the_edited_map_point(self):
        from tti.recap import snapshot
        w = self.w
        w.open_mission_map('Tankers')
        editor = w.map_panel
        editor.item.setCurrentIndex(1)
        key = editor.item.currentData()
        editor.axes[0].setValue(editor.axes[0].value()+25)
        editor.apply.click()
        w.open_mission_map('Blue Bullseye')
        rows, _, _ = snapshot(w.model, w.pack)
        entry = next(row for row in rows if row.target and row.target[0]=='map')
        self.assertEqual(entry.page,10)
        w.jump_target(entry.target)
        self.assertEqual(editor.layer.currentText(),'Tankers')
        self.assertEqual(editor.item.currentData(),key)

    def test_bullseye_still_works_when_map_plan_is_unavailable(self):
        w = self.w
        with patch('tti.map_ui.MapPlan',side_effect=ValueError('Duplicate zone')):
            w.open_mission_map('Blue Bullseye')
        self.assertTrue(w.map_panel.map_error.isVisible())
        self.assertEqual(w.subtitle.text(), 'Move Blue Bullseye. Save with Export New MIZ.')
        self.assertTrue(w.blue_panel.isVisible())
        self.assertIs(w.blue_panel.model,w.model)
        w.refresh_page()
        self.assertFalse(w.map_panel.map_error.isVisible())
        self.assertTrue(w.map_panel.editor.isVisible())
