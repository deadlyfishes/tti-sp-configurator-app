"""Configurator window controls. Dialogs keep their platform title bars."""
import sys

from PySide6.QtCore import QEvent, QPoint, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QRadialGradient, QRegion
from PySide6.QtWidgets import QAbstractButton, QApplication, QHBoxLayout, QMainWindow, QWidget

if sys.platform == 'win32':
    import ctypes
    from ctypes import wintypes


class CaptionButton(QAbstractButton):
    def __init__(self, name, action):
        super().__init__()
        self.setFixedSize(36, 26)
        self.setAttribute(Qt.WA_Hover)
        self.setFocusPolicy(Qt.TabFocus)
        self.glow = QVariantAnimation(self)
        self.glow.setDuration(110)
        self.glow.setStartValue(0.)
        self.glow.setEndValue(1.)
        self.glow.valueChanged.connect(lambda _: self.update())
        self.set_label(name)
        self.clicked.connect(action)

    def set_label(self, name):
        self.setText(name)
        self.setToolTip(name)
        self.setAccessibleName(name)
        self.update()

    def enterEvent(self, event):
        super().enterEvent(event)
        self.glow.setDirection(QVariantAnimation.Forward)
        self.glow.start()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self.glow.setDirection(QVariantAnimation.Backward)
        self.glow.start()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(self.width()/2+.5, self.height()/2+.5)
        level = 1. if self.isDown() or self.hasFocus() else self.glow.currentValue()
        close = self.text() == 'Close'
        if level:
            tone = QColor('#ff5768' if close else '#82ceff')
            glow = QRadialGradient(0, 0, 17)
            tone.setAlpha(round(85*level))
            glow.setColorAt(0, tone)
            tone.setAlpha(0)
            glow.setColorAt(1, tone)
            p.fillRect(QRectF(-18,-13,36,26),glow)
            tone.setAlpha(round(level * (185 if close else 42) * (1.25 if self.isDown() else 1)))
            p.setBrush(tone)
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(QRectF(-15,-10,30,20),5,5)
            p.setBrush(Qt.NoBrush)
        ink = QColor('#ffffff' if level else '#c6d3e2')
        icon = QPainterPath()
        if self.text() == 'Minimize':
            icon.moveTo(-4,0)
            icon.lineTo(4,0)
        elif self.text() == 'Maximize':
            icon.addRoundedRect(QRectF(-4,-4,8,8),1,1)
        elif self.text() == 'Restore':
            icon.addRoundedRect(QRectF(-4,-2,6,6),1,1)
            icon.moveTo(-2,-3)
            icon.lineTo(-2,-4)
            icon.lineTo(4,-4)
            icon.lineTo(4,2)
            icon.lineTo(3,2)
        else:
            icon.moveTo(-4,-4)
            icon.lineTo(4,4)
            icon.moveTo(4,-4)
            icon.lineTo(-4,4)
        p.strokePath(icon.translated(0,1),QPen(QColor(0,6,15,105),1.8))
        p.strokePath(icon,QPen(ink,1.15,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))


class WindowControls(QWidget):
    """Only the three buttons overlay the content. There is no full-width widget."""
    def __init__(self, window):
        super().__init__(window)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 6, 0)
        layout.setSpacing(0)
        self.minimize = CaptionButton('Minimize', window.showMinimized)
        self.maximize = CaptionButton('Maximize', self.toggle_maximized)
        self.close_button = CaptionButton('Close', window.close)
        for button in (self.minimize, self.maximize, self.close_button):
            layout.addWidget(button)
        self.setFixedSize(layout.sizeHint())

    def toggle_maximized(self):
        window = self.window()
        if window.isMaximized():
            window.showNormal()
        else:
            window.showMaximized()

class ConfiguratorFrame(QMainWindow):
    """Keep window controls alive when unloading and rebuilding the central workspace."""
    window_controls = None
    native_corners = False

    def install_frame(self):
        # Edge sizing below uses Windows hit tests. Keep native resizing on other desktops.
        if QApplication.platformName() not in ('windows', 'offscreen'):
            return
        self.setWindowFlag(Qt.FramelessWindowHint)
        self.window_controls = WindowControls(self)
        if QApplication.platformName() == 'windows':
            # Retain Windows' resizable frame behavior without painting its caption.
            hwnd = wintypes.HWND(int(self.winId()))
            user = ctypes.windll.user32
            style = user.GetWindowLongW(hwnd, -16)  # GWL_STYLE
            user.SetWindowLongW(hwnd, -16, style | 0x00040000)  # WS_THICKFRAME
            # Let Windows 11 handle rounding, including snapped and maximized states.
            preference = ctypes.c_int(2)  # DWMWCP_ROUND
            self.native_corners = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 33, ctypes.byref(preference), ctypes.sizeof(preference)) == 0

    def update_corners(self):
        if not self.window_controls or self.native_corners:
            return
        if self.isMaximized() or self.isFullScreen():
            self.clearMask()
        elif not self.isMinimized():
            path = QPainterPath()
            path.addRoundedRect(QRectF(self.rect()), 9, 9)
            self.setMask(QRegion(path.toFillPolygon().toPolygon()))

    def position_controls(self):
        controls = self.window_controls
        if controls:
            controls.move(self.width() - controls.width(), 0)
            controls.raise_()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_corners()
        self.position_controls()

    def mouseDoubleClickEvent(self, event):
        pos = event.position()
        if event.button() == Qt.LeftButton and self.frame_hit(pos.x(), pos.y()) == 2:
            self.window_controls.toggle_maximized()
        else:
            super().mouseDoubleClickEvent(event)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange and self.window_controls:
            self.update_corners()
            self.window_controls.maximize.set_label('Restore' if self.isMaximized() else 'Maximize')

    def nativeEvent(self, kind, message):
        if sys.platform == 'win32' and kind == b'windows_generic_MSG':
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == 0x0084 and self.window_controls:  # WM_NCHITTEST
                # Screen coordinates are signed on monitors left of the primary display.
                pt = wintypes.POINT(ctypes.c_short(msg.lParam).value,
                                    ctypes.c_short(msg.lParam >> 16).value)
                if ctypes.windll.user32.ScreenToClient(wintypes.HWND(msg.hWnd), ctypes.byref(pt)):
                    scale = self.devicePixelRatioF()
                    hit = self.frame_hit(pt.x / scale, pt.y / scale)
                    if hit is not None:
                        return True, hit
        return super().nativeEvent(kind, message)

    def frame_hit(self, x, y):
        # Route drags, double-clicks, the system menu and sizing to Windows.
        if not self.isMaximized() and not self.isFullScreen():
            left, right = x < 5, x >= self.width()-5
            if y < 5:
                return 13 if left else 14 if right else 12  # HTTOPLEFT, HTTOPRIGHT, HTTOP
            if y >= self.height()-5:
                return 16 if left else 17 if right else 15  # bottom corners and edge
            if left or right:
                return 10 if left else 11  # HTLEFT, HTRIGHT
        controls = self.window_controls
        if controls and y < controls.height() and x < controls.x():
            bar = getattr(self, 'menu_bar', None)
            if bar and bar.isVisible() and bar.rect().contains(bar.mapFrom(self, QPoint(int(x), int(y)))):
                return None
            return 2  # HTCAPTION
        return None
