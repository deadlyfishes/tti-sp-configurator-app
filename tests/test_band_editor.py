import os
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from zipfile import ZipFile

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import Qt, QPoint
from PySide6.QtTest import QTest
from app import Window, QApplication, ROOT
from tti.core import Mission
from tti.recap import snapshot


class BandTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.w = Window()
        cls.w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
        cls.w.resize(1650, 995)
        cls.w.show()
        cls.editor = cls.w.band_editor

    @classmethod
    def tearDownClass(cls):
        cls.w.model.changes.clear()
        cls.w.close()

    def setUp(self):
        w = self.w
        w.model.changes.clear()
        w.search.clear()
        w.modified.setChecked(False)
        self.editor.fit_zone.setChecked(False)
        w.band_table.setChecked(False)
        w.band_view.setCurrentIndex(0)
        w.nav.setCurrentRow(13)
        w.refresh_page()
        self.app.processEvents()
        self.assertIs(w.stack.currentWidget(), self.editor)
        self.row = self.editor.rows['MR']
        self.assertEqual(self.row.values(), (16, 60, False))

    def drag(self, start, end):
        slider = self.row.slider
        a, b = [QPoint(round(slider.x(v)), 13) for v in (start, end)]
        QTest.mousePress(slider, Qt.LeftButton, pos=a)
        QTest.mouseMove(slider, b)
        QTest.mouseRelease(slider, Qt.LeftButton, pos=b)
        self.app.processEvents()

    def test_overview_fits_zones_then_focus_fits_the_selected_range(self):
        e = self.editor
        e.change_view()
        state = self.w.model.pending_state()
        self.assertFalse(e.map.overview)
        self.assertGreater(e.map.radius, 0)
        self.assertEqual(e.map.radius, e.map.auto_radius())
        e.zoom.setCurrentIndex(1)
        self.assertTrue(e.map.overview)
        self.assertFalse(e.map.centered)
        self.assertEqual(e.map.radius, 0)
        self.row.solo.click()
        self.assertEqual(e.map.solo, self.row.name)
        self.assertEqual(e.map.radius, 60)
        self.assertTrue(e.map.centered)
        self.row.solo.click()
        self.assertIsNone(e.map.solo)
        self.assertEqual(e.map.radius, e.map.auto_radius())
        self.assertEqual(state, self.w.model.pending_state())

    def test_fit_while_editing_is_optional(self):
        e = self.editor
        self.row.solo.click()
        self.app.processEvents()
        frame = e.map.frame()
        self.drag(60, 45)
        self.assertEqual(e.map.frame(), frame)
        state = self.w.model.pending_state()
        e.fit_zone.click()
        self.assertEqual(e.map.radius, 45)
        self.assertEqual(state, self.w.model.pending_state())
        self.row.high.setValue(75)
        self.assertEqual(e.map.radius, 75)
        QTest.mousePress(e.map, Qt.LeftButton, pos=QPoint(50, 50))
        QTest.mouseRelease(e.map, Qt.LeftButton, pos=QPoint(80, 80))
        self.assertFalse(e.fit_zone.isChecked())
        frame = e.map.frame()
        self.row.high.setValue(65)
        self.assertEqual(e.map.frame(), frame)
        QTest.mouseDClick(e.map, Qt.LeftButton)
        self.assertEqual(e.map.radius, 65)
        e.fit_zone.click()
        from PySide6.QtGui import QWheelEvent
        pos = e.map.rect().center().toPointF()
        wheel = QWheelEvent(pos, pos, QPoint(), QPoint(0, 120), Qt.NoButton,
                            Qt.NoModifier, Qt.NoScrollPhase, False)
        self.app.sendEvent(e.map, wheel)
        self.assertFalse(e.fit_zone.isChecked())
        frame = e.map.frame()
        self.row.high.setValue(55)
        self.assertEqual(e.map.frame(), frame)
        e.fit_zone.click()
        e.zoom.setCurrentIndex(e.zoom.findData(30))
        self.assertFalse(e.fit_zone.isChecked())
        self.assertEqual(e.map.radius, 30)

    def test_zone_count_tracks_limits(self):
        from tti.zone_map import zones_in_range
        self.assertEqual(zones_in_range(1), '1 Zone in Range')
        self.assertEqual(zones_in_range(60), '60 Zones in Range')
        for maximum in (60, 120):
            self.row.high.setValue(maximum)
            count = len(self.editor.map.zones_in_band(self.row.name))
            self.assertEqual(self.row.count.text(), zones_in_range(count))
        self.row.any_zone.click()
        self.assertFalse(self.row.count.text())

    def test_handles_bar_and_map(self):
        self.drag(16, 23)
        self.drag(60, 70)
        self.assertEqual(self.row.values(), (23, 70, False))
        self.drag(40, 50)
        self.assertEqual(self.row.values(), (33, 80, False))
        self.assertIn(('A2G Easy', 33, 80, False), self.editor.map.bands)
        self.assertEqual(self.editor.map.bands, snapshot(self.w.model, self.w.pack)[1])
        self.assertIn('MR_MissionDist_Min = 33', self.w.model.edited()['Mission Settings.lua'])
        self.drag(33, 90)
        self.assertEqual(self.row.values(), (80, 80, False))
        self.drag(80, 25)
        self.assertEqual(self.row.values(), (25, 80, False))
        self.drag(80, 100)
        self.assertGreater(self.row.slider.limit, 100)

    def test_center_rounding_and_coarse_scale_click(self):
        self.row = self.editor.rows['SEAD']
        self.row.slider.setFixedWidth(458)
        try:
            self.row.high.setValue(350)
            self.drag(350, 354)
            self.assertEqual(self.row.high.value(), 354)
            self.row.high.setValue(1950)
            self.drag(1950, 1950)
            self.assertEqual(self.row.high.value(), 1950)
        finally:
            self.row.slider.setMinimumWidth(160)
            self.row.slider.setMaximumWidth(16777215)

    def test_random_filter_and_reset(self):
        self.row.high.setValue(75)
        self.row.any_zone.click()
        self.assertFalse(self.row.slider.isEnabled())
        self.assertFalse(self.row.low.isEnabled())
        self.assertNotIn('A2G Easy', self.editor.map.visible_bands)
        self.row.any_zone.click()
        self.assertEqual(self.row.values(), (16, 75, False))
        self.w.modified.setChecked(True)
        self.assertTrue(self.editor.rows['SEAD'].isHidden())
        self.assertFalse(self.row.isHidden())
        self.row.reset.click()
        self.assertEqual(self.row.values(), (16, 60, False))
        self.assertTrue(self.row.isHidden())
        self.w.modified.setChecked(False)
        self.w.search.setText('MR_MissionDist_Max')
        self.assertFalse(self.row.isHidden())
        self.assertTrue(self.editor.rows['AG'].isHidden())

    def test_table_and_precision(self):
        self.row.low.setValue(20.5)
        self.row.high.setValue(502)
        self.assertGreaterEqual(self.row.slider.limit, 502)
        self.w.band_table.click()
        self.assertIs(self.w.stack.currentWidget(), self.w.table_page)
        self.w.band_table.click()
        self.assertEqual(self.row.values(), (20.5, 502, False))
        self.row.low.setValue(600)
        self.assertEqual(self.row.low.value(), self.row.high.value())
        self.w.reset_selected()
        self.assertEqual(self.row.values(), (16, 60, False))

    def test_preset_and_exports(self):
        self.row.low.setValue(27)
        self.editor.rows['INF'].any_zone.click()
        model = self.w.model
        preset = model.preset()
        model.changes.clear()
        model.load_preset(preset)
        with TemporaryDirectory() as folder:
            saved = model.save_games(Path(folder))
            self.assertIn('MR_MissionDist_Min = 27', (saved/'Mission Settings.lua').read_text(encoding='utf-8'))
            path = Path(folder)/'bands.miz'
            model.export(path)
            with ZipFile(model.path) as a, ZipFile(path) as b:
                changed = [name for name in a.namelist() if a.read(name) != b.read(name)]
                # Desktop exports also refresh the TTI radio card. No other files change.
                self.assertCountEqual(changed, ['mission', 'KNEEBOARD/IMAGES/INTEL_RADIO_FREQ_SP.jpg'])
            other = Mission(path)
            self.assertEqual(snapshot(other, self.w.pack)[1], self.editor.map.bands)

    def test_solo_is_view_only_and_clickable(self):
        from tti.zone_map import BandDialog, NM
        from math import dist
        e = self.editor
        m = self.w.model
        before = m.preset()
        for row in e.active:
            e.view.setCurrentIndex(e.view.findData(row.name))
            self.app.processEvents()
            self.assertEqual([r for r in e.active if r.isVisible()], [row])
            self.assertEqual(e.map.solo, row.name)
            self.assertEqual(e.map.frame()[0], e.map.anchor(row.name))
            lo, hi, skip = row.values()
            expected = {k for k, xy in e.map.points.items()
                        if not skip and lo <= dist(xy, e.map.anchor(row.name))/NM <= hi}
            self.assertEqual(set(e.map.highlights()), expected)
            self.assertEqual(e.results.count(), len(expected))
        self.row.solo.click()
        self.assertEqual(e.map.solo, self.row.name)
        e.results.setCurrentRow(0)
        self.assertIn(e.map.selected, e.map.highlights())
        d = BandDialog(self.w, e.map.bands, e.map.solo)
        self.addCleanup(d.close)
        self.assertEqual(d.map.highlights(), e.map.highlights())
        d.boxes['A2G SEAD'].click()
        self.assertFalse(d.map.highlights())
        self.row.solo.click()
        self.assertIsNone(e.map.solo)
        self.assertFalse(e.map.highlights())
        self.assertEqual(m.preset(), before)

    def test_live_solo_limits_and_random(self):
        e = self.editor
        self.row.solo.click()
        self.row.low.setValue(0)
        self.row.high.setValue(0)
        self.assertEqual(e.results.count(), len(e.map.highlights()))
        self.row.high.setValue(500)
        self.assertTrue(e.map.highlights())
        self.row.any_zone.click()
        self.assertFalse(e.map.highlights())
        self.assertTrue(e.results.isHidden())
        self.assertIn('limits ignored', e.legend.text())
        self.row.reset.click()
        self.assertEqual(e.map.solo, self.row.name)
        self.assertEqual(self.row.values(), (16,60,False))

    def test_choose_reference_and_reset(self):
        from tti.band_references import GROUPS, INTERVAL
        e = self.editor
        main, helo = e.starts
        for box, code in ((main, 'Cvn'), (main, 'Lha'), (helo, 'Cvn')):
            self.assertGreater(box.findData(code), 0)
            box.setCurrentIndex(box.findData(code))
        e.interval.setValue(45)
        model = self.w.model
        text = model.edited()['Mission Settings.lua']
        for key, value in [(GROUPS[0]+'Cvn','false'),(GROUPS[0]+'Lha','true'),
                           (GROUPS[1]+'Cvn','true'), (INTERVAL,'45')]:
            self.assertIn(key+' = '+value, text)
        self.assertEqual(e.map.base,'LHA-1 Tarawa')
        self.assertEqual(e.map.helo_label,'CVN-7X')
        e.restore_refs.click()
        self.assertFalse(model.edit_count())
        self.assertEqual(e.map.origin, e.map.fixed[0])
