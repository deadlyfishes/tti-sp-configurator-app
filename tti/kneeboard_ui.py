"""One offline renderer for the workshop, stand-alone JPEG and exported MIZ."""
from pathlib import Path
from PySide6.QtCore import Qt, QRect, QBuffer, QIODevice, QSaveFile
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
                               QRadioButton, QScrollArea, QDialog, QFileDialog, QSizePolicy, QMessageBox)
from tti.kneeboard import (PAGE, NAV_PAGE, MODES, STYLES, DEFAULT_STYLE, STYLE_KEY,
                           style_key, mission_card, standard, weather_card)
from tti.inputs import Choice
from tti.kneeboard_print import render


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
    image = render(card,navigation,style)
    buffer = QBuffer()
    if not buffer.open(QIODevice.WriteOnly) or not image.save(buffer,'JPG',94):
        raise ValueError('Cannot encode the kneeboard page. Choose Keep original or restore JPEG support.')
    data = bytes(buffer.data())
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
        self.pages.addItems(['1   Radio & TACAN', '2   Weather & Navigation'])
        self.pages.currentIndexChanged.connect(lambda _: self.bind(self.model))
        selector('Preview Page',self.pages)
        self.style_note = caption('Your style is saved on this computer and applies to new JPG and MIZ exports.')
        panel.addSpacing(6)
        heading = caption('Pages Included in the Exported MIZ')
        heading.setStyleSheet('font-size:16px;font-weight:600')
        self.buttons = []
        for mode, description in zip(MODES, (
                'Generate both pages from this mission. The navigation sheet includes the weather, start position and Blue Bullseye.',
                'Use the standard radio sheet only. Carrier entries appear on maps with carrier operations.',
                'Leave every existing kneeboard page unchanged.')):
            button = QRadioButton(mode)
            button.setStyleSheet('font-weight:bold')
            button.clicked.connect(self.choose)
            self.buttons.append(button)
            panel.addWidget(button)
            caption(description)
        self.status = caption('')
        actions = QHBoxLayout()
        self.zoom = QPushButton('Enlarge')
        self.zoom.clicked.connect(self.preview.zoom)
        self.save = QPushButton('Save JPG…')
        self.save.clicked.connect(self.save_image)
        actions.addWidget(self.zoom)
        actions.addWidget(self.save)
        panel.addLayout(actions)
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
        self.bind(self.model)

    def bind(self,model):
        self.pages.blockSignals(True)
        if model is not self.model or model.kneeboard != MODES[0]:
            self.pages.setCurrentIndex(0)
        self.pages.blockSignals(False)
        self.pages.setEnabled(model.kneeboard == MODES[0])
        self.model = model
        mode = model.kneeboard
        self.styles.setEnabled(mode != MODES[2])
        self.style_note.setEnabled(mode != MODES[2])
        model.kneeboard_style = self.styles.currentData()
        self.buttons[MODES.index(mode)].setChecked(True)
        self.data = b''
        msg = 'Only the TTI radio page is replaced in the new MIZ.'
        if mode == MODES[2]:
            msg = 'No page will be added or replaced.'
        else:
            try:
                self.data = jpeg(model,mode,navigation=self.pages.currentIndex()==1)
                if mode == MODES[0]:
                    msg = ('Saved Games snapshot. Re-export after changing external files.' if model.use_saved else
                           'Only recognized entries appear. Confirm availability in flight.')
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
        name = NAV_PAGE if self.pages.currentIndex() else PAGE
        path,_ = QFileDialog.getSaveFileName(self,'Save kneeboard page',Path(name).name,'JPEG (*.jpg)')
        if path:
            if Path(path).suffix.lower() not in ('.jpg','.jpeg'):
                QMessageBox.warning(self,'Save kneeboard page','Choose a .jpg filename.')
                return
            out = QSaveFile(path)
            if not out.open(QIODevice.WriteOnly) or out.write(self.data)!=len(self.data) or not out.commit():
                QMessageBox.warning(self,'Save kneeboard page',out.errorString())
