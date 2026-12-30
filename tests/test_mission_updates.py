import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch
from zipfile import ZipFile

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import QSettings
from PySide6.QtTest import QTest
from app import QApplication, STYLE, Window, themes
from tti import dcs, mission_releases as mr, mission_updates as ui


def sample(path, version, status='RELEASE'):
    path.parent.mkdir(exist_ok=True, parents=True)
    with ZipFile(path, 'w') as archive:
        archive.writestr('l10n/DEFAULT/Mission Settings.lua',
            f'-- tti_mission_version = "9.9"\ntti_mission_version = "{version}"\n'
            f'tti_mission_status = "{status}"\ntti_mission_revision = 7\n'
            'tti_configurator_min_version = "0.18"\ntti_configurator_format = 1\n')


class MissionChecks(unittest.TestCase):
    def test_changelog(self):
        self.assertEqual(mr.published('<p>TTI SP v9.2</p><!--<h2>TTI SP v9.1</h2>-->'
            '<h3>Configurator v0.21a</h3><h2 class="test"><b>TTI SP</b>&nbsp;v2.10.1a '
            '&#8211; TTI Mission Configurator v0.20M</h2><h2>TTI SP v2.9</h2>'), '2.10.1a')
        for page in ('<p>TTI SP v2.10</p>', '<h2>TTI SP v2.9.1a TEST</h2>', '<h2>TTI SP v2.9.1b.4</h2>'):
            self.assertIsNone(mr.published(page))

    def test_mixed_profiles_and_legacy(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            sample(root/'Exports'/'My Hornet v9.9.miz', '2.9.1c')
            sample(root/'pilot.MIZ', '2.10.1A')
            sample(root/'Syria.miz', '2.10.1b')
            sample(root/'Test.miz', '2.11', 'TEST')
            sample(root/'Invalid.miz', '9.8.7.6')
            (root/'Broken.miz').write_bytes(b'not an archive')
            with ZipFile(root/'Other.miz', 'w') as z:
                z.writestr('mission', 'non-TTI mission')
            with ZipFile(root/'Old v2.2.7b.miz', 'w') as z:
                z.writestr(mr.PREFIX+'TTI_DatabaseSpawning_Blue_Air_SP.lua','')
            opened = mr.Local(root/'Exports'/'..'/'pilot.MIZ', '2.10.1A')
            report = mr.scan([root/'Exports'/'..'], Event(), opened)
            self.assertEqual((report.newest, report.skipped, len(report.items)), ('2.10.1b', 1, 6))
            self.assertEqual(report.items[0], opened)
            self.assertEqual({m.status('2.10.1a') for m in report.items},
                {'Update available','Newer than website','Up to date','Test build 7','Filename only','Unverified label'})
            self.assertEqual(opened.status(None),'Website unavailable')
            stop = Event()
            stop.set()
            self.assertFalse(mr.scan([root], stop).items)


class AppTools(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.w = Window()
        self.addCleanup(self.w.close)
        self.w.deck.settings = QSettings(str(self.root/'prefs.ini'), QSettings.IniFormat)

    def test_choose_launch_and_forget(self):
        folder = self.root/'DCS World'
        exe = folder/'bin'/'DCS.exe'
        exe.parent.mkdir(parents=True)
        self.assertIsNone(dcs.executable(folder))
        exe.touch()
        self.assertEqual(dcs.executable(exe.parent),exe)
        with patch.object(dcs.subprocess, 'Popen') as start, patch.object(dcs.QFileDialog,
                'getExistingDirectory', side_effect=['',str(folder)]) as choose:
            self.w.dcs_button.click()
            start.assert_not_called()
            self.w.dcs_button.click()
            start.assert_called_once_with([str(exe)], cwd=str(exe.parent))
            self.w.dcs_button.click()
            self.assertEqual((choose.call_count,start.call_count),(2,2))
        gallery = themes.Gallery(self.w,STYLE)
        self.assertEqual(gallery.dcs_folder,str(folder))
        gallery.clear_dcs.click()
        gallery.reject()
        self.assertEqual(self.w.deck.settings.value(dcs.FOLDER),str(folder))
        gallery = themes.Gallery(self.w,STYLE)
        gallery.clear_dcs.click()
        gallery.accept()
        self.assertFalse(self.w.deck.settings.contains(dcs.FOLDER))

    def test_separate_manual_check(self):
        sample(self.root/'My flight.miz','2.9.1b')
        def wait(dialog):
            for _ in range(120):
                if not dialog.timer.isActive():
                    return
                QTest.qWait(20)
            self.fail('Mission check did not finish')
        with patch.object(mr,'defaults',return_value=(self.root,)), \
             patch.object(mr,'latest',side_effect=['2.9.1c', OSError()]) as check:
            self.assertIs(self.w.menu_bar.help.actions()[-1].menu(), self.w.menu_bar.updates)
            actions=self.w.menu_bar.updates.actions()
            self.assertEqual([a.text() for a in actions[:2]],['Configurator','TTI SP Missions'])
            self.assertTrue(actions[-1].isCheckable())
            self.assertIs(actions[-1], self.w.menu_bar.auto_updates)
            check.assert_not_called()
            with patch.object(ui.MissionUpdates,'exec',lambda d: wait(d)) as _:
                actions[1].trigger()
            check.assert_called_once_with()
            dialog=ui.MissionUpdates(self.w)
            wait(dialog)
            self.assertEqual(dialog.table.item(0,1).text(),'v2.9.1b')
            self.assertEqual(dialog.table.item(0,2).text(),'Website unavailable')
            dialog.reject()
            self.assertTrue(dialog.cancelled.is_set())
