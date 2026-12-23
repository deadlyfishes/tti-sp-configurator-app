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
