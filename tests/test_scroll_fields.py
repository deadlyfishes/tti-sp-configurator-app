import os
import unittest
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QScrollArea, QVBoxLayout, QWidget
from app import Window, ROOT, install_theme
from tti.dropdowns import MenuCombo
from tti.inputs import Choice, DecimalField, IntegerField, TimeField


def wheel(widget):
    # Deliver through the window so Qt can bubble the gesture to the viewport.
    top = widget.window()
    pos = widget.mapTo(top, widget.rect().center())
    QTest.wheelEvent(top.windowHandle(), pos, QPoint(0, -120))
    QApplication.processEvents()


class FieldScrollTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        install_theme(cls.app)

    def test_nested_fields_scroll_and_keep_values(self):
        scroll = QScrollArea()
        self.addCleanup(scroll.close)
        scroll.resize(340, 260)
        body = QWidget()
        body.setFixedSize(295, 900)
        layout = QVBoxLayout(body)
        combo = MenuCombo()
        combo.setEditable(True)
        simple = Choice()
        for c in (combo, simple):
            c.addItems(['One', 'Two', 'Three'])
            c.setCurrentIndex(1)
        controls = (combo, simple, IntegerField(), DecimalField(), TimeField())
        for field in controls:
            layout.addWidget(field)
        layout.addStretch()
        scroll.setWidget(body)
        scroll.show()
        QTest.qWait(60)
        bar = scroll.verticalScrollBar()
        for field in controls:
            if isinstance(field, Choice):
                value = field.currentText
            elif isinstance(field, TimeField):
                value = field.time
                field.setTime(field.time().addSecs(3600))
            else:
                value = field.value
                field.setValue(5)
            for focused in (False, True):
                with self.subTest(field=type(field).__name__, focused=focused):
                    if focused:
                        field.setFocus()
                    else:
                        field.clearFocus()
                    bar.setValue(0)
                    self.app.processEvents()
                    before = value()
                    wheel(field)
                    self.assertEqual(before, value())
                    self.assertGreater(bar.value(), 0)
        bar.setValue(0)
        QTest.keyClick(controls[2], Qt.Key_Up)
        self.assertEqual(controls[2].value(), 6)
        QTest.keyClick(simple, Qt.Key_Down)
        self.assertEqual(simple.currentIndex(), 2)

    def test_popup_scrolls_without_committing(self):
        combo = MenuCombo()
        self.addCleanup(combo.close)
        combo.addItems([f'Option {i}' for i in range(60)])
        combo.setMaxVisibleItems(5)
        combo.show()
        combo.showPopup()
        self.addCleanup(combo.hidePopup)
        QTest.qWait(60)
        wheel(combo.view().viewport())
        self.assertGreater(combo.view().verticalScrollBar().value(), 0)
        self.assertEqual(combo.currentIndex(), 0)

    def test_settings_selection_and_reflow(self):
        w = Window()
        self.addCleanup(w.close)
        w.resize(1260, 790)
        w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
        w.show()
        w.nav.setCurrentRow(3)
        QTest.qWait(150)
        table = w.table
        # Compact layouts can show the entire fixture. Force a scrollable viewport.
        table.setMaximumHeight(250)
        QTest.qWait(150)
        self.assertGreater(table.verticalScrollBar().maximum(), 0)
        row = next(i for i,(f,*_) in enumerate(w.rows) if f.key=='mission_era')
        field = table.cellWidget(row,0)
        field.setFocus()
        wheel(field)
        self.assertGreater(table.verticalScrollBar().value(), 0)
        self.assertEqual(w.model.edit_count(), 0)
        table.scrollToTop()
        narrow = [table.rowHeight(i) for i in range(table.rowCount())]
        table.setColumnWidth(1, 475)
        QTest.qWait(180)
        self.assertTrue(any(table.rowHeight(i)>h for i,h in enumerate(narrow)))
        table.setColumnWidth(1,245)
        QTest.qWait(180)
        self.assertEqual([table.rowHeight(i) for i in range(table.rowCount())], narrow)
        self.assertEqual(w.model.edit_count(), 0)
