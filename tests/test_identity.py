import unittest
from tti.core import Mission,ROOT
from tti.identity import identity,briefing,current_era,fallback
from tti.classification import classify,CLASSES,icon_path,flag_paths
from tti.datapack import load
class IdentityTest(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.m=Mission(next((ROOT/'tests/fixtures').glob('*.miz')))
 def test_identity(self):
  self.assertEqual(identity(self.m),('Through The Inferno (Georgian Coast)','v2.8.2a','Caucasus'))
  data,name=briefing(self.m); self.assertTrue(data.startswith(b'\xff\xd8')); self.assertTrue(name.endswith('TTI-GCR-Image-Cover.jpg'))
  self.assertEqual(current_era(self.m),'modern'); self.assertTrue(fallback('Caucasus').exists());self.assertTrue(fallback('unknown').exists())
 def test_icons(self):
  for c in CLASSES:self.assertTrue(icon_path(c).exists())
  for role,domain,c in [('Fighter','air','CAP'),('Strike aircraft','air','Attacker'),('Transport aircraft','air','Transport'),('Attack helicopter','air','Helicopter'),('Infantry','ground','Infantry'),('Support vehicle','ground','Unarmed'),('Main battle tank','ground','MBT'),('Surface-to-air missile system','ground','SAM'),('Self-propelled anti-aircraft gun','ground','AAA'),('Naval vessel','ground','Ship')]:
   self.assertEqual(classify(role,domain),c)
  self.assertEqual(len(flag_paths('Soviet Union / Russia')),2)
  self.assertTrue(all(p.exists() for p in flag_paths('United States / United Kingdom')))
  self.assertEqual(flag_paths('Not catalogued'),[])
 def test_pack(self):
  pack=load(ROOT/'data'/'TTI-data.json')
  self.assertEqual(pack['units']['F-104G']['name'],'F-104 Starfighter');self.assertEqual(len(pack['units']),402)
  self.assertEqual(len(pack['settings']),357)
  for key in ('enable_native_jtac', 'native_jtac_frequency', 'native_jtac_modulation',
              'troops_in_contact_urban_preference'):
   self.assertIn('Mission Settings.lua::' + key, pack['settings'])
