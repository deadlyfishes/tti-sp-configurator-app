"""Desktop appearance. All resources work offline in both source and frozen builds."""
from PySide6.QtCore import QSize
from PySide6.QtGui import QColor, QFont, QFontDatabase, QIcon, QPalette, QPixmap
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


# Keys are stable workspace IDs. These glyphs are separate from unit artwork.
_NAV_PATHS = {
    16: 'M3 18l12-12 3 3L6 21z M12 9l3 3 M6 2v6M3 5h6 M19 13v6M16 16h6 M20 2v4M18 4h4',
    0: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
    1: 'M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5q-6-2-10 1v14',
    2: 'M10 9V4q2-5 4 0v5l8 5v2l-8-2v4l3 3v1l-5-1-5 1v-1l3-3v-4l-8 2v-2z',
    3: 'M2 7h4m5 0h11M2 17h11m5 0h4 M6 5h5v4H6z M13 15h5v4h-5z',
    4: 'M20 9a9 9 0 1 1-5-5 M17 12a5 5 0 1 1-5-5 M12 12l9-9',
    5: 'M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0 M12 1v6m0 10v6M1 12h6m10 0h6M12 12h.1',
    6: 'M2 6h4c6 0 6 12 12 12h4l-3-3m3 3-3 3M2 18h4q2 0 4-3m4-6q2-3 4-3h4l-3-3m3 3-3 3',
    7: 'M2 12h20l-5 6H6z M8 12V7h6v5M11 7V3 M3 21h17',
    8: 'M12 2l9 5v10l-9 5-9-5V7z M3 7l9 5 9-5M12 12v10M7.5 4.5l9 5',
    9: 'M2 7l10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5',
    10: 'M3 4h18v8H3z M12 17v-2h5v-3 M10 17h4v5h-4z',
    11: 'M7 19a5 5 0 0 1-1-10 7 7 0 0 1 13 2 4 4 0 0 1-1 8z',
    12: 'M3 5l7 7-7 7 M13 19h8',
    13: 'M2 5l7-3 6 3 7-3v17l-7 3-6-3-7 3z M9 2v17M15 5v17',
    15: 'M8 5H4v16h16V5h-4 M8 3h8v4H8z M8 11h8 M8 15h8 M8 18h4',
    14: 'M4 4h6v6H4z M14 7h7 M3 17l3 3 5-6 M14 17h7',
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


def decorate_navigation(view, order, normal='#a7bed4', selected='#7edbff'):
    view.nav_colors = normal, selected
    view.setIconSize(QSize(16, 16))
    for row, page in enumerate(order):
        icon = QIcon()
        for mode, color in ((QIcon.Normal, normal), (QIcon.Selected, selected)):
            svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" '
                   f'viewBox="0 0 24 24"><path d="{_NAV_PATHS[page]}" fill="none" '
                   f'stroke="{color}" stroke-width="1.8" stroke-linecap="round" '
                   'stroke-linejoin="round"/></svg>')
            if page in getattr(view, 'validation_pages', ()):
                svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24">'
                       '<circle cx="12" cy="12" r="11" fill="#ffbf54" stroke="#231a12"/>'
                       '<path d="M12 5V14 M12 16V19" stroke="#241b12" stroke-width="3"/></svg>')
            pixmap = QPixmap()
            if pixmap.loadFromData(svg.encode(), 'SVG'):
                icon.addPixmap(pixmap, mode)
        view.item(row).setIcon(icon)
