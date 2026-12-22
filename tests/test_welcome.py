import os
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt, QEvent
from app import QApplication, Window, ROOT
from tti.welcome import MISSIONS


class WelcomeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = Window()
        self.home = self.window.welcome
        self.window.resize(1280, 720)
        self.window.show()
        self.app.processEvents()

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        self.app.sendPostedEvents(None, QEvent.DeferredDelete)

    def test_immediate_open_cancel_and_unload(self):
        home, w = self.home, self.window
        self.assertTrue(home.open_miz.isVisible())
        self.assertFalse(w.deck.isVisible())
        self.assertFalse(w.deck.timer.isActive())
        corner = home.open_miz.geometry().bottomRight()
        self.assertLess(home.width() - corner.x(), 48)
        self.assertLess(home.height() - corner.y(), 48)
        with patch('app.QFileDialog.getOpenFileName', return_value=('', '')) as choose:
            home.open_miz.click()
            choose.assert_called_once()
        self.assertTrue(home.isVisible())
        miz = next((ROOT / 'tests/fixtures').glob('*.miz'))
        with patch('app.QFileDialog.getOpenFileName', return_value=(str(miz), '')):
            QTest.keyClick(home, Qt.Key_O, Qt.ControlModifier)
            self.app.processEvents()
        self.assertIsNotNone(w.model)
        self.assertIsNone(home.player)
        self.assertFalse(home.isVisible())
        self.assertTrue(w.deck.isVisible())
        w.unload_mission()
        self.app.processEvents()
        self.assertTrue(w.welcome.open_miz.isVisible())

    def test_sidebar_before_open(self):
        from PySide6.QtWidgets import QPushButton
        home, w = self.home, self.window
        self.assertTrue(w.nav.view.isVisible() and w.badge.isVisible())
        self.assertTrue(w.download.isVisible() and w.open_button.isVisible())
        self.assertFalse(w.reset_all.isVisible())
        self.assertTrue(all(b.y() > home.height() // 2 for b in home.findChildren(QPushButton)))
        for page in w.nav.order[2:]:
            w.nav.setCurrentRow(page)
            self.assertTrue(home.isVisible())
            self.assertIn(w.nav.item(page).text(), home.pending.text())
        w.nav.setCurrentRow(2)
        miz = next((ROOT / 'tests/fixtures').glob('*.miz'))
        with patch('app.QFileDialog.getOpenFileName', return_value=(str(miz), '')):
            w.open_button.click()
        self.assertTrue(w.table_page.isVisible())
        self.assertTrue(w.reset_all.isVisible())
        self.assertFalse(w.download.isVisible())
        self.assertEqual(w.nav.currentRow(), 2)

    def test_navigation_and_offline_fallback(self):
        home, w = self.home, self.window
        with patch.object(w.deck, 'open_link') as browser:
            w.download.click()
            browser.assert_called_once_with(MISSIONS)
        initial_size = w.size()
        w.nav.setCurrentRow(1)
        self.app.processEvents()
        self.assertTrue(w.doc.isVisible())
        self.assertEqual(w.size(), initial_size)
        w.nav.setCurrentRow(0)
        with patch('tti.welcome.MEDIA', ROOT/'missing-video'):
            home.autoplay.stop()
            home.play()
        self.assertFalse(home.motion.isVisible())
        self.assertTrue(home.open_miz.isVisible())
        self.assertFalse(home.poster.isNull())
