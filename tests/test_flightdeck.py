import os
import tempfile
import unittest
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtCore import QSettings
from app import QApplication, Window, STYLE
from tti.flightdeck import FlightDeck, PHOTOS

class FlightDeckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_rotation_and_preferences(self):
        with tempfile.TemporaryDirectory() as d:
            prefs=QSettings(str(Path(d)/'test.ini'), QSettings.IniFormat)
            deck=FlightDeck(prefs)
            self.assertTrue(all(not p.isNull() for p in deck.images))
            self.assertEqual(deck.timer.interval(),45000)
            deck.timer.timeout.emit()
            self.assertEqual(deck.index,1)
            deck.buttons[2].click()
            self.assertFalse(deck.timer.isActive())
            deck.buttons[0].click()
            deck.buttons[0].click()
            self.assertEqual(deck.index,len(PHOTOS)-1)
            restored=FlightDeck(prefs)
            self.assertEqual(restored.index,deck.index)
            self.assertEqual(restored.mode,'Paused')
            deck.buttons[3].click()
            self.assertEqual(deck.mode,'Off')
            deck.buttons[3].click()
            self.assertTrue(deck.timer.isActive())

    def test_overview_navigation(self):
        w=Window()
        w.setStyleSheet(STYLE)
        w.show()
        self.app.processEvents()
        self.assertTrue(w.actions_bar.isHidden())
        w.import_path(next((Path(__file__).parent/'fixtures').glob('*.miz')))
        self.app.processEvents()
        self.assertTrue(w.actions_bar.isVisible())
        self.assertFalse(w.deck.editing)
        w.overview_tabs.setCurrentIndex(1)
        self.assertTrue(w.deck.editing)
        w.overview_tabs.setCurrentIndex(0)
        w.nav.setCurrentRow(9)
        self.assertTrue(w.deck.editing)
        w.nav.setCurrentRow(0)
        self.assertFalse(w.deck.editing)
        self.assertFalse(w.model.ai.changes)
        w.close()

    def test_branding_is_visible(self):
        from PySide6.QtWidgets import QLabel
        w = Window()
        w.setStyleSheet(STYLE)
        w.resize(1280, 720)
        w.show()
        self.app.processEvents()
        banner = next(x for x in w.overview.findChildren(QLabel)
                      if '107th' in x.accessibleName())
        for logo in (banner, w.badge):
            self.assertTrue(logo.isVisible())
            self.assertFalse(logo.pixmap().isNull())
            self.assertGreater(logo.height(), 60)
        self.assertFalse(w.windowIcon().pixmap(32, 32).isNull())
        w.close()

    def test_dcs_rotation(self):
        with tempfile.TemporaryDirectory() as folder:
            deck = FlightDeck(QSettings(str(Path(folder)/'test.ini'), QSettings.IniFormat))
            seen = set()
            for _ in PHOTOS:
                filename, source, subject, author = PHOTOS[deck.index]
                if source == 'DCS World':
                    self.assertFalse(deck.images[deck.index].isNull())
                    self.assertIn(subject, deck.caption.text())
                    self.assertTrue(deck.caption.text().endswith('deadlyfishes'))
                    seen.add(filename)
                deck.timer.timeout.emit()
            self.assertEqual(len(seen), 5)
            self.assertEqual(deck.index, 0)

    def test_offline_photo_credits_and_cache(self):
        from tti.core import REF
        credits = (REF / 'Photo credits.txt').read_text(encoding='utf-8')
        with tempfile.TemporaryDirectory() as d:
            deck = FlightDeck(QSettings(str(Path(d)/'deck.ini'), QSettings.IniFormat))
            self.assertEqual(len(set(p[0] for p in PHOTOS)), len(PHOTOS))
            self.assertGreaterEqual(len(PHOTOS), 19)
            for i, (filename, _, title, author) in enumerate(PHOTOS):
                if filename.endswith('.webp') and not filename.startswith('dcs-'):
                    self.assertIn(title + '   /   ' + filename, credits)
                    self.assertIn('Photograph by ' + author, credits)
                    self.assertGreaterEqual(deck.images[i].width(), 1000)
            self.assertLessEqual(deck.images.load.cache_info().currsize, 2)
