import os,unittest
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import QApplication,Window,STYLE
from tti.core import ROOT
class LayoutTest(unittest.TestCase):
 def test_pylon_priority(self):
  app=QApplication.instance() or QApplication([])
  app.setStyleSheet(STYLE)
  w=Window();w.resize(1350,820);w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
  w.show();w.nav.setCurrentRow(9);app.processEvents()
  p=w.ai_panel
  self.assertFalse(p.extra_panel.isVisible())
  self.assertFalse(w.settings_toolbar.isVisible())
  self.assertGreater(p.table.height(),250)
  h=p.table.height()
  p.extra.click();app.processEvents();self.assertTrue(p.extra_panel.isVisible())
  self.assertLess(p.table.height(),h)
  p.extra.click();app.processEvents();self.assertEqual(p.table.height(),h)
  w.nav.setCurrentRow(3);app.processEvents();self.assertTrue(w.settings_toolbar.isVisible())
  w.close()
