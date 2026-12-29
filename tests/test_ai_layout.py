import os,unittest
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
from app import QApplication,Window,STYLE
from tti.core import ROOT
class LayoutTest(unittest.TestCase):
 def test_pylon_priority(self):
  app=QApplication.instance() or QApplication([])
  app.setStyleSheet(STYLE)
  w=Window();w.resize(1350,820);w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
  w.show();w.nav.setCurrentRow(9)
  # Allow the native window and nested splitter to finish their initial layout.
  QTest.qWaitForWindowExposed(w)
  QTest.qWait(100)
  p=w.ai_panel
  self.assertFalse(p.extra_panel.isVisible())
  self.assertFalse(w.settings_toolbar.isVisible())
  # A three-station B-52 should end at station 3, without an empty grid below it.
  p.search.setText('blue_antiship_b52')
  app.processEvents()
  self.assertEqual(p.table.rowCount(),3)
  self.assertTrue(p.table.horizontalHeaderItem(1).textAlignment() & Qt.AlignLeft)
  self.assertEqual(p.table.verticalScrollBar().maximum(),0)
  self.assertEqual(p.table.viewport().height(),p.table.verticalHeader().length())
  self.assertLess(p.extra.y()-p.table.geometry().bottom(),16)
  # Long templates should keep all available height and scroll when necessary.
  p.search.setText('blue_cas_tornadogr4')
  app.processEvents()
  self.assertGreater(p.table.verticalScrollBar().maximum(),0)
  self.assertGreater(p.table.height(),250)
  h=p.table.height()
  p.extra.click();QTest.qWait(100);self.assertTrue(p.extra_panel.isVisible())
  self.assertLess(p.table.height(),h)
  p.extra.click();QTest.qWait(100);self.assertEqual(p.table.height(),h)
  w.nav.setCurrentRow(3);app.processEvents();self.assertTrue(w.settings_toolbar.isVisible())
  w.close()
