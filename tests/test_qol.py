import unittest
from tti.core import Mission,ROOT,fields
from tti.qol import SECTIONS,location,different,reset_field,dependencies,original_roster
from tti.datapack import load
class QolTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.m=Mission(next((ROOT/'tests/fixtures').glob('*.miz')))
 def test_all_fields_routed(self):
  for n,s in self.m.scripts.items():
   for f in fields(s):
    if f.kind!='pool':
     page,section=location(n,f.key);self.assertIn(section,SECTIONS[page])
  self.assertNotIn('Distance bands', SECTIONS[5])
  self.assertEqual(SECTIONS[13],['Distance bands'])
  self.assertEqual(location('Mission Settings.lua','convoy_missions_autostart'),(5,'Automatic starts'))
  self.assertEqual(location('Mission Settings.lua','redGroundConvoyMaxUnits'),(5,'Convoy settings & rosters'))
  self.assertEqual(location('Mission Settings.lua','redGroundResupplyMaxUnits'),(5,'Reinforcement settings'))
 def test_diff_reset_and_dependencies(self):
  n='Mission Settings.lua';f=next(f for f in fields(self.m.scripts[n]) if f.key=='MR_MissionDist_Min')
  self.m.changes={n:{f.line:str(float(f.value))}};self.assertFalse(different(self.m,n,f))
  self.m.changes[n][f.line]='23';self.assertTrue(different(self.m,n,f));reset_field(self.m,n,f);self.assertFalse(different(self.m,n,f))
  self.assertEqual(dependencies(f.key),[('randomAnyZone_MR','false')])
 def test_data_pack(self):
  pack=load(ROOT/'data'/'TTI-data.json')
  self.assertEqual(pack['units']['F-104G']['name'],'F-104 Starfighter');self.assertEqual(len(pack['units']),402)
  for n,s in self.m.scripts.items():
   for f in fields(s):
    if f.kind!='pool':self.assertTrue(pack['settings'][n+'::'+f.key]['description'])
