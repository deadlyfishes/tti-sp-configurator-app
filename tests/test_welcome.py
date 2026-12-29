import os
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt, QEvent, QPoint, QRect
from app import QApplication, Window, ROOT, install_theme
from tti.compatibility import VERSION
from tti.welcome import MISSIONS


class WelcomeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        # Use the same bundled fonts and layout metrics even when run in isolation.
        install_theme(cls.app)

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

    def test_floating_controls_and_close_guard(self):
        w = self.window
        controls = w.window_controls
        self.assertTrue(w.windowFlags() & Qt.FramelessWindowHint)
        self.assertIsNone(w.menuWidget())
        self.assertEqual(w.centralWidget().geometry(), w.rect())
        self.assertEqual(controls.geometry().topRight(), w.rect().topRight())
        self.assertLessEqual(controls.width(),116)
        self.assertLessEqual(controls.height(),28)
        if not w.native_corners:
            self.assertFalse(w.mask().contains(QPoint(0,0)))
            self.assertTrue(w.mask().contains(w.rect().center()))
        self.assertEqual(w.frame_hit(120, 15), 2)
        for button in (controls.minimize, controls.maximize, controls.close_button):
            center = button.mapTo(w, button.rect().center())
            self.assertIs(w.childAt(center), button)
            self.assertIsNone(w.frame_hit(center.x(), center.y()))
        self.assertEqual(w.frame_hit(1, 1), 13)
        self.assertEqual(w.frame_hit(w.width()-1, w.height()-1), 17)
        QTest.mouseClick(controls.maximize, Qt.LeftButton)
        self.assertTrue(w.isMaximized())
        self.assertTrue(w.mask().isEmpty())
        self.assertEqual(controls.maximize.accessibleName(), 'Restore')
        self.assertIsNone(w.frame_hit(w.width()-1, w.height()-1))
        QTest.mouseDClick(w, Qt.LeftButton, pos=QPoint(120, 15))
        self.assertFalse(w.isMaximized())
        self.assertEqual(controls.maximize.accessibleName(), 'Maximize')
        QTest.mouseClick(controls.minimize, Qt.LeftButton)
        self.assertTrue(w.isMinimized())
        w.showNormal()
        with patch.object(w, 'confirm_changes', return_value=False) as confirm:
            QTest.mouseClick(controls.close_button, Qt.LeftButton)
            confirm.assert_called_once_with('Close Configurator')
            self.assertTrue(w.isVisible())

    def test_controls_stay_above_workspace_after_resize_and_unload(self):
        w = self.window
        controls = w.window_controls
        w.resize(1120, 720)
        w.nav.setCurrentRow(2)
        self.app.processEvents()
        prompt = w.welcome.pending
        self.assertFalse(controls.geometry().intersects(QRect(prompt.mapTo(w, QPoint()), prompt.size())))
        w.import_path(next((ROOT / 'tests/fixtures').glob('*.miz')))
        self.app.processEvents()
        self.assertGreaterEqual(w.header.mapTo(w, QPoint()).y(), controls.height())
        w.unload_mission()
        self.app.processEvents()
        self.assertEqual(controls.geometry().topRight(), w.rect().topRight())
        close = controls.close_button
        self.assertIs(w.childAt(close.mapTo(w, close.rect().center())), close)

    def test_classic_actions_and_editor_shortcut(self):
        from tti import themes
        w = self.window
        themes.refresh(w, 'original')
        self.assertEqual(w.app_version.text(), f'TTI Mission Configurator · v{VERSION}')
        self.assertTrue(w.app_version.isVisible())
        self.assertLess(w.badge.geometry().bottom(), w.app_version.y())
        self.assertLess(w.app_version.geometry().bottom(), w.open_button.y())
        self.assertLessEqual(w.app_version.sizeHint().width(), w.app_version.width())
        for button in (w.open_button, w.welcome.open_miz):
            self.assertEqual(button.text(), 'Open Mission')
            self.assertFalse(button.icon().isNull())
            self.assertTrue(button.graphicsEffect().isEnabled())
        w.import_path(next((ROOT / 'tests/fixtures').glob('*.miz')))
        self.app.processEvents()
        self.assertTrue(w.app_version.isVisible())
        with patch('app.QFileDialog.getOpenFileName', return_value=('', '')) as choose:
            QTest.keyClick(w, Qt.Key_O, Qt.ControlModifier)
            choose.assert_called_once()
            choose.reset_mock()
            w.unload_mission()
            self.app.processEvents()
            QTest.keyClick(w, Qt.Key_O, Qt.ControlModifier)
            choose.assert_called_once()
        themes.refresh(w, 'steam')
        self.assertTrue(w.app_version.isVisible())
        self.assertEqual(w.app_version.text(), w.windowTitle())
        self.assertFalse(w.welcome.open_miz.graphicsEffect().isEnabled())
        themes.refresh(w, 'original')
        self.assertTrue(w.welcome.open_miz.graphicsEffect().isEnabled())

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

    def test_skip_intro_and_open_app_settings(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from PySide6.QtCore import QSettings
        with TemporaryDirectory() as folder:
            prefs = QSettings(str(Path(folder)/'local.ini'), QSettings.IniFormat)
            prefs.setValue('startup/intro', False)
            prefs.setValue('appearance/interval', 60)
            with patch('tti.flightdeck.QSettings', return_value=prefs):
                w = Window()
                try:
                    w.show()
                    self.app.processEvents()
                    self.assertFalse(w.welcome.autoplay.isActive())
                    self.assertTrue(w.welcome.photos.isVisible())
                    self.assertEqual(w.deck.timer.interval(),60000)
                    with patch('tti.themes.Gallery.exec', return_value=0) as opened:
                        w.menu_bar.settings.trigger()
                        opened.assert_called_once()
                finally:
                    w.close()
                    w.deleteLater()
                    self.app.sendPostedEvents(None, QEvent.DeferredDelete)

    def test_caption_menus_and_visual_settings(self):
        w = self.window
        bar = w.menu_bar
        self.assertEqual([a.text() for a in bar.actions()], ['&File', '&Edit', '&View', '&Help'])
        self.assertFalse(any(a.isEnabled() for a in bar.mission_actions))
        self.assertTrue(bar.settings.isEnabled())
        self.assertIs(bar.view.actions()[-1].menu(), bar.visual)
        self.assertEqual(bar.visual.actions()[0].text(), 'Themes…')
        opened = []
        def inspect(gallery):
            opened.append((gallery.tabs.currentIndex(), gallery.focusWidget()))
        with patch('tti.themes.Gallery.exec', inspect):
            bar.visual.actions()[0].trigger()
            bar.visual.actions()[1].trigger()
            bar.visual.actions()[2].trigger()
            QTest.keyClick(w, Qt.Key_Comma, Qt.ControlModifier)
        self.assertEqual([tab for tab, _ in opened], [1, 0, 0, 0])
        self.assertEqual(opened[1][1].accessibleName(), 'Interface Font')
        self.assertEqual(opened[2][1].accessibleName(), 'Map Background')
        for page in (0, 1, 0):
            w.nav.setCurrentRow(page)
            self.app.processEvents()
            for action in bar.actions():
                center = bar.mapTo(w, bar.actionGeometry(action).center())
                self.assertIs(w.childAt(center), bar)
                self.assertIsNone(w.frame_hit(center.x(), center.y()))
        if w.window_controls:
            self.assertEqual(w.frame_hit(w.width() // 2, 15), 2)

    def test_sidebar_before_open(self):
        from PySide6.QtWidgets import QPushButton
        home, w = self.home, self.window
        self.assertTrue(w.nav.view.isVisible() and w.badge.isVisible())
        self.assertTrue(w.welcome.download.isVisible() and w.open_button.isVisible())
        self.assertFalse(w.menu_bar.reset_all.isEnabled())
        self.assertTrue(all(b.mapTo(home, b.rect().center()).y() > home.height() // 2
                            for b in home.findChildren(QPushButton) if b.isVisible()))
        for page in w.nav.order[2:]:
            w.nav.setCurrentRow(page)
            self.assertTrue(home.isVisible())
            self.assertIn(w.nav.item(page).text(), home.pending.text())
        w.nav.setCurrentRow(2)
        miz = next((ROOT / 'tests/fixtures').glob('*.miz'))
        with patch('app.QFileDialog.getOpenFileName', return_value=(str(miz), '')):
            w.open_button.click()
        self.assertTrue(w.table_page.isVisible())
        self.assertTrue(w.menu_bar.reset_all.isEnabled())
        self.assertFalse(w.welcome.download.isVisible())
        self.assertEqual(w.nav.currentRow(), 2)

    def test_download_available_before_and_after_open(self):
        w = self.window
        with patch.object(w.deck, 'open_link') as open_link:
            self.assertTrue(w.welcome.download.isVisible())
            self.assertFalse(w.footer_download.isVisible())
            self.assertLess(w.welcome.support.geometry().right(), w.welcome.download.x())
            w.welcome.download.click()
            open_link.assert_called_once_with(MISSIONS)
            open_link.reset_mock()
            w.nav.setCurrentRow(1)
            self.assertFalse(w.welcome.download.isVisible())
            self.assertTrue(w.footer_download.isVisible())
            w.import_path(next((ROOT / 'tests/fixtures').glob('*.miz')))
            w.deck.mode = 'Paused'
            w.deck.sync()
            self.app.processEvents()
            w.resize(1024, 720)
            self.app.processEvents()
            self.assertLess(w.footer_download.minimumSizeHint().width(), w.footer_download.sizeHint().width())
            self.assertEqual(w.welcome.download.text(), 'TTI SP Missions')
            self.assertEqual(w.footer_download.text(), 'TTI SP Missions')
            self.assertTrue(w.footer_download.toolTip().startswith('Download TTI SP Missions'))
            w.deck.mode = 'Off'
            w.deck.sync()
            self.app.processEvents()
            self.assertFalse(w.welcome.download.isVisible())
            self.assertTrue(w.footer_download.isVisible())
            strip = w.deck.caption.parentWidget()
            footer = w.deck.controls.layout()
            support = w.deck.support
            self.assertEqual(strip.x(), 0)
            self.assertLess(strip.geometry().right(), w.footer_download.x())
            self.assertEqual(footer.indexOf(support) + 1, footer.indexOf(w.footer_download))
            self.assertEqual(footer.indexOf(w.footer_download), footer.count() - 1)
            self.assertLess(support.geometry().right(), w.footer_download.x())
            w.footer_download.click()
            open_link.assert_called_once_with(MISSIONS)
            w.unload_mission()
            self.app.processEvents()
            self.assertTrue(w.welcome.download.isVisible())
            self.assertFalse(w.footer_download.isVisible())

    def test_fade_into_shared_rotation(self):
        home, w = self.home, self.window
        w.deck.mode = 'Rotate'
        home.frame = home.poster
        home.release(fade=True)
        self.assertFalse(home.frame.isNull())
        self.assertFalse(w.deck.timer.isActive())
        home.dissolve.setCurrentTime(home.dissolve.duration())
        self.app.processEvents()
        self.assertTrue(home.frame.isNull())
        self.assertTrue(home.photos.isVisible() and home.open_miz.isVisible())
        self.assertTrue(w.deck.timer.isActive())
        self.assertEqual(w.deck.timer.interval(), 45000)
        first = w.deck.index
        w.deck.timer.timeout.emit()
        self.assertNotEqual(w.deck.index, first)
        self.assertEqual(home.credit.text(), w.deck.caption.text())
        w.nav.setCurrentRow(3)
        self.assertTrue(w.deck.timer.isActive())
        photo = w.deck.index
        w.import_path(next((ROOT / 'tests/fixtures').glob('*.miz')))
        self.assertTrue(w.deck.controls.isVisible())
        self.assertFalse(home.isVisible())
        self.assertEqual(w.deck.index, photo)

    def test_photo_preferences_and_cancel_fade(self):
        home, w = self.home, self.window
        for mode in ('Paused', 'Off'):
            w.deck.mode = mode
            w.deck.sync()
            home.frame = home.poster
            home.release(fade=True)
            home.dissolve.setCurrentTime(home.dissolve.duration())
            self.assertFalse(w.deck.timer.isActive())
            self.assertEqual(home.photo_buttons[3].text(), w.deck.buttons[3].text())
            self.assertEqual(home.photo_buttons[0].isVisible(), mode == 'Paused')
        home.frame = home.poster
        home.release(fade=True)
        w.nav.setCurrentRow(1)
        self.assertTrue(w.doc.isVisible())
        self.assertTrue(home.frame.isNull())
        self.assertEqual(home.dissolve.state().name, 'Stopped')

    def test_navigation_and_offline_fallback(self):
        home, w = self.home, self.window
        with patch.object(w.deck, 'open_link') as browser:
            w.welcome.download.click()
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
        self.assertTrue(home.photos.isVisible())
        self.assertTrue(home.open_miz.isVisible())
        self.assertFalse(home.poster.isNull())
