"""One offline renderer for the workshop, stand-alone JPEG and exported MIZ."""
from pathlib import Path
from PySide6.QtCore import Qt, QRect, QBuffer, QIODevice, QSaveFile
from PySide6.QtGui import QPainter, QImage, QColor, QFont, QPixmap, QGuiApplication
from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
                               QRadioButton, QScrollArea, QDialog, QFileDialog, QSizePolicy, QMessageBox)
from tti.core import ROOT
from tti.kneeboard import PAGE, NAV_PAGE, MODES, mission_card, standard, weather_card
from tti.inputs import Choice

INK, BLUE, PINK, TEAL = '#142d43', '#415f70', '#a31256', '#006965'


def render(card, navigation=False):
    if not QGuiApplication.instance():
        raise ValueError('Kneeboard rendering requires a Qt application.')
    page = QImage(1440,2048,QImage.Format_RGB32)
    page.fill(QColor('#fffdf5'))
    p = QPainter(page)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    def box(x,y,w,h,color):
        p.fillRect(int(x),int(y),int(w),int(h),QColor(color))
    def label(x,y,width,value,size=40,color=INK,bold=True,right=False):
        font = QFont('Inter')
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
        for y in range(230,2048,54):
            box(0,y,1440,2,'#deebeb')
        box(102,0,3,2048,'#dd8884')
        box(111,0,2,2048,'#edbab2')
        for y in range(56,2048,88):
            p.setPen(Qt.NoPen)
            for dy,r,c in ((2,17,'#f1e9d6'),(-1,15,'#7c8b8d'),(1,13,'#233746')):
                p.setBrush(QColor(c))
                p.drawEllipse(49-r,y+dy-r,r*2,r*2)
            box(0,y-4,51,11,'#899ba2')
            box(0,y-3,51,4,'#e4e8e6')
        label(148,53,920,'THROUGH THE INFERNO    /    SINGLE PLAYER',29,TEAL)
        label(143,145,930,'Weather & navigation' if navigation else 'Radio & TACAN',87)
        logo = QImage(str(ROOT/'assets/brand/jet.webp'))
        if not logo.isNull():
            p.drawImage(1380-logo.scaledToHeight(161).width(),25,logo.scaledToHeight(161,Qt.SmoothTransformation))
        box(144,213,1242,4,INK)
        label(151,253,780,card.title.upper(),35)
        label(949,253,430,'02    /    WGS84' if navigation else 'FREQUENCIES   /   MHz AM',29,PINK,right=True)
        y = 302
        if card.snapshot:
            box(144,y,1242,111,'#e5efed')
            for i,(name,value) in enumerate(card.snapshot):
                x = 168+308*i
                label(x,y+30,284,name,24,TEAL)
                label(x,y+74,284,value,39)
            y += 132
        if navigation:
            for index,(heading,rows) in enumerate(card.sections,1):
                box(144,y,1242,64,INK)
                box(144,y,9,64,'#ea754c')
                label(172,y+32,930,f'{index:02}    {heading.upper()}',34,'#ffffff')
                label(1110,y+32,245,'WIND FROM' if index==1 else 'POSITION',25,'#ffffff',right=True)
                y += 64
                for name,value in rows:
                    label(169,y+36,305,name,33,BLUE)
                    label(480,y+36,875,value,41,PINK if name in ('DDM','MGRS') else TEAL if index==1 else INK,right=True)
                    y += 72
                    box(145,y-1,1240,2,'#a5c4c9')
                y += 18
            box(144,1955,1241,3,INK)
            label(151,1997,1230,card.note,30,BLUE,False)
            return page
        units = sum(1.52 if r.detail else 1 for _,rows in card.sections for r in rows)
        step = min(128,(1938-y-len(card.sections)*85)/max(1,units))
        for i,(name,rows) in enumerate(card.sections,1):
            box(144,y,1242,65,INK)
            box(144,y,9,65,'#ea754c')
            label(172,y+32,538,f'{i:02}    {name.upper()}',34,'#ffffff')
            label(729,y+32,264,'RADIO',26,'#ffffff',right=True)
            last = ('SERVICE' if card.snapshot else 'TERRAIN') if name.startswith('Airfield') else 'TACAN  /  ICLS'
            label(1009,y+32,353,last,26,'#ffffff',right=True)
            y += 65
            for row in rows:
                h = step*(1.52 if row.detail else 1)
                center = y+h/2
                label(168,center-(20 if row.detail else 0),572,row.name,43)
                if row.detail:
                    label(168,center+24,571,row.detail,32,BLUE,False)
                label(753,center,240,row.radio or '—',49,PINK,right=True)
                label(1010,center,352,row.nav or '—',39,TEAL,right=True)
                y += h
                box(145,y-1,1240,2,'#a5c4c9')
            y += 20
        if y < 1790:
            label(155,y+48,1190,'FLIGHT NOTES' if card.sections else 'No supported radio entries found. Check the mission briefing.',33,BLUE)
        box(144,1955,1241,3,INK)
        label(151,1997,1230,card.note,30,BLUE,False)
    finally:
        p.end()
    return page


def jpeg(model, mode, saved=None, navigation=False):
    if mode not in MODES[:2]:
        raise ValueError('Unknown kneeboard export mode')
    if navigation and mode != MODES[0]:
        raise ValueError('Page two requires Mission settings.')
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
        options = QWidget()
        panel = QVBoxLayout(options)
        panel.setSpacing(12)
        panel.addStretch()
        def caption(message):
            item = QLabel(message)
            item.setWordWrap(True)
            item.setStyleSheet('color:#b8cedf')
            panel.addWidget(item)
            return item
        self.pages = Choice()
        self.pages.setAccessibleName('Preview kneeboard page')
        self.pages.addItems(['1   Radio & TACAN', '2   Weather & navigation'])
        self.pages.currentIndexChanged.connect(lambda _: self.bind(self.model))
        panel.addWidget(self.pages)
        heading = caption('KNEEBOARD   /   EXPORT MIZ')
        heading.setStyleSheet('font-weight:bold;color:#7bd3ff')
        self.buttons = []
        for mode, description in zip(MODES, (
                'Refresh both pages on export, even without edits. Page two shows weather, the starting reference and Blue bullseye.',
                'One fixed radio sheet for all maps. Removes the generated weather page.',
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
