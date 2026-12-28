"""One offline renderer for the workshop, stand-alone JPEG and exported MIZ."""
from pathlib import Path
from PySide6.QtCore import Qt, QRect, QBuffer, QIODevice, QSaveFile, QSignalBlocker
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
                               QCheckBox, QRadioButton, QScrollArea, QDialog, QFileDialog, QSizePolicy, QMessageBox)
from tti.kneeboard import (PAGE, NAV_PAGE, MODES, STYLES, DEFAULT_STYLE, STYLE_KEY,
                           style_key, mission_card, standard, weather_card)
from tti.inputs import Choice
from tti.kneeboard_print import render, render_startup
from tti.startup import GUIDES, ORIGIN, START_PAGES
from tti.startup_ui import GuidePicker, personal_recommendation, source_label, source_text


def encode_jpeg(image):
    buffer = QBuffer()
    if not buffer.open(QIODevice.WriteOnly) or not image.save(buffer,'JPG',94):
        raise ValueError('Cannot encode the kneeboard page. Choose Keep original or restore JPEG support.')
    return bytes(buffer.data())


def startup_jpeg(guide, style, index=0):
    return encode_jpeg(render_startup(guide,style,index))


def jpeg(model, mode, saved=None, navigation=False):
    if mode not in MODES[:2]:
        raise ValueError('Unknown kneeboard export mode')
    if navigation and mode != MODES[0]:
        raise ValueError('Page two requires Mission Settings.')
    card = weather_card(model) if navigation else standard(model) if mode == MODES[1] else mission_card(model, saved)
    cache = '_last_weather_card' if navigation else '_last_card'
    # Re-read the settings for every export. Reuse the exact preview bytes only
    # when the complete card, including its Saved Games notice, is unchanged.
    cached, data = getattr(model, cache, (None, None))
    style = style_key(getattr(model,'kneeboard_style',None))
    key = (style,card)
    if cached == key:
        return data
    data = encode_jpeg(render(card,navigation,style))
    if model is not None:
        setattr(model,cache,(key,data))
    return data


