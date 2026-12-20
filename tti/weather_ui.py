"""Mission weather workspace. Network replies only populate a preview."""
import json
import math
import re
from zipfile import ZipFile

from PySide6.QtCore import QSize, Qt, QTime, QUrl
from PySide6.QtGui import QPixmap, QIcon
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QListWidget, QListWidgetItem, QTabWidget, QTimeEdit, QPushButton,
    QLabel, QDoubleSpinBox, QPlainTextEdit, QScrollArea, QGroupBox, QAbstractItemView)
from tti.dropdowns import MenuCombo
from tti.weather import (BASES, CLOUDS, NAMES, LIMITS, PRESET, ARCHIVE, AIRFIELDS,
                         decode, describe, start_fields)


def message(text):
    label = QLabel(text)
    label.setWordWrap(True)
    label.setTextFormat(Qt.PlainText)
    return label


class WeatherPanel(QWidget):
    def __init__(self):
        super().__init__()
        self.network = QNetworkAccessManager(self)
        self.reply = None
        self.model = None
        self.pending = {}
        self.syncing = False
        root = QVBoxLayout(self)
        bar = QHBoxLayout()
        root.addLayout(bar)
        bar.addWidget(QLabel('Mission time'))
        self.time = QTimeEdit()
        self.time.setDisplayFormat('HH:mm:ss')
        self.time.timeChanged.connect(lambda t:self.edit('start_time',t.msecsSinceStartOfDay()//1000))
        bar.addWidget(self.time)
        self.status = message('')
        bar.addWidget(self.status,1)
        reset = QPushButton('Restore weather && time')
        reset.clicked.connect(self.restore)
        bar.addWidget(reset)
        columns = QHBoxLayout()
        root.addLayout(columns,1)
        self.tabs = QTabWidget()
        columns.addWidget(self.tabs,3)
        gallery = QWidget()
        self.tabs.addTab(gallery,'Cloud presets')
        left = QVBoxLayout(gallery)
        search = QLineEdit()
        search.setPlaceholderText('Filter by name, description or cloud cover…')
        search.setClearButtonEnabled(True)
        left.addWidget(search)
        self.gallery = QListWidget()
        self.gallery.setIconSize(QSize(126,72))
        self.gallery.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.gallery.setWordWrap(True)
        self.gallery.setSpacing(2)
        left.addWidget(self.gallery)
        with ZipFile(ARCHIVE) as z:
            for row in CLOUDS:
                title = row['name'] if row['lua_id'] else 'No preset  ·  legacy clouds'
                desc = row['description'] or 'Use the mission’s legacy density and precipitation'
                item = QListWidgetItem(title+'\n'+desc)
                if row['thumbnail']:
                    pix = QPixmap()
                    pix.loadFromData(z.read(row['thumbnail']))
                    item.setIcon(QIcon(pix))
                item.setSizeHint(QSize(0,80))
                item.setToolTip((row['metar'] or '')+'   '+(row['lua_id'] or ''))
                self.gallery.addItem(item)
        search.textChanged.connect(self.filter)
        self.search = search
        self.gallery.currentRowChanged.connect(self.choose)
        self.cloud_note = message('')
        left.addWidget(self.cloud_note)
        self.build_reports()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMinimumWidth(315)
        columns.addWidget(scroll,2)
        controls = QWidget()
        scroll.setWidget(controls)
        manual = QVBoxLayout(controls)
        self.inputs = {}
        for title,keys in [('Conditions',[k for k in LIMITS if k!='start_time' and not k.startswith('wind.')]),
                           ('Wind toward  ·  DCS',[k for k in LIMITS if k.startswith('wind.')])]:
            box = QGroupBox(title)
            manual.addWidget(box)
            form = QFormLayout(box)
            for key in keys:
                name,low,high = LIMITS[key]
                spin = QDoubleSpinBox()
                spin.setDecimals(0 if key in ('clouds.density','clouds.iprecptns') else 2)
                spin.setRange(low,high)
                spin.setKeyboardTracking(False)
                spin.valueChanged.connect(lambda value,k=key:self.edit(k,value))
                self.inputs[key]=spin
                form.addRow(name,spin)
        manual.addWidget(message('Manual edits are included in Export MIZ. Wind direction is where the air moves. METAR reports where it comes from.'))
        manual.addStretch()
        from tti.mission_ui import OptionsPanel
        self.options=OptionsPanel()
        self.tabs.addTab(self.options,'Mission options')
        self.tabs.currentChanged.connect(lambda i:scroll.setVisible(i!=2))

    def build_reports(self):
        panel = QWidget()
        self.tabs.addTab(panel,'Live weather / METAR')
        layout = QVBoxLayout(panel)
        layout.addWidget(message('Select a reporting station or enter its ICAO code. Fetching a report leaves the mission unchanged.'))
        self.station = MenuCombo()
        self.station.currentIndexChanged.connect(self.station_changed)
        layout.addWidget(self.station)
        row = QHBoxLayout()
        layout.addLayout(row)
        self.code = QLineEdit()
        self.code.setMaxLength(4)
        self.code.setPlaceholderText('ICAO')
        row.addWidget(self.code,1)
        self.fetch = QPushButton('Fetch METAR')
        self.fetch.clicked.connect(self.lookup)
        row.addWidget(self.fetch)
        self.source = message('')
        layout.addWidget(self.source)
        self.raw = QPlainTextEdit()
        self.raw.setPlaceholderText('Paste one METAR or SPECI report here…')
        self.raw.setMaximumHeight(95)
        layout.addWidget(self.raw)
        row = QHBoxLayout()
        layout.addLayout(row)
        row.addWidget(QLabel('Field elevation (m MSL)'))
        self.elevation = QDoubleSpinBox()
        self.elevation.setRange(-500,6000)
        self.elevation.setDecimals(0)
        row.addWidget(self.elevation)
        preview = QPushButton('Preview')
        preview.clicked.connect(self.preview)
        row.addWidget(preview)
        self.summary = QPlainTextEdit()
        self.summary.setReadOnly(True)
        layout.addWidget(self.summary,1)
        self.apply_btn = QPushButton('Apply preview to mission')
        self.apply_btn.setObjectName('primary')
        self.apply_btn.clicked.connect(self.apply_report)
        layout.addWidget(self.apply_btn)
        self.raw.textChanged.connect(self.invalidate)
        self.elevation.valueChanged.connect(self.invalidate)
        self.code.textChanged.connect(self.invalidate)
        self.code.textEdited.connect(self.manual_station)

    def manual_station(self):
        self.station.blockSignals(True)
        self.station.setCurrentText('Enter a station manually')
        self.station.blockSignals(False)
        self.source.clear()
        self.raw.clear()
        self.elevation.setValue(0)

    def station_changed(self):
        self.raw.clear()
        self.elevation.setValue(0)
        self.code.setText(self.station.currentData() or '')
        self.source.setText('No mapped station here. Select a nearby airport or paste a report.'
                            if not self.code.text() else '')

    def bind(self,model):
        self.options.bind(model.options)
        if self.model is not model:
            self.cancel()
            self.model = model
            self.raw.clear()
            self.elevation.setValue(0)
            self.search.clear()
            self.invalidate()
            self.tabs.setCurrentIndex(0)
            self.station.clear()
            starts = start_fields(model)
            for name,code in starts.items():
                self.station.addItem('Player start  ·  '+name+('  /  '+code if code!='-' else '  /  unmapped'),
                                     code if code!='-' else '')
            self.station.addItem('Enter a station manually','')
            fields = AIRFIELDS.get(model.weather.theatre,[])
            origin = next((f for f in fields if f[1] in starts),None)
            choices = []
            for _,name,x,y,code in fields:
                if code!='-' and name not in starts:
                    distance = round(math.hypot(origin[2]-x,origin[3]-y)/1000) if origin else 0
                    label = name+'  /  '+code
                    if origin:
                        label += f'   •   {distance} km from {origin[1]}'
                    choices.append((distance,label,code))
            for _,label,code in sorted(choices):
                self.station.addItem(label,code)
        self.sync()

    def sync(self):
        self.syncing = True
        weather = self.model.weather
        values = weather.original | weather.changes
        self.time.setEnabled('start_time' in values)
        self.time.setTime(QTime.fromMSecsSinceStartOfDay(int(values.get('start_time',0))%86400*1000))
        for key,spin in self.inputs.items():
            spin.setValue(values.get(key,0))
            spin.setEnabled(key in values)
        self.gallery.setEnabled(PRESET in values)
        index = next((i for i,c in enumerate(CLOUDS) if c['lua_id']==values.get(PRESET)),-1)
        self.gallery.setCurrentRow(index)
        self.syncing = False
        self.info()

    def info(self):
        w = self.model.weather
        cloud = w.changes.get(PRESET,w.original.get(PRESET))
        self.status.setText(f"  {NAMES.get(cloud,cloud) or 'No preset'}   •   {len(w.changes)} edits")
        for key in ('clouds.density','clouds.iprecptns'):
            self.inputs[key].setEnabled(cloud is None and key in w.original)
        entry = next((x for x in CLOUDS if x['lua_id']==cloud),{})
        hint = (entry.get('metar') or 'Legacy cloud settings') if entry else 'Imported preset preserved'
        if cloud in BASES:
            low,high = BASES[cloud]
            hint += f'   •   Suggested base {low:,}–{high:,} m'
        self.cloud_note.setText(hint)

    def edit(self,key,value):
        if not self.syncing and self.model:
            self.model.weather.update({key:value})
            self.info()

    def filter(self,text):
        for i,c in enumerate(CLOUDS):
            item = self.gallery.item(i)
            item.setHidden(text.casefold() not in (item.text()+' '+item.toolTip()).casefold())

    def choose(self,index):
        if index>=0:
            self.edit(PRESET,CLOUDS[index]['lua_id'])

    def restore(self):
        self.model.weather.changes.clear()
        self.search.clear()
        self.sync()

    def invalidate(self):
        self.pending = {}
        self.apply_btn.setEnabled(False)
        self.summary.clear()
        self.cancel()

    def cancel(self):
        if self.reply is not None:
            reply,self.reply = self.reply,None
            self.fetch.setEnabled(True)
            reply.abort()

    def lookup(self):
        code = self.code.text().strip().upper()
        self.invalidate()
        if not re.fullmatch('[A-Z][A-Z0-9]{3}',code):
            self.source.setText('Enter a four-character station code.')
            return
        self.raw.clear()
        self.elevation.setValue(0)
        self.source.setText('Checking Aviation Weather Center…')
        req = QNetworkRequest(QUrl('https://aviationweather.gov/api/data/metar?ids='+code+'&format=json'))
        req.setRawHeader(b'User-Agent',b'TTI-Mission-Configurator/0.15 (throughtheinferno.com)')
        req.setTransferTimeout(12000)
        self.fetch.setEnabled(False)
        self.reply = reply = self.network.get(req)
        reply.finished.connect(lambda:self.receive(reply,code))

    def receive(self,reply,code):
        reply.deleteLater()
        if reply is not self.reply:
            return
        self.reply = None
        self.fetch.setEnabled(True)
        try:
            if reply.error()!=QNetworkReply.NoError:
                raise ValueError(reply.errorString())
            results = json.loads(bytes(reply.readAll()) or b'[]')
            record = next(x for x in results if x.get('icaoId')==code)
            self.raw.setPlainText(record['rawOb'])
            self.elevation.setValue(float(record.get('elev') or 0))
            self.source.setText(str(record.get('name') or code)+'   •   Verify elevation before applying.')
            self.preview()
        except (ValueError,TypeError,StopIteration,KeyError,AttributeError) as exc:
            self.source.setText(f'{code}  •  {str(exc) or "No current report"}. Try another station or paste a METAR.')

    def preview(self):
        self.invalidate()
        try:
            changes,note = decode(self.raw.toPlainText(),self.elevation.value())
            self.model.weather.validate(changes)
        except ValueError as exc:
            self.summary.setPlainText(str(exc))
            return
        self.pending = changes
        self.summary.setPlainText('\n'.join([note]+[
            LIMITS.get(k,('Cloud preset',))[0]+'   '+describe(k,v) for k,v in changes.items()
        ]+['','Only listed fields change. Mission date and time stay unchanged.']))
        self.apply_btn.setEnabled(True)

    def apply_report(self):
        if self.pending:
            self.model.weather.update(self.pending)
            self.search.clear()
            self.sync()
            self.pending = {}
            self.apply_btn.setEnabled(False)
            self.summary.appendPlainText('\nApplied. Export MIZ to save.')

