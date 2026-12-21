import os
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox
from app import Window, ROOT
from tti.core import Mission
from tti.identity import current_era
from tti.defenses import SOURCE
from tti.recap import snapshot


class DefensePoolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.w = Window()
        cls.w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
        cls.w.show()

    @classmethod
    def tearDownClass(cls):
        cls.w.model.changes.clear()
        cls.w.close()

    def setUp(self):
        w = self.w
        w.model.changes.clear()
        w.nav.setCurrentRow(5)
        w.section.setCurrentText('Home Airfield Defenses')
        w.defense_table.setChecked(False)
        w.search.clear()
        w.refresh_page()
        self.pool = w.defense_pool
        self.assertIs(w.stack.currentWidget(), self.pool)
        self.pool.era.setCurrentIndex(0)
        self.pool.kind.setCurrentIndex(0)
        self.a, self.b = self.pool.positions

    def test_browse_assign_and_restore(self):
        p, w = self.pool, self.w
        mission_era = current_era(w.model)
        self.assertEqual(set(p.units), set(w.model.airbase_defenses()))
        for n in range(4):
            p.era.setCurrentIndex(n)
            self.assertEqual(current_era(w.model), mission_era)
        self.assertEqual(p.era.currentText(), 'WWII')
        p.kind.setCurrentText('SAM')
        p.table.sortItems(0, Qt.DescendingOrder)
        w.search.setText('blue_aa_sam_hawk')
        self.assertEqual(p.table.rowCount(), 1)
        p.table.selectRow(0)
        self.assertEqual(w.model.edited(), w.model.scripts)
        self.a.assign.click()
        self.assertEqual(self.a.current, 'blue_aa_sam_hawk')
        self.assertNotEqual(self.b.current, self.a.current)
        self.assertEqual(w.model.edit_count(), 1)
        self.assertIn('mainAirbaseAntiAirType_WW2_1 = "blue_aa_sam_hawk"', w.model.edited()[SOURCE])
        w.search.setText('no match')
        self.assertFalse(self.b.assign.isEnabled())
        self.a.reset.click()
        self.assertEqual(w.model.edit_count(), 0)

    def test_two_independent_switches_and_exports(self):
        w, p = self.w, self.pool
        self.a.enabled.click()
        w.search.setText('Hawk')
        p.table.selectRow(0)
        self.assertFalse(self.a.assign.isEnabled())
        self.b.assign.click()
        p.era.setCurrentIndex(1)
        self.assertFalse(self.a.enabled.isChecked())
        self.assertTrue(self.b.enabled.isChecked())
        p.era.setCurrentIndex(0)
        self.assertEqual(self.b.current, 'blue_aa_sam_hawk')
        w.defense_table.click()
        self.assertIs(w.stack.currentWidget(), w.table_page)
        row = next(i for i, (f,*_) in enumerate(w.rows) if f.key==self.b.key)
        self.assertEqual(w.table.cellWidget(row,0).currentData(), self.b.current)
        w.defense_table.click()
        with TemporaryDirectory() as folder:
            path = Path(folder)/'custom.miz'
            w.model.export(path)
            text = Mission(path).scripts[SOURCE]
            self.assertIn('mainAirbaseAntiAirType_Modern_2 = "blue_aa_sam_hawk"', text)
            self.assertIn('enable_friendly_airbase_aa_1 = false', text)
        with patch.object(QMessageBox,'question',return_value=QMessageBox.Yes):
            w.reset_section()
        self.assertEqual(w.model.edit_count(), 0)

    def test_band_display_order_and_color(self):
        from tti.bands import COLORS
        self.w.nav.setCurrentRow(13)
        bands = snapshot(self.w.model,self.w.pack)[1]
        names = ['A2G Easy','A2G Hard','A2G Helo','A2G Infantry Assault','A2G SEAD']
        self.assertEqual([b[0] for b in bands],names)
        self.assertEqual([r.name for r in self.w.band_editor.active],names)
        self.assertEqual([COLORS[n] for n in names],['#69efac','#ff853d','#ce9bff','#ffbd62','#d5ab86'])
        self.assertEqual(self.w.band_editor.rows['MR'].solo.text(),'Focus')
