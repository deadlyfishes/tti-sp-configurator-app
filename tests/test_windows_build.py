from contextlib import chdir
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import windows_build as win


class RunTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(chdir(self.enterContext(TemporaryDirectory())))
        for name in ('requirements.txt', 'app.py', 'tti/photos.py', 'installer/build.py',
                     'installer/Setup.cs', 'scripts/windows_build.py', 'scripts/update_helper.py',
                     'assets/player-photos.zip', 'reference/guide.txt', *win.DATA_FILES):
            self.write(name)
        for name in win.MANUALS:
            self.write(Path(win.DOCS) / name)
        self.write(win.APP / win.EXE)
        self.write(win.APP / win.DATA / win.STAMP, json.dumps({
            'files': ['assets/player-photos.zip'], 'default_pack': 'original'}))
        self.write(win.APP / win.DATA / 'assets/player-photos.zip')
        self.write(win.APP / win.DOCS / win.MANUALS[0])
        self.write(win.STATE, win.build_record(win.input_digest(), win.APP))

    @staticmethod
    def write(name, data='old'):
        path = Path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding='utf-8')

    def test_only_relevant_changes_trigger_rebuild(self):
        Path('app.py').touch()
        for extra in ('docs/development.md', 'tests/test_example.py', 'tti/__pycache__/x.pyc',
                      'build/log.txt', '.git/HEAD'):
            self.write(extra)
        self.assertIsNone(win.rebuild_reason())
        for path in ('app.py', 'tti/photos.py', 'assets/player-photos.zip', 'reference/guide.txt',
                     win.DATA_FILES[0], Path(win.DOCS) / win.MANUALS[0], 'installer/Setup.cs',
                     'requirements.txt', 'scripts/update_helper.py'):
            with self.subTest(path=path):
                self.write(path, 'new')
                self.assertTrue(win.rebuild_reason())
                self.write(path)
        self.write('assets/new.svg')
        self.assertTrue(win.rebuild_reason())
        Path('assets/new.svg').unlink()
        Path('tti/photos.py').unlink()
        self.assertTrue(win.rebuild_reason())

    def test_missing_or_replaced_output(self):
        for path in (win.STATE, win.APP / win.EXE, win.APP / win.DATA / 'assets/player-photos.zip'):
            backup = path.read_bytes()
            path.unlink()
            self.assertTrue(win.rebuild_reason())
            path.write_bytes(backup)
        self.write(win.APP / win.EXE, 'new')
        self.assertTrue(win.rebuild_reason())
        self.write(win.APP / win.EXE)
        record = json.loads(win.STATE.read_text(encoding='utf-8'))
        del record['inputs']
        self.write(win.STATE, json.dumps(record))
        self.assertTrue(win.rebuild_reason())
        self.write(win.STATE, 'broken')
        self.assertTrue(win.rebuild_reason())

    @patch.object(win, 'build')
    @patch.object(subprocess, 'run')
    @patch.object(subprocess, 'Popen')
    def test_current_launch_skips_pip_and_build(self, launch, pip, build):
        win.run(['Test Mission.miz'])
        build.assert_not_called()
        pip.assert_not_called()
        launch.assert_called_once_with([str((win.APP / win.EXE).resolve()), 'Test Mission.miz'])

    @patch.object(win, 'build')
    @patch.object(subprocess, 'run')
    @patch.object(subprocess, 'Popen')
    def test_stale_build_then_launch_or_stop_on_failure(self, launch, pip, build):
        self.write('assets/player-photos.zip', 'new')
        win.run([])
        build.assert_called_once()
        launch.assert_called_once()
        launch.reset_mock()
        build.side_effect = subprocess.CalledProcessError(1, 'PyInstaller')
        with self.assertRaises(subprocess.CalledProcessError):
            win.run([])
        launch.assert_not_called()

    def test_no_success_record_for_partial_build(self):
        with patch.object(win, 'build_setup', side_effect=RuntimeError('failed')):
            with self.assertRaises(RuntimeError):
                win.build()
        self.assertFalse(win.STATE.exists())
        inputs = win.input_digest()
        self.write('app.py', 'changed while building')
        with self.assertRaises(RuntimeError):
            win.build_record(inputs, win.APP)
        self.assertFalse(win.STATE.exists())

    def staged_package(self):
        dist = win.APP.parent / 'stage'
        root = dist / win.APP.name
        self.write(root / win.EXE, 'new')
        self.write(root / win.DATA / win.STAMP, 'new')
        self.write(root / win.DATA / 'assets/player-photos.zip', 'new')
        self.write(root / win.DOCS / win.MANUALS[0], 'new')
        self.write(dist / 'portable.zip', 'new')
        self.write(win.APP.parent / 'portable.zip')
        return dist / 'portable.zip'

    def test_replace_in_place_keeps_local_files(self):
        self.write(win.APP / 'user.miz')
        self.write(win.APP / win.DATA / 'personal.txt')
        package = self.staged_package()
        self.assertFalse(win.publish_local(package, win.input_digest()))
        for path in (win.APP / 'user.miz', win.APP / win.DATA / 'personal.txt'):
            self.assertEqual(path.read_text(encoding='utf-8'), 'old')
        for path in (win.APP / win.EXE, win.APP.parent / package.name,
                     win.APP / win.DATA / 'assets/player-photos.zip'):
            self.assertEqual(path.read_text(encoding='utf-8'), 'new')
        self.assertIsNone(win.rebuild_reason())

    def test_failed_replacement_restores_previous_build(self):
        package = self.staged_package()
        rename = Path.rename

        def locked(path, target):
            if path == win.APP / win.DOCS:
                raise PermissionError('In use')
            return rename(path, target)

        with patch.object(Path, 'rename', locked), self.assertRaises(PermissionError):
            win.publish_local(package, win.input_digest())
        for path in (win.APP / win.EXE, win.APP.parent / package.name,
                     win.APP / win.DATA / 'assets/player-photos.zip'):
            self.assertEqual(path.read_text(encoding='utf-8'), 'old')

    def test_locked_old_dll_does_not_block_launch_after_success(self):
        self.write('app.py', 'updated')
        package = self.staged_package()
        with patch.object(win, 'build_package', return_value=package), \
             patch.object(win.shutil, 'rmtree', side_effect=PermissionError('DLL in use')), \
             patch.object(subprocess, 'run'), patch.object(subprocess, 'Popen') as launch:
            self.assertEqual(win.run([]), 0)
        launch.assert_called_once_with([str((win.APP / win.EXE).resolve())])
        self.assertIsNone(win.rebuild_reason())

    def test_missing_metadata_retains_backup(self):
        package = self.staged_package()
        (win.APP / win.DATA / win.STAMP).unlink()
        self.write(win.APP / win.DATA / 'personal.txt')
        self.assertTrue(win.publish_local(package, win.input_digest()))
        self.assertTrue((package.parent / 'previous' / win.DATA / 'personal.txt').is_file())
        self.assertIsNone(win.rebuild_reason())
