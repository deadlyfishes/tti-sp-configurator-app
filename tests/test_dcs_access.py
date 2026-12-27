import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tti import dcs_access as access


class AccessTests(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)/'Game'
        self.bak=Path(temp.name)/'Backup'
        self.path=self.root/'Scripts'/'MissionScripting.lua'
        self.path.parent.mkdir(parents=True)
        (self.root/'bin').mkdir()
        (self.root/'bin'/'DCS.exe').touch()
        self.original=(b'\xef\xbb\xbf-- custom header\r\nlocal function sanitizeModule(name) end\r\n'
                       b"do\r\n\tsanitizeModule('os')\r\n\tsanitizeModule('io')\r\n"
                       b'  sanitizeModule("lfs") -- keep this\r\nend\r\n')
        self.path.write_bytes(self.original)
        run=patch.object(access,'dcs_running',return_value=False)
        self.running=run.start()
        self.addCleanup(run.stop)

    def inspect(self):
        return access.inspect_access(str(self.root/'bin'),self.bak)

    def test_permissions_backup_restore(self):
        state=self.inspect()
        self.assertFalse(self.bak.exists())
        saved=access.apply(state,persistence=False)
        self.assertEqual(saved.enabled,{b'lfs'})
        self.assertEqual(saved.backup.read_bytes(),self.original)
        both=access.apply(saved)
        self.assertEqual(both.enabled,{b'io',b'lfs'})
        self.assertEqual(access.apply(both),both)
        self.assertEqual(self.path.read_bytes().replace(access.MARK,b''),self.original)
        self.assertFalse(access.apply(both,restore=True).enabled)
        self.assertEqual(self.path.read_bytes(),self.original)

    def test_existing_comments_preserved(self):
        prior=self.original.replace(b'  sanitizeModule',b'  --sanitizeModule')
        self.path.write_bytes(prior)
        both=access.apply(self.inspect())
        self.assertEqual(both.data.count(access.MARK),1)
        access.apply(both,restore=True)
        self.assertEqual(self.path.read_bytes(),prior)

    def test_refuse_changed_file_or_backup(self):
        state=self.inspect()
        self.running.return_value=True
        with self.assertRaises(ValueError):
            access.apply(state)
        self.running.return_value=False
        self.path.write_bytes(self.original+b"sanitizeModule('io')\n")
        with self.assertRaises(ValueError):
            self.inspect()
        self.path.write_bytes(self.original+b'-- user edit')
        with self.assertRaises(ValueError):
            access.apply(state)
        both=access.apply(self.inspect())
        self.path.write_bytes(both.data+b'-- newer file')
        with self.assertRaises(ValueError):
            access.apply(both,restore=True)
        self.path.write_bytes(both.data)
        both.backup.write_bytes(b'bad')
        with self.assertRaises(ValueError):
            access.apply(both,restore=True)
        self.assertEqual(self.path.read_bytes(),both.data)
