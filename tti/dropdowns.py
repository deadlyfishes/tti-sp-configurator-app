"""Variable-height menu labels without changing underlying values."""
from math import ceil

from tti.inputs import Choice
from PySide6.QtCore import QPointF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QTextLayout, QTextOption
from PySide6.QtWidgets import (QListView, QStyle, QStyledItemDelegate,
                               QStyleOptionComboBox, QStylePainter)


class StartCellDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        # Keep the text in the model for sorting, search and accessibility.
        # The embedded start selector is the only label in editable cells.
        if self.parent().cellWidget(index.row(), index.column()) is None:
            super().paint(painter, option, index)


def wrapped(text, font, width):
    layout = QTextLayout(text, font)
    options = QTextOption()
    options.setWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
    layout.setTextOption(options)
    layout.beginLayout()
    height = 0
    while True:
        line = layout.createLine()
        if not line.isValid():
            break
        line.setLineWidth(max(1, width))
        line.setPosition(QPointF(0, height))
        height += ceil(line.height())
    layout.endLayout()
    return layout, height


class MenuLabel(QStyledItemDelegate):
    def sizeHint(self, option, index):
        view = self.parent()
        width = max(90, view.minimumWidth() - view.verticalScrollBar().sizeHint().width() - 6)
        _, height = wrapped(index.data() or '', option.font, width - 22)
        return QSize(width, height + 14)

    def paint(self, painter, option, index):
        painter.save()
        rect = option.rect
        painter.setClipRect(rect)
        if option.state & (QStyle.State_Selected | QStyle.State_MouseOver):
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor('#244964'))
            painter.drawRoundedRect(rect.adjusted(1,1,-1,-1),5,5)
        painter.setPen(QColor('#eef5fe' if option.state & QStyle.State_Enabled else '#8496ac'))
        layout, height = wrapped(index.data() or '', option.font, rect.width() - 22)
        layout.draw(painter, QPointF(rect.x()+11, rect.y()+(rect.height()-height)//2))
        painter.restore()


class MenuCombo(Choice):
    def showPopup(self):
        if not self.count():
            return
        if not hasattr(self, '_menu'):
            self._menu = QListView()
            self._menu.setUniformItemSizes(False)
            self._menu.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            self._menu.setVerticalScrollMode(QListView.ScrollPerPixel)
            self.setView(self._menu)
            self.setItemDelegate(MenuLabel(self._menu))
        screen = self.screen().availableGeometry().width()
        self._menu.setMinimumWidth(min(screen - 32, max(165, self.width())))
        self._menu.doItemsLayout()
        rows = min(self.count(), self.maxVisibleItems())
        height = sum(self._menu.sizeHintForRow(i) for i in range(rows))
        self._menu.setMinimumHeight(min(height, self.screen().availableGeometry().height() // 2))
        super().showPopup()


class SectionCombo(MenuCombo):
    """Wrap the selected navigation label as well as its menu rows."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.currentTextChanged.connect(self.update_height)

    def label_area(self, option):
        return self.style().subControlRect(QStyle.CC_ComboBox, option,
                                           QStyle.SC_ComboBoxEditField, self).adjusted(2,0,-2,0)

    def update_height(self):
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        width = max(70, self.label_area(option).width())
        _, height = wrapped(self.currentText(), self.font(), width)
        self.setMinimumHeight(max(self.sizeHint().height(), height + 18))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_height()

    def paintEvent(self, event):
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        area = self.label_area(option)
        painter = QStylePainter(self)
        option.currentText = ''
        painter.drawComplexControl(QStyle.CC_ComboBox, option)
        painter.setClipRect(area)
        painter.setPen(self.palette().buttonText().color())
        layout, height = wrapped(self.currentText(), self.font(), area.width())
        layout.draw(painter, QPointF(area.x(), (self.height()-height)//2))
