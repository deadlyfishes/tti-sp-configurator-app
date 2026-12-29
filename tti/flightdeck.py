"""Offline aircraft backgrounds. Images and credits are independent of mission data."""
from functools import lru_cache

from PySide6.QtCore import QUrl, Qt, QSettings, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import QDesktopServices, QColor, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import QMessageBox, QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel, QSizePolicy
from tti.core import ROOT

# Append new photos so a saved index still selects the same wallpaper.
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
    ('a10c.webp', 'USAF', 'A-10C Thunderbolt II', 'Ryan Callaghan'),
    ('tomcat.webp', 'USN', 'F-14D Tomcat', 'Scott Timmester'),
    ('dcs-ed-hornet.webp', 'DCS World', 'F/A-18C Hornet', 'Eagle Dynamics'),
    ('apache.webp', 'Romania', 'AH-64D Apache', 'U.S. Army'),
    ('ford.webp', 'USN', 'F/A-18F over USS Gerald R. Ford', 'Erik Hildebrandt'),
    ('dcs-ed-j11a.webp', 'DCS World', 'J-11A Flanker B+', 'Eagle Dynamics'),
    ('strike.webp', 'USAF', 'F-15E Strike Eagle', 'Aaron Allmon'),
    ('dcs-ed-starfighter.webp', 'DCS World', 'F-104 Starfighter', 'Eagle Dynamics'),
    ('sunset.webp', 'USAF', 'F-15Es at Mountain Home', 'Debbie Lockhart'),
    ('dcs-ed-mig29a.webp', 'DCS World', 'MiG-29A Fulcrum', 'Eagle Dynamics'),
    ('dcs-ed-viper.webp', 'DCS World', 'F-16C Viper', 'Eagle Dynamics'),
    ('dcs-ed-tomcat.webp', 'DCS World', 'F-14 Tomcat', 'Eagle Dynamics'),
    ('dcs-ed-bones.webp', 'DCS World', 'F-14A Tomcat', 'Eagle Dynamics'),
    ('dcs-j11a-formation.webp', 'DCS World', 'J-11A Formation', 'deadlyfishes'),
    ('dcs-night-formation.webp', 'DCS World', 'Night Formation (NVG)', 'deadlyfishes'),
    ('dcs-overlook-2.webp', 'DCS World', 'City Overlook 2', 'deadlyfishes'),
    ('dcs-hornet-low-pass.webp', 'DCS World', 'F/A-18C Low Pass', 'deadlyfishes'),
    ('dcs-canyon-formation.webp', 'DCS World', 'Canyon Formation', 'deadlyfishes'),
    ('dcs-huey-sunset.webp', 'DCS World', 'Huey Sunset', 'deadlyfishes'),
)


# Fraction of excess width/height to hide at the left/top when filling the window.
PHOTO_ALIGNMENT = {
    'dcs-j11a-formation.webp': (.88, .5),
    'dcs-canyon-formation.webp': (.15, 0),
    'dcs-huey-sunset.webp': (.78, .5),
}


