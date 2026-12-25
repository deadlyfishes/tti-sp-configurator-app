import os
import unittest
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
from app import QApplication, Window, ROOT, STYLE


class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_copy_and_search(self):
        w = Window()
        w.setStyleSheet(STYLE)
        w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
        w.show()
        w.nav.setCurrentRow(9)
        panel = w.ai_panel
        panel.reference_button.click()
        d = panel.reference
        self.app.processEvents()
        self.assertGreaterEqual(d.proxy.rowCount(), 2149)
        code = '{GD_F100_AIM-9B_x1_Left}'
        d.search.setText(code.lower())
        self.assertEqual(d.proxy.rowCount(), 1)
        d.copy.click()
        self.assertEqual(self.app.clipboard().text(), code)
        self.app.clipboard().clear()
        d.table.setFocus()
        self.app.processEvents()
        QTest.keyClick(d.table, Qt.Key_C, Qt.ControlModifier)
        self.assertEqual(self.app.clipboard().text(), code)
        d.search.setText('no-such-custom-store-here')
        self.assertFalse(d.copy.isEnabled())
        self.assertFalse(panel.model.changes)
        key = panel.key
        i = panel.model.station_ids(key)[0]
        before = panel.model.options(key, i)
        panel.model.set_manual_station(key, i, '{MiXeD_test_123}')
        panel.show_reference()
        d.search.setText('mixed_test_123')
        self.assertEqual(d.exact.text(), '{MiXeD_test_123}')
        self.assertEqual(before, panel.model.options(key, i))
        d.close()
        panel.model.changes.clear()
        w.close()

    def test_footer(self):
        w = Window()
        w.nav.setCurrentRow(1)
        w.show()
        with patch('tti.flightdeck.QDesktopServices.openUrl', return_value=True) as browser:
            for mode in ('Rotate', 'Off', 'Paused'):
                w.deck.mode = mode
                w.deck.sync()
                for b in w.deck.links:
                    self.assertTrue(b.isVisible())
                    b.click()
                    self.assertEqual(browser.call_args.args[0].toString(), b.toolTip())
            self.assertEqual(browser.call_count, 6)
        w.close()
