import os
import tempfile
import unittest
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtCore import QSettings
from app import QApplication, Window, STYLE
from tti.flightdeck import FlightDeck, PHOTOS, wallpaper_frame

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
        w = Window()
        w.setStyleSheet(STYLE)
        w.resize(1280, 720)
        w.show()
        self.app.processEvents()
        self.assertTrue(w.badge.isVisible())
        self.assertFalse(w.badge.pixmap().isNull())
        self.assertFalse(w.welcome.poster.isNull())
        w.nav.setCurrentRow(1)
        self.assertTrue(w.badge.isVisible())
        self.assertFalse(w.badge.pixmap().isNull())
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
                    expected = 'Eagle Dynamics' if filename.startswith('dcs-ed-') else 'deadlyfishes'
                    self.assertEqual(author, expected)
                    self.assertTrue(deck.caption.text().endswith(expected))
                    seen.add(filename)
                deck.timer.timeout.emit()
            self.assertEqual(len(seen), 18)
            self.assertEqual(deck.index, 0)

    def test_offline_photo_credits_and_cache(self):
        from tti.core import REF
        credits = (REF / 'Photo credits.txt').read_text(encoding='utf-8')
        with tempfile.TemporaryDirectory() as d:
            deck = FlightDeck(QSettings(str(Path(d)/'deck.ini'), QSettings.IniFormat))
            self.assertEqual(len(set(p[0] for p in PHOTOS)), len(PHOTOS))
            self.assertEqual(len(PHOTOS), 28)
            for i, (filename, _, title, author) in enumerate(PHOTOS):
                if filename.endswith('.webp') and not filename.startswith('dcs-'):
                    self.assertIn(title + '   /   ' + filename, credits)
                    self.assertIn('Photograph by ' + author, credits)
                    self.assertGreaterEqual(deck.images[i].width(), 1000)
            self.assertLessEqual(deck.images.load.cache_info().currsize, 2)


    def test_dcs_wallpaper_frames_and_labels(self):
        from tti.core import REF, ROOT
        credits = (REF / 'Photo credits.txt').read_text(encoding='utf-8')
        files = {p.name for p in (ROOT / 'assets' / 'wallpapers').glob('*.webp')}
        self.assertEqual(files, {p[0] for p in PHOTOS if p[0].endswith('.webp')})
        self.assertFalse(files & {'knights.webp', 'j11.webp', 'flanker.webp', 'fulcrum.webp'})
        with tempfile.TemporaryDirectory() as folder:
            deck = FlightDeck(QSettings(str(Path(folder)/'test.ini'), QSettings.IniFormat))
            names = set()
            for i, (filename, source, title, author) in enumerate(PHOTOS):
                if author == 'deadlyfishes':
                    self.assertEqual(source, 'DCS World')
                    self.assertIn(title + '   /   ' + filename, credits)
                    image = deck.images[i]
                    if filename == 'dcs-j11a-formation.webp':
                        self.assertEqual(wallpaper_frame(filename, image), image.rect().adjusted(36, 0, 0, -26))
                    if filename in ('dcs-canyon-formation.webp', 'dcs-huey-sunset.webp'):
                        self.assertEqual(wallpaper_frame(filename, image), image.rect().adjusted(32, 0, 0, 0))
                if author != 'Eagle Dynamics':
                    continue
                names.add(title)
                self.assertEqual(source, 'DCS World')
                self.assertIn(title + '   /   ' + filename, credits)
                image = deck.images[i]
                frame = wallpaper_frame(filename, image)
                self.assertEqual(frame.top(), {1080: 94, 1152: 100}[image.height()])
                self.assertEqual(frame.bottom(), image.height() - 1)
                self.assertEqual(frame.width(), image.width())
            self.assertEqual(names, {'F/A-18C Hornet', 'MiG-29A Fulcrum', 'J-11A Flanker B+',
                                     'F-16C Viper', 'F-104 Starfighter', 'F-14 Tomcat', 'F-14A Tomcat'})
