import unittest
from collections import Counter
from tti.core import Mission,ROOT,fields
from tti.categories import category
class Categories(unittest.TestCase):
 def test_assignment(self):
  m=Mission(next((ROOT/'tests/fixtures').glob('*.miz')))
  counts=Counter(category(n,f.key) for n,s in m.scripts.items() for f in fields(s) if f.kind!='pool')
  self.assertEqual(set(counts),{'General','Air','Ground','Distance bands','Objectives','Traffic','Carrier','Logistics'})
  self.assertEqual(sum(counts.values()),sum(f.kind!='pool' for s in m.scripts.values() for f in fields(s)))
  for key,expected in [('a2a_autospawn_enable','Air'),('a2g_easy_autostart','Ground'),('MR_MissionDist_Min','Distance bands'),('MR_ObjectiveType','Objectives'),('carrier_ref_point_update_time','Carrier'),('enable_ai_transport_ops','Logistics'),('voice_lines_audio','General')]:
   self.assertEqual(category('Mission Settings.lua',key),expected)
