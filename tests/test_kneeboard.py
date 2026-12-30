import os
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from zipfile import ZipFile

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage
from tti.core import Mission, ROOT, fields
from tti.kneeboard import PAGE, MODES, mission_card, standard, owns, airfield
from tti.kneeboard_ui import jpeg
from tti.mission_guide import GUIDE


class KneeboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.source = next((ROOT/'tests/fixtures').glob('*.miz'))
        cls.m = Mission(cls.source)

    def setUp(self):
        self.m.changes.clear()
        self.m.weather.changes.clear()
        self.m.kneeboard = MODES[0]
        self.m.kneeboard_style = None

    def setting(self,key,value):
        for name,s in self.m.scripts.items():
            for f in fields(s):
                if f.key == key:
                    self.m.changes.setdefault(name,{})[f.line] = value
                    return
        self.fail(key)

    def test_reference_is_independent(self):
        self.assertIn('Focus',str(standard()))
        self.assertIn('132.550',str(standard()))
        self.assertIn('Overlord',str(mission_card(self.m)))
        self.assertNotIn('Nellis',str(mission_card(self.m)))
        self.assertIn('43X',str(mission_card(self.m)))
        self.assertIn('41Y',str(mission_card(self.m)))
        self.assertIn('259.000',str(mission_card(self.m)))
        self.assertIn('Saved Games',mission_card(self.m,True).note)
        self.assertFalse(owns('KNEEBOARD/IMAGES/INTEL_RADIO_FREQ_SP-extra.jpg'))
        self.assertTrue(owns(PAGE.lower().replace('.jpg','.png')))

    def test_edits_and_eras(self):
        old = jpeg(self.m, MODES[0])
        self.setting('tanker_boom_fast_speed_tas_kts','388')
        self.setting('tanker_basket_enable','false')
        self.setting('cv_lha_enable','false')
        self.setting('atis_enable','true')
        self.setting('main_airbase_atis_freq','141.75')
        self.m.weather.update({'start_time':30000})
        page = str(mission_card(self.m))
        self.assertTrue(old != jpeg(self.m, MODES[0]))
        for item in ('388 KTAS','141.750','08:20:00'):
            self.assertIn(item,page)
        self.assertNotIn('Shell',page)
        self.assertNotIn('Tarawa',page)
        self.setting('mission_era','"ww2"')
        page = str(mission_card(self.m))
        for item in ('Texaco','Overlord','CVN-7X'):
            self.assertNotIn(item,page)
        self.assertIn('WWII',page)

    def test_terrain_branch(self):
        code = 'if env.mission.theatre == "Syria" and syra_map_type == "syr_al" then\nmain_airbase_name = "Aleppo"\nend'
        self.assertEqual(airfield(code,'Syria',{}),{})
        self.assertEqual(airfield(code,'Syria',{'syra_map_type':'syr_al'})['main_airbase_name'],'Aleppo')

    def test_flight_forms(self):
        from tti.kneeboard_print import ASSETS, render
        from tti.kneeboard import weather_card
        from PySide6.QtGui import QRawFont
        for filename in ('StardosStencil-Bold.ttf','CourierPrime-Bold.ttf','IBMPlexMono-SemiBold.ttf',
                         'SpecialElite-Regular.ttf'):
            font = QRawFont(str(ASSETS/filename),40)
            self.assertTrue(font.isValid(),filename)
            self.assertTrue(all(font.glyphIndexesForString('0123456789.')))
            if filename.startswith(('CourierPrime','IBMPlex')):
                self.assertTrue(all(font.glyphIndexesForString('0123456789.°′″')))
        self.assertFalse(QImage(str(ASSETS/'paper.png')).isNull())
        state = self.m.pending_state()
        forms = [render(mission_card(self.m)),render(weather_card(self.m),True),render(standard())]
        logo = forms[0].copy(45,66,195,111)
        colors = [logo.pixelColor(x,y) for x in range(0,195,3) for y in range(0,111,3)]
        self.assertTrue(any(c.blue()-c.red() > 50 for c in colors))
        self.assertTrue(any(c.red()-c.green() > 70 for c in colors))
        stamps = []
        for form in forms:
            self.assertEqual((form.width(),form.height()),(1440,2048))
            stamp = form.copy(1010,40,380,165)
            self.assertTrue(any(stamp.pixelColor(x,y).red()-stamp.pixelColor(x,y).green()>70
                                for x in range(0,380,5) for y in range(0,165,5)))
            self.assertNotIn(stamp,stamps)
            stamps.append(stamp)
        self.assertEqual(forms[2],render(standard()))
        self.assertEqual(state,self.m.pending_state())

    def test_typewritten_entries(self):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QPainter
        from tti.kneeboard_print import entry, stationery
        stationery()
        def sample():
            image = QImage(320,240,QImage.Format_ARGB32_Premultiplied)
            image.fill(Qt.transparent)
            with QPainter(image) as painter:
                for y in (40,120,200):
                    entry(painter,22,y,277,'251.000',64,'right')
            return image
        image = sample()
        self.assertEqual(image,sample())
        self.assertNotEqual(image.copy(0,0,320,80),image.copy(0,80,320,80))
        # Even on the dense reference sheet no ink should touch a ruling.
        for y in (0,79,80,159,160,239):
            self.assertFalse(any(image.pixelColor(x,y).alpha() for x in range(320)))
        for x in (0,319):
            self.assertFalse(any(image.pixelColor(x,y).alpha() for y in range(240)))

    def test_carrier_switch_and_cached_reference(self):
        from unittest.mock import patch
        from tti.kneeboard import carrier_literals, inputs
        from tti.navigation import start
        branch = 'if inland then\ncarrierOpsTheatre = false\nelse\ncarrierOpsTheatre = true\nend'
        self.assertEqual(carrier_literals(branch),{})
        flags = carrier_literals('carrierOpsTheatre = false -- no ships')
        self.assertEqual(flags,{'carrierOpsTheatre':'false'})
        self.setting('startWithMainAirbaseOnMovingCvn','true')
        self.assertIn('CVN-7X',start(self.m)[0])
        full = jpeg(self.m,MODES[1])
        with patch.dict(inputs(self.m)[-1],flags):
            self.assertNotIn('Carriers',dict(mission_card(self.m).sections))
            self.assertNotIn('Carriers',dict(standard(self.m).sections))
            self.assertIn('Gudauta',start(self.m)[0])
            inland = jpeg(self.m,MODES[1])
            self.assertNotEqual(inland,full)
            self.m.kneeboard = MODES[1]
            with TemporaryDirectory() as folder:
                path = Path(folder)/'inland.miz'
                self.m.export(path)
                with ZipFile(path) as archive:
                    self.assertEqual(inland,archive.read(PAGE))
        self.assertEqual(full,jpeg(self.m,MODES[1]))

    def test_style_selector_and_exported_bytes(self):
        from unittest.mock import patch
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QFileDialog
        from tti.kneeboard import NAV_PAGE, STYLES, STYLE_KEY
        from tti.kneeboard_ui import Workshop
        from tti.mission_save import export_summary
        m = self.m
        with TemporaryDirectory() as folder:
            prefs = QSettings(str(Path(folder)/'display.ini'),QSettings.IniFormat)
            prefs.setValue(STYLE_KEY,'retired-style')
            panel = Workshop(prefs)
            self.addCleanup(panel.close)
            panel.bind(m)
            state = m.pending_state()
            original = panel.data
            self.assertEqual(panel.styles.currentText(),'Vintage Military')
            self.assertEqual(panel.styles.count(),6)
            images = set()
            for key,name in STYLES.items():
                with self.subTest(style=name):
                    panel.styles.setCurrentText(name)
                    self.assertEqual(m.kneeboard_style,key)
                    self.assertEqual(panel.pages.currentIndex(),0)
                    self.assertEqual(m.pending_state(),state)
                    self.assertIn(name,export_summary(m))
                    radio = panel.data
                    images.add(radio)
                    panel.pages.setCurrentIndex(1)
                    navigation = panel.data
                    self.assertNotEqual(navigation,radio)
                    jpg = Path(folder)/(key+'.jpg')
                    with patch.object(QFileDialog,'getSaveFileName',return_value=(str(jpg),'')):
                        panel.save_image()
                    self.assertEqual(jpg.read_bytes(),navigation)
                    target = Path(folder)/(key+'.miz')
                    m.export(target)
                    with ZipFile(target) as z:
                        self.assertEqual(z.read(PAGE),radio)
                        self.assertEqual(z.read(NAV_PAGE),navigation)
                    panel.buttons[1].click()
                    self.assertTrue(panel.styles.isEnabled())
                    self.assertFalse(panel.pages.isEnabled())
                    self.assertNotIn(panel.data,(radio,navigation))
                    images.add(panel.data)
                    panel.buttons[0].click()
                    self.assertEqual(panel.data,radio)
            self.assertEqual(len(images),12)
            panel.pages.setCurrentIndex(1)
            before = panel.data
            panel.styles.setCurrentText('Night Operations')
            self.assertEqual(panel.pages.currentIndex(),1)
            self.assertNotEqual(panel.data,before)
            panel.buttons[2].click()
            self.assertFalse(panel.styles.isEnabled())
            self.assertFalse(panel.save.isEnabled())
            self.assertFalse(panel.data)
            self.assertNotIn('Night Operations',export_summary(m))
            panel.buttons[0].click()
            self.assertEqual(panel.styles.currentText(),'Night Operations')
            self.assertEqual(prefs.value(STYLE_KEY),'night')
            reopened = Workshop(prefs)
            self.addCleanup(reopened.close)
            self.assertEqual(reopened.styles.currentData(),'night')
            panel.styles.setCurrentText('Vintage Military')
            self.assertEqual(panel.data,original)
            self.assertEqual(m.pending_state(),state)

    def test_style_assets_and_fallback(self):
        from PySide6.QtGui import QRawFont
        from tti.kneeboard_print import ASSETS, binding, render
        from tti.kneeboard import Card, STYLES
        self.assertTrue(QRawFont(str(ASSETS/'Kalam-Bold.ttf'),40).isValid())
        loop = binding()
        self.assertTrue(any(loop.pixelColor(x,24).alpha() for x in range(loop.width())))
        for style in STYLES:
            page = render(Card('Unknown',(), 'No services'),style=style)
            self.assertEqual((page.width(),page.height()),(1440,2048))
        self.assertEqual(render(standard(),style='missing'),render(standard()))

    def test_archive_modes(self):
        with TemporaryDirectory() as folder:
            for i,mode in enumerate(MODES):
                m = self.m
                m.kneeboard = mode
                out = Path(folder)/f'{i}.miz'
                m.export(out)
                with ZipFile(out) as result, ZipFile(self.source) as original:
                    for entry in original.namelist():
                        if entry.startswith('KNEEBOARD/') and (not owns(entry) or i==2):
                            self.assertEqual(original.read(entry),result.read(entry))
                    if i==2:
                        self.assertEqual(set(original.namelist()),set(result.namelist()))
                    else:
                        self.assertEqual([n for n in result.namelist() if owns(n)],[PAGE])
                        self.assertEqual(result.read(PAGE),jpeg(m,mode))
                        self.assertEqual(QImage.fromData(result.read(PAGE)).width(),1440)

    def test_handbook(self):
        self.assertEqual(len(GUIDE),len({g.title for g in GUIDE}))
        for item in GUIDE:
            self.assertFalse(QImage(str(ROOT/'assets/guide'/(item.image+'.jpg'))).isNull())
        for name in ('MissionZone-1','ShipConvoyWpt5','CPS_HELO','mainBlueAirbase_helo'):
            self.assertIn(name,str(GUIDE))
        convoy = next(item for item in GUIDE if item.image == 'convoy-start')
        for control in ('Zoom to Point', 'Add Point', 'Snap to Road', 'Apply Position', 'Add Here'):
            self.assertIn(control, str(convoy.steps))
