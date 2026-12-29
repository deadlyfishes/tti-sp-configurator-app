"""Desktop appearance. All resources work offline in both source and frozen builds."""
from functools import lru_cache

from PySide6.QtCore import QEvent, QRectF, QSize, Qt
from PySide6.QtGui import (QColor, QFont, QFontDatabase, QFontMetricsF, QIcon, QLinearGradient,
                           QPainter, QPalette, QPixmap)
from PySide6.QtWidgets import (QAbstractScrollArea, QGraphicsDropShadowEffect, QListWidget,
                               QScrollArea, QStyle, QStyledItemDelegate, QTableWidget,
                               QToolTip, QTreeWidget, QWidget)

from tti.core import ROOT


def configure_fonts(app):
    for filename in ('SpaceGrotesk.ttf', 'Rubik.ttf', 'DMSans.ttf', 'Inter-Regular.ttf', 'Inter-Bold.ttf'):
        path = ROOT / 'assets' / 'fonts' / filename
        if path.is_file():
            # Windows can retain file-backed fonts after the updater exits.
            QFontDatabase.addApplicationFontFromData(path.read_bytes())
    font = QFont()
    font.setFamilies(['DM Sans', 'Inter', 'Segoe UI', 'Arial'])
    font.setPixelSize(14)
    app.setFont(font)

    # Native tooltips can use the inactive palette even when the app is active.
    font.setPixelSize(13)
    QToolTip.setFont(font)
    palette = QToolTip.palette()
    for role in (QPalette.ToolTipBase, QPalette.Window, QPalette.Base):
        palette.setColor(role, QColor('white'))
    for role in (QPalette.ToolTipText, QPalette.WindowText, QPalette.Text):
        palette.setColor(role, QColor('black'))
    QToolTip.setPalette(palette)


def shadow(widget, blur=18, offset=3):
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setOffset(0, offset)
    effect.setColor(QColor(1, 7, 16, 112))
    widget.setGraphicsEffect(effect)


