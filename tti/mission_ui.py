from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QLabel,
    QScrollArea,QCheckBox,QSpinBox,QPushButton,QDialog,QLineEdit)
from tti.dropdowns import MenuCombo
from tti.mission_options import NAMES, CHOICES


class OptionsPanel(QWidget):
    def __init__(self):
        super().__init__()
        layout=QVBoxLayout(self)
        note=QLabel('Check Enforce to override pilot settings in the exported MIZ. DCS ignores overrides if “No force from mission, use mine” is selected.')
        note.setWordWrap(True)
        layout.addWidget(note)
        tools=QHBoxLayout()
        layout.addLayout(tools)
        self.search=QLineEdit(placeholderText='Find an option…')
        self.search.setClearButtonEnabled(True)
        tools.addWidget(self.search,1)
        self.count=QLabel()
        tools.addWidget(self.count)
        reset=QPushButton('Restore mission options')
        reset.clicked.connect(self.restore)
        tools.addWidget(reset)
        scroll=QScrollArea()
        scroll.setWidgetResizable(True)
        layout.addWidget(scroll,1)
        body=QWidget()
        scroll.setWidget(body)
        grid=QGridLayout(body)
        grid.setVerticalSpacing(5)
        grid.setAlignment(Qt.AlignTop)
        self.rows={}
        for col in (0,4):
            for i,title in enumerate(('Enforce','Option','Value')):
                grid.addWidget(QLabel(title,objectName='muted'),0,col+i)
            grid.setColumnStretch(col+1,1)
        grid.setColumnMinimumWidth(3,20)
        for i,(k,title) in enumerate(NAMES.items()):
            check=QCheckBox()
            check.setAccessibleName('Enforce '+title)
            label=QLabel(title)
            label.setWordWrap(True)
            if k in CHOICES:
                value=MenuCombo()
                for key,name in CHOICES[k].items():
                    value.addItem(name,key)
                signal=value.currentIndexChanged
            elif k=='birds':
                value=QSpinBox()
                value.setRange(0,100)
                value.setSuffix(' %')
                signal=value.valueChanged
            else:
                value=QCheckBox()
                signal=value.toggled
            value.setAccessibleName(title)
            self.rows[k]=(check,label,value)
            for j,widget in enumerate(self.rows[k]):
                grid.addWidget(widget,i%13+1,(i//13)*4+j)
            check.toggled.connect(lambda _,key=k:self.edit(key))
            signal.connect(lambda _,key=k:self.edit(key))
        self.search.textChanged.connect(self.filter)

    def filter(self,text):
        for k,row in self.rows.items():
            for widget in row:
                widget.setVisible(text.casefold() in (NAMES[k]+' '+k).casefold())

    def bind(self,options):
        if getattr(self,'options',None) is not options:
            self.search.clear()
        self.options=options
        for k,(check,label,value) in self.rows.items():
            current=options.changes.get(k,options.original.get(k))
            val=options.defaults[k] if current is None else current
            check.blockSignals(True)
            value.blockSignals(True)
            check.setChecked(current is not None)
            check.setEnabled(k not in options.blocked)
            label.setToolTip('Unsupported format preserved' if k in options.blocked else k)
            if k in CHOICES:
                value.setCurrentIndex(value.findData(val))
            elif k=='birds':
                value.setValue(val)
            else:
                value.setChecked(val)
                value.setText('On' if val else 'Off')
            value.setEnabled(check.isChecked() and check.isEnabled())
            check.blockSignals(False)
            value.blockSignals(False)
        self.update_count()

    def update_count(self):
        n=sum(row[0].isChecked() for row in self.rows.values())
        self.count.setText(f'{n} enforced  •  {len(self.options.changes)} edited')

    def edit(self,k):
        check,_,value=self.rows[k]
        value.setEnabled(check.isChecked())
        if k in CHOICES:
            val=value.currentData()
        elif k=='birds':
            val=value.value()
        else:
            val=value.isChecked()
            value.setText('On' if val else 'Off')
        if not check.isChecked():
            val=None
        if val==self.options.original.get(k):
            self.options.changes.pop(k,None)
        else:
            self.options.changes[k]=val
        self.update_count()

    def restore(self):
        self.options.changes.clear()
        self.bind(self.options)


COLORS=['#49cbea','#ee9562','#ac92ff','#66d59b','#ebc55a']


class Pie(QWidget):
    def __init__(self,widths):
        super().__init__()
        self.widths=widths
        self.setFixedSize(260,260)

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        total=sum(self.widths)
        angle=90*16
        for color,width in zip(COLORS,self.widths):
            if width:
                span=round(5760*width/total)
                p.setPen(QPen(QColor(color),54,Qt.SolidLine,Qt.FlatCap))
                p.drawArc(QRectF(35,35,190,190),angle,-span)
                angle-=span
        p.setPen(QColor('#e7f4ff'))
        p.drawText(self.rect(),Qt.AlignCenter,f'{total:g} NM\ncombined width' if total else 'No active ranges')
        p.end()


class BandDialog(QDialog):
    def __init__(self,parent,bands):
        super().__init__(parent)
        self.setWindowTitle('Mission distance bands')
        self.setMinimumWidth(720)
        layout=QVBoxLayout(self)
        layout.addWidget(QLabel('Distance band widths',objectName='heading'))
        layout.addWidget(QLabel('Each slice compares maximum minus minimum distance. Overlapping bands count separately.'))
        widths=[hi-lo if not ignore and 0<=lo<hi else 0 for _,lo,hi,ignore in bands]
        row=QHBoxLayout()
        layout.addLayout(row)
        row.addWidget(Pie(widths))
        grid=QGridLayout()
        row.addLayout(grid,1)
        for col,name in enumerate(['Mission','Range (NM)','Width','Share']):
            grid.addWidget(QLabel(name,objectName='muted'),0,col)
        for i,((name,lo,hi,ignore),width,color) in enumerate(zip(bands,widths,COLORS),1):
            status='Any zone' if ignore else 'Invalid range' if lo<0 or hi<lo else f'{lo:g} – {hi:g}'
            for col,text in enumerate([name,status,f'{width:g} NM' if width else '—',
                                       f'{width/sum(widths):.1%}' if width else '—']):
                label=QLabel(text)
                if col==0:
                    label.setStyleSheet('color:'+ (color if width else '#a0afbe'))
                grid.addWidget(label,i,col)
        layout.addWidget(QLabel('Random zones and zero or invalid widths are excluded. Slice sizes do not predict spawn chance.'))
        close=QPushButton('Close')
        close.clicked.connect(self.accept)
        layout.addWidget(close,0,Qt.AlignRight)
