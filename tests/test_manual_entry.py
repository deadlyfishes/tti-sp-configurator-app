import tempfile,unittest,zipfile
from pathlib import Path
from tti.core import Mission,ROOT
from tti.ai_loadouts import stations

class ManualEntryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=next((ROOT/'tests/fixtures').glob('*.miz'))

    def test_manual_roundtrip(self):
        m=Mission(self.fixture); a=m.ai
        identifier='TEST_Custom-Identifier_123'
        selected=[]
        for side in ('Blue','Red'):
            k,i=next((k,i) for k in a.templates for i in a.station_ids(k)
                     if '_'+side+'_Air_' in k[0] and
                     not k[1].lower().startswith('a2a_') and i in stations(a.current(k)))
            with self.assertRaises(ValueError):
                a.set_station(k,i,identifier)
            a.set_manual_station(k,i,identifier)
            self.assertEqual(stations(a.current(k))[i],identifier)
            self.assertNotIn(identifier,a.options(k,i))
            selected.append((k,i))
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder)/'roundtrip.miz';m.export(target)
            reopened=Mission(target)
            for k,i in selected:
                self.assertEqual(stations(reopened.ai.current(k))[i],identifier)
            with zipfile.ZipFile(m.path) as original,zipfile.ZipFile(target) as export:
                self.assertIsNone(export.testzip())
                self.assertEqual({n for n in original.namelist() if original.read(n)!=export.read(n)},
                                 {k[0] for k,i in selected})
        for k,i in selected:
            a.reset(k)
        self.assertFalse(a.rendered())

    def test_manual_empty_and_invalid(self):
        a=Mission(self.fixture).ai
        k,i=next((k,i) for k in a.templates for i in a.station_ids(k)
                 if i not in stations(a.current(k)) and a.options(k,i))
        original=a.current(k)
        for invalid in ('','   ','line\nbreak','null\x00'):
            with self.assertRaises(ValueError):a.set_manual_station(k,i,invalid)
        self.assertEqual(a.current(k),original)
        with self.assertRaises(ValueError):a.set_manual_station(k,9999,'TEST')
        a.set_manual_station(k,i,'TEST_Mod')
        self.assertEqual(stations(a.current(k))[i],'TEST_Mod')
        a.set_station(k,i,None)
        self.assertNotIn(i,stations(a.current(k)))
