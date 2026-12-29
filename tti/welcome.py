"""Play the intro once, then share the editor’s photo rotation."""
from PySide6.QtCore import Qt, QTimer, QUrl, QSize, QRect, QRectF, QVariantAnimation, QEasingCurve
from PySide6.QtGui import (QColor, QFont, QFontMetricsF, QIcon, QImage, QLinearGradient,
                           QPainter, QPen, QPixmap, QRegion)
from PySide6.QtWidgets import (QWidget, QPushButton, QLabel, QHBoxLayout, QVBoxLayout,
                               QStyle, QStyleOptionButton, QStylePainter, QSizePolicy, QBoxLayout)
from tti.core import ROOT
from tti.flightdeck import PhotoStrip
from tti.appearance import shadow

MEDIA = ROOT / 'assets' / 'intro'
MISSIONS = 'https://throughtheinferno.com/single-player-missions/'
ICONS = {
    'download': 'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
    'folder': 'M2 16V5q0-1 1-1h6l3 3h7q1 0 1 1v2M2 19l3-9h17l-3 9Z',
    'openFolder': ('M1 6a2 2 0 0 1 2-2h5c1.6 0 2 2.4 4 2.4h7q2 0 2 2v.4H6q-2 0-2.6 2.4L1 18Z'
                   'M2 20l3-8.4q.4-1.1 1.6-1.1h15.6q1.7 0 1.1 1.8l-2.4 6.6q-.4 1.1-2 1.1Z'),
    'pause': 'M8 5v14M16 5v14',
    'play': 'M6 4l13 8-13 8Z',
    'replay': 'M3 4v6h6M3 10a9 9 0 1 1 1 7',
    'community': 'M3 4h18v13H10l-6 4v-4H3ZM8 10h1m3 0h1m3 0h1',
    'web': 'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM3 12h18M12 3q-8 9 0 18 8-9 0-18',
    'heart': 'M12 21 4 13C-3 5 7 0 12 7c5-7 15-2 8 6Z',
}


def symbol(name, color='#eeeef1'):
    pix = QPixmap()
    ink = f'fill="{color}"' if name == 'openFolder' else f'stroke="{color}" fill="none"'
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24">'
           f'<path d="{ICONS[name]}" {ink} stroke-width="{3 if name=="pause" else 1.8}" '
           'stroke-linecap="round" stroke-linejoin="round"/></svg>')
    pix.loadFromData(svg.encode(), 'SVG')
    return QIcon(pix)


