"""Desktop appearance. All resources work offline in both source and frozen builds."""
from functools import lru_cache

from PySide6.QtCore import QSize
from PySide6.QtGui import QColor, QFont, QFontDatabase, QIcon, QPainter, QPalette, QPixmap
from PySide6.QtWidgets import QGraphicsDropShadowEffect, QToolTip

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


# Workspace IDs are independent of sidebar display order.
_WORKSPACES = {
    0: 'overview', 1: 'documentation', 3: 'general', 4: 'air-combat',
    5: 'ground-attack', 6: 'traffic', 7: 'carrier', 8: 'logistics',
    9: 'loadouts', 10: 'liveries', 11: 'weather', 12: 'zeus',
    13: 'ground-zones', 14: 'options', 15: 'kneeboard', 16: 'quickstart',
}


def settings_icon():
    # Use a vector gear so the button is independent of installed symbol fonts.
    svg = b"""<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 24 24">
      <g stroke="#9ddfff" stroke-width="1.8" stroke-linejoin="round" fill="none">
        <path d="M10 1.5h4l.5 2.7 1.3.55 2.3-1.55 2.7 2.7-1.55 2.3.55 1.3 2.7.5v4l-2.7.5-.55 1.3 1.55 2.3-2.7 2.7-2.3-1.55-1.3.55-.5 2.7h-4l-.5-2.7-1.3-.55-2.3 1.55-2.7-2.7 1.55-2.3-.55-1.3-2.7-.5v-4l2.7-.5.55-1.3-1.55-2.3 2.7-2.7 2.3 1.55 1.3-.55z"/>
        <circle cx="12" cy="12" r="3.5"/>
      </g></svg>"""
    gear = QPixmap()
    gear.loadFromData(svg, 'SVG')
    return QIcon(gear)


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
