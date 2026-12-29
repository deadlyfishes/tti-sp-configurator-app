import tempfile,unittest,pathlib
from tti.core import Mission,ROOT,Slot
from tti.catalog import era_index
from tti.datapack import *
from tti.player_eras import PLAYER_ERAS
from tti.player_names import PLAYER_NAMES
class PackTest(unittest.TestCase):
 def test_player_names_and_shared_unit_labels(self):
  self.assertEqual(PLAYER_NAMES.keys(),PLAYER_ERAS.keys())
  self.assertEqual(len(set(PLAYER_NAMES.values())),len(PLAYER_NAMES))
  for filename in ('TTI-data.json','TTI-data.example.json'):
   pack=load(ROOT/'data'/filename)
   for typ,label in PLAYER_NAMES.items():
    slot=Slot(0,'Custom mission group',typ,1,0,0,0,0,True,'')
    self.assertEqual(player_details(pack,slot)[0],label)
    self.assertEqual(player_details(None,slot)[0],label)
   slot=Slot(0,'[CAP] MiG-29A','MiG-29A',1,0,0,0,0,True,'')
   self.assertEqual(player_details(pack,slot)[0],'MiG-29A (FC)')
   self.assertEqual(decorate(pack,slot.aircraft,'','','','')[0],'MiG-29A')
   pack['units'][slot.aircraft]['name']='Custom MiG'
   self.assertEqual(player_details(pack,slot)[0],'Custom MiG')
   self.assertEqual(slot.aircraft,'MiG-29A')

 def test_pack(self):
  m=Mission(next((ROOT/'tests/fixtures').glob('*.miz'))); d=defaults(m,era_index(m)); original=m.render()
  d['units']['BMD-1']['name']='BMD test'; d['settings']['Mission Era.lua::mission_era']['name']='Era test'
  with tempfile.TemporaryDirectory() as tmp:
   p=pathlib.Path(tmp)/'pack.json';save(p,d);r=load(p)
   self.assertEqual(decorate(r,'BMD-1','x','x','x','Modern')[0],'BMD test')
   self.assertEqual(setting(r,'Mission Era.lua','mission_era','x','x')[0],'Era test')
   self.assertEqual(m.render(),original)
   self.assertRaises(ValueError,validate,{'schema':2,'settings':{},'units':{}})