class OpenMissionButton(QPushButton):
    """The same file picker from the sidebar and welcome screen."""
    def __init__(self, action, *, sidebar=False):
        super().__init__(objectName='primary' if sidebar else 'openMiz')
        self.sidebar = sidebar
        self.classic = False
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip('Open a TTI mission (.miz)  •  Ctrl+O')
        self.clicked.connect(action)
        shadow(self, 12 if sidebar else 21, 3 if sidebar else 6)
        self.pressed.connect(lambda: self.graphicsEffect().setOffset(0, 2))
        self.released.connect(lambda: self.graphicsEffect().setOffset(0, 3 if sidebar else 6))

    def set_classic(self, classic):
        self.classic = classic
        if self.sidebar:
            self.setText('Open Mission' if classic else 'Open Mission…')
            self.setIcon(symbol('openFolder', '#ffc05a') if classic else QIcon())
        else:
            self.setText('Open Mission' if classic else 'OPEN MIZ')
            self.setIcon(symbol('openFolder' if classic else 'folder', '#221807'))
            self.setIconSize(QSize(21, 21))
            self.setFixedSize(QSize(226, 64) if classic else QSize(202, 50))
            self.graphicsEffect().setColor(QColor(0, 2, 8, 192))
            self.graphicsEffect().setEnabled(classic)
        self.update()

    def paintEvent(self, event):
        if not self.classic:
            return super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        hover, down = self.underMouse(), self.isDown()
        focus = self.hasFocus() and self.window().testAttribute(Qt.WA_KeyboardFocusChange)
        font = self.font()
        font.setBold(True)
        if self.sidebar:
            rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
            if down:
                p.translate(0, 1)
            p.setPen(QPen(QColor('#fff1c9'), 2) if focus else Qt.NoPen)
            p.setBrush(QColor('#14283b' if down else '#304962' if hover else '#1c334c'))
            p.drawRoundedRect(rect, rect.height()/2, rect.height()/2)
            self.icon().paint(p, QRect(15, self.height()//2-9, 18, 18))
            font.setPixelSize(14)
            font.setLetterSpacing(QFont.AbsoluteSpacing, -.3)
            p.setFont(font)
            p.setPen(QColor('#f3f7fe'))
            p.drawText(self.rect().adjusted(43, 0, -62, 0), Qt.AlignVCenter, self.text())
            font.setWeight(QFont.Medium)
            font.setPixelSize(12)
            font.setLetterSpacing(QFont.AbsoluteSpacing, 0)
            p.setFont(font)
            p.setPen(QColor('#e2ecf5' if hover else '#adbed2'))
            p.drawText(self.rect().adjusted(0, 0, -22, 0), Qt.AlignVCenter | Qt.AlignRight, 'Ctrl+O')
            return

        rect = QRectF(self.rect()).adjusted(5, 5, -5, -7)
        rect.translate(0, 2 if down else -1 if hover else 0)
        if focus:
            p.setPen(QPen(QColor('#f2faff'), 2))
            p.drawRoundedRect(rect.adjusted(-4, -4, 4, 4), 30, 30)
        fill = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        fill.setColorAt(0, QColor('#eda123' if down else '#ffda7e' if hover else '#ffca61'))
        fill.setColorAt(1, QColor('#eba02b' if down else '#ffb93e' if hover else '#ffab28'))
        p.setBrush(fill)
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(rect, rect.height()/2, rect.height()/2)
        font.setLetterSpacing(QFont.AbsoluteSpacing, -.35)
        font.setPixelSize(17)
        x = round((self.width() - QFontMetricsF(font).horizontalAdvance(self.text()) - 32)/2)
        self.icon().paint(p, QRect(x, int(rect.center().y())-11, 22, 22))
        p.setFont(font)
        p.setPen(QColor('#221807'))
        p.drawText(rect.adjusted(x+32-rect.left(), 0, 0, 0), Qt.AlignVCenter, self.text())


class MissionDownload(QPushButton):
    def __init__(self, deck):
        super().__init__(symbol('download', '#a5e5ff'), 'TTI SP Missions', objectName='missions')
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(f'Download {self.text()}\n{MISSIONS}')
        self.clicked.connect(lambda: deck.open_link(MISSIONS))

    def minimumSizeHint(self):
        # Allow the footer to shrink to the icon on small screens.
        return QSize(self.iconSize().width() + 26, self.sizeHint().height())

    def paintEvent(self, event):
        # Only change the painted label so layout and accessibility stay stable.
        option = QStyleOptionButton()
        self.initStyleOption(option)
        metrics = option.fontMetrics
        space = self.width() - self.sizeHint().width() + metrics.horizontalAdvance(self.text())
        option.text = next((s for s in (self.text(), 'SP Missions', 'Missions')
                            if metrics.horizontalAdvance(s) <= space), '')
        QStylePainter(self).drawControl(QStyle.CE_PushButton, option)


class Welcome(QWidget):
    def __init__(self, window):
        super().__init__()
        self.setObjectName('welcome')
        self.setAttribute(Qt.WA_OpaquePaintEvent)
        self.setStyleSheet("""
            #welcome QLabel {background:transparent;}
            #welcome QPushButton {background:transparent;color:#eeeef1;font-size:13px;
                font-weight:600;padding:9px 7px;border:1px solid transparent;border-radius:6px;}
            #welcome QPushButton:hover,#welcome QPushButton:focus {background:rgba(255,255,255,27);color:white;border-color:#bb8c52;}
            #welcome QPushButton#missions {color:#a5e5ff; border-color:#397ea5; background:#143954;}
            #welcome QPushButton#missions:hover,#welcome QPushButton#missions:focus {background:#205578; border-color:#89d9ff;}
            #welcome QPushButton#motion {border:1px solid #827977;border-radius:19px;padding:0;}
            #welcome QPushButton#motion:hover,#welcome QPushButton#motion:focus {border-color:#ffb443;}
            #welcome QPushButton#openMiz {background:#ffad24;color:#17110a;font-weight:700;
                letter-spacing:1px;font-size:15px;border-radius:25px;padding:0 27px;}
            #welcome QPushButton#openMiz:hover,#welcome QPushButton#openMiz:focus {background:#ffc758;border-color:#fff2c5;}
            #welcome QPushButton#openMiz:pressed {background:#e89714;}
        """)
        self.original_style = self.styleSheet()
        self.poster = QImage(str(MEDIA / 'tti.jpg'))
        self.frame = QImage()
        self.player = None
        self.sink = None
        self.finished = False
        self.deck = window.deck
        self.dissolve = QVariantAnimation(self)
        self.dissolve.setDuration(1500)
        self.dissolve.setStartValue(1.)
        self.dissolve.setEndValue(0.)
        self.dissolve.setEasingCurve(QEasingCurve.InOutSine)
        self.dissolve.valueChanged.connect(lambda _: self.update())
        self.dissolve.finished.connect(self.show_photos)
        self.autoplay = QTimer(self, singleShot=True, interval=100)
        self.autoplay.timeout.connect(self.play)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 18, 32, 30)
        top, bottom = QHBoxLayout(), QHBoxLayout()
        layout.addLayout(top)
        layout.addStretch()
        self.photos = PhotoStrip((source.text(), source.click) for source in self.deck.buttons)
        self.photos.hide()
        self.photo_buttons, self.credit = self.photos.buttons, self.photos.caption
        layout.addWidget(self.photos)
        self.deck.changed.connect(self.sync_photos)
        self.deck.fade.valueChanged.connect(self.repaint_photo)
        self.community_bar = QWidget()
        self.community_bar.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.community_bar.setLayout(bottom)
        bottom.setContentsMargins(0, 0, 0, 0)
        self.bottom = QHBoxLayout()
        self.bottom.addWidget(self.community_bar, 1)
        layout.addLayout(self.bottom)
        self.caption = caption = QLabel('TTI MISSION CONFIGURATOR')
        caption.setStyleSheet('font-weight:700; font-size:13px; letter-spacing:1.1px;')
        top.addWidget(caption)
        top.addStretch()
        self.pending = QLabel()
        self.pending.setStyleSheet('color:#ffcd7c; font-size:13px; font-weight:600;')
        top.addWidget(self.pending)

        def button(row, name, label, action, style=''):
            widget = QPushButton(label, objectName=style)
            widget.setCursor(Qt.PointingHandCursor)
            widget.setIcon(symbol(name))
            widget.setIconSize(QSize(17, 17))
            widget.clicked.connect(action)
            row.addWidget(widget)
            return widget

        deck = window.deck
        self.motion = button(bottom, 'pause', '', self.toggle, 'motion')
        self.motion.setFixedSize(38, 38)
        self.set_control('pause')
        bottom.addStretch()
        for name, link in zip(('community', 'web'), deck.links):
            button(bottom, name, link.text(), link.click)
        self.support = button(bottom, 'heart', deck.support.text(), deck.support.click)
        self.download = MissionDownload(deck)
        bottom.addWidget(self.download)
        self.open_miz = OpenMissionButton(self.choose_mission)
        self.bottom.addWidget(self.open_miz, 0, Qt.AlignRight)

    def resizeEvent(self, event):
        self.fit_footer()
        super().resizeEvent(event)

    def fit_footer(self):
        # Give Open Mission its own row before any community links get clipped.
        needed = self.community_bar.sizeHint().width() + self.bottom.spacing() + self.open_miz.width()
        self.bottom.setDirection(QBoxLayout.TopToBottom if self.layout().contentsRect().width() < needed
                                 else QBoxLayout.LeftToRight)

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
        if not self.deck.settings.value('startup/intro', True, type=bool):
            self.set_control('replay')
            self.show_photos()
        elif self.finished:
            self.show_photos()
        elif self.player is None:
            self.autoplay.start()

    def hideEvent(self, event):
        self.autoplay.stop()
        self.release()
        super().hideEvent(event)

    def release(self, fade=False):
        self.autoplay.stop()
        self.dissolve.stop()
        self.finished = True
        if self.player is not None:
            self.sink.videoFrameChanged.disconnect(self.present)
            self.player.mediaStatusChanged.disconnect(self.status)
            self.player.stop()
            self.player.setSource(QUrl())
            self.player.deleteLater()
            self.player = self.sink = None
        self.set_control('replay')
        if fade and self.isVisible() and not self.frame.isNull():
            self.dissolve.start()
        else:
            self.frame = QImage()
        self.update()

    def repaint_photo(self, _):
        if self.finished and self.isVisible():
            self.update()

    def sync_photos(self):
        for button, source in zip(self.photo_buttons, self.deck.buttons):
            button.setText(source.text())
            button.setVisible(not source.isHidden())
        self.credit.setVisible(not self.deck.caption.isHidden())
        self.credit.setText(self.deck.caption.text())
        self.credit.setToolTip(self.deck.caption.toolTip())
        self.update()

    def show_photos(self):
        self.frame = QImage()
        self.finished = True
        self.sync_photos()
        self.photos.show()
        if self.deck.mode == 'Rotate' and self.deck.wallpaper.isNull() and not self.deck.timer.isActive():
            self.deck.timer.start()

    def fallback(self):
        self.release()
        self.motion.hide()
        self.show_photos()

    def play(self):
        if not self.isVisible() or self.player is not None:
            return
        self.dissolve.stop()
        self.deck.timer.stop()
        self.deck.fade.stop()
        self.photos.hide()
        self.frame = QImage()
        video = MEDIA / 'tti.mp4'
        try:
            from PySide6.QtMultimedia import QMediaPlayer, QVideoSink
        except ImportError:
            return self.fallback()
        if not video.is_file():
            return self.fallback()
        self.finished = False
        self.set_control('pause')
        self.player = QMediaPlayer(self)
        if not self.player.isAvailable():
            self.player.deleteLater()
            self.player = None
            return self.fallback()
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
        if status == state.InvalidMedia:
            self.fallback()
        elif status == state.EndOfMedia:
            self.release(fade=True)
            if self.frame.isNull():
                self.show_photos()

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
        if self.finished:
            self.deck.draw_background(p, self.rect())
            if self.frame.isNull():
                return
            p.setOpacity(self.dissolve.currentValue())
        image = self.poster if self.frame.isNull() else self.frame
        if not image.isNull():
            # Preserve the left-aligned title even on narrow windows.
            width = min(self.width(), round(self.height() * 2.5))
            bounds = QRect(0, 0, width, round(width * image.height() / image.width()))
            bounds.moveCenter(self.rect().center())
            # Fade the letterbox bars with the title, without dimming the photo twice.
            p.setClipRegion(QRegion(self.rect()).subtracted(QRegion(bounds)))
            p.fillRect(self.rect(), QColor('#09090c'))
            p.setClipping(False)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawImage(bounds, image)
        else:
            p.fillRect(self.rect(), QColor('#09090c'))
        shade = QLinearGradient(0, 0, 0, self.height())
        for stop, alpha in ((0,235),(.13,130),(.27,0),(.71,0),(.9,136),(1,247)):
            shade.setColorAt(stop, QColor(5, 6, 10, alpha))
        p.fillRect(self.rect(), shade)
        p.end()
