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

    def test_credited_artwork(self):
        from PySide6.QtGui import QPixmap
        folder = ROOT/'assets'/'themes'
        credits = (folder/'CREDITS.txt').read_text(encoding='utf-8-sig')
        for file, author in [('Wikipe-tan_head.png','Kasuga'),('cat.svg','Twitter'),
                             ('death-skull.svg','sbed'),('horned-skull.svg','Lorc'),('ak47.svg','Skoll')]:
            self.assertIn(author,credits)
            self.assertFalse(QPixmap(str(folder/file)).isNull(),file)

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

    def test_unknown_preference_falls_back_to_original(self):
        self.settings.setValue(themes.KEY,'removed')
        self.assertEqual(themes.saved(self.settings),'original')
        self.assertEqual(themes.stylesheet(STYLE,'original'),
                         STYLE.replace('url(assets/', 'url('+(ROOT/'assets').as_posix()+'/'))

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
        gallery = themes.Gallery(w,STYLE)
        gallery.show()
        before = w.theme_key
        self.assertEqual(set(gallery.tiles),set(themes.THEMES)-({'gun'} if before!='gun' else set()))
        self.assertEqual(sum(len(keys) for _,keys in themes.GROUPS),29)
        for key,tile in gallery.tiles.items():
            with self.subTest(theme=key):
                tile.click()
                self.app.processEvents()
                self.assertEqual(w.theme_key,key)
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
