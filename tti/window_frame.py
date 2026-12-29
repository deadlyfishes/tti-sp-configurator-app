"""Configurator window controls. Dialogs keep their platform title bars."""
import sys

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QApplication, QHBoxLayout, QMainWindow, QWidget

if sys.platform == 'win32':
    import ctypes
    from ctypes import wintypes


class CaptionButton(QAbstractButton):
    def __init__(self, name, action):
        super().__init__()
        self.setFixedSize(46, 32)
        self.setAttribute(Qt.WA_Hover)
        self.setFocusPolicy(Qt.TabFocus)
        self.set_label(name)
        self.clicked.connect(action)

    def set_label(self, name):
        self.setText(name)
        self.setToolTip(name)
        self.setAccessibleName(name)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        hover = self.underMouse() or self.hasFocus()
        if hover or self.isDown():
            if self.text() == 'Close':
                p.fillRect(self.rect(), QColor('#b3162a' if self.isDown() else '#d72a40'))
            else:
                p.fillRect(self.rect(), QColor(255, 255, 255, 48 if self.isDown() else 28))
        p.setPen(QPen(QColor('#ffffff' if hover else '#d6e1ee'), 1.25))
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(self.rect().center().x()+.5, self.rect().center().y()+.5)
        if self.text() == 'Minimize':
            p.drawLine(-5, 0, 5, 0)
        elif self.text() == 'Maximize':
            p.drawRoundedRect(QRectF(-5, -5, 10, 10), 1, 1)
        elif self.text() == 'Restore':
            p.drawRoundedRect(QRectF(-5, -3, 8, 8), 1, 1)
            p.drawPolyline([QPointF(-3,-4), QPointF(-3,-5), QPointF(5,-5), QPointF(5,3), QPointF(4,3)])
        else:
            p.drawLine(-5, -5, 5, 5)
            p.drawLine(5, -5, -5, 5)


class WindowControls(QWidget):
    """Only the three buttons overlay the content. There is no full-width widget."""
    def __init__(self, window):
        super().__init__(window)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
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

    def position_controls(self):
        controls = self.window_controls
        if controls:
            controls.move(self.width() - controls.width(), 0)
            controls.raise_()

    def resizeEvent(self, event):
        super().resizeEvent(event)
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
            return 2  # HTCAPTION
        return None