class Preview(QPushButton):
    def __init__(self):
        super().__init__()
        self.image = QPixmap()
        self._thumbnail_key = None
        self.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Ignored)
        self.setAccessibleName('Enlarge kneeboard page')
        self.setCursor(Qt.PointingHandCursor)
        self.clicked.connect(self.zoom)

    def paintEvent(self,event):
        p = QPainter(self)
        if not self.image.isNull():
            # Downsample once at display resolution to keep thin lines and
            # decimal points legible in the small workshop preview.
            dpr = self.devicePixelRatioF()
            key = self.image.cacheKey(), self.size(), dpr
            if self._thumbnail_key != key:
                self._thumbnail = self.image.scaled(self.size()*dpr,Qt.KeepAspectRatio,Qt.SmoothTransformation)
                self._thumbnail.setDevicePixelRatio(dpr)
                self._thumbnail_key = key
            size = self._thumbnail.deviceIndependentSize().toSize()
            rect = QRect(0,0,size.width(),size.height())
            rect.moveCenter(self.rect().center())
            p.drawPixmap(rect.topLeft(),self._thumbnail)
        p.end()

    def zoom(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('Kneeboard Workshop')
        scroll = QScrollArea()
        full = QLabel()
        full.setPixmap(self.image.scaledToWidth(890,Qt.SmoothTransformation))
        scroll.setWidget(full)
        scroll.setAlignment(Qt.AlignCenter)
        QVBoxLayout(dialog).addWidget(scroll)
        dialog.resize(960,880)
        dialog.exec()


class Workshop(QWidget):
    def __init__(self,settings=None):
        super().__init__()
        self.settings = settings
        self.model = None
        layout = QHBoxLayout(self)
        self.preview = Preview()
        layout.addWidget(self.preview,5)
        options = QWidget(objectName='cardOptions')
        panel = QVBoxLayout(options)
        panel.setContentsMargins(20,12,20,12)
        panel.setSpacing(9)
        panel.addStretch()
        def caption(message):
            item = QLabel(message)
            item.setWordWrap(True)
            item.setStyleSheet('color:#b8cedf')
            panel.addWidget(item)
            return item
        selectors = QHBoxLayout()
        selectors.setSpacing(14)
        panel.addLayout(selectors)
        def selector(title,control):
            column = QVBoxLayout()
            column.setSpacing(5)
            label = QLabel(title,objectName='metricLabel')
            label.setBuddy(control)
            column.addWidget(label)
            column.addWidget(control)
            selectors.addLayout(column,1)

        self.styles = Choice()
        self.styles.setAccessibleName('Kneeboard Style')
        for key,name in STYLES.items():
            self.styles.addItem(name,key)
        saved = settings.value(STYLE_KEY,DEFAULT_STYLE,type=str) if settings is not None else DEFAULT_STYLE
        self.styles.setCurrentIndex(self.styles.findData(style_key(saved)))
        self.styles.currentIndexChanged.connect(self.change_style)
        selector('Kneeboard Style',self.styles)
        self.pages = Choice()
        self.pages.setAccessibleName('Preview kneeboard page')
        self.pages.setSizeAdjustPolicy(Choice.AdjustToMinimumContentsLengthWithIcon)
        self.pages.setMinimumContentsLength(12)
        self.pages.currentIndexChanged.connect(self.show_page)
        selector('Preview Page',self.pages)
        self.navigation = QWidget()
        controls = QHBoxLayout(self.navigation)
        controls.setContentsMargins(0,0,0,0)
        self.back_step = QPushButton('Previous')
        self.next_step = QPushButton('Next')
        self.back_step.clicked.connect(lambda: self.pages.setCurrentIndex(self.pages.currentIndex()-1))
        self.next_step.clicked.connect(lambda: self.pages.setCurrentIndex(self.pages.currentIndex()+1))
        self.phase = QLabel()
        self.phase.setAlignment(Qt.AlignCenter)
        self.phase.setWordWrap(True)
        controls.addWidget(self.back_step)
        controls.addWidget(self.phase,1)
        controls.addWidget(self.next_step)
        panel.addWidget(self.navigation)
        self.navigation.hide()
        self.style_note = caption('Your style is saved on this computer and applies to new JPG and MIZ exports.')
        panel.addSpacing(6)
        heading = caption('Pages Included in the Exported MIZ')
        heading.setStyleSheet('font-size:16px;font-weight:600')
        self.buttons = []
        for mode, description in zip(MODES, (
                'Radio & TACAN plus Weather & Navigation, including start position and Blue Bullseye.',
                'Use the standard radio sheet. Carrier entries appear on maps with carrier operations.',
                'Leave every existing kneeboard page unchanged.')):
            button = QRadioButton(mode)
            button.setStyleSheet('font-weight:bold')
            button.clicked.connect(self.choose)
            self.buttons.append(button)
            panel.addWidget(button)
            caption(description)
        self.startup = QCheckBox('Add Optional Quick Aircraft Start Guide')
        self.startup.clicked.connect(self.toggle_guides)
        panel.addWidget(self.startup)
        self.pick = QPushButton('Choose Aircraft…')
        self.pick.clicked.connect(self.pick_guides)
        panel.addWidget(self.pick)
        self.sources = source_label()
        panel.addWidget(self.sources)
        self.status = caption('')
        actions = QHBoxLayout()
        self.zoom = QPushButton('Enlarge')
        self.zoom.clicked.connect(self.preview.zoom)
        self.save = QPushButton('Save JPG…')
        self.save.clicked.connect(self.save_image)
        actions.addWidget(self.zoom)
        actions.addWidget(self.save)
        panel.addLayout(actions)
        self.recommendation = personal_recommendation()
        panel.addWidget(self.recommendation)
        panel.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setWidget(options)
        layout.addWidget(scroll,6)

    def change_style(self):
        if self.settings is not None:
            self.settings.setValue(STYLE_KEY,self.styles.currentData())
        if self.model is not None:
            self.bind(self.model)

    def choose(self):
        self.model.kneeboard = next(mode for mode,b in zip(MODES,self.buttons) if b.isChecked())
        if self.model.kneeboard == MODES[2]:
            self.model.startup_guides = self.model.original_guides
        self.bind(self.model)

    def toggle_guides(self, checked):
        if checked:
            self.pick_guides()
        else:
            self.model.startup_guides = ()
            self.bind(self.model)

    def pick_guides(self):
        picker = GuidePicker(self.model,self)
        if picker.exec():
            keys = picker.selection()
            previous = self.model.startup_guides
            self.model.startup_guides = keys
            current = self.pages.currentData()
            guide,_ = START_PAGES.get(current,(None,0))
            added = next((key for key in keys if key not in previous),None)
            if added or not guide or guide.key not in keys:
                current = GUIDES[added or keys[0]].filename(0)
            self.bind(self.model,current)
        else:
            self.startup.setChecked(bool(self.model.startup_guides))
        picker.deleteLater()

    def bind(self,model,preview=None):
        if preview is None and model is self.model:
            preview = self.pages.currentData()
        self.model = model
        mode = model.kneeboard
        enabled = mode != MODES[2]
        guides = model.startup_guides if enabled else ()
        with QSignalBlocker(self.pages):
            self.pages.clear()
            self.pages.addItem('1   Radio & TACAN',PAGE)
            if mode == MODES[0]:
                self.pages.addItem('2   Weather & Navigation',NAV_PAGE)
            for key in guides:
                guide = GUIDES[key]
                for i in range(len(guide.pages)):
                    number = f'{i+1}/{len(guide.pages)}  ' if len(guide.pages)>1 else ''
                    self.pages.addItem(f'{self.pages.count()+1}   {number}{guide.title}',guide.filename(i))
            self.pages.setCurrentIndex(max(0,self.pages.findData(preview)))
        self.pages.setEnabled(self.pages.count()>1)
        self.startup.setEnabled(enabled)
        self.startup.setChecked(bool(guides))
        self.pick.setVisible(bool(guides))
        self.pick.setText(f'Choose Aircraft…   ({len(guides)} selected)')
        self.styles.setEnabled(mode != MODES[2])
        self.style_note.setEnabled(mode != MODES[2])
        model.kneeboard_style = self.styles.currentData()
        self.buttons[MODES.index(mode)].setChecked(True)
        self.show_page()

    def show_page(self):
        model = self.model
        mode = model.kneeboard
        page = self.pages.currentData()
        self.pages.setToolTip(self.pages.currentText())
        guide,index = START_PAGES.get(page,(None,0))
        self.navigation.setVisible(bool(guide and len(guide.pages)>1))
        if guide:
            self.phase.setText(f'{index+1} of {len(guide.pages)}   ·   {guide.pages[index].phase}')
            self.back_step.setEnabled(index>0)
            self.next_step.setEnabled(index+1<len(guide.pages))
        self.sources.setVisible(bool(guide))
        self.recommendation.setVisible(bool(guide))
        self.sources.setText(source_text(guide,self.settings) if guide else '')
        self.data = b''
        msg = 'The standard TTI radio sheet replaces the mission sheets.'
        if mode == MODES[2]:
            msg = 'No page will be added or replaced.'
        else:
            try:
                if guide:
                    self.data = startup_jpeg(guide,model.kneeboard_style,index)
                    msg = ORIGIN
                else:
                    self.data = jpeg(model,mode,navigation=page==NAV_PAGE)
                    if mode == MODES[0]:
                        msg = ('Saved Games snapshot. Re-export after changing external files.' if model.use_saved else
                               'Only recognized entries appear. Confirm availability in flight.')
                    if model.startup_guides:
                        msg += ' Select an aircraft in Preview Page for its guide and sources.'
            except (ValueError,OSError) as exc:
                msg = str(exc)
        pix = QPixmap()
        if self.data:
            pix.loadFromData(self.data)
        self.preview.image = pix
        self.preview.update()
        self.preview.setEnabled(bool(self.data))
        self.zoom.setEnabled(bool(self.data))
        self.save.setEnabled(bool(self.data))
        self.status.setText(msg)

    def save_image(self):
        name = self.pages.currentData()
        path,_ = QFileDialog.getSaveFileName(self,'Save kneeboard page',Path(name).name,'JPEG (*.jpg)')
        if path:
            if Path(path).suffix.lower() not in ('.jpg','.jpeg'):
                QMessageBox.warning(self,'Save kneeboard page','Choose a .jpg filename.')
                return
            out = QSaveFile(path)
            if not out.open(QIODevice.WriteOnly) or out.write(self.data)!=len(self.data) or not out.commit():
                QMessageBox.warning(self,'Save kneeboard page',out.errorString())
