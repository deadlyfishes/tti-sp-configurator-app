import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import QSettings, Qt
from PySide6.QtTest import QTest
from tti.core import fields
from app import QApplication, ROOT, STYLE, Window, install_theme, themes


class ThemeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        install_theme(cls.app)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.settings = QSettings(str(Path(temp.name)/'style.ini'),QSettings.IniFormat)

    def test_classic_default_preserves_explicit_style(self):
        self.assertEqual(themes.saved(self.settings), 'original')
        self.settings.setValue(themes.KEY, 'ops')
        self.assertEqual(themes.saved(self.settings), 'ops')

    def test_app_settings_preview_save_and_cancel(self):
        from PySide6.QtGui import QFontInfo
        from tti.update_ui import AUTO
        w = Window()
        self.addCleanup(w.close)
        self.addCleanup(self.app.setStyleSheet,self.app.styleSheet())
        w.deck.settings = self.settings
        self.app.setStyleSheet(themes.configured_style(STYLE, 'original', self.settings))
        themes.refresh(w, 'original')
        w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
        state = w.model.pending_state()
        css = self.app.styleSheet()
        layout = w.rail.layout()
        self.assertEqual(layout.indexOf(w.settings_button), layout.count()-1)
        self.assertEqual(layout.indexOf(w.update_button), layout.count()-2)
        g = themes.Gallery(w, STYLE)
        self.assertEqual(w.settings_button.text(), 'App Settings')
        self.assertFalse(w.settings_button.icon().isNull())
        self.assertEqual(g.font_choice.currentText(), 'Inter')
        self.assertEqual(g.size_choice.currentText(), 'Compact')
        self.assertEqual(g.map_background.currentText(), 'Strong Relief')
        g.map_background.setCurrentText('Flat')
        self.assertEqual(QFontInfo(w.title.font()).family(), 'Inter')
        self.assertEqual(w.band_editor.map.font().pixelSize(), 14)
        g.font_choice.setCurrentText('Rubik')
        g.size_choice.setCurrentText('Large')
        self.assertEqual(QFontInfo(w.title.font()).family(), 'Rubik')
        self.assertEqual(w.band_editor.map.font().pixelSize(), 16)
        g.intro.setChecked(False)
        g.reject()
        self.assertEqual(self.app.styleSheet(), css)
        self.assertFalse(self.settings.contains('appearance/font'))
        self.assertFalse(self.settings.contains('startup/intro'))
        self.assertFalse(self.settings.contains('appearance/mapBackground'))
        self.assertEqual(w.band_editor.map.map_background, 'relief')
        g = themes.Gallery(w, STYLE)
        g.font_choice.setCurrentText('DM Sans')
        g.size_choice.setCurrentText('Standard')
        g.map_background.setCurrentText('Flat')
        g.interval.setCurrentIndex(g.interval.findData(60))
        g.background.setCurrentIndex(g.background.findData('Paused'))
        self.assertFalse(g.interval.isEnabled())
        g.auto.setChecked(False)
        g.intro.setChecked(False)
        g.accept()
        self.assertFalse(self.settings.value(AUTO, True, type=bool))
        for chart in (w.band_editor.map, w.zone_panel.preview, w.map_panel.view, w.blue_panel.map):
            self.assertEqual(chart.map_background, 'flat')
        self.assertEqual(w.deck.timer.interval(),60000)
        self.assertEqual(w.deck.mode,'Paused')
        self.assertEqual(self.app.styleSheet(), themes.configured_style(STYLE, 'original', self.settings))
        g = themes.Gallery(w, STYLE)
        self.assertEqual(g.font_choice.currentData(), 'DM Sans')
        self.assertEqual(g.size_choice.currentText(), 'Standard')
        self.assertFalse(g.intro.isChecked())
        self.assertEqual(g.map_background.currentText(), 'Flat')
        g.reset_general()
        g.accept()
        self.assertEqual(w.band_editor.map.map_background, 'relief')
        self.assertEqual(self.app.styleSheet(), css)
        self.assertEqual(state,w.model.pending_state())

    def test_credited_artwork(self):
        from PySide6.QtGui import QPixmap
        folder = ROOT/'assets'/'themes'
        credits = (folder/'CREDITS.txt').read_text(encoding='utf-8-sig')
        for file, author in [('Axolote_rosa.jpg','Reegn.23'),('Su-27.jpg','Humphreys'),
                             ('ak47.svg','Skoll')]:
            self.assertIn(author,credits)
            self.assertFalse(QPixmap(str(folder/file)).isNull(),file)

    def test_category_and_local_screenshot(self):
        w = Window()
        self.addCleanup(w.close)
        self.addCleanup(self.app.setStyleSheet,self.app.styleSheet())
        w.deck.settings = self.settings
        gallery = themes.Gallery(w,STYLE)
        gallery.sections.setCurrentText('Aircraft')
        self.assertEqual({k for k,v in gallery.tiles.items() if not v.isHidden()},
                         {'f18','f16','f14','su27'})
        for key in ('f18','f16','f14','su27'):
            gallery.tiles[key].click()
            self.assertFalse(w.deck.wallpaper.isNull())
            self.assertFalse(w.deck.timer.isActive())
        gallery.sections.setCurrentIndex(0)
        gallery.tiles['pip'].click()
        image = str(ROOT/'assets'/'themes'/'Su-27.jpg')
        gallery.set_photo(image)
        self.assertIn('Su-27',w.deck.wallpaper_credit)
        gallery.reject()
        self.assertFalse(self.settings.contains('appearance/backgrounds/pip'))
        gallery = themes.Gallery(w,STYLE)
        gallery.tiles['pip'].click()
        gallery.set_photo(image)
        gallery.accept()
        self.assertEqual(self.settings.value('appearance/backgrounds/pip'),image)
        gallery = themes.Gallery(w,STYLE)
        gallery.set_photo('')
        self.assertTrue(w.deck.wallpaper.isNull())
        gallery.reject()
        self.assertIn('Su-27',w.deck.wallpaper_credit)
        gallery = themes.Gallery(w,STYLE)
        gallery.set_photo('')
        gallery.accept()
        self.assertFalse(self.settings.contains('appearance/backgrounds/pip'))

    def test_legacy_and_shortcuts(self):
        from PySide6.QtWidgets import QPushButton
        w = Window()
        self.addCleanup(w.close)
        self.addCleanup(self.app.setStyleSheet,self.app.styleSheet())
        w.deck.settings = self.settings
        self.settings.setValue(themes.KEY,'gun')
        themes.refresh(w,themes.saved(self.settings))
        gallery = themes.Gallery(w,STYLE)
        self.assertTrue(gallery.tiles['gun'].isChecked())
        gallery.tiles['bms'].click()
        self.assertTrue(w.quick_bar.isHidden())
        w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
        self.assertFalse(w.quick_bar.isHidden())
        buttons = w.quick_bar.findChildren(QPushButton)
        self.assertEqual(len(buttons),6)
        for button in buttons:
            button.click()
            button.click()
            self.assertEqual(w.nav.currentRow(),button.property('page'))
            self.assertTrue(button.isChecked())
        gallery.reject()
        self.assertEqual(w.theme_key,'gun')
        self.assertTrue(w.quick_bar.isHidden())

    def test_removed_styles_fall_back_to_original(self):
        for name in ('ac8','ac04','bf3','ow','edge','candy','anime'):
            self.settings.setValue(themes.KEY,name)
            self.assertEqual(themes.saved(self.settings),'original')
            self.assertNotIn(name,themes.skins.FACES)

    def test_unknown_preference_falls_back_to_original(self):
        self.settings.setValue(themes.KEY,'removed')
        self.assertEqual(themes.saved(self.settings),'original')
        self.assertTrue(themes.stylesheet(STYLE,'original').startswith(
            STYLE.replace('url(assets/', 'url('+(ROOT/'assets').as_posix()+'/')))

    def test_classic_typography(self):
        from PySide6.QtGui import QFontInfo
        w = Window()
        self.addCleanup(w.close)
        self.addCleanup(self.app.setStyleSheet, self.app.styleSheet())
        self.app.setStyleSheet(themes.stylesheet(STYLE, 'original'))
        w.show()
        self.app.processEvents()
        self.assertEqual(QFontInfo(w.title.font()).family(), 'DM Sans')
        self.assertEqual(w.title.font().letterSpacing(), 0)
        self.assertEqual(w.band_editor.map.font().letterSpacing(), 0)
        self.assertEqual(QFontInfo(w.band_editor.map.font()).family(), 'DM Sans')
        self.assertEqual(w.band_editor.map.font().pixelSize(), 15)
        w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
        w.resize(1280, 720)
        for page in (13, 16, 2, 3, 2, 13):
            w.nav.setCurrentRow(page)
            self.app.processEvents()
            self.assertEqual((w.width(), w.height()), (1280, 720), page)

    def test_preview_cancel_and_apply_with_open_mission(self):
        w = Window()
        self.addCleanup(w.close)
        self.addCleanup(self.app.setStyleSheet,self.app.styleSheet())
        w.deck.settings = self.settings
        w.resize(1280,720)
        w.show()
        w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
        w.nav.setCurrentRow(3)
        model = w.model
        name,field = next((n,f) for n,s in model.scripts.items()
                          for f in fields(s)
                          if f.value in ('true','false'))
        model.changes.setdefault(name,{})[field.line] = 'false' if field.value=='true' else 'true'
        expected = model.edited()
        # Exercise each named theme’s own typeface without an interface override.
        self.settings.setValue('appearance/font', '')
        gallery = themes.Gallery(w,STYLE)
        gallery.show()
        before = w.theme_key
        self.assertEqual(set(gallery.tiles),set(themes.THEMES)-({'gun'} if before!='gun' else set()))
        self.assertEqual(sum(len(keys) for _,keys in themes.GROUPS),39)
        for key,tile in gallery.tiles.items():
            with self.subTest(theme=key):
                tile.click()
                self.app.processEvents()
                self.assertEqual(w.theme_key,key)
                caption = w.welcome.caption.text()
                captions = {'slack':'# tti-sp-ops','lomac':'Through The INFERNO','cm':'TTI Configurator'}
                self.assertEqual(caption,captions.get(key,'TTI MISSION CONFIGURATOR'))
                self.assertLessEqual(w.height(),720)
                self.assertLessEqual(w.nav.view.sizeHintForColumn(0),w.nav.view.viewport().width())
                self.assertFalse(w.badge.pixmap().isNull())
                if key in themes.skins.FACES:
                    self.assertIn(themes.skins.FACES[key][0],w.title.font().families())
                    self.assertEqual(w.deck.skin,key)
                    self.assertFalse(w.skin_logo.isHidden() and w.badge.isHidden())
                self.assertFalse(self.settings.contains(themes.KEY))
        QTest.keyClick(gallery,Qt.Key_Escape)
        self.assertEqual(w.theme_key,before)
        self.assertFalse(self.settings.contains(themes.KEY))
        gallery = themes.Gallery(w,STYLE)
        gallery.tiles['ru'].click()
        gallery.accept()
        self.settings.sync()
        self.assertEqual(themes.saved(QSettings(self.settings.fileName(),QSettings.IniFormat)),'ru')
        self.assertIs(w.model,model)
        self.assertEqual(w.nav.currentRow(),3)
        self.assertTrue(model.edited()==expected)
        model.changes.clear()
