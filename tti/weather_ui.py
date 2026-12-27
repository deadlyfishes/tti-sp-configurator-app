"""Mission weather workspace. Network replies only populate a preview."""
import json
import math
import re
from zipfile import ZipFile

from tti.inputs import DecimalField, IntegerField, TimeField
from PySide6.QtCore import QSettings, QSize, Qt, QTime, QUrl
from PySide6.QtGui import QPixmap, QIcon
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QListWidget, QListWidgetItem, QTabWidget, QPushButton,
    QLabel, QPlainTextEdit, QScrollArea, QGroupBox, QAbstractItemView, QCheckBox, QGridLayout, QSizePolicy)
from tti.dropdowns import MenuCombo
from tti.weather import (BASES, CLOUDS, NAMES, LIMITS, PRESET, ARCHIVE, AIRFIELDS,
                         decode, describe, start_fields, limit_speed, limited_winds,
                         SURFACE, MPS_PER_KT, WIND_LEVELS, HIGH_SURFACE_KT)


def message(text):
    label = QLabel(text)
    label.setWordWrap(True)
    label.setTextFormat(Qt.PlainText)
    return label


def wind_warning(speed):
    if speed is None or round(speed/MPS_PER_KT, 1) < HIGH_SURFACE_KT:
        return ''
    return (f'High surface wind   •   {speed/MPS_PER_KT:.1f} kt. '
            'DCS may produce over 50 kt at 1,600 ft.')


