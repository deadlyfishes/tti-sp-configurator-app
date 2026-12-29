"""Searchable, offline Documentation workspace."""
from PySide6.QtCore import Qt, QSignalBlocker, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QMenu, QMessageBox, QGraphicsDropShadowEffect
from tti.manuals import MANUALS, document
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import (QCheckBox, QDialog, QFrame, QHBoxLayout, QLabel,
                               QLineEdit, QListWidget, QListWidgetItem, QPlainTextEdit,
                               QPushButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget)
from tti.core import ROOT, REF
from tti.guide_content import chapters

SHOTS = ROOT / 'assets' / 'guide'


def button_text(value):
    """Escape Qt shortcut markers in plain button and menu captions."""
    return value.replace('&', '&&')


def text(value, style=''):
    widget = QLabel(objectName=style)
    widget.setTextFormat(Qt.PlainText)
    widget.setText(value)
    widget.setWordWrap(True)
    widget.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
    widget.setMinimumWidth(0)
    return widget


class Cover(QWidget):
    def __init__(self, pixmap):
        super().__init__()
        self.photo = pixmap
        self.setFixedHeight(164)
        self.setAccessibleName('F-16C Viper in DCS World by deadlyfishes')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 16, 18, 12)
        layout.addStretch()
        layout.addWidget(text('DCS WORLD    /    SINCE 2016', 'kicker'))
        title = text('Through The Inferno', 'guideCover')
        title.setStyleSheet('color:white;font-size:26px;font-weight:600;')
        shadow = QGraphicsDropShadowEffect(title)
        shadow.setOffset(0, 1)
        shadow.setBlurRadius(5)
        shadow.setColor(QColor(0, 0, 0, 195))
        title.setGraphicsEffect(shadow)
        layout.addWidget(title)
        layout.addStretch()
        layout.addWidget(QLabel('F-16C Viper   •   deadlyfishes', objectName='muted'), 0, Qt.AlignRight)

    def paintEvent(self, event):
        if self.photo.isNull():
            return
        painter = QPainter(self)
        pix = self.photo.scaled(self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        painter.drawPixmap((self.width()-pix.width())//2, (self.height()-pix.height())*2//5, pix)
        shade = QLinearGradient(0, 0, self.width(), 0)
        shade.setColorAt(0, QColor(4, 16, 30, 242))
        shade.setColorAt(0.7, QColor(4, 16, 30, 50))
        painter.fillRect(self.rect(), shade)
        shade = QLinearGradient(0, self.height()-45, 0, self.height())
        shade.setColorAt(0, Qt.transparent)
        shade.setColorAt(1, QColor(4, 16, 30, 230))
        painter.fillRect(self.rect(), shade)
        painter.end()


class Screenshot(QPushButton):
    def __init__(self, title, image):
        super().__init__()
        self.title, self.image = title, image
        self.setToolTip('Enlarge screenshot')
        self.setAccessibleName('Enlarge screenshot of ' + title)
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.setMaximumWidth(image.width())
        self.setFixedHeight(200)
        self.clicked.connect(self.enlarge)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.setFixedHeight(round(self.width() * self.image.height() / self.image.width()))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        painter.drawPixmap(self.rect(), self.image)
        painter.setPen(QColor('#6dd4ff' if self.hasFocus() or self.underMouse() else '#38516c'))
        painter.drawRect(self.rect().adjusted(0, 0, -1, -1))
        painter.end()

    def enlarge(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(self.title)
        layout = QVBoxLayout(dialog)
        scroll = QScrollArea()
        photo = QLabel()
        photo.setPixmap(self.image)
        scroll.setWidget(photo)
        scroll.setAlignment(Qt.AlignCenter)
        layout.addWidget(scroll)
        close = QPushButton('Close')
        close.clicked.connect(dialog.accept)
        layout.addWidget(close, 0, Qt.AlignRight)
        bounds = self.screen().availableGeometry()
        dialog.resize(min(bounds.width()-60, self.image.width()+44),
                      min(bounds.height()-90, self.image.height()+95))
        dialog.exec()
        dialog.deleteLater()


class Guide(QWidget):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.entries = []
        self.active = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        top = QHBoxLayout()
        layout.addLayout(top)
        top.addWidget(QLabel('Documentation', objectName='heading'))
        top.addStretch()
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText('Search guides, settings and files…')
        self.search.setAccessibleName('Search documentation')
        self.search.setMinimumWidth(260)
        top.addWidget(self.search, 1)
        self.pdf = QPushButton('PDF Guides')
        menu = QMenu(self.pdf)
        for label,name in zip(('Quick Start Guide','TTI SP Mission Features Guide','Setup and Configuration Guide'), MANUALS):
            menu.addAction(button_text(label)).triggered.connect(lambda checked=False,n=name: self.open_pdf(n))
        self.pdf.setMenu(menu)
        top.addWidget(self.pdf)
        self.dev = QCheckBox('Developer Mode')
        self.dev.setToolTip('Show the Data Pack menu in the sidebar and include audit and catalogue reports in this guide.')
        top.addWidget(self.dev)
        row = QHBoxLayout()
        layout.addLayout(row, 1)
        self.index = QListWidget()
        self.index.setAccessibleName('Documentation topics')
        self.index.setFixedWidth(286)
        self.index.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.index.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.index.setStyleSheet("""
          QListWidget {background:rgba(10,24,41,224); border:1px solid #344860; border-radius:7px;}
          QListWidget::item {padding:7px 8px; border-left:3px solid transparent;}
          QListWidget::item:disabled {color:#80cee9; font-size:11px; font-weight:bold;}
          QListWidget::item:hover:enabled {background:#1b3047;}
          QListWidget::item:selected {background:#194360; color:white; border-left:3px solid #65d2ff;}
        """)
        row.addWidget(self.index)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        row.addWidget(self.scroll, 1)
        self.search.textChanged.connect(self.filter)
        self.dev.toggled.connect(self.filter)
        self.index.currentRowChanged.connect(self.render)

    def open_pdf(self,name):
        path = document(name)
        if not path.is_file() or not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            QMessageBox.warning(self,'PDF Guides',f'Open the PDF with a local viewer or reinstall if missing.\n{path}')

    def sync(self):
        self.entries = list(chapters(self.owner.model))
        self.filter()

    def filter(self):
        words = self.search.text().casefold().split()
        first = selected = -1
        group = None
        with QSignalBlocker(self.index):
            self.index.clear()
            for section, topic in self.entries:
                if topic.developer and not self.dev.isChecked():
                    continue
                content = ' '.join([section, topic.title, topic.intro, *(' '.join(step) for step in topic.steps)]).casefold()
                if not all(word in content for word in words):
                    continue
                if group != section:
                    group = section
                    heading = QListWidgetItem(group.upper().replace('MISSION – FEATURES GUIDE','MISSION\nFEATURES GUIDE'), self.index)
                    heading.setFlags(Qt.NoItemFlags)
                item = QListWidgetItem(topic.title, self.index)
                if topic.page == 13 and not topic.section:
                    item.setText('Ground Mission\nZones Settings')
                    item.setToolTip(topic.title)
                item.setData(Qt.UserRole, topic)
                if first < 0:
                    first = self.index.row(item)
                if topic.title == self.active:
                    selected = self.index.row(item)
            self.index.setCurrentRow(selected if selected >= 0 else first)
        self.render()

    def link_button(self, caption, url):
        button = QPushButton(button_text(caption), objectName='photoControl')
        button.setToolTip(url)
        button.clicked.connect(lambda checked=False: self.owner.deck.open_link(url))
        return button

    @staticmethod
    def add_shot(body, filename, title, caption):
        photo = QPixmap(str(SHOTS / (filename + '.jpg')))
        if photo.isNull():
            return
        body.addWidget(Screenshot(title, photo))
        body.addWidget(text(caption + '   •   Select image to enlarge', 'muted'))

    def render(self):
        item = self.index.currentItem()
        topic = item.data(Qt.UserRole) if item else None
        self.active = topic.title if topic else None
        panel = QFrame(objectName='panel')
        panel.setStyleSheet('QFrame#panel {background:rgba(14,29,47,239);border:1px solid #354b62;border-radius:8px;}')
        body = QVBoxLayout(panel)
        body.setContentsMargins(21, 17, 21, 20)
        body.setSpacing(7)
        if topic is None:
            body.addWidget(text('No matching guides', 'missionHeading'))
            body.addWidget(text('Try a shorter search or clear the search box.'))
        else:
            header = QHBoxLayout()
            header.addWidget(text(topic.title, 'missionHeading'), 1)
            if topic.page is not None and self.owner.model:
                jump = QPushButton('Open Workspace  →', objectName='photoControl')
                jump.clicked.connect(lambda: self.open_page(topic))
                header.addWidget(jump)
            body.addLayout(header)
            if topic.title == 'TTI Overview':
                body.addWidget(Cover(QPixmap(str(ROOT / 'assets' / 'wallpapers' / 'dcs-viper.webp'))))
            body.addWidget(text(topic.intro))
            if topic.action:
                body.addWidget(self.link_button(*topic.action), 0, Qt.AlignLeft)
            shots = {step: (name, caption) for step, name, caption in topic.step_shots}
            for step, (heading, content) in enumerate(topic.steps, 1):
                body.addSpacing(10)
                title = text(heading, 'guideSection')
                title.setStyleSheet('color:#87dcff; font-weight:600; font-size:15px;')
                body.addWidget(title)
                body.addWidget(text(content))
                if step in shots:
                    filename, caption = shots[step]
                    self.add_shot(body, filename, caption, caption)
            if topic.shot:
                body.addSpacing(10)
                self.add_shot(body, topic.shot, topic.title, 'Georgian Coast')
            if topic.links:
                links = QHBoxLayout()
                for caption, url in topic.links:
                    links.addWidget(self.link_button(caption, url))
                links.addStretch()
                body.addLayout(links)
            if topic.report:
                report = QPlainTextEdit()
                report.setReadOnly(True)
                try:
                    report.setPlainText((REF / topic.report).read_text(encoding='utf-8-sig', errors='replace'))
                except OSError:
                    report.setPlainText('This reference file is missing from the installation.')
                body.addWidget(report, 1)
            else:
                following = self.index.item(self.index.currentRow()+1)
                if following and following.data(Qt.UserRole):
                    more = QPushButton(button_text(following.data(Qt.UserRole).title) + '  →', objectName='photoControl')
                    more.clicked.connect(lambda: self.index.setCurrentRow(self.index.currentRow()+1))
                    body.addSpacing(6)
                    body.addWidget(more, 0, Qt.AlignLeft)
        if not topic or not topic.report:
            body.addStretch()
        self.scroll.setWidget(panel)
        self.scroll.verticalScrollBar().setValue(0)

    def open_page(self, topic):
        if topic.page==9:
            self.owner.open_ai(topic.section)
            return
        if topic.page==10:
            self.owner.open_mission_map(topic.section)
            return
        self.owner.nav.setCurrentRow(topic.page)
        if topic.page==13:
            self.owner.zone_tabs.setCurrentIndex(int(topic.section=='Check and Manage Zones'))
            if not topic.section:
                self.owner.band_table.setChecked(False)
        elif topic.section:
            self.owner.section.setCurrentText(topic.section)
