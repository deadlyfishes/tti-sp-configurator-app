"""Configurator window controls. Dialogs keep their platform title bars."""
import sys

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QApplication, QHBoxLayout, QLabel, QMainWindow, QWidget

from tti.compatibility import VERSION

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


class TitleBar(QWidget):
    def __init__(self, window):
        super().__init__(window, objectName='titleBar')
        self.setAttribute(Qt.WA_StyledBackground)
        self.setFixedHeight(32)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 0, 0)
        layout.setSpacing(0)
        mark = QLabel()
        mark.setPixmap(window.windowIcon().pixmap(18, 18))
        layout.addWidget(mark)
        layout.addSpacing(9)
        layout.addWidget(QLabel('TTI MISSION CONFIGURATOR'))
        layout.addSpacing(9)
        layout.addWidget(QLabel('v' + VERSION, objectName='version'))
        layout.addStretch()
        self.minimize = CaptionButton('Minimize', window.showMinimized)
        self.maximize = CaptionButton('Maximize', self.toggle_maximized)
        self.close_button = CaptionButton('Close', window.close)
        for button in (self.minimize, self.maximize, self.close_button):
            layout.addWidget(button)

    def set_theme(self, theme):
        self.setStyleSheet(f"""
            #titleBar {{background:{theme.base};border-bottom:1px solid {theme.panel};}}
            #titleBar QLabel {{background:transparent;color:#e1eaf5;font-size:12px;
                              font-weight:700;letter-spacing:0.8px;}}
            #titleBar QLabel#version {{color:{theme.secondary};font-weight:500;letter-spacing:0;}}
        """)

    def toggle_maximized(self):
        window = self.window()
        if window.isMaximized():
            window.showNormal()
        else:
            window.showMaximized()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.toggle_maximized()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.window().windowHandle().startSystemMove()


class ConfiguratorFrame(QMainWindow):
    """Keep the title bar alive when unloading and rebuilding the central workspace."""
    def install_frame(self):
        # Edge sizing below uses Windows hit tests. Keep native resizing on other desktops.
        if QApplication.platformName() not in ('windows', 'offscreen'):
            return
        self.setWindowFlag(Qt.FramelessWindowHint)
        self.title_bar = TitleBar(self)
        self.setMenuWidget(self.title_bar)
        if QApplication.platformName() == 'windows':
            # Retain Windows' resizable frame behavior without painting its caption.
            hwnd = wintypes.HWND(int(self.winId()))
            user = ctypes.windll.user32
            style = user.GetWindowLongW(hwnd, -16)  # GWL_STYLE
            user.SetWindowLongW(hwnd, -16, style | 0x00040000)  # WS_THICKFRAME

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange and hasattr(self, 'title_bar'):
            self.title_bar.maximize.set_label('Restore' if self.isMaximized() else 'Maximize')

    def nativeEvent(self, kind, message):
        if sys.platform == 'win32' and kind == b'windows_generic_MSG':
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == 0x0084 and hasattr(self, 'title_bar'):  # WM_NCHITTEST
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
        if y < self.title_bar.height() and x < self.title_bar.minimize.x():
            return 2  # HTCAPTION
        return None
