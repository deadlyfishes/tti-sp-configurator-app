import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, MagicMock
import zipfile
import hashlib
from urllib.error import HTTPError

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import QSettings
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
from app import Window, ROOT
from tti import releases as r, install as i, update_ui as ui
from tti.compatibility import VERSION


def release(tag='v9.12a', content=b'payload'):
    name = 'TTI-Mission-Configurator-Windows.zip'
    asset = dict(name=name, state='uploaded', size=len(content),
                 digest='sha256:' + hashlib.sha256(content).hexdigest(),
                 browser_download_url=f'{r.RELEASES}/download/{tag}/{name}')
    return dict(tag_name=tag, published_at='2026-01-01T00:00:00Z',
                draft=False, prerelease=False, body='Release notes', assets=[asset])


class ReleaseTests(unittest.TestCase):
    def test_only_published_latest(self):
        import json
        with patch.object(r, 'fetch', return_value=io.BytesIO(json.dumps(release()).encode())) as fetch:
            self.assertTrue(r.check().url)
            fetch.assert_called_once_with('https://api.github.com/repos/deadlyfishes/tti-sp-configurator-app/releases/latest')
        for data in ({'configurator': '88.0'}, {'sha': 'abc'}, {'tag_name':'v33.2'},
                     dict(release(), draft=True), dict(release(), prerelease=True),
                     dict(release(), published_at=None), release('v'+VERSION), release('v0.19d')):
            self.assertIsNone(r.candidate(data))
        with patch.object(r, 'fetch', side_effect=HTTPError(r.LATEST, 404, '', {}, None)):
            self.assertIsNone(r.check())
            with self.assertRaises(HTTPError):
                r.check(require_published=True)
        for data in ({}, release('v'+VERSION), dict(release(), draft=True)):
            with patch.object(r, 'fetch', return_value=io.BytesIO(json.dumps(data).encode())):
                if data.get('draft') is False:
                    self.assertIsNone(r.check(require_published=True))
                else:
                    with self.assertRaises(ValueError):
                        r.check(require_published=True)
        with patch.object(r, 'fetch', side_effect=HTTPError(r.LATEST, 403, '', {}, None)):
            with self.assertRaises(HTTPError):
                r.check()

    def test_numeric_versions_and_letters(self):
        self.assertTrue(r.candidate(release('v0.21a'), '0.20M').url)
        self.assertIsNone(r.candidate(release('v0.21A'), '0.21a'))
        self.assertTrue(r.candidate(release('v0.20a'), '0.20').url)
        self.assertTrue(r.candidate(release('v0.20'), '0.19d').url)
        self.assertIsNone(r.candidate(release('v0.20a'), '0.20b'))
        with self.assertRaises(ValueError):
            r.candidate(release('v0.20-test'))

    def test_must_have_one_trusted_asset(self):
        for changes in ({'name':'Source.zip'}, {'digest':None}, {'state':'new'},
                        {'size':r.MAX_ZIP+1}, {'browser_download_url':'https://example.org/file'}):
            data = release()
            data['assets'][0].update(changes)
            self.assertFalse(r.candidate(data).url)
        data = release()
        data['assets'] *= 2
        self.assertFalse(r.candidate(data).url)

    def test_verified_stream_and_recheck(self):
        rel = r.candidate(release())
        with tempfile.TemporaryDirectory() as d, patch.object(r, 'check', return_value=rel):
            for n, raw in enumerate((b'payload', b'corrupt', b'short', b'too long')):
                path = Path(d) / str(n)
                with patch.object(r, 'fetch', return_value=io.BytesIO(raw)):
                    if n:
                        with self.assertRaises(ValueError):
                            r.download(rel, path, MagicMock())
                    else:
                        r.download(rel, path, MagicMock())
                        self.assertEqual(path.read_bytes(), raw)
            with patch.object(r, 'check', return_value=None), self.assertRaises(ValueError):
                r.download(rel, Path(d)/'stale', MagicMock())


class InstallerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'portable'
        self.work = self.root / '.tti-update-test'
        self.source = Path(temp.name) / 'release'
        self.work.mkdir(parents=True)
        self.archive = self.work / 'update.zip'
        self.new = self.work / 'new'
        for path, version in [(self.root, '0.20'), (self.source, '0.20a')]:
            (path/i.DATA).mkdir(parents=True)
            for name in [i.EXE, 'README.pdf', i.DATA+'/'+i.HELPER, i.DATA+'/'+i.PACK]:
                (path / name).write_bytes(b'MZ' + version.encode())
            i.stamp(path, version)


    def test_new_package_and_rollback(self):
        (self.source/'README.pdf').unlink()
        (self.source/i.DOCS).mkdir()
        for name in i.MANUALS:
            (self.source/i.DOCS/name).write_bytes(b'%PDF-test')
        self.stage()
        i.preserve(self.root,self.new)
        with patch.object(i,'restart',side_effect=RuntimeError),self.assertRaises(RuntimeError):
            i.swap(self.root,self.work,'v0.20a')
        self.assertTrue((self.root/'README.pdf').is_file())
        self.assertFalse((self.root/i.DOCS).exists())

    def test_prefer_portable(self):
        data=release()
        name='TTI-Mission-Configurator-v9.12a-Portable.zip'
        data['assets'].append(dict(data['assets'][0],name=name,browser_download_url=r.RELEASES+'/download/v9.12a/'+name))
        self.assertTrue(r.candidate(data).url.endswith(name))

    def stage(self, prefix='', extra=None):
        with zipfile.ZipFile(self.archive, 'w') as z:
            for f in self.source.rglob('*'):
                if f.is_file():
                    z.write(f, prefix + f.relative_to(self.source).as_posix())
            if extra:
                z.writestr(extra, b'x')
        i.extract(self.archive, self.new, 'v0.20a', i.sha(self.archive))

    def test_keep_custom_files_and_local_icons(self):
        self.stage(i.EXE[:-4]+'/')
        for path in ['my.miz', 'preset.json', i.DATA+'/'+i.PACK, i.DATA+'/assets/unit-icons/test.png']:
            p = self.root / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b'private')
        i.preserve(self.root, self.new)
        with patch.object(i, 'restart') as restart:
            i.swap(self.root, self.work, 'v0.20a')
            restart.assert_called_once()
        self.assertEqual(i.metadata(self.root)['version'], '0.20a')
        for path in ['my.miz', 'preset.json', i.DATA+'/'+i.PACK, i.DATA+'/assets/unit-icons/test.png']:
            self.assertEqual((self.root / path).read_bytes(), b'private')

    def test_replace_stock_data_and_rollback_failed_start(self):
        self.stage()
        i.preserve(self.root, self.new)
        self.assertEqual((self.new/i.DATA/i.PACK).read_bytes(), b'MZ0.20a')
        with patch.object(i, 'restart', side_effect=RuntimeError), self.assertRaises(RuntimeError):
            i.swap(self.root, self.work, 'v0.20a')
        self.assertEqual((self.root/i.EXE).read_bytes(), b'MZ0.20')
        self.assertEqual(i.metadata(self.root)['version'], '0.20')

    def test_partial_swap_rollback(self):
        self.stage()
        move = i.move
        def locked(src, dst):
            if src == self.new/'README.pdf':
                raise PermissionError()
            move(src, dst)
        with patch.object(i, 'move', side_effect=locked), self.assertRaises(PermissionError):
            i.swap(self.root, self.work, 'v0.20a')
        self.assertEqual(i.metadata(self.root)['version'], '0.20')
        self.assertEqual((self.root/'README.pdf').read_bytes(), b'MZ0.20')

    def test_extract_without_pathlib_reserved_method(self):
        # Older Python versions still expose the removed method. Fail if called.
        from pathlib import PureWindowsPath
        with patch.object(PureWindowsPath, 'is_reserved', create=True,
                          side_effect=AttributeError('removed API')):
            self.stage()
        self.assertEqual(i.metadata(self.new)['version'], '0.20a')

    def test_windows_component_validation(self):
        for name in ['NUL', 'con.TXT', 'PRN .cfg', 'LPT1.png', 'COM².foo', 'AUX',
                     'conin$', 'CONOUT$.log', 'a.', 'a ', 'a:b', 'a?b', '..', '']:
            with self.subTest(name=name), self.assertRaises(ValueError):
                i.safe_parts(f'{i.DATA}/{name}/data.json')
        for name in ['config.txt', 'COM10', 'console.dll', 'auxiliary.png', 'TTI-Updater.exe']:
            self.assertEqual(i.safe_parts(f'{i.DATA}/{name}'), [i.DATA, name])

    def test_bad_archive(self):
        for extra in ['../corrupt', 'foo.bat', i.DATA+'/../bad', i.DATA+'/con.txt',
                      i.DATA+'/UPPER:ads', i.DATA+'/tti-DATA.json']:
            with self.assertRaises(ValueError):
                self.stage(extra=extra)
            import shutil
            shutil.rmtree(self.new, ignore_errors=True)
        with self.assertRaises(ValueError):
            i.extract(self.archive, self.new, 'v0.20a', '0'*64)
        self.assertFalse((self.root/'corrupt').exists())

    def test_wrong_release_version(self):
        i.stamp(self.source,'9.8')
        with self.assertRaises(ValueError):
            self.stage()


class DialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.w = Window()
        self.addCleanup(self.w.close)
        self.w.deck.settings = QSettings(str(Path(temp.name)/'test.ini'), QSettings.IniFormat)
        self.w.show()

    def wait_for_reply(self):
        for _ in range(100):
            d = self.w.update_dialog
            if d is None or not d.timer.isActive():
                return
            QTest.qWait(40)
        self.fail('Update check did not finish')

    def test_startup_menu_and_verified_versions(self):
        from dataclasses import replace
        from tti import mission_releases
        w = self.w
        h = w.header_updates
        toggle = w.menu_bar.auto_updates
        self.assertTrue(toggle.isChecked())
        self.assertFalse(h.app_check.isVisible())
        toggle.trigger()
        self.assertEqual(h.startup_choices(), (False, False))
        with patch.object(ui, 'installed', return_value=True), patch.object(ui.QTimer, 'singleShot') as timer, \
             patch.object(mission_releases, 'latest') as latest:
            ui.startup(w, [])
            timer.assert_not_called()
            latest.assert_not_called()
        toggle.trigger()
        self.assertEqual(h.startup_choices(), (True, True))
        with patch.object(ui, 'installed', return_value=True), patch.object(ui.QTimer, 'singleShot') as timer, \
             patch.object(mission_releases, 'latest', return_value='2.9.1c') as latest, \
             patch.object(mission_releases, 'scan') as scan, patch.object(r, 'check', return_value=None):
            ui.startup(w, [])
            self.assertIsNone(w.model)
            timer.call_args.args[1]()
            self.wait_for_reply()
            for _ in range(50):
                if not h.running:
                    break
                QTest.qWait(20)
            self.assertTrue(h.app_check.isVisible())
            self.assertEqual(w.app_version.toolTip(), 'Configurator App up to date!')
            self.assertFalse(h.mission_check.isVisible())
            w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
            info = replace(w.model.compatibility, status='RELEASE', version='2.9.1c')
            w.model.compatibility = info
            h.opened()
            self.assertTrue(h.mission_check.isVisible())
            self.assertEqual(h.mission_check.toolTip(), 'Mission up to date!')
            self.assertEqual(w.mission_meta.toolTip(), 'Mission up to date!')
            w.model.compatibility = replace(info, status='TEST')
            h.opened()
            self.assertFalse(h.mission_check.isVisible())
            w.model.compatibility = replace(info, version='2.9.1b')
            h.opened()
            self.assertFalse(h.mission_check.isVisible())
            self.assertTrue(h.mission_button.isVisible())
            latest.assert_called_once_with()
            scan.assert_not_called()
        h.mission_result(None)
        self.assertFalse(h.mission_check.isVisible())
        w.unload_mission()
        self.app.processEvents()
        self.assertTrue(h.app_check.isVisible())
        self.assertFalse(h.mission_check.isVisible())
        with patch.object(r, 'check', side_effect=OSError('offline')):
            ui.show_updates(w, True)
            self.wait_for_reply()
            self.assertFalse(h.app_check.isVisible())

    def test_individual_startup_choices_preserved_until_toggled(self):
        w = self.w
        w.deck.settings.setValue(ui.AUTO, False)
        w.menu_bar.sync_auto_updates()
        toggle = w.menu_bar.auto_updates
        self.assertFalse(toggle.isChecked())
        self.assertIn('mission only', toggle.text())
        self.assertEqual(w.header_updates.startup_choices(), (True, False))
        with patch.object(r, 'check', return_value=None):
            w.updates()
            self.wait_for_reply()
            box = w.update_dialog.auto
            self.assertTrue(box.isTristate())
            box.click()
            self.assertEqual(w.header_updates.startup_choices(), (True, True))
            self.assertTrue(toggle.isChecked())
            box.click()
            self.assertEqual(w.header_updates.startup_choices(), (False, False))
            self.assertFalse(toggle.isChecked())
            w.update_dialog.reject()

    def test_independent_header_alerts(self):
        from dataclasses import replace
        from tti.welcome import MISSIONS
        from tti import mission_releases
        from tti.header_updates import AUTO_MISSIONS
        w=self.w
        w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
        h=w.header_updates
        self.assertNotIn('Format ',w.compatibility_status.text())
        self.assertFalse(h.mission_button.isVisible())
        w.model.compatibility=replace(w.model.compatibility,version='2.9.1a',status='RELEASE')
        with patch.object(mission_releases,'latest',return_value='2.9.1c') as latest:
            h.started=True
            w.deck.settings.setValue(AUTO_MISSIONS,False)
            h.opened()
            latest.assert_not_called()
            w.deck.settings.setValue(AUTO_MISSIONS,True)
            h.opened()
            for _ in range(50):
                if not h.running:
                    break
                QTest.qWait(20)
            h.opened()
            latest.assert_called_once_with()
        self.assertTrue(h.mission_button.isVisible())
        with patch.object(w.deck,'open_link') as browser:
            h.mission_button.click()
            browser.assert_called_once_with(MISSIONS)
        with patch.object(ui,'installed',return_value=True), patch.object(r,'check',return_value=r.candidate(release())), \
                patch.object(ui,'stage') as stage:
            ui.show_updates(w,True)
            self.wait_for_reply()
            self.assertIsNone(w.update_dialog)
            self.assertTrue(h.app_button.isVisible())
            h.app_button.click()
            self.assertTrue(w.update_dialog.action.isVisible())
            stage.assert_not_called()
            w.update_dialog.skip.click()
            self.assertFalse(h.app_button.isVisible())
            self.assertTrue(h.mission_button.isVisible())
        for status,version in [('TEST','2.8.1'),('RELEASE','2.9.1c'),('RELEASE','2.10.0')]:
            w.model.compatibility=replace(w.model.compatibility,status=status,version=version)
            h.opened()
            self.assertFalse(h.mission_button.isVisible())
        w.unload_mission()
        self.assertFalse(h.mission_button.isVisible())

    def test_skip_manual_override_and_disabled_startup(self):
        with patch.object(ui,'installed', return_value=True), patch.object(r, 'check', return_value=r.candidate(release())) as check:
            ui.show_updates(self.w, True)
            self.wait_for_reply()
            self.assertTrue(self.w.update_dialog.action.isVisible())
            self.w.update_dialog.skip.click()
            ui.show_updates(self.w, True)
            self.wait_for_reply()
            self.assertIsNone(self.w.update_dialog)
            self.w.updates()
            self.wait_for_reply()
            self.assertTrue(self.w.update_dialog.action.isVisible())
            self.w.update_dialog.auto.click()
            self.w.update_dialog.reject()
            with patch.object(ui.QTimer,'singleShot') as timer:
                ui.startup(self.w, [])
                timer.assert_not_called()
            self.assertEqual(check.call_count,3)

    def test_offline_silent_and_save_cancelled(self):
        with patch.object(r, 'check', side_effect=OSError('offline')):
            ui.show_updates(self.w, True)
            self.wait_for_reply()
            self.assertIsNone(self.w.update_dialog)
            self.w.updates()
            self.wait_for_reply()
            d = self.w.update_dialog
            self.assertIn('offline', d.status.text())
            self.w.model = MagicMock()
            with patch.object(QMessageBox,'question',return_value=QMessageBox.Save), patch.object(self.w,'export', return_value=False):
                self.assertFalse(d.confirm())
            self.w.model = None
            self.w.pack['units']['custom'] = {}
            with patch.object(QMessageBox,'question',return_value=QMessageBox.Cancel):
                self.assertFalse(d.confirm())
            d.reject()
