import tempfile,unittest,pathlib
from tti.core import Mission,ROOT
from tti.catalog import era_index
from tti.datapack import *
class PackTest(unittest.TestCase):
 def test_pack(self):
  m=Mission(next((ROOT/'tests/fixtures').glob('*.miz'))); d=defaults(m,era_index(m)); original=m.render()
  d['units']['BMD-1']['name']='BMD test'; d['settings']['Mission Era.lua::mission_era']['name']='Era test'
  with tempfile.TemporaryDirectory() as tmp:
   p=pathlib.Path(tmp)/'pack.json';save(p,d);r=load(p)
   self.assertEqual(decorate(r,'BMD-1','x','x','x','Modern')[0],'BMD test')
   self.assertEqual(setting(r,'Mission Era.lua','mission_era','x','x')[0],'Era test')
   self.assertEqual(m.render(),original)
   self.assertRaises(ValueError,validate,{'schema':2,'settings':{},'units':{}})
