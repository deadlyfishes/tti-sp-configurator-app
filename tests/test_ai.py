import unittest,tempfile,zipfile
from pathlib import Path
from tti.core import Mission,ROOT
from tti.ai_loadouts import values
class AITest(unittest.TestCase):
 def test_export(self):
  m=Mission(next((ROOT/'tests/fixtures').glob('*.miz')))
  self.assertGreater(len(m.ai.templates),100)
  k=next(k for k,t in m.ai.templates.items() if 'gun' in values(t.payload))
  original=m.ai.current(k);v=values(original)['gun'];m.ai.set_values(k,{'gun':0 if v else 1})
  self.assertNotEqual(original,m.ai.current(k))
  with tempfile.TemporaryDirectory() as d:
   target=Path(d)/'test.miz';m.export(target)
   with zipfile.ZipFile(m.path) as a,zipfile.ZipFile(target) as b:
    self.assertEqual([n for n in a.namelist() if a.read(n)!=b.read(n)],[k[0]])
   m.ai.reset(k);self.assertFalse(m.ai.rendered())
