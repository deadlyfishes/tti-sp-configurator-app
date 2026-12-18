import unittest
from tti.core import Mission,ROOT,fields
from tti.catalog import unit,era_index
from tti.photos import photo,MANIFEST
class CatalogueTest(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.m=Mission(next((ROOT/'tests/fixtures').glob('*.miz')))
 def test_actual_group_names_types(self):
  m=self.m
  self.assertEqual(m.database['red_cap_f5'][2],'F-5E-3')
  self.assertEqual(m.database['red_cap_f100d'][2],'F-100D')
  self.assertEqual(m.database['red_ar_mephisto'][2],'M1134 Stryker ATGM')
  self.assertIn('S-300PS',m.database['red_aa_sam_sa10'][2])
  self.assertNotIn('red_helo_ah64a',m.database) # commented out
  self.assertNotIn('red_cap_la7',m.database)
  self.assertIn('unavailable',unit(m,'red_cap_la7',era_index(m))[1])
 def test_photo_manifest(self):
  for entry in MANIFEST.values():
   self.assertTrue(entry['author']);self.assertTrue(entry['license']);self.assertTrue(entry['source'].startswith(('https://commons.wikimedia.org/','https://www.dvidshub.net/')));self.assertTrue((ROOT/'assets'/entry['file']).is_file())
  for t,d in [('FA-18C_hornet','air'),('BMD-1','ground'),('M-1 Abrams','ground')]:
   p,e=photo(t,d);self.assertIsNotNone(e);self.assertEqual(p.read_bytes()[:2],b'\xff\xd8')