class ScrollFade(QWidget):
    """Hint at additional rows, without covering scrollbars or intercepting clicks."""
    def __init__(self, area):
        # A viewport child moves with the cells when a Qt item view scrolls.
        super().__init__(area)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setFocusPolicy(Qt.NoFocus)
        self.view = area.viewport()
        self.bar = area.verticalScrollBar()
        self.view.installEventFilter(self)
        self.bar.rangeChanged.connect(self.sync)
        self.bar.valueChanged.connect(self.sync)
        self.sync()

    def eventFilter(self, obj, event):
        if event.type() in (QEvent.Move, QEvent.Resize, QEvent.Show):
            self.sync()
        return False

    def sync(self, *args):
        rect = self.view.geometry()
        if rect.height() < 120 or self.bar.value() >= self.bar.maximum():
            self.hide()
            return
        height = min(44, rect.height()//9)
        self.setGeometry(rect.left(), rect.bottom()+1-height, rect.width(), height)
        self.show()
        self.raise_()

    def paintEvent(self, event):
        from tti.themes import THEMES
        theme = THEMES[getattr(self.window(),'theme_key','original')]
        color = QColor(theme.paper or theme.base)
        fade = QLinearGradient(0, 0, 0, self.height())
        for stop, opacity in ((0,0),(.35,40),(.72,138),(1,233)):
            color.setAlpha(opacity)
            fade.setColorAt(stop, color)
        painter = QPainter(self)
        painter.fillRect(self.rect(), fade)


def add_scroll_fades(root):
    for area in root.findChildren(QAbstractScrollArea):
        if isinstance(area,(QScrollArea,QListWidget,QTableWidget,QTreeWidget)):
            ScrollFade(area)


class WorkspaceDelegate(QStyledItemDelegate):
    """Paint only the active Classic row. Keep Qt's layout, hover and other themes."""
    def paint(self, painter, option, index):
        if not (option.state & QStyle.State_Selected and
                getattr(option.widget.window(), 'theme_key', None) == 'original'):
            return super().paint(painter, option, index)

        self.initStyleOption(option, index)
        r = QRectF(option.rect)
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        fill = QLinearGradient(r.topLeft(), r.topRight())
        fill.setColorAt(0, QColor('#203851'))
        fill.setColorAt(1, QColor('#192d43'))
        painter.setBrush(fill)
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(r.adjusted(0, 1, 0, -1), 7, 7)

        # Use the model icon so a validation warning still replaces the aircraft.
        icon = QRectF(r.left()+14, r.center().y()-9, 18, 18)
        option.icon.paint(painter, icon.toRect(), Qt.AlignCenter, QIcon.Selected)
        text = r.adjusted(38, 0, -9, 0)
        font = QFont(option.font)
        font.setWeight(QFont.DemiBold)
        # Keep the longest workspace names readable when the scrollbar appears.
        spare = text.width() - QFontMetricsF(font).horizontalAdvance(option.text)
        if spare < 0:
            font.setLetterSpacing(QFont.AbsoluteSpacing, (spare - 1) / max(1, len(option.text)))
        painter.setFont(font)
        painter.setPen(Qt.white)
        label = painter.fontMetrics().elidedText(option.text, Qt.ElideRight, int(text.width()))
        painter.drawText(text, Qt.AlignLeft | Qt.AlignVCenter, label)

        painter.restore()


# Workspace IDs are independent of sidebar display order.
_WORKSPACES = {
    0: 'overview', 1: 'documentation', 3: 'general', 4: 'air-combat',
    5: 'ground-attack', 6: 'traffic', 7: 'carrier', 8: 'logistics',
    9: 'loadouts', 10: 'mission-map', 11: 'weather', 12: 'zeus',
    13: 'ground-zones', 14: 'options', 15: 'kneeboard', 16: 'quickstart',
}


def settings_icon():
    return QIcon(str(ROOT/'assets/workspaces/settings.svg'))


@lru_cache(maxsize=34)
def workspace_pixmap(page, light=False):
    if page == 2:
        # Share the Fighter filter artwork, including a pilot's local override.
        from tti.unit_icons import unit_pixmap
        pix = unit_pixmap('CAP', 72)
        if pix.isNull():
            pix = QPixmap(str(ROOT/'assets/classes/cap.png'))
        if light:
            pix = pix.copy()
            painter = QPainter(pix)
            painter.setCompositionMode(QPainter.CompositionMode_SourceIn)
            painter.fillRect(pix.rect(), QColor('#12547a'))
            painter.end()
        return pix
    data = (ROOT/'assets/workspaces'/(_WORKSPACES[page]+'.svg')).read_bytes()
    if light:
        for bright, dark in _LIGHT_PALETTE.items():
            data = data.replace(bright, dark)
    pix = QPixmap()
    pix.loadFromData(data, 'SVG')
    return pix


_LIGHT_PALETTE = {
    b'#70cfff': b'#075282', b'#59dfbd': b'#045846', b'#ff9384': b'#962d29',
    b'#ffd27a': b'#764300', b'#c6adff': b'#553589', b'#daf4ff': b'#203450',
    b'#339d96': b'#308482', b'#10223a': b'#ffffff',
}


def decorate_navigation(view, order, normal='#a7bed4', selected='#7edbff'):
    view.nav_colors = normal, selected
    view.setIconSize(QSize(18, 18))
    for row, page in enumerate(order):
        icon = QIcon()
        if page in getattr(view, 'validation_pages', ()):
            pixmap = QPixmap()
            pixmap.loadFromData(
                b'<svg xmlns="http://www.w3.org/2000/svg" width="72" height="72" viewBox="0 0 24 24">'
                b'<circle cx="12" cy="12" r="11" fill="#ffbf54" stroke="#231a12"/>'
                b'<path d="M12 5V14 M12 16V19" stroke="#241b12" stroke-width="3"/></svg>', 'SVG')
            icon.addPixmap(pixmap, QIcon.Normal)
            icon.addPixmap(pixmap, QIcon.Selected)
        else:
            for mode, color in ((QIcon.Normal, normal), (QIcon.Selected, selected)):
                icon.addPixmap(workspace_pixmap(page, QColor(color).lightness() < 100), mode)
        view.item(row).setIcon(icon)