class WeatherPanel(QWidget):
    def __init__(self, settings=None):
        super().__init__()
        self.settings = settings or QSettings('Through The Inferno', 'Mission Configurator')
        self.network = QNetworkAccessManager(self)
        self.reply = None
        self.model = None
        self.pending = {}
        self.syncing = False
        root = QVBoxLayout(self)
        bar = QHBoxLayout()
        root.addLayout(bar)
        bar.addWidget(QLabel('Mission time'))
        self.time = TimeField()
        self.time.setDisplayFormat('HH:mm:ss')
        self.time.timeChanged.connect(lambda t:self.edit('start_time',t.msecsSinceStartOfDay()//1000))
        bar.addWidget(self.time)
        self.status = message('')
        bar.addWidget(self.status,1)
        reset = QPushButton('Restore Weather && Time')
        reset.clicked.connect(self.restore)
        bar.addWidget(reset)
        columns = QHBoxLayout()
        root.addLayout(columns,1)
        self.tabs = QTabWidget()
        columns.addWidget(self.tabs,3)
        gallery = QWidget()
        self.tabs.addTab(gallery,'Cloud Presets')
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
        self.build_limits()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMinimumWidth(315)
        columns.addWidget(scroll,2)
        controls = QWidget()
        scroll.setWidget(controls)
        manual = QVBoxLayout(controls)
        self.inputs = {}
        self.knot_labels = {}
        self.wind_status = message('')
        self.wind_status.setStyleSheet('color: #ffca7c')
        for title,keys in [('Conditions',[k for k in LIMITS if k!='start_time' and not k.startswith('wind.')]),
                           ('Wind toward  ·  DCS',[k for k in LIMITS if k.startswith('wind.')])]:
            box = QGroupBox(title)
            manual.addWidget(box)
            form = QFormLayout(box)
            for key in keys:
                name,low,high = LIMITS[key]
                spin = DecimalField()
                spin.setDecimals(0 if key in ('clouds.density','clouds.iprecptns') else 2)
                spin.setRange(low,high)
                spin.setKeyboardTracking(False)
                spin.valueChanged.connect(lambda value,k=key:self.edit(k,value))
                self.inputs[key]=spin
                if key in self.caps:
                    row = QHBoxLayout()
                    row.addWidget(spin,1)
                    self.knot_labels[key] = QLabel()
                    row.addWidget(self.knot_labels[key])
                    form.addRow(name,row)
                    if key == SURFACE:
                        form.addRow(self.wind_status)
                else:
                    form.addRow(name,spin)
        manual.addWidget(message('Manual edits are included in Export New MIZ. Wind direction is where the air moves. METAR reports where it comes from.'))
        manual.addStretch()

    def build_limits(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.limits_index = self.tabs.addTab(scroll, 'Wind Limits')
        panel = QWidget()
        scroll.setWidget(panel)
        layout = QVBoxLayout(panel)
        layout.addWidget(message('Saved on this computer. The MIZ stores only the resulting winds.'))
        scale = QGroupBox('Live Weather / METAR')
        layout.addWidget(scale)
        form = QFormLayout(scale)
        self.percent = IntegerField()
        self.percent.setRange(0,100)
        self.percent.setSuffix(' %')
        self.percent.setKeyboardTracking(False)
        self.percent.setValue(self.settings.value('wind/percent',50,type=int))
        form.addRow('Surface wind multiplier',self.percent)
        form.addRow(message('50% turns 18 kt into 9 kt before limits. Use 100% for full speed.'))
        box = QGroupBox('Maximum Speeds')
        layout.addWidget(box)
        grid = QGridLayout(box)
        for i,title in enumerate(('Limit layer','Maximum','Current → limited')):
            grid.addWidget(QLabel(title),0,i)
        self.caps = {}
        for i,(level,name) in enumerate(WIND_LEVELS.items(),1):
            key = 'wind.'+level+'.speed'
            toggle = QCheckBox(name)
            toggle.setChecked(self.settings.value('wind/'+level+'/enabled',key==SURFACE,type=bool))
            field = IntegerField()
            field.setRange(0,194)
            field.setSuffix(' kt')
            field.setAccessibleName(name+' maximum in knots')
            field.setKeyboardTracking(False)
            field.setValue(self.settings.value('wind/'+level+'/knots',25,type=int))
            field.setEnabled(toggle.isChecked())
            toggle.toggled.connect(field.setEnabled)
            value = QLabel()
            self.caps[key] = toggle,field,value
            for j,widget in enumerate((toggle,field,value)):
                grid.addWidget(widget,i,j)
            toggle.toggled.connect(self.limits_changed)
            field.valueChanged.connect(self.limits_changed)
        self.percent.valueChanged.connect(self.limits_changed)
        self.cap_warning = message('25 kt at the surface is high. DCS can more than double it at 1,600 ft.')
        self.cap_warning.setStyleSheet('color: #ffca7c')
        layout.addWidget(self.cap_warning)
        self.apply_limits = QPushButton('Apply Limits to Current Winds')
        self.apply_limits.clicked.connect(self.cap_current)
        layout.addWidget(self.apply_limits)
        layout.addWidget(message('Limits apply to manual edits and imported surface wind. Applying limits to current winds skips the multiplier.'))
        layout.addStretch()
        self.refresh_wind()

    def limits(self):
        return {key:field.value() if toggle.isChecked() else None
                for key,(toggle,field,_) in self.caps.items()}

    def limits_changed(self):
        self.settings.setValue('wind/percent',self.percent.value())
        for key,(toggle,field,_) in self.caps.items():
            prefix = 'wind/'+key.split('.')[1]+'/'
            self.settings.setValue(prefix+'enabled',toggle.isChecked())
            self.settings.setValue(prefix+'knots',field.value())
        self.refresh_wind()
        if self.summary.toPlainText():
            self.preview()

    def refresh_wind(self, notice=''):
        limits = self.limits()
        cap = limits[SURFACE]
        summary = f'{self.percent.value()}% of METAR wind   •   '+(f'{cap} kt max' if cap is not None else 'No surface limit')
        self.wind_link.setText(summary+'   •   Edit limits')
        self.cap_warning.setVisible(cap is None or cap >= HIGH_SURFACE_KT)
        if not self.model:
            return
        w = self.model.weather
        values = {key:speed for key,speed in (w.original | w.changes).items() if key not in w.ambiguous}
        reductions = limited_winds(values,limits)
        for key,(_,_,label) in self.caps.items():
            current = f'{values[key]/MPS_PER_KT:.1f} kt' if key in values else 'N/A'
            self.knot_labels[key].setText(current)
            label.setText(current+(f' → {limits[key]} kt' if key in reductions else ''))
        self.apply_limits.setEnabled(bool(reductions))
        warning = wind_warning(values.get(SURFACE))
        if reductions:
            warning += ' Open Wind Limits to reduce existing speeds above the maximum.'
        self.wind_status.setText(' '.join((notice,warning)).strip())
        self.wind_status.setVisible(bool(self.wind_status.text()))

    def cap_current(self):
        weather = self.model.weather
        changes = limited_winds(weather.original | weather.changes,self.limits())
        weather.update(changes)
        self.sync()

    def build_reports(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        panel = QWidget()
        scroll.setWidget(panel)
        self.tabs.addTab(scroll,'Live Weather / METAR')
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(8,4,8,4)
        layout.setSpacing(4)
        self.station = MenuCombo()
        self.station.currentIndexChanged.connect(self.station_changed)
        layout.addWidget(self.station)
        row = QHBoxLayout()
        layout.addLayout(row)
        self.code = QLineEdit()
        self.code.setMaxLength(4)
        self.code.setPlaceholderText('Enter an ICAO code')
        row.addWidget(self.code,1)
        self.fetch = QPushButton('Fetch METAR')
        self.fetch.clicked.connect(self.lookup)
        row.addWidget(self.fetch)
        self.source = message('')
        layout.addWidget(self.source)
        self.raw = QPlainTextEdit()
        self.raw.setPlaceholderText('Paste one METAR or SPECI report here…')
        self.raw.setFixedHeight(2*self.raw.fontMetrics().lineSpacing()+10)
        layout.addWidget(self.raw)
        self.wind_link = QPushButton()
        self.wind_link.clicked.connect(lambda:self.tabs.setCurrentIndex(self.limits_index))
        layout.addWidget(self.wind_link)
        row = QHBoxLayout()
        layout.addLayout(row)
        row.addWidget(QLabel('Field elevation (m MSL)'))
        self.elevation = DecimalField()
        self.elevation.setRange(-500,6000)
        self.elevation.setDecimals(0)
        row.addWidget(self.elevation)
        preview = QPushButton('Preview')
        preview.clicked.connect(self.preview)
        row.addWidget(preview)
        self.summary = QPlainTextEdit()
        self.summary.setReadOnly(True)
        self.summary.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Ignored)
        self.summary.setMinimumHeight(4*self.summary.fontMetrics().lineSpacing()+10)
        layout.addWidget(self.summary,1)
        self.report_warning = message('')
        self.report_warning.setStyleSheet('color: #ffca7c')
        layout.addWidget(self.report_warning)
        self.apply_btn = QPushButton('Apply Preview to Mission')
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
            spin.setEnabled(key in values and key not in weather.ambiguous)
        self.gallery.setEnabled(PRESET in values)
        index = next((i for i,c in enumerate(CLOUDS) if c['lua_id']==values.get(PRESET)),-1)
        self.gallery.setCurrentRow(index)
        self.syncing = False
        self.info()
        self.refresh_wind()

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
            notice = ''
            if key in self.caps:
                cap = self.limits()[key]
                limited = limit_speed(value,cap)
                if limited != value:
                    value = limited
                    notice = f'{WIND_LEVELS[key.split(".")[1]]} limited to {cap} kt.'
            self.model.weather.update({key:value})
            if notice:
                self.sync()
            else:
                self.info()
            if key in self.caps:
                self.refresh_wind(notice)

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
        self.report_warning.hide()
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
            changes,note = decode(self.raw.toPlainText(),self.elevation.value(),
                                  wind_percent=self.percent.value(),max_surface_kt=self.limits()[SURFACE])
            self.model.weather.validate(changes)
        except ValueError as exc:
            self.summary.setPlainText(str(exc))
            return
        self.pending = changes
        warning = wind_warning(changes.get(SURFACE))
        self.report_warning.setText(warning)
        self.report_warning.setVisible(bool(warning))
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
            self.report_warning.hide()
            self.summary.appendPlainText('\nApplied. Export New MIZ to save.')

