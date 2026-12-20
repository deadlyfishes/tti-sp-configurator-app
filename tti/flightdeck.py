"""Offline aircraft backgrounds. Images and credits are independent of mission data."""
from PySide6.QtCore import QUrl, Qt, QSettings, QTimer, QVariantAnimation
from PySide6.QtGui import QDesktopServices, QColor, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import QMessageBox, QWidget, QHBoxLayout, QPushButton, QLabel
from tti.core import ROOT

PHOTOS = (
    ('FA-18.jpg', 'USN', 'F/A-18 Hornet', 'PH3 Jayme Pastoric'),
    ('F-16.jpg', 'USAF', 'F-16 Fighting Falcon', 'MSgt Benjamin Bloker'),
    ('F-14.jpg', 'USN', 'F-14A Tomcat', 'Cdr. David Baranek'),
    ('F-15.jpg', 'USAF', 'F-15 Eagle', 'SSgt Jeffrey Allen'),
    ('dcs-apache.webp', 'DCS World', 'AH-64D Apache', 'deadlyfishes'),
    ('dcs-viper.webp', 'DCS World', 'F-16C Viper', 'deadlyfishes'),
    ('dcs-warthog.webp', 'DCS World', 'A-10 Thunderbolt II', 'deadlyfishes'),
    ('dcs-overlook.webp', 'DCS World', 'City overlook', 'deadlyfishes'),
    ('dcs-kabul.webp', 'DCS World', 'A-10 over Kabul', 'deadlyfishes'),
)


class FlightDeck(QWidget):
    def __init__(self, settings=None):
        super().__init__()
        self.settings = settings or QSettings('Through The Inferno', 'Mission Configurator')
        self.index = self.settings.value('photo', 0, type=int) % len(PHOTOS)
        self.mode = self.settings.value('background', 'Rotate')
        self.images = []
        for key, *_ in PHOTOS:
            self.images.append(QPixmap(str(ROOT / 'assets' / 'wallpapers' / key)))
        self.timer = QTimer(self, interval=45000)
        self.timer.timeout.connect(self.advance)
        self.fade = QVariantAnimation(self)
        self.fade.setDuration(850)
        self.fade.setStartValue(0.)
        self.fade.setEndValue(1.)
        self.fade.valueChanged.connect(lambda _: self.update())
        self.previous = self.index
        self.editing = False
        self.controls = QWidget()
        bar = QHBoxLayout(self.controls)
        bar.setContentsMargins(0, 4, 0, 0)
        self.caption = QLabel()
        self.caption.setMinimumWidth(0)
        self.caption.setObjectName('credit')
        for title, callback in [('Previous', lambda: self.advance(-1)), ('Next', self.advance),
                                ('Pause', self.toggle), ('Hide photos', self.hide_photos)]:
            button = QPushButton(title)
            button.setObjectName('photoControl')
            button.clicked.connect(lambda _, fn=callback: fn())
            bar.addWidget(button)
        self.buttons = self.controls.findChildren(QPushButton)
        bar.addWidget(self.caption, 1)
        bar.addSpacing(10)
        self.links = []
        for text, url in [('Join Discord', 'https://discord.gg/throughtheinferno'),
                          ('TTI Website', 'https://throughtheinferno.com/')]:
            link = QPushButton(text)
            link.setObjectName('photoControl')
            link.setToolTip(url)
            link.clicked.connect(lambda _, target=url: self.open_link(target))
            bar.addWidget(link)
            self.links.append(link)
        self.support=QPushButton('Support this project',objectName='photoControl')
        self.support.clicked.connect(self.show_support)
        bar.addWidget(self.support)
        self.sync()

    def show_support(self):
        box=QMessageBox(self)
        box.setWindowTitle('Support this project')
        box.setText('<h3>Support Through The Inferno</h3>')
        url='https://www.patreon.com/throughtheinferno'
        kofi_url='https://ko-fi.com/throughtheinferno'
        box.setInformativeText('Thank you for supporting TTI development.')
        for label in box.findChildren(QLabel):
            label.setMinimumWidth(370)
        patreon=box.addButton('Patreon (monthly donation support)',QMessageBox.ActionRole)
        kofi=box.addButton('Ko-fi (one-time support donation)',QMessageBox.ActionRole)
        kofi.setToolTip(kofi_url)
        patreon.setToolTip(url)
        box.addButton(QMessageBox.Close)
        box.exec()
        if box.clickedButton()==patreon:
            self.open_link(url)
        elif box.clickedButton()==kofi:
            self.open_link(kofi_url)

    def open_link(self, target):
        if not QDesktopServices.openUrl(QUrl(target)):
            QMessageBox.warning(self, 'Unable to open browser', target)

    def sync(self):
        active = self.mode != 'Off'
        if self.mode == 'Rotate':
            self.timer.start()
        else:
            self.timer.stop()
        _, source, subject, author = PHOTOS[self.index]
        self.caption.setText(f'{source}    /    {subject}     •     {author}' if active else '')
        for b in self.buttons[:3]:
            b.setVisible(active)
        self.buttons[2].setText('Pause' if self.mode == 'Rotate' else 'Resume')
        self.buttons[3].setText('Hide photos' if active else 'Show photos')
        self.update()

    def advance(self, step=1):
        self.fade.stop()
        self.previous = self.index
        self.index = (self.index + step) % len(PHOTOS)
        if self.mode == 'Paused':
            self.settings.setValue('photo', self.index)
        self.sync()
        if self.isVisible():
            self.fade.start()

    def toggle(self):
        self.set_mode('Paused' if self.mode == 'Rotate' else 'Rotate')

    def hide_photos(self):
        self.set_mode('Rotate' if self.mode == 'Off' else 'Off')

    def set_mode(self, mode):
        self.fade.stop()
        self.mode = mode
        self.settings.setValue('background', mode)
        self.settings.setValue('photo', self.index)
        self.sync()

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor('#0c1725'))
        if self.mode == 'Off':
            return
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        def draw(i):
            image = self.images[i]
            if image.isNull():
                return
            area = self.rect().adjusted(220, 0, 0, 0)
            # Frame the simulator captures above the telemetry strip and below HUD text.
            source = image.rect()
            if PHOTOS[i][0] == 'dcs-apache.webp':
                source.adjust(0, 0, 0, -26)
            elif PHOTOS[i][0] == 'dcs-warthog.webp':
                source.adjust(0, 34, 0, 0)
            size = source.size().scaled(area.size(), Qt.KeepAspectRatioByExpanding)
            rect = image.rect()
            rect.setSize(size)
            rect.moveCenter(area.center())
            p.drawPixmap(rect, image, source)
        if self.fade.state() == QVariantAnimation.Running:
            draw(self.previous)
            p.setOpacity(self.fade.currentValue())
        draw(self.index)
        p.setOpacity(1.)
        shade = QLinearGradient(0, 0, 0, self.height())
        for pos, opacity in [(0, 215), (.42, 85), (.7, 170), (1, 248)]:
            shade.setColorAt(pos, QColor(4, 15, 30, 210 if self.editing else opacity))
        p.fillRect(self.rect(), shade)
        edge = QLinearGradient(220, 0, self.width() * .73, 0)
        edge.setColorAt(0, QColor(5, 16, 30, 185))
        edge.setColorAt(1, Qt.transparent)
        p.fillRect(self.rect(), edge)

