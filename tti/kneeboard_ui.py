"""One offline renderer for the workshop, stand-alone JPEG and exported MIZ."""
from pathlib import Path
from PySide6.QtCore import Qt, QRect, QBuffer, QIODevice, QSaveFile
from PySide6.QtGui import QPainter, QImage, QColor, QFont, QPixmap, QGuiApplication
from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
                               QRadioButton, QScrollArea, QDialog, QFileDialog, QSizePolicy, QMessageBox)
from tti.core import ROOT
from tti.kneeboard import PAGE, NAV_PAGE, MODES, mission_card, standard, weather_card
from tti.inputs import Choice

INK, SECONDARY, RADIO, NAV = '#151e22', '#36464b', '#102d48', '#163e37'
PAPER, RULE, STRIPE = '#f6f6ef', '#83918f', '#e3e8e4'


def render(card, navigation=False):
    if not QGuiApplication.instance():
        raise ValueError('Kneeboard rendering requires a Qt application.')
    page = QImage(1440,2048,QImage.Format_RGB32)
    page.fill(QColor(PAPER))
    p = QPainter(page)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    def box(x,y,w,h,color):
        p.fillRect(int(x),int(y),int(w),int(h),QColor(color))
    def label(x,y,width,value,size=40,color=INK,bold=True,right=False,numeric=False):
        font = QFont('Consolas' if numeric else 'Segoe UI')
        font.setBold(bold)
        font.setPixelSize(size)
        p.setFont(font)
        while size > 23 and p.fontMetrics().horizontalAdvance(value) > width:
            size -= 1
            font.setPixelSize(size)
            p.setFont(font)
        p.setPen(QColor(color))
        txt = p.fontMetrics().elidedText(value, Qt.ElideRight,width)
        p.drawText(QRect(x,int(y)-48,width,96),Qt.AlignVCenter | (Qt.AlignRight if right else Qt.AlignLeft),txt)
    try:
        # Keep both sheets on the same grid so a page change leaves the eye in place.
        box(46,44,1348,8,INK)
        box(46,52,195,153,INK)
        label(72,103,157,'TTI  SP',38,PAPER)
        label(72,162,157,'NAV' if navigation else 'COM',51,'#ffd281')
        label(272,101,1090,'WEATHER & NAVIGATION' if navigation else 'RADIO & TACAN',63)
        label(275,169,730,card.title.upper(),35,SECONDARY)
        label(1005,169,380,'WGS 84' if navigation else 'MHz   AM',35,SECONDARY,right=True)
        box(46,204,1348,4,INK)
        y = 224
        if card.snapshot:
            for i,(name,value) in enumerate(card.snapshot):
                x = 46+337*i
                if i:
                    box(x,y,2,101,RULE)
                label(x+18,y+22,301,name,28,SECONDARY)
                label(x+18,y+71,301,value,43,numeric=True)
            y += 122
        header_height = 65
        # Reserve space for all rows before painting, including the seven-field standard sheet.
        if navigation:
            units = sum(len(rows) for _,rows in card.sections)
        else:
            units = sum(1.6 if row.detail else 1 for _,rows in card.sections for row in rows)
        step = min(132,(1944-y-len(card.sections)*(header_height+20))/max(1,units))
        for i,(heading,rows) in enumerate(card.sections):
            box(46,y,1348,header_height,INK)
            label(65,y+31,935 if navigation else 615,heading.upper(),36,PAPER)
            if navigation:
                last = 'WIND FROM' if i==0 else 'POSITION'
            else:
                label(700,y+31,280,'RADIO',30,PAPER,right=True)
                last = ('SERVICE' if card.snapshot else 'TERRAIN') if heading.startswith('Airfield') else 'TACAN  /  ICLS'
            label(1005,y+31,366,last,30,PAPER,right=True)
            y += header_height
            for n,row in enumerate(rows):
                h = step if navigation or not row.detail else step*1.6
                middle = y+h/2
                if n%2:
                    box(46,y,1348,h,STRIPE)
                if navigation:
                    name,value = row
                    label(65,middle,285,name,36,SECONDARY)
                    label(368,middle,1003,value,46,NAV if i else RADIO,right=True,numeric=True)
                else:
                    for x in (686,1002):
                        box(x,y,2,h,RULE)
                    label(65,middle-(h*.18 if row.detail else 0),600,row.name,min(45,int(step*.62)))
                    if row.detail:
                        label(65,middle+h*.22,600,row.detail,min(34,int(step*.50)),SECONDARY,False)
                    label(706,middle,274,row.radio or 'N/A',min(56,int(step*.76)),RADIO,right=True,numeric=True)
                    label(1017,middle,355,row.nav or 'N/A',41,NAV,right=True,numeric=True)
                y += h
                box(46,y-2,1348,2,RULE)
            y += 20
        if not card.sections:
            label(65,y+42,1300,'No supported radio entries found. Check the mission briefing.',34)
        elif y < 1800:
            label(65,y+32,1300,'NOTES',29,SECONDARY)
            for line in range(int(y)+105,1920,84):
                box(46,line,1348,2,RULE)
        box(46,1954,1348,4,INK)
        label(50,1996,1340,card.note,32,SECONDARY,False)
    finally:
        p.end()
    return page


def jpeg(model, mode, saved=None, navigation=False):
    if mode not in MODES[:2]:
        raise ValueError('Unknown kneeboard export mode')
    if navigation and mode != MODES[0]:
        raise ValueError('Page two requires Mission Settings.')
    card = weather_card(model) if navigation else standard() if mode == MODES[1] else mission_card(model, saved)
    cache = '_last_weather_card' if navigation else '_last_card'
    # Re-read the settings for every export. Reuse the exact preview bytes only
    # when the complete card, including its Saved Games notice, is unchanged.
    cached, data = getattr(model, cache, (None, None))
    if cached == card:
        return data
    image = render(card,navigation)
    buffer = QBuffer()
    if not buffer.open(QIODevice.WriteOnly) or not image.save(buffer,'JPG',94):
        raise ValueError('Cannot encode the kneeboard page. Choose Keep original or restore JPEG support.')
    data = bytes(buffer.data())
    if model is not None:
        setattr(model,cache,(card,data))
    return data


class Preview(QPushButton):
    def __init__(self):
        super().__init__()
        self.image = QPixmap()
        self.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Ignored)
        self.setAccessibleName('Enlarge kneeboard page')
        self.setCursor(Qt.PointingHandCursor)
        self.clicked.connect(self.zoom)

    def paintEvent(self,event):
        p = QPainter(self)
        if not self.image.isNull():
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            size = self.image.size().scaled(self.size(),Qt.KeepAspectRatio)
            rect = QRect(0,0,size.width(),size.height())
            rect.moveCenter(self.rect().center())
            p.drawPixmap(rect,self.image)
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
    def __init__(self):
        super().__init__()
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
        caption('Preview page').setObjectName('metricLabel')
        self.pages = Choice()
        self.pages.setAccessibleName('Preview kneeboard page')
        self.pages.addItems(['1   Radio & TACAN', '2   Weather & Navigation'])
        self.pages.currentIndexChanged.connect(lambda _: self.bind(self.model))
        panel.addWidget(self.pages)
        panel.addSpacing(10)
        heading = caption('Pages included in the exported MIZ')
        heading.setStyleSheet('font-size:16px;font-weight:600')
        self.buttons = []
        for mode, description in zip(MODES, (
                'Generate both pages from this mission. The navigation sheet includes the weather, start position and Blue Bullseye.',
                'Use the same radio sheet on every map and omit the generated navigation sheet.',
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