def wallpaper_frame(filename, image):
    """Select the visible area before scaling, including during a cross-fade."""
    frame = image.rect()
    if filename.startswith('dcs-ed-'):
        # The DCS website banner occupies 1/12 of the height. Skip its bright seam too.
        frame.adjust(0, frame.height() // 12 + 4, 0, 0)
    elif filename == 'dcs-apache.webp':
        frame.adjust(0, 0, 0, -26)
    elif filename == 'dcs-warthog.webp':
        frame.adjust(0, 34, 0, 0)
    elif filename == 'dcs-j11a-formation.webp':
        # Exclude the partial wingtip on the left and the DCS telemetry strip.
        frame.adjust(36, 0, 0, -26)
    elif filename in ('dcs-canyon-formation.webp', 'dcs-huey-sunset.webp'):
        # DCS message indicator at the left edge.
        frame.adjust(32, 0, 0, 0)
    return frame


class WallpaperImages:
    """Keep only the two decoded frames needed to cross-fade."""
    def __init__(self):
        self.load = lru_cache(maxsize=2)(self._read)

    @staticmethod
    def _read(filename):
        return QPixmap(str(ROOT / 'assets' / 'wallpapers' / filename))

    def __len__(self):
        return len(PHOTOS)

    def __getitem__(self, index):
        return self.load(PHOTOS[index][0])


class PhotoCredit(QLabel):
    """Keep the full credit available in the tooltip on narrow windows."""

    def paintEvent(self, event):
        painter = QPainter(self)
        text = self.fontMetrics().elidedText(self.text(), Qt.ElideRight, self.width())
        painter.drawText(self.rect(), Qt.AlignLeft | Qt.AlignVCenter, text)


class PhotoStrip(QWidget):
    """Shared compact photo controls for the home screen and editor."""

    def __init__(self, actions):
        super().__init__()
        self.setStyleSheet("""
            QLabel#credit {color:#c5d7e8; font-size:12px;}
            QPushButton {background:rgba(10,24,40,145); color:#afc7dc; font-size:11px;
                font-weight:500; border:1px solid #344c62; border-radius:4px; padding:2px 5px;}
            QPushButton:hover, QPushButton:focus {background:#213e58; color:white; border-color:#73cfff;}
            QPushButton:pressed {background:#102337;}
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        self.caption = PhotoCredit(objectName='credit')
        self.caption.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        layout.addWidget(self.caption)
        row = QHBoxLayout()
        row.setSpacing(4)
        layout.addLayout(row)
        self.buttons = []
        for title, callback in actions:
            button = QPushButton(title)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(lambda _, fn=callback: fn())
            row.addWidget(button)
            self.buttons.append(button)
        row.addStretch()


class FlightDeck(QWidget):
    changed = Signal()


    def __init__(self, settings=None):
        super().__init__()
        self.settings = settings or QSettings('Through The Inferno', 'Mission Configurator')
        self.index = self.settings.value('photo', 0, type=int) % len(PHOTOS)
        self.mode = self.settings.value('background', 'Rotate')
        self.images = WallpaperImages()
        interval = self.settings.value('appearance/interval', 45, type=int)
        self.timer = QTimer(self, interval=1000*(interval if interval in (15, 30, 45, 60, 120) else 45))
        self.timer.timeout.connect(self.advance)
        self.fade = QVariantAnimation(self)
        self.fade.setDuration(850)
        self.fade.setStartValue(0.)
        self.fade.setEndValue(1.)
        self.fade.valueChanged.connect(lambda _: self.update())
        self.previous = self.index
        self.wallpaper = QPixmap()
        self.wallpaper_credit = ''
        self.skin = ''
        self.tint = None
        self.editing = False
        self.controls = QWidget(objectName='editorFooter')
        bar = QHBoxLayout(self.controls)
        bar.setContentsMargins(0, 0, 0, 0)
        strip = PhotoStrip([('Previous', lambda: self.advance(-1)), ('Next', self.advance),
                            ('Pause', self.toggle), ('Hide Photos', self.hide_photos)])
        self.footer_space = QWidget()
        bar.addWidget(self.footer_space,1)
        self.footer_space.hide()
        self.strip = strip
        self.buttons, self.caption = strip.buttons, strip.caption
        bar.addWidget(strip, 1, Qt.AlignVCenter)
        self.links = []
        for text, url in [('Join Discord', 'https://discord.gg/throughtheinferno'),
                          ('TTI Website', 'https://throughtheinferno.com/')]:
            link = QPushButton(text)
            link.setObjectName('photoControl')
            link.setCursor(Qt.PointingHandCursor)
            link.setToolTip(url)
            link.clicked.connect(lambda _, target=url: self.open_link(target))
            bar.addWidget(link)
            self.links.append(link)
        self.support=QPushButton('Support This Project',objectName='photoControl')
        self.support.setCursor(Qt.PointingHandCursor)
        self.support.clicked.connect(self.show_support)
        bar.addWidget(self.support)
        self.sync()

    def show_support(self):
        box=QMessageBox(self)
        box.setWindowTitle('Support This Project')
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

    def set_editing(self, active):
        self.editing = active
        self.footer_space.setVisible(self.plain_workspace())
        self.strip.setVisible(not self.plain_workspace())
        self.update()

    def plain_workspace(self):
        return self.editing and getattr(self, 'operations', False) and self.wallpaper.isNull()

    def set_wallpaper(self, key, path=None):
        self.operations = key == 'ops'
        from tti.instruments import wallpaper
        if path is None:
            path = self.settings.value('appearance/backgrounds/'+key,'',type=str)
        self.wallpaper, self.wallpaper_credit = wallpaper(key,path)
        self.set_editing(self.editing)
        self.photo_focus = .464 if key == 'axolotl' and not path else None
        self.sync()
        if not self.isVisible() and not getattr(getattr(self.window(),'welcome',None),'finished',False):
            self.timer.stop()

    def sync(self):
        active = self.mode != 'Off'
        if self.mode == 'Rotate' and self.wallpaper.isNull():
            self.timer.start()
        else:
            self.timer.stop()
        _, source, subject, author = PHOTOS[self.index]
        credit = f'{source}  /  {subject}  •  {author}'
        caption = f'{subject}  •  {author}' if author == 'Eagle Dynamics' else credit
        if not self.wallpaper.isNull():
            credit = caption = self.wallpaper_credit
        self.caption.setVisible(active)
        self.caption.setText(caption if active else '')
        self.caption.setToolTip(credit if active else '')
        for b in self.buttons[:3]:
            b.setVisible(active and self.wallpaper.isNull())
        self.buttons[2].setText('Pause' if self.mode == 'Rotate' else 'Resume')
        self.buttons[3].setText('Hide Photos' if active else 'Show Photos')
        self.changed.emit()
        self.update()

    def advance(self, step=1):
        if not self.wallpaper.isNull():
            return
        self.fade.stop()
        self.previous = self.index
        self.index = (self.index + step) % len(PHOTOS)
        if self.mode == 'Paused':
            self.settings.setValue('photo', self.index)
        self.sync()
        # The home screen also paints this rotation while the editor is hidden.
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
        self.draw_background(p, self.rect(), self.editing)

    def draw_background(self, p, area, editing=False):
        p.fillRect(area, QColor(self.tint or '#0c1725'))
        if self.mode == 'Off' or (editing and self.plain_workspace()):
            return
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        def draw(i):
            image = self.images[i] if self.wallpaper.isNull() else self.wallpaper
            if image.isNull():
                return
            filename = PHOTOS[i][0] if self.wallpaper.isNull() else ''
            source = wallpaper_frame(filename, image)
            size = source.size().scaled(area.size(), Qt.KeepAspectRatioByExpanding)
            rect = image.rect()
            rect.setSize(size)
            rect.moveCenter(area.center())
            if filename in PHOTO_ALIGNMENT:
                x, y = PHOTO_ALIGNMENT[filename]
                rect.moveLeft(area.left() - round((size.width() - area.width()) * x))
                rect.moveTop(area.top() - round((size.height() - area.height()) * y))
            if not self.wallpaper.isNull() and self.photo_focus and not editing:
                # Keep the face in the gap above the mission overview panels.
                top = round(area.height()*.37-size.height()*self.photo_focus)
                rect.moveTop(max(area.height()-size.height(),min(0,top)))
            p.drawPixmap(rect, image, source)
        if self.fade.state() == QVariantAnimation.Running:
            draw(self.previous)
            p.setOpacity(self.fade.currentValue())
        draw(self.index)
        p.setOpacity(1.)
        shade = QLinearGradient(0, 0, 0, area.height())
        for pos, opacity in [(0, 215), (.42, 85), (.7, 170), (1, 248)]:
            tint = QColor(self.tint or '#040f1e')
            tint.setAlpha(210 if editing else opacity)
            shade.setColorAt(pos, tint)
        p.fillRect(area, shade)
        edge = QLinearGradient(0, 0, area.width() * .65, 0)
        edge_color = QColor(self.tint or '#05101e')
        edge_color.setAlpha(185)
        edge.setColorAt(0, edge_color)
        edge.setColorAt(1, Qt.transparent)
        p.fillRect(area, edge)
        if self.skin:
            from tti.skins import overlay
            overlay(p, area, self.skin)

THEME = """
QWidget {background:transparent;color:#e9f1fb;font-family:"DM Sans","Inter","Segoe UI","Arial";font-size:14px;}
QMainWindow,QDialog,QMessageBox,QMenu,QComboBox QAbstractItemView,QStatusBar {background:#0e1b2c;}
QToolTip {background-color:#ffffff;color:#000000;border:1px solid #a9baca;padding:6px 9px;font-size:13px;font-weight:400;opacity:255;}
QFrame#rail {background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #101f33,stop:0.5 #0a1626,stop:1 #091321);border-right:1px solid #304259;}
QFrame#panel,QWidget#settings {background:rgba(13,28,46,235);border:1px solid #334861;border-radius:9px;}
QFrame#missionHeader {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #192f48,stop:1 #0e1d31);border:1px solid #405a72;border-radius:10px;}
QListWidget#navigation {background:transparent;border:none;outline:none;color:#cfdeef;font-size:13px;}
QListWidget#navigation::item {padding:5px 8px;border-left:3px solid transparent;border-radius:5px;}
QListWidget#navigation::item:hover {background:#1b3047;color:white;}
QListWidget#navigation::item:selected {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #1b4462,stop:1 #15304c);color:#b5e8ff;border-left:3px solid #61d1ff;}
QLabel#brand {font-size:30px;font-weight:700;color:#65caff;letter-spacing:2px;}
QLabel#kicker {color:#84d8ff;font-size:11px;font-weight:700;letter-spacing:1.7px;}
QLabel#metricLabel {color:#aec6da;font-size:11px;font-weight:700;letter-spacing:0.8px;}
QLabel#muted,QLabel#credit {color:#b9cde1;font-size:13px;}
QLabel#heading {color:#f6f9ff;font-size:27px;font-weight:700;letter-spacing:-0.6px;}
QLabel#missionHeading {color:#f6f9ff;font-size:20px;font-weight:700;letter-spacing:-0.3px;}
QLabel#heroTitle {font-size:42px;font-weight:700;letter-spacing:-1px;}
QPushButton {background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #253c55,stop:1 #192e44);border:1px solid #415b74;padding:8px 12px;border-radius:6px;font-size:13px;font-weight:600;}
QPushButton:hover,QMenu::item:selected {background:#2a4c69;border-color:#6590b2;color:white;}
QPushButton:pressed {background:#102337;}
QPushButton#primary {background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #83ddff,stop:1 #4bbafa);color:#051b2c;border:1px solid #9fe3ff;font-weight:700;}
QPushButton#primary:hover {background:#a1e6ff;}
QPushButton#primary:pressed {background:#37abe8;}
QPushButton#primary:disabled {background:#2a4056;border-color:#42576b;color:#a4b8ce;}
QPushButton#photoControl {font-size:12px;padding:6px 9px;background:rgba(10,24,40,210);border-color:#3c526a;}
QPushButton#photoControl:hover {background:#244465;}
QPushButton#missions {color:#a5e5ff; background:#143954; border-color:#397ea5; font-size:13px; padding:8px 6px;}
#editorFooter QPushButton#missions, #editorFooter QPushButton#photoControl {font-size:12px; padding:6px;}
QPushButton#missions:hover,QPushButton#missions:focus {background:#205578; color:white; border-color:#89d9ff;}
QPushButton#missions:pressed {background:#102f46;}
QPushButton:disabled,QComboBox:disabled {color:#94a9be;}
QMenu {border:1px solid #3b536c;padding:4px;}
QMenu::item {padding:8px 20px;border-radius:4px;}
QMenu::separator {height:1px;background:#344c63;margin:4px 8px;}
QTabWidget::pane {border:none;}
QTabBar::tab {padding:10px 17px;background:rgba(10,23,40,215);color:#bbcee2;border-bottom:2px solid #364b61;font-size:13px;}
QTabBar::tab:hover {background:#1c344c;}
QTabBar::tab:selected {color:#a4e4ff;border-bottom:2px solid #60ccff;background:#193850;}
QTreeWidget,QTextEdit,QListView,QTableView {background:#101e30;alternate-background-color:#16273b;selection-background-color:#225073;selection-color:white;gridline-color:#22354a;}
QTableView::item:selected {background:#225073;color:white;border:none;border-radius:0;}
QTableWidget#missionFields {outline:none;}
QTableWidget#missionFields::item {padding:3px 1px;}
QHeaderView::section {background:#20354d;color:#c7def0;font-size:13px;font-weight:600;padding:8px;border:none;border-bottom:1px solid #405771;}
QScrollArea,QScrollArea > QWidget > QWidget {background:transparent;}
QTableView::indicator {width:16px;height:16px;border:1px solid #7791a8;background:#142236;border-radius:3px;}
QCheckBox::indicator:checked,QTableView::indicator:checked {background:#65caff;border:1px solid #ace7ff;image:url(assets/check.svg);}
QCheckBox::indicator:disabled,QTableView::indicator:disabled {background:#415a71;border-color:#5a758b;}
QComboBox::drop-down {width:20px;border:none;}
QComboBox::down-arrow {image:url(assets/chevron.svg);height:12px;width:12px;}
QCheckBox::indicator:hover,QCheckBox::indicator:focus {border-color:#8cdbff;}
QLineEdit,QComboBox {background:#14263a;border:1px solid #3b536d;border-radius:6px;padding:8px;selection-background-color:#245a7a;}
QLineEdit:hover,QComboBox:hover {border-color:#5981a4;}
QLineEdit:focus,QComboBox:focus,QPushButton:focus,QSpinBox:focus,QDoubleSpinBox:focus {border:1px solid #76d3ff;}
QPushButton#primary:focus,QPushButton#photoControl:focus {border-color:white;}
"""