THEME = """
QWidget {background:transparent;color:#eef5fe;font-family:"Segoe UI", "Inter", "Arial";font-size:14px;}
QMainWindow,QDialog,QMessageBox,QMenu,QToolTip,QComboBox QAbstractItemView,QStatusBar {background:#101d2c;}
QFrame#rail {background:#0a1523;border-right:1px solid #344558;}
QFrame#panel,QWidget#settings {background:rgba(14,30,48,225);border:1px solid #354b60;border-radius:8px;}
QListWidget#navigation {background:transparent;border:none;outline:none;}
QListWidget#navigation::item {padding:6px 9px;border-left:3px solid transparent;}
QListWidget#navigation::item:hover {background:#172c40;}
QListWidget#navigation::item:selected {background:#193851;color:#95daff;border-left:3px solid #4ebafa;}
QLabel#brand {font-size:30px;font-weight:800;color:#65caff;letter-spacing:2px;}
QLabel#kicker {color:#85d5ff;font-size:12px;font-weight:700;letter-spacing:2px;}
QLabel#muted,QLabel#credit {color:#bbcede;font-size:13px;}
QLabel#heroTitle {font-size:42px;font-weight:750;letter-spacing:-1px;}
QPushButton {background:#1c3045;border:1px solid #395067;padding:8px 12px;border-radius:5px;}
QPushButton:hover,QMenu::item:selected {background:#294c69;}
QPushButton#primary {background:#60c5ff;color:#071827;border:1px solid #83d3ff;}
QPushButton#primary:hover {background:#96ddff;}
QPushButton#photoControl {font-size:12px;padding:6px 10px;background:rgba(12,29,47,155);}
QPushButton:disabled,QComboBox:disabled {color:#8496ac;}
QMenu::item {padding:8px 20px;}
QTabWidget::pane {border:none;}
QTabBar::tab {padding:10px 18px;background:rgba(11,25,42,185);color:#c0d3e5;border-bottom:2px solid #364b61;}
QTabBar::tab:selected {color:#88d8ff;border-bottom:2px solid #55bcff;background:#152f46;}
QTreeWidget,QTextEdit,QListView,QTableView {background:#101e2f;alternate-background-color:#18293b;selection-background-color:#26506e;}
QScrollArea,QScrollArea > QWidget > QWidget {background:transparent;}
QCheckBox::indicator:checked {background:#43b7ff;border:2px solid #b4e6ff;}
QLineEdit:focus,QComboBox:focus,QPushButton:focus {border:1px solid #62bdf5;}
"""
