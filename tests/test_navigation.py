import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication
from tti.core import Mission, ROOT
from tti.navigation import original, start, blue_point, formats, grids, latlon, angle
from tti.kneeboard import MODES, NAV_PAGE, PAGE, weather_card
from tti.bullseye_ui import Bullseye
from tti.kneeboard_ui import Workshop


class NavigationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.m = Mission(next((ROOT/'tests/fixtures').glob('*.miz')))

    def setUp(self):
        self.m.kneeboard = MODES[0]
        self.m.bullseye = None
        self.m.weather.changes.clear()

    def test_reference(self):
        m = self.m
        self.assertIn('Gudauta',start(m)[0])
        self.assertAlmostEqual(latlon('Caucasus',start(m)[1])[0],43.113319,places=5)
        self.assertIn('37T  FH  60772  63195',str(weather_card(m)))
        self.assertIn('40R  DP  24244  94933',grids(*latlon('PersianGulf',(0,0))))
        self.assertIn('W 002° 00.000',angle(-1.99999999,True,False))
        self.assertIn('S 02° 00′ 00.00',angle(-1.99999999,False,True))
        self.assertIn('Projection unavailable',str(formats('Unknown',(0,0))))
        self.assertIn('Unavailable',str(formats('Unknown',None)))
        self.assertFalse(blue_point('mission={["coalition"]={["blue"]={["bullseye"]={["x"]=1,["x"]=3,["y"]=2,},},},}'))

    def test_kneeboard_omits_local_coordinates_but_editors_keep_them(self):
        from unittest.mock import patch
        m = self.m
        for heading, rows in weather_card(m).sections[1:]:
            with self.subTest(section=heading):
                self.assertEqual([name for name, _ in rows], ['DDM','DMS','DD','MGRS','UTM'])
        self.assertIn('DCS X / Y', dict(formats(m.weather.theatre, original(m))))
        with patch('tti.navigation.MAPS', {}):
            for _, rows in weather_card(m).sections[1:]:
                self.assertEqual(rows, [('WGS84', 'Projection unavailable')])
            self.assertIn('DCS X / Y', dict(formats('Unknown', (0,0))))

    def test_export_only_pages_and_remove_stale(self):
        m = self.m
        with TemporaryDirectory() as t:
            path = Path(t)/'card.miz'
            m.export(path)
            with ZipFile(m.path) as before,ZipFile(path) as after:
                self.assertEqual(set(before.namelist())|{PAGE,NAV_PAGE},set(after.namelist()))
                for name in before.namelist():
                    if name not in (PAGE,NAV_PAGE):
                        self.assertEqual(before.read(name),after.read(name),name)
                data = after.read(NAV_PAGE)
            panel=Workshop()
            panel.bind(m)
            panel.pages.setCurrentIndex(1)
            self.assertEqual(panel.data,data)
            m.weather.update({'wind.atGround.dir':200,'wind.atGround.speed':10})
            panel.bind(m)
            self.assertNotEqual(panel.data,data)
            self.assertIn('020°   /   19.4 kt',str(weather_card(m)))
            saved=Mission(path)
            for mode in MODES:
                saved.kneeboard=mode
                target=Path(t)/(mode+'.miz')
                saved.export(target)
                with ZipFile(target) as result:
                    self.assertEqual(result.namelist().count(NAV_PAGE),int(mode!=MODES[1]))
                    if mode==MODES[2]:
                        self.assertEqual(result.read(NAV_PAGE),data)

    def test_blue_edit_and_restore(self):
        m = self.m
        panel = Bullseye()
        panel.bind(m)
        panel.choice.setCurrentText('MissionZone-1')
        self.assertIsNone(m.bullseye)
        panel.apply.click()
        self.assertEqual(m.edit_count(),1)
        from tti.navigation import edits
        rendered=m.render()
        self.assertEqual(len(edits(m)),2)
        for a,b,new in sorted(edits(m),reverse=True):
            self.assertIn(new,rendered)
        bounds=sorted(edits(m))
        self.assertTrue(rendered.startswith(m.m[:bounds[0][0]]))
        self.assertTrue(rendered.endswith(m.m[bounds[-1][1]:]))
        with TemporaryDirectory() as t:
            out=Path(t)/'blue.miz'
            m.export(out)
            saved=Mission(out)
            self.assertEqual(original(saved),m.bullseye)
            self.assertEqual(weather_card(saved),weather_card(m))
        panel.restore.click()
        self.assertEqual(m.edit_count(),0)
        self.assertEqual(m.render(),m.m)

    def map_panel(self):
        panel = Bullseye()
        panel.resize(1050, 570)
        panel.bind(self.m)
        panel.show()
        self.app.processEvents()
        self.addCleanup(panel.close)
        return panel

    def test_map_placement_drag_and_export(self):
        from PySide6.QtTest import QTest
        from PySide6.QtCore import Qt, QPoint
        from math import dist
        panel = self.map_panel()
        view = panel.map
        point = QPoint(162, 115)
        expected = view.world(point)
        QTest.mouseClick(view, Qt.LeftButton, pos=point)
        self.assertLess(dist(panel.pending, expected), .001)
        self.assertIsNone(self.m.bullseye)
        old = panel.preview.text()
        end = point + QPoint(62, 35)
        QTest.mousePress(view, Qt.LeftButton, pos=point)
        QTest.mouseMove(view, end)
        self.assertNotEqual(panel.preview.text(), old)
        self.assertLess(dist(view.screen(panel.pending).toTuple(), end.toTuple()), .01)
        QTest.mouseRelease(view, Qt.LeftButton, pos=end)
        miles = dist(panel.pending, start(self.m)[1])/1852
        self.assertIn(f'{miles:.1f} NM', panel.distance.text())
        self.assertIsNone(self.m.bullseye)
        panel.apply.click()
        with TemporaryDirectory() as folder:
            out = Path(folder)/'placed.miz'
            self.m.export(out)
            saved = Mission(out)
            self.assertEqual(original(saved), panel.pending)
            self.assertEqual(weather_card(saved), weather_card(self.m))
            with ZipFile(out) as result:
                self.assertIn(NAV_PAGE, result.namelist())
        panel.restore.click()
        self.assertEqual(view.target, original(self.m))
        self.assertIsNone(self.m.bullseye)

    def test_map_pan_zoom_and_manual(self):
        from PySide6.QtTest import QTest
        from PySide6.QtCore import Qt, QPoint, QPointF
        from PySide6.QtGui import QWheelEvent
        from math import dist
        panel = self.map_panel()
        view = panel.map
        initial = panel.pending
        point = QPoint(28, 46)
        QTest.mousePress(view, Qt.LeftButton, pos=point)
        QTest.mouseMove(view, point + QPoint(20, 24))
        QTest.mouseRelease(view, Qt.LeftButton, pos=point + QPoint(20, 24))
        self.assertIsNotNone(view.view_center)
        anchor = view.world(point)
        view.wheelEvent(QWheelEvent(QPointF(point), QPointF(point), QPoint(), QPoint(0,120),
                                    Qt.NoButton, Qt.NoModifier, Qt.ScrollUpdate, False))
        self.assertGreater(view.zoom_factor, 1)
        self.assertLess(dist(anchor, view.world(point)), .001)
        self.assertEqual(initial, panel.pending)
        view.reset_view()
        self.assertIsNone(view.view_center)
        panel.choice.setCurrentIndex(panel.choice.findText('Airfield', Qt.MatchStartsWith))
        self.assertEqual(view.target, panel.choice.currentData())
        panel.axes[0].setValue(12456)
        self.assertEqual(view.target[0], 12456)
        self.assertEqual(panel.choice.currentIndex(), 0)
        self.assertIsNone(self.m.bullseye)
