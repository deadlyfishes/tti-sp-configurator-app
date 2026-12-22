"""Pre-mission home. The editor and its wallpaper rotation stay independent."""
from PySide6.QtCore import Qt, QTimer, QUrl, QSize, QRect
from PySide6.QtGui import QColor, QIcon, QImage, QLinearGradient, QPainter, QPixmap, QShortcut
from PySide6.QtWidgets import QWidget, QPushButton, QLabel, QHBoxLayout, QVBoxLayout
from tti.compatibility import VERSION
from tti.core import ROOT

MEDIA = ROOT / 'assets' / 'intro'
MISSIONS = 'https://throughtheinferno.com/single-player-missions/'
ICONS = {
    'download': 'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
    'guide': 'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',
    'update': 'M4 10a8 8 0 0 1 14-3l2 2m0-6v6h-6M20 14a8 8 0 0 1-14 3l-2-2m0 6v-6h6',
    'folder': 'M2 16V5q0-1 1-1h6l3 3h7q1 0 1 1v2M2 19l3-9h17l-3 9Z',
    'pause': 'M8 5v14M16 5v14',
    'play': 'M6 4l13 8-13 8Z',
    'replay': 'M3 4v6h6M3 10a9 9 0 1 1 1 7',
    'community': 'M3 4h18v13H10l-6 4v-4H3ZM8 10h1m3 0h1m3 0h1',
    'web': 'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM3 12h18M12 3q-8 9 0 18 8-9 0-18',
    'heart': 'M12 21 4 13C-3 5 7 0 12 7c5-7 15-2 8 6Z',
}


def symbol(name, color='#eeeef1'):
    pix = QPixmap()
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24">'
           f'<path d="{ICONS[name]}" stroke="{color}" stroke-width="{3 if name=="pause" else 1.8}" '
           'stroke-linecap="round" stroke-linejoin="round" fill="none"/></svg>')
    pix.loadFromData(svg.encode(), 'SVG')
    return QIcon(pix)


