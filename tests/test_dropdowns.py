import os
import unittest
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from app import QApplication, Window, ROOT, STYLE, Qt
from tti.dropdowns import MenuCombo, StartCellDelegate, wrapped
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QStyleOptionViewItem
from PySide6.QtTest import QTest


class DropdownTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.w = Window()
        cls.w.setStyleSheet(STYLE)
        cls.w.import_path(next((ROOT / 'tests/fixtures').glob('*.miz')))
        cls.w.show()

    @classmethod
    def tearDownClass(cls):
        cls.w.close()

    def test_section_wrap_and_select(self):
        self.w.nav.setCurrentRow(5)
        self.app.processEvents()
        combo = self.w.section
        combo.showPopup()
        self.app.processEvents()
        view = combo.view()
        label = 'Ground unit spawn pools'
        row = combo.findText(label)
        self.assertGreater(row, 0)
        self.assertGreater(view.sizeHintForRow(row), view.sizeHintForRow(0))
        index = combo.model().index(row, 0)
        view.scrollTo(index)
        self.app.processEvents()
        rect = view.visualRect(index)
        layout, height = wrapped(label, view.font(), rect.width()-22)
        self.assertGreater(layout.lineCount(), 1)
        self.assertGreaterEqual(rect.height(), height)
        QTest.mouseClick(view.viewport(), Qt.LeftButton, pos=rect.center())
        self.app.processEvents()
        self.assertEqual(combo.currentText(), label)
        self.assertGreaterEqual(combo.height(), height)
        self.assertTrue(self.w.pool.isVisible())

    def test_start_drawn_once(self):
        self.w.nav.setCurrentRow(2)
        self.app.processEvents()
        table = self.w.table
        row = next(i for i in range(table.rowCount()) if table.cellWidget(i, 3))
        combo = table.cellWidget(row, 3)
        combo.setCurrentIndex(1-combo.currentIndex())
        self.assertEqual(table.item(row, 3).text(), combo.currentText())
        delegate = table.itemDelegateForColumn(3)
        self.assertIsInstance(delegate, StartCellDelegate)
        pix = QPixmap(180, 44)
        pix.fill(Qt.transparent)
        blank = pix.toImage()
        painter = QPainter(pix)
        option = QStyleOptionViewItem()
        option.rect = pix.rect()
        delegate.paint(painter, option, table.model().index(row, 3))
        painter.end()
        self.assertEqual(pix.toImage(), blank)
        combo.setCurrentIndex(1-combo.currentIndex())

    def test_editable_identifier(self):
        combo = MenuCombo()
        combo.setEditable(True)
        combo.addItem('Very long store name ' * 5, '{A-b_C}')
        combo.completer().setFilterMode(Qt.MatchContains)
        combo.show()
        combo.showPopup()
        self.app.processEvents()
        combo.hidePopup()
        self.assertEqual(combo.currentData(), '{A-b_C}')
        self.assertEqual(combo.completer().filterMode(), Qt.MatchContains)
        combo.close()

    def test_era_heading_fits_one_line(self):
        self.app.processEvents()
        heading = self.w.era_heading
        self.assertFalse(heading.wordWrap())
        self.assertGreaterEqual(heading.contentsRect().width(),
                                heading.fontMetrics().horizontalAdvance(heading.text()))
