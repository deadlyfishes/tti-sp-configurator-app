import unittest,tempfile,zipfile
from pathlib import Path
from tti.core import Mission,ROOT
from tti.ai_loadouts import stations
class StationTest(unittest.TestCase):
 def test_empty_roundtrip(self):
  m=Mission(next((ROOT/'tests/fixtures').glob('*.miz')));a=m.ai
  k,i=next((k,i) for k in a.templates for i in a.station_ids(k) if i not in stations(a.current(k)) and a.options(k,i))
  v=a.options(k,i)[0];a.set_station(k,i,v);self.assertEqual(stations(a.current(k))[i],v)
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'out.miz';m.export(p);b=Mission(p);self.assertEqual(stations(b.ai.current(k))[i],v)
   with zipfile.ZipFile(m.path) as x,zipfile.ZipFile(p) as y:
    self.assertIsNone(y.testzip());self.assertEqual([n for n in x.namelist() if x.read(n)!=y.read(n)],[k[0]])
  a.set_station(k,i,None);self.assertNotIn(i,stations(a.current(k)));a.set_station(k,i,v)
  with self.assertRaises(ValueError):a.set_station(k,i,'invalid')
