import os
import unittest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QFontInfo, QPalette, QFontDatabase
from PySide6.QtWidgets import QApplication, QToolTip, QTableWidget

from app import ROOT, Window, install_theme


class AppearanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        install_theme(cls.app)

    def test_font_assets(self):
        for weight in ('Regular', 'Bold'):
            path = ROOT / 'assets' / 'fonts' / f'Inter-{weight}.ttf'
            font_id = QFontDatabase.addApplicationFont(str(path))
            self.assertIn('Inter', QFontDatabase.applicationFontFamilies(font_id))
            QFontDatabase.removeApplicationFont(font_id)
        self.assertTrue((ROOT / 'assets' / 'fonts' / 'OFL.txt').is_file())
        self.assertEqual(QFontInfo(self.app.font()).family(), 'DM Sans')

    def test_actual_tooltip_contrast(self):
        p = QToolTip.palette()
        for group in (QPalette.Active, QPalette.Inactive, QPalette.Disabled):
            self.assertEqual(p.color(group, QPalette.ToolTipBase), QColor('white'))
            self.assertEqual(p.color(group, QPalette.ToolTipText), QColor('black'))
        table = QTableWidget()
        self.addCleanup(table.close)
        table.show()
        self.app.processEvents()
        QToolTip.showText(table.mapToGlobal(QPoint(40, 40)), 'Mission setting\nLua key', table.viewport())
        self.addCleanup(QToolTip.hideText)
        self.app.processEvents()
        tip = next(w for w in self.app.topLevelWidgets()
                   if w.isVisible() and w.windowType() == Qt.ToolTip)
        image = tip.grab().toImage()
        pixels = [image.pixelColor(x,y).lightness() for x in range(2,image.width()-2)
                  for y in range(2,image.height()-2)]
        self.assertGreater(pixels.count(255), len(pixels) // 2)
        self.assertLess(min(pixels), 30)

    def test_workspace_art_and_warning_priority(self):
        from tti.appearance import decorate_navigation, workspace_pixmap
        from tti.unit_icons import unit_pixmap
        from PySide6.QtWidgets import QListWidget
        from app import WorkspaceNavigation
        view = QListWidget()
        nav = WorkspaceNavigation(view)
        nav.addItems([str(i) for i in nav.order])
        for page in nav.order:
            for light in (True, False):
                self.assertFalse(workspace_pixmap(page, light).isNull(), page)
        self.assertEqual(workspace_pixmap(2).toImage(), unit_pixmap('CAP', 72).toImage())
        original = nav.item(2).icon().pixmap(18, 18).toImage()
        view.validation_pages = {2}
        decorate_navigation(view, nav.order)
        self.assertNotEqual(nav.item(2).icon().pixmap(18, 18).toImage(), original)
        view.validation_pages.clear()
        decorate_navigation(view, nav.order)
        self.assertEqual(nav.item(2).icon().pixmap(18, 18).toImage(), original)

    def test_workspace_icons_and_compact_editor(self):
        w = Window()
        self.addCleanup(w.close)
        w.import_path(next((ROOT / 'tests' / 'fixtures').glob('*.miz')))
        w.resize(1280,720)
        w.show()
        for page in w.nav.order:
            self.assertFalse(w.nav.item(page).icon().isNull())
        for page in (2, 5, 0):
            w.nav.setCurrentRow(page)
            self.app.processEvents()
            self.assertLessEqual(w.height(), 720)
            self.assertLessEqual(w.nav.view.sizeHintForColumn(0), w.nav.view.viewport().width())

    def test_classic_action_hierarchy_and_footer(self):
        from app import STYLE, themes
        from PySide6.QtGui import QFont
        self.addCleanup(self.app.setStyleSheet, self.app.styleSheet())
        self.app.setStyleSheet(themes.configured_style(STYLE, 'original', font='Inter', size='Compact'))
        w = Window()
        self.addCleanup(w.close)
        themes.refresh(w, 'original')
        w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
        w.resize(1280, 720)
        w.show()
        w.nav.setCurrentRow(10)
        self.app.processEvents()
        tools = w.map_panel
        self.assertEqual(tools.add_point.font().weight(), QFont.Medium)
        self.assertGreater(tools.apply.font().weight(), tools.add_point.font().weight())
        self.assertTrue(w.export_button.font().bold())
        # Sample clear space at the left edge, away from the label and border.
        def fill(button):
            image = button.grab().toImage()
            x = round(10 * image.devicePixelRatio())
            return [image.pixelColor(x, y) for y in (image.height()//4, 3*image.height()//4)]
        top, bottom = fill(tools.add_point)
        self.assertEqual(top, bottom)
        top, bottom = fill(w.export_button)
        self.assertNotEqual(top, bottom)
        for link in [*w.deck.links, w.deck.support, w.footer_download]:
            self.assertEqual(link.cursor().shape(), Qt.PointingHandCursor)
            self.assertGreaterEqual(link.width(), link.sizeHint().width())
            link.setFocus(Qt.TabFocusReason)
            self.assertTrue(link.hasFocus())
        self.assertFalse(w.has_pending_edits())

    def test_classic_fields_and_scroll_fade(self):
        from tti.appearance import ScrollFade
        from app import STYLE, themes
        from PySide6.QtCore import Qt
        self.addCleanup(self.app.setStyleSheet, self.app.styleSheet())
        self.app.setStyleSheet(themes.configured_style(STYLE,'original',font='Inter',size='Compact'))
        w = Window()
        self.addCleanup(w.close)
        w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
        w.resize(1350,760)
        w.show()
        w.nav.setCurrentRow(2)
        self.app.processEvents()
        for field in (w.table, w.search, w.section, w.modified, w.map_panel.axes[0]):
            self.assertEqual(field.font().pixelSize(), w.nav.view.font().pixelSize())
        for table in (w.table, w.ai_panel.table):
            self.assertTrue(table.alternatingRowColors())
            self.assertFalse(table.showGrid())
        fade = w.table.findChild(ScrollFade)
        self.assertTrue(fade.isVisible())
        self.assertTrue(fade.testAttribute(Qt.WA_TransparentForMouseEvents))
        self.assertEqual(fade.geometry().bottom(),w.table.viewport().geometry().bottom())
        bar = w.table.verticalScrollBar()
        bar.setValue(bar.maximum())
        self.assertFalse(fade.isVisible())
        bar.setValue(bar.minimum())
        self.assertTrue(fade.isVisible())
        w.search.setText('no-aircraft-matches-this')
        self.app.processEvents()
        self.assertFalse(fade.isVisible())
