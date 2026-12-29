import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import QApplication, Window, QMessageBox
from tti.core import ROOT, Mission, fields
from tti.settings_source import PREFIX, SELECTOR, LOADER, FOLDER

OLD = next((ROOT/'tests/fixtures').glob('*.miz'))


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.example = cls.root/'resources.miz'
        # Generate a small file-based test case without publishing a user's new mission.
        old = Mission(OLD)
        with ZipFile(OLD) as src, ZipFile(cls.example,'w') as dst:
            for info in src.infolist():
                if info.filename not in ('mission',PREFIX+'mapResource'):
                    dst.writestr(info,src.read(info))
            mapping = []
            refs = []
            sources = {**old.scripts,SELECTOR:old.source.source,LOADER:None}
            for i,(name,text) in enumerate(sources.items()):
                key = f'ResKey_Action_{i+10000}'
                mapping.append(f'["{key}"] = "{name}",')
                refs.append(f'a_do_script_file(getValueResourceByKey("{key}"));')
                if text is not None:
                    dst.writestr(PREFIX+name,text.replace('\n','\r\n').encode('utf-8-sig'))
            dst.writestr(PREFIX+'mapResource','\n'.join(mapping))
            dst.writestr('mission','mission = {}\n'+'\n'.join(refs))

    def test_resource_round_trip(self):
        m = Mission(self.example)
        self.assertEqual(m.source.issue,'')
        self.assertFalse(m.use_saved)
        self.assertEqual(len(m.scripts),13)
        self.assertTrue(m.source.directory.endswith('DCS\\'+FOLDER))
        m.use_saved = True
        key = 'Mission Era.lua'
        field = next(f for f in fields(m.scripts[key]) if f.key=='mission_era')
        m.changes[key]={field.line:'"cold_war"'}
        preset=m.preset()
        m.use_saved=False
        m.load_preset(preset)
        self.assertTrue(m.use_saved)
        target=self.root/'saved.miz'
        m.export(target)
        n=Mission(target)
        self.assertTrue(n.use_saved)
        self.assertEqual(n.scripts,m.edited())
        with ZipFile(self.example) as a, ZipFile(target) as b:
            self.assertEqual({p for p in a.namelist() if a.read(p)!=b.read(p)},
                             {PREFIX+key,PREFIX+SELECTOR})
            for path in (PREFIX+key,PREFIX+SELECTOR):
                self.assertTrue(b.read(path).startswith(b'\xef\xbb\xbf'))
                self.assertIn(b'\r\n',b.read(path))
        folder=n.save_games(self.root)
        self.assertEqual({p.name:p.read_bytes().decode() for p in folder.iterdir()},n.scripts)
        with self.assertRaises(ValueError): n.save_games(folder)
        with self.assertRaises(FileExistsError): n.save_games(self.root)
        n.use_saved=False
        n.export(self.root/'internal.miz')
        self.assertFalse(Mission(self.root/'internal.miz').use_saved)

    def test_legacy_source_preserved(self):
        m=Mission(OLD)
        m.use_saved=True
        m.export(self.root/'legacy.miz')
        n=Mission(self.root/'legacy.miz')
        self.assertTrue(n.use_saved)
        self.assertEqual(n.m,n.render())
        self.assertEqual(m.m,n.render(saved=False))

    def test_checkbox(self):
        app=QApplication.instance() or QApplication([])
        w=Window()
        self.addCleanup(w.close)
        w.import_path(OLD)
        w.show()
        app.processEvents()
        self.assertTrue(w.source_check.isVisible())
        with patch.object(QMessageBox,'exec',autospec=True) as warning:
            w.source_check.click()
            self.assertEqual(warning.call_count,1)
            w.nav.setCurrentRow(3)
            self.assertFalse(w.source_panel.isVisible())
            w.jump_target(('source',))
            self.assertEqual(w.nav.currentRow(), 0)
            self.assertTrue(w.source_check.isVisible())
            self.assertTrue(w.source_check.isChecked())
            self.assertIn(FOLDER,w.source_hint.text())
            w.source_check.click()
            self.assertFalse(w.model.use_saved)
            self.assertEqual(warning.call_count,1)
