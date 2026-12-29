import os
import unittest
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import QApplication,Window,ROOT
from tti.zone_map import BandDialog,NM


class MapTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        cls.w=Window()
        cls.w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))

    @classmethod
    def tearDownClass(cls):
        cls.w.close()

    def test_navigation(self):
        nav=self.w.nav
        self.assertEqual(nav.view.item(2).text(),'Quickstart Config Wizard')
        zones_row = nav.order.index(5) + 1
        self.assertEqual(nav.view.item(zones_row).text(),'Ground Mission Zones')
        nav.view.setCurrentRow(zones_row)
        self.assertIs(self.w.stack.currentWidget(),self.w.band_editor)
        self.w.zone_tabs.setCurrentIndex(1)
        self.assertIs(self.w.stack.currentWidget(),self.w.zone_panel)
        self.assertIn(1,self.w.zone_panel.preview.points)
        nav.view.setCurrentRow(zones_row + 1)
        self.assertEqual(nav.view.currentItem().text(), 'Random Air Traffic')
        self.assertEqual(nav.currentRow(),6)

    def test_pan_zoom_and_pick(self):
        from PySide6.QtCore import QPointF,QPoint,Qt
        from PySide6.QtGui import QWheelEvent
        from PySide6.QtTest import QTest
        from tti.zone_map import ZoneMap
        chart=ZoneMap()
        chart.terrain='Caucasus'
        chart.points={1:(-200000,500000),2:(-190000,510000),3:(-210000,490000)}
        chart.resize(600,400)
        chart.show()
        self.app.processEvents()
        original=chart.frame()
        clicks=[]
        chart.picked.connect(clicks.append)
        center=QPoint(300,200)
        QTest.mousePress(chart,Qt.LeftButton,pos=center)
        QTest.mouseMove(chart,center+QPoint(60,30))
        QTest.mouseRelease(chart,Qt.LeftButton,pos=center+QPoint(60,30))
        self.assertFalse(clicks)
        self.assertNotEqual(original,chart.frame())
        wheel=QWheelEvent(QPointF(360,230),QPointF(360,230),QPoint(),QPoint(0,120),
                          Qt.NoButton,Qt.NoModifier,Qt.NoScrollPhase,False)
        self.app.sendEvent(chart,wheel)
        self.app.processEvents()
        self.assertGreater(chart.frame()[1],original[1])
        self.assertEqual(chart.hits[1].toPoint(),QPoint(360,230))
        position, hits = chart.frame(), dict(chart.hits)
        shaded = chart.grab().toImage()
        chart.map_background = 'flat'
        self.assertNotEqual(shaded,chart.grab().toImage())
        self.assertEqual(position,chart.frame())
        self.assertEqual(hits,chart.hits)
        QTest.mouseClick(chart,Qt.LeftButton,pos=QPoint(360,230))
        self.assertEqual(clicks,[1])
        chart.reset_button().click()
        self.assertEqual(original,chart.frame())
        chart.close()

    def test_relief_coverage(self):
        from tti.navigation import AIRFIELDS, MAPS
        from tti import relief
        for key in MAPS:
            with self.subTest(key):
                name = 'MarianaIslands' if key == 'MarianaIslandsWWII' else key
                info, images = relief.layers(name)
                for _, field, x, y, _ in AIRFIELDS[key]:
                    row = (info['north']-x)/info['meters']
                    col = (y-info['west'])/info['meters']
                    self.assertTrue(0 <= row < images[0].height(),field)
                    self.assertTrue(0 <= col < images[0].width(),field)

    def test_relief_alignment_and_fallback(self):
        from unittest.mock import patch
        from PySide6.QtGui import QImage, QPainter
        from tti import relief
        from tti.navigation import AIRFIELDS
        from tti.zone_map import ZoneMap
        center = next(a[2:4] for a in AIRFIELDS['Caucasus'] if a[1]=='Gudauta')
        image = QImage(301,301,QImage.Format_RGB32)
        with QPainter(image) as p:
            self.assertFalse(relief.draw(p,'Unknown',image.rect(),center,.002))
            self.assertTrue(relief.draw(p,'Caucasus',image.rect(),center,.002))
        # Gudauta is on land. A point 70 km south is in the Black Sea.
        base, sea = image.pixelColor(150,150), image.pixelColor(150,290)
        self.assertGreater(base.green(),base.blue())
        self.assertGreater(sea.blue(),sea.green())
        chart = ZoneMap()
        self.addCleanup(chart.close)
        chart.terrain = 'Caucasus'
        chart.origin = center
        with patch('tti.relief.layers',return_value=None):
            fallback = chart.grab().toImage()
        chart.map_background = 'flat'
        self.assertEqual(fallback,chart.grab().toImage())

    def test_overlap(self):
        bands=[('A2G Easy',16,60,False),('A2G Hard',60,250,False),
               ('A2G SEAD',90,350,False),('A2G Helo',3,15,False),('A2G Infantry Assault',3,15,False)]
        d=BandDialog(self.w,bands)
        self.addCleanup(d.close)
        d.show()
        self.app.processEvents()
        chart=d.map
        self.assertEqual(chart.base,'Gudauta')
        x,y=chart.origin
        self.assertEqual(chart.matches((x+100*NM,y)),['A2G Hard','A2G SEAD'])
        d.toggle('A2G SEAD',False)
        self.assertEqual(chart.matches((x+100*NM,y)),['A2G Hard'])
        u,v=chart.helo
        self.assertEqual(chart.matches((u+8*NM,v)),['A2G Helo','A2G Infantry Assault'])
        d.zoom.setCurrentIndex(d.zoom.findData(15))
        self.assertEqual(chart.radius,15)
        self.assertFalse(d.grab().isNull())

    def test_solo_boundary_and_color(self):
        from tti.zone_map import ZoneMap, IN_RANGE, OUTSIDE
        view = ZoneMap()
        self.addCleanup(view.close)
        view.origin = (0,0)
        view.centered = True
        view.resize(700,600)
        view.radius = 40
        view.points = {1:(-10*NM,0), 2:(-20*NM,0), 3:(-21*NM,8*NM)}
        view.bands = [('A2G Easy', 10, 20, False)]
        view.visible_bands = {'A2G Easy'}
        view.solo = 'A2G Easy'
        self.assertEqual(set(view.highlights()), {1,2})
        image = view.grab().toImage()
        for i, pt in view.hits.items():
            color = image.pixelColor(pt.toPoint()).name()
            self.assertEqual(color, IN_RANGE if i in (1,2) else OUTSIDE)
        view.origin = None
        self.assertEqual(view.highlights(), {})