class Welcome(QWidget):
    def __init__(self, window):
        super().__init__()
        self.setObjectName('welcome')
        self.setAttribute(Qt.WA_OpaquePaintEvent)
        self.setStyleSheet("""
            #welcome QLabel {background:transparent;}
            #welcome QPushButton {background:transparent;color:#eeeef1;font-size:13px;
                font-weight:600;padding:9px 10px;border:1px solid transparent;border-radius:6px;}
            #welcome QPushButton:hover,#welcome QPushButton:focus {background:rgba(255,255,255,27);color:white;border-color:#bb8c52;}
            #welcome QPushButton#motion {border:1px solid #827977;border-radius:19px;padding:0;}
            #welcome QPushButton#motion:hover,#welcome QPushButton#motion:focus {border-color:#ffb443;}
            #welcome QPushButton#openMiz {background:#ffad24;color:#17110a;font-weight:700;
                letter-spacing:1px;font-size:15px;border-radius:25px;padding:0 27px;}
            #welcome QPushButton#openMiz:hover,#welcome QPushButton#openMiz:focus {background:#ffc758;border-color:#fff2c5;}
            #welcome QPushButton#openMiz:pressed {background:#e89714;}
        """)
        self.poster = QImage(str(MEDIA / 'tti.jpg'))
        self.frame = QImage()
        self.player = None
        self.sink = None
        self.finished = False
        self.autoplay = QTimer(self, singleShot=True, interval=100)
        self.autoplay.timeout.connect(self.play)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 18, 32, 30)
        top, bottom = QHBoxLayout(), QHBoxLayout()
        layout.addLayout(top)
        layout.addStretch()
        layout.addLayout(bottom)
        self.brand = QLabel()
        self.brand.setAccessibleName('Through The Inferno')
        self.brand.setPixmap(QPixmap(str(ROOT / 'assets/brand/jet.webp')).scaledToWidth(114, Qt.SmoothTransformation))
        top.addWidget(self.brand)
        top.addSpacing(10)
        caption = QLabel('MISSION CONFIGURATOR')
        caption.setStyleSheet('font-weight:700; font-size:13px; letter-spacing:1.1px;')
        top.addWidget(caption)
        version = QLabel('v' + VERSION)
        version.setStyleSheet('color:#ffbd59; font-size:12px;')
        top.addWidget(version)
        top.addStretch()

        def button(row, name, label, action, style=''):
            widget = QPushButton(label, objectName=style)
            widget.setCursor(Qt.PointingHandCursor)
            widget.setIcon(symbol(name, '#17110a' if style == 'openMiz' else '#eeeef1'))
            widget.setIconSize(QSize(21, 21) if style == 'openMiz' else QSize(17, 17))
            widget.clicked.connect(action)
            row.addWidget(widget)
            return widget

        deck = window.deck
        self.download = button(top, 'download', 'Download missions', lambda: deck.open_link(MISSIONS))
        self.help = button(top, 'guide', 'Documentation', lambda: window.nav.setCurrentRow(1))
        button(top, 'update', 'Check for updates', window.updates)
        self.motion = button(bottom, 'pause', '', self.toggle, 'motion')
        self.motion.setFixedSize(38, 38)
        self.set_control('pause')
        bottom.addSpacing(12)
        for name, link in zip(('community', 'web'), deck.links):
            button(bottom, name, link.text(), link.click)
        button(bottom, 'heart', deck.support.text(), deck.support.click)
        bottom.addStretch()
        self.open_miz = button(bottom, 'folder', 'OPEN MIZ', self.choose_mission, 'openMiz')
        self.open_miz.setFixedSize(202, 50)
        self.open_miz.setToolTip('Open a TTI mission (.miz)')
        self.open_shortcut = QShortcut('Ctrl+O', self)
        self.open_shortcut.activated.connect(self.choose_mission)

    def choose_mission(self):
        playing = self.player is not None and self.player.isPlaying()
        if playing:
            self.player.pause()
        self.window().open()
        if playing and self.player is not None and self.isVisible():
            self.player.play()

    def set_control(self, name):
        self.motion.setIcon(symbol(name))
        title = {'pause':'Pause video', 'play':'Resume video', 'replay':'Replay video'}[name]
        self.motion.setToolTip(title)
        self.motion.setAccessibleName(title)

    def showEvent(self, event):
        super().showEvent(event)
        self.open_miz.setFocus()
        if not self.finished and self.player is None:
            self.autoplay.start()

    def hideEvent(self, event):
        self.autoplay.stop()
        if self.player is not None:
            self.release()
        super().hideEvent(event)

    def release(self):
        self.finished = True
        if self.player is not None:
            self.sink.videoFrameChanged.disconnect(self.present)
            self.player.mediaStatusChanged.disconnect(self.status)
            self.player.stop()
            self.player.setSource(QUrl())
            self.player.deleteLater()
            self.player = self.sink = None
        self.frame = QImage()
        self.set_control('replay')
        self.update()

    def play(self):
        if not self.isVisible():
            return
        video = MEDIA / 'tti.mp4'
        try:
            from PySide6.QtMultimedia import QMediaPlayer, QVideoSink
        except ImportError:
            self.motion.hide()
            return
        if not video.is_file():
            self.motion.hide()
            return
        self.finished = False
        self.set_control('pause')
        self.player = QMediaPlayer(self)
        if not self.player.isAvailable():
            self.player.deleteLater()
            self.player = None
            self.motion.hide()
            return
        self.sink = QVideoSink(self.player)
        self.sink.videoFrameChanged.connect(self.present)
        self.player.mediaStatusChanged.connect(self.status, Qt.QueuedConnection)
        self.player.setVideoSink(self.sink)
        self.player.setSource(QUrl.fromLocalFile(str(video)))
        if self.player:
            self.player.play()

    def status(self, status):
        if self.player is None or self.sender() != self.player:
            return
        state = self.player.MediaStatus
        if status in (state.InvalidMedia, state.EndOfMedia):
            self.release()
            if status == state.InvalidMedia:
                self.motion.hide()

    def toggle(self):
        if self.player is None:
            self.autoplay.stop()
            self.play()
        elif self.player.isPlaying():
            self.player.pause()
            self.set_control('play')
        else:
            self.player.play()
            self.set_control('pause')

    def present(self, frame):
        if self.player is not None and self.sender() == self.sink and frame.isValid():
            image = frame.toImage()
            if not image.isNull():
                self.frame = image
                self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor('#09090c'))
        image = self.poster if self.frame.isNull() else self.frame
        if not image.isNull():
            # Preserve the left-aligned title even on narrow windows.
            width = min(self.width(), round(self.height() * 2.5))
            bounds = QRect(0, 0, width, round(width * image.height() / image.width()))
            bounds.moveCenter(self.rect().center())
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawImage(bounds, image)
        shade = QLinearGradient(0, 0, 0, self.height())
        for stop, alpha in ((0,235),(.13,130),(.27,0),(.71,0),(.9,136),(1,247)):
            shade.setColorAt(stop, QColor(5, 6, 10, alpha))
        p.fillRect(self.rect(), shade)
        p.end()
