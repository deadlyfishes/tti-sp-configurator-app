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
        self.assertEqual(nav.view.item(6).text(),'Ground Mission Zones')
        nav.view.setCurrentRow(6)
        self.assertIs(self.w.stack.currentWidget(),self.w.zone_panel)
        self.assertIn(1,self.w.zone_panel.preview.points)
        nav.view.setCurrentRow(7)
        self.assertEqual(nav.currentRow(),6)

    def test_overlap(self):
        bands=[('Easy ground',16,60,False),('Hard ground',60,250,False),
               ('SEAD',90,350,False),('Helicopter',3,15,False),('Infantry',3,15,False)]
        d=BandDialog(self.w,bands)
        self.addCleanup(d.close)
        d.show()
        self.app.processEvents()
        chart=d.map
        self.assertEqual(chart.base,'Gudauta')
        x,y=chart.origin
        self.assertEqual(chart.matches((x+100*NM,y)),['Hard ground','SEAD'])
        d.toggle('SEAD',False)
        self.assertEqual(chart.matches((x+100*NM,y)),['Hard ground'])
        u,v=chart.helo
        self.assertEqual(chart.matches((u+8*NM,v)),['Helicopter','Infantry'])
        d.zoom.setCurrentIndex(d.zoom.findData(15))
        self.assertEqual(chart.radius,15)
        self.assertFalse(d.grab().isNull())
