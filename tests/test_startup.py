import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from urllib.parse import urlsplit
from zipfile import ZipFile

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication, QFileDialog
from tti.core import Mission, ROOT
from tti.datapack import load
from tti.edit_session import EditSession
from tti.kneeboard import PAGE, NAV_PAGE, MODES, STYLES
from tti.kneeboard_print import source_lines
from tti.kneeboard_ui import Workshop, startup_jpeg
from tti.mission_save import export_summary
from tti.player_eras import PLAYER_ERAS
from tti.recap import snapshot
from tti.startup import GUIDES, ORIGIN, existing_guides
from tti.startup_ui import GuidePicker, source_text


class StartGuideTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.source = next((ROOT/'tests/fixtures').glob('*.miz'))

    def test_catalog_and_references(self):
        self.assertCountEqual([typ for g in GUIDES.values() for typ in g.types],PLAYER_ERAS.keys())
        self.assertNotEqual(GUIDES['mig-29-fc'].checks,GUIDES['mig-29-full'].checks)
        self.assertEqual(len({g.page.casefold() for g in GUIDES.values()}),len(GUIDES))
        for g in GUIDES.values():
            with self.subTest(guide=g.key):
                self.assertTrue(g.sources)
                self.assertGreaterEqual(len(g.checks),6)
                for _,url in g.sources:
                    link = urlsplit(url)
                    self.assertEqual(link.scheme,'https')
                    self.assertIn(link.hostname, {
                        'www.digitalcombatsimulator.com', 'shared.akamai.steamstatic.com',
                        'www.razbamsimulationsllc.com', 'f14.manuals.heatblur.se',
                        'f4.manuals.heatblur.se', 'grinnellidesigns.github.io', 'forum.dcs.world',
                    })
                    self.assertNotIn('/files/',link.path)
                    if link.hostname == 'forum.dcs.world':
                        self.assertEqual(link.path,'/applications/core/interface/file/attachment.php')
                    if link.hostname == 'shared.akamai.steamstatic.com':
                        self.assertIn('/manuals/',link.path)
                self.assertNotIn('chuck',repr(g).casefold())
                refs = list(source_lines(g))
                self.assertGreaterEqual(len(refs),1)
                for title,lines in refs:
                    self.assertIn(title,source_text(g))
                    self.assertLessEqual(max(map(len,lines),default=0),72)
                image = QImage.fromData(startup_jpeg(g,'vintage'))
                self.assertEqual((image.width(),image.height()),(1440,2048))

    def test_installed_manual(self):
        g = GUIDES['oh-58d']
        with TemporaryDirectory() as td:
            root = Path(td)
            exe = root/'bin-mt'/'DCS.exe'
            exe.parent.mkdir()
            exe.touch()
            self.assertIsNone(g.installed_manual(td))
            manual = root/'Mods'/'aircraft'/g.local[0]
            manual.parent.mkdir(parents=True)
            manual.touch()
            for where in (root,exe.parent):
                self.assertEqual(g.installed_manual(str(where)),manual)

    def test_picker_and_preview(self):
        m = Mission(self.source)
        m.kneeboard = MODES[0]
        panel = Workshop()
        self.addCleanup(panel.close)
        panel.bind(m)
        self.assertFalse(panel.startup.isChecked())
        self.assertEqual(panel.pages.count(),2)
        with patch.object(GuidePicker,'exec',return_value=0):
            panel.startup.click()
        self.assertFalse(panel.startup.isChecked())
        self.assertEqual(m.startup_guides,())

        def choose(picker):
            self.assertFalse(picker.apply.isEnabled())
            picker.search.setText('F-18')
            self.assertFalse(picker.boxes['fa-18c'].isHidden())
            picker.boxes['fa-18c'].click()
            picker.search.setText('viper')
            self.assertIn('1 hidden',picker.count.text())
            picker.boxes['f-16cm'].click()
            self.assertTrue(picker.apply.isEnabled())
            return 1

        with patch.object(GuidePicker,'exec',choose):
            panel.startup.click()
        self.assertEqual(m.startup_guides,('f-16cm','fa-18c'))
        self.assertEqual(panel.pages.count(),4)
        panel.pages.setCurrentIndex(3)
        self.assertIn('#page=93',panel.sources.text())
        self.assertNotIn('chuck',panel.sources.text().casefold())
        self.assertEqual(panel.status.text(),ORIGIN)
        self.assertFalse(panel.recommendation.isHidden())
        self.assertEqual(panel.recommendation.text().count('href='),1)
        self.assertIn('href="https://chucksguides.com/"',panel.recommendation.text())
        self.assertIn('without using his guides',panel.recommendation.text())
        with TemporaryDirectory() as td:
            jpg = Path(td)/'test.jpg'
            with patch.object(QFileDialog,'getSaveFileName',return_value=(str(jpg),'')) as save:
                panel.save_image()
            self.assertEqual(save.call_args.args[2],Path(GUIDES['fa-18c'].page).name)
            self.assertEqual(jpg.read_bytes(),panel.data)
        panel.buttons[1].click()
        self.assertEqual(panel.pages.currentData(),'fa-18c')
        self.assertEqual(panel.pages.count(),3)
        panel.startup.click()
        self.assertFalse(panel.pages.isEnabled())
        self.assertTrue(panel.sources.isHidden())
        self.assertTrue(panel.recommendation.isHidden())
        self.assertEqual(m.startup_guides,())
        panel.buttons[2].click()
        self.assertFalse(panel.startup.isEnabled())

    def test_round_trip_keep_remove_and_history(self):
        key = 'fa-18c'
        name = GUIDES[key].page
        mine = name.replace('FA-18C','MY-CUSTOM')
        self.assertEqual(existing_guides([mine,name.lower().replace('/','\\')]),(key,))
        m = Mission(self.source)
        m.kneeboard = MODES[0]
        session = EditSession(m)
        self.assertFalse(m.original_guides)
        m.startup_guides = (key,)
        pack = load(ROOT/'data'/'TTI-data.json')
        self.assertTrue(session.capture(pack))
        self.assertTrue(m.edit_count())
        self.assertFalse(m.edit_count(include_kneeboard=False))
        self.assertIn('1 start guide',export_summary(m))
        self.assertTrue(any(e.changed and 'Hornet' in e.current for e in snapshot(m,pack)[0]))
        session.step()
        self.assertFalse(m.startup_guides)
        session.step(forward=True)
        self.assertEqual(m.startup_guides,(key,))
        with TemporaryDirectory() as td:
            for style in STYLES:
                out = Path(td)/(style+'.miz')
                m.kneeboard_style = style
                m.export(out)
                with ZipFile(out) as z, ZipFile(self.source) as src:
                    self.assertEqual(z.read(name),startup_jpeg(GUIDES[key],style))
                    self.assertIn(NAV_PAGE,z.namelist())
                    for path in src.namelist():
                        if path == 'mission' or path.endswith('.lua'):
                            self.assertEqual(z.read(path),src.read(path))
            with ZipFile(out,'a') as z:
                z.writestr(mine,b'custom')
            reopened = Mission(out)
            self.assertEqual(reopened.startup_guides,(key,))
            reopened.startup_guides = ()
            for mode in MODES:
                reopened.kneeboard = mode
                target = Path(td)/(mode+'.miz')
                reopened.export(target)
                with ZipFile(target) as z:
                    self.assertIn(PAGE,z.namelist())
                    self.assertEqual(z.read(mine),b'custom')
                    self.assertEqual(name in z.namelist(),mode==MODES[2])
                    self.assertEqual(NAV_PAGE in z.namelist(),mode!=MODES[1])
