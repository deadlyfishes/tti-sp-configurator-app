"""Distance Bands in nautical miles, with a shared DCS zone preview."""

from tti.inputs import DecimalField, Choice
from tti.directions import direction_key, parse, STRENGTH, direction_errors, preferred, caption as direction_text
from tti.core import quote, unquote
from PySide6.QtCore import Qt, QPointF, QRectF, Signal, QSignalBlocker, QLocale
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QWidget, QFrame, QLabel, QCheckBox, QPushButton,
    QHBoxLayout, QVBoxLayout, QScrollArea, QSizePolicy, QListWidget, QListWidgetItem, QGridLayout,
)
from tti.qol import different, reset_field
from tti.bands import BAND_NAMES, COLORS
from tti.zone_map import ZoneMap, IN_RANGE, zones_in_range
from tti.band_references import GROUPS, CARRIERS, INTERVAL, REFERENCE_KEYS, selection
from tti.zones import current

SOURCE = 'Mission Settings.lua'
SCALES = {'MR': 100, 'AG': 300, 'SEAD': 400, 'AGH': 30, 'INF': 30}


def keys(prefix):
    return (prefix + '_MissionDist_Min', prefix + '_MissionDist_Max', 'randomAnyZone_' + prefix)


class RangeSlider(QWidget):
    """Drag an endpoint or translate the interval without changing its width."""
    changed = Signal(float, float)
    released = Signal()
    margin = 19

    def __init__(self, color):
        super().__init__()
        self.color = QColor(color)
        self.low, self.high, self.limit = 0, 1, 1
        self.drag = None
        self.hover_part = None
        self.setMinimumWidth(160)
        self.setFixedHeight(43)
        self.setMouseTracking(True)
        self.setToolTip('Drag a handle to set a limit, or drag the colored bar to move both limits.')

    def x(self, value):
        return self.margin + value * (self.width() - self.margin*2) / self.limit

    def set_range(self, low, high, scale):
        self.low, self.high = low, high
        # Keep the axis steady during a drag. Reaching the edge adds headroom.
        if self.drag is None:
            self.limit = scale
            while high >= self.limit:
                self.limit *= 2
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        tint = self.color if self.isEnabled() else QColor('#82909a')
        left, right = round(self.x(self.low)), round(self.x(self.high))
        y = 11
        rail = self.width() - 2*self.margin
        p.fillRect(self.margin, y-2, rail, 5, QColor('#0b1115'))
        p.fillRect(self.margin, y, rail, 1, QColor('#667782'))
        hover = self.hover_part if self.isEnabled() and self.drag is None else None
        glow = QColor(tint)
        glow.setAlpha(65)
        if hover == 2:
            p.fillRect(left, y-5, right-left, 11, glow)
        p.fillRect(left, y-2, right-left, 5, tint.lighter(130) if hover == 2 else tint)
        font = p.font()
        font.setPixelSize(11)
        p.setFont(font)
        ticks = 5 if rail >= 270 else 2
        p.setPen(QColor('#bfcbd2'))
        for i in range(ticks*5+1):
            value = self.limit * i / (ticks*5)
            x = round(self.x(value))
            p.drawLine(x, 19, x, 25 if i%5 == 0 else 21)
            if i%5 == 0:
                p.drawText(QRectF(x-24, 25, 48, 17), Qt.AlignCenter, f'{value:g}')
        # Opposed stops share an edge at equal limits. The tick marks stay visible.
        for i, x in enumerate((left, right)):
            start = x if i else x-10
            if hover == i:
                p.fillRect(start-4, 0, 18, 21, glow)
            p.fillRect(start-1, 2, 12, 17, QColor('#10181c'))
            p.fillRect(start, 3, 10, 15, QColor('#ffffff') if self.drag in (i,2) or hover == i else tint)
            for offset in (3,6):
                p.fillRect(start+offset, 6, 1, 9, QColor('#344349'))
        p.end()

    def hit(self, x):
        lo, hi = self.x(self.low), self.x(self.high)
        if lo + 10 < x < hi - 10:
            return 2
        return 0 if x < (lo + hi)/2 else 1

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton:
            return
        x = event.position().x()
        self.hover_part = None
        self.drag = self.hit(x)
        self.initial = (self.low, self.high)
        self.start = x
        self.pressed_handle = None
        self.setCursor(Qt.ClosedHandCursor)
        if self.drag != 2:
            center = self.x(self.initial[self.drag])
            # Center clicks land on the nearest pixel. Measure from the exact
            # handle position so rounding both ends cannot add a nautical mile.
            if abs(x - center) <= 0.5:
                self.start = center
                self.pressed_handle = x
            elif abs(x - center) > 10:
                self.start = center
                self.move_to(x)
        self.update()

    def leaveEvent(self, event):
        self.hover_part = None
        self.update()
        super().leaveEvent(event)

    def mouseMoveEvent(self, event):
        x = event.position().x()
        if self.drag is None:
            part = self.hit(x)
            self.setCursor(Qt.OpenHandCursor if part == 2 else Qt.SizeHorCursor)
            if event.position().y() > 21 or not self.x(self.low)-11 <= x <= self.x(self.high)+11:
                part = None
            if part != self.hover_part:
                self.hover_part = part
                self.update()
        else:
            self.move_to(x)

    def move_to(self, x):
        lo, hi = self.initial
        delta = round((x - self.start) * self.limit / (self.width() - 2*self.margin))
        if x == self.pressed_handle:
            delta = 0
        # Overlapping handles separate in the direction of the first movement.
        if lo == hi and delta and self.low == self.high:
            self.drag = 0 if delta < 0 else 1
        if self.drag == 0:
            lo = min(hi, max(0, lo + delta))
        elif self.drag == 1:
            hi = max(lo, min(self.limit, hi + delta))
        else:
            shift = min(self.limit - hi, max(-lo, delta))
            lo, hi = lo + shift, hi + shift
        if (lo, hi) != (self.low, self.high):
            self.changed.emit(lo, hi)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.drag is not None:
            self.move_to(event.position().x())
            self.drag = None
            self.unsetCursor()
            self.released.emit()
            self.update()


class Distance(DecimalField):
    def textFromValue(self, value):
        return f'{value:.3f}'.rstrip('0').rstrip('.')



class BandRow(QFrame):
    edited = Signal()
    restore = Signal()

    def __init__(self, prefix, name, color):
        super().__init__()
        self.prefix, self.name = prefix, name
        self.setObjectName('panel')
        self.setMaximumHeight(118)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 6, 12, 4)
        layout.setSpacing(3)
        header = QHBoxLayout()
        layout.addLayout(header)
        title = QLabel(name)
        title.setStyleSheet(f'font-size:15px; font-weight:700; color:{color}')
        header.addWidget(title, 1)
        header.setSpacing(6)
        self.count = QLabel('', objectName='muted')
        coverage = QHBoxLayout()
        layout.addLayout(coverage)
        coverage.addWidget(self.count, 1)
        self.any_zone = QCheckBox('Ignore Distance Band Limits')
        self.any_zone.setStyleSheet('font-size:12px')
        self.any_zone.setAccessibleName(name + ' • Ignore Distance Band Limits')
        self.any_zone.setToolTip('Ignore both limits and keep their values for later.')
        self.any_zone.toggled.connect(self.update_values)
        coverage.addWidget(self.any_zone)
        self.directions = ()
        self.compass = QPushButton('Any Direction', objectName='photoControl')
        self.compass.setAccessibleName(name + ' preferred directions')
        header.addWidget(self.compass)
        self.solo = QPushButton('Focus', objectName='photoControl')
        self.solo.setToolTip('Focus on this mission type or return to all bands without changing the mission.')
        header.addWidget(self.solo)
        self.reset = QPushButton('Reset', objectName='photoControl')
        self.reset.setToolTip('Restore the imported range, directions and checkbox state.')
        self.reset.clicked.connect(lambda: self.restore.emit())
        header.addWidget(self.reset)
        line = QHBoxLayout()
        layout.addLayout(line)
        self.slider = RangeSlider(color)
        self.slider.setAccessibleName(name + ' distance in nautical miles')
        self.slider.changed.connect(self.set_distances)
        self.slider.released.connect(self.sync)
        self.low, self.high = Distance(), Distance()
        for spin, label in ((self.low, 'Min'), (self.high, 'Max')):
            spin.setLocale(QLocale.c())
            spin.setPrefix(label + ' ')
            spin.setDecimals(3)
            spin.setRange(0, 1_000_000_000)
            spin.setSuffix(' NM')
            spin.setAccessibleName(name + ' ' + label + ' in nautical miles')
            spin.setKeyboardTracking(False)
            spin.setFixedWidth(116)
            spin.setFocusPolicy(Qt.StrongFocus)
            spin.valueChanged.connect(self.update_values)
            if spin is self.high:
                line.addWidget(self.slider, 1)
            line.addWidget(spin)

    def set_distances(self, lo, hi):
        with QSignalBlocker(self.low), QSignalBlocker(self.high):
            self.low.setMaximum(hi)
            self.high.setMinimum(lo)
            self.low.setValue(lo)
            self.high.setValue(hi)
        self.update_values()

    def update_values(self):
        self.sync()
        self.edited.emit()

    def sync(self):
        lo, hi, skip = self.values()
        self.low.setMaximum(hi)
        self.high.setMinimum(lo)
        for control in (self.low, self.high, self.slider):
            control.setEnabled(not skip)
        self.compass.setEnabled(not skip)
        self.slider.set_range(lo, hi, SCALES[self.prefix])

    def values(self):
        return self.low.value(), self.high.value(), self.any_zone.isChecked()


class BandEditor(QWidget):
    def __init__(self, window):
        super().__init__()
        self.owner = window
        self.selected = None
        self.rows = {}
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setMinimumWidth(430)
        outer.addWidget(self.scroll, 3)
        cards = QWidget()
        self.scroll.setWidget(cards)
        layout = QVBoxLayout(cards)
        layout.setContentsMargins(0, 0, 4, 0)
        layout.setSpacing(5)
        self.view = window.band_view
        self.refs = QFrame(objectName='panel')
        grid = QGridLayout(self.refs)
        grid.setContentsMargins(12, 8, 12, 9)
        grid.setVerticalSpacing(4)
        grid.addWidget(QLabel('STARTING REFERENCES', objectName='metricLabel'), 0, 0, 1, 2)
        self.restore_refs = QPushButton('Reset', objectName='photoControl')
        self.restore_refs.setToolTip('Restore references, carrier update interval and direction preference.')
        self.restore_refs.clicked.connect(self.reset_refs)
        grid.addWidget(self.restore_refs, 0, 2, Qt.AlignRight)
        self.starts = []
        for col, (title, prefix) in enumerate(zip(('Easy / Hard / SEAD', 'Helo / Infantry Assault'), GROUPS)):
            box = Choice()
            box.setAccessibleName(title + ' reference')
            box.currentIndexChanged.connect(lambda _, k=prefix, b=box: self.set_start(k,b))
            grid.addWidget(QLabel(title), 1, col)
            grid.addWidget(box, 2, col)
            grid.setColumnStretch(col, 1)
            self.starts.append(box)
        self.interval = Distance()
        self.interval.setDecimals(3)
        self.interval.setRange(0.001, 1_000_000_000)
        self.interval.setSuffix(' sec')
        self.interval.setAccessibleName('Carrier position update interval')
        self.interval.setToolTip('How often TTI updates the moving reference point in flight.')
        self.interval.setKeyboardTracking(False)
        self.interval.valueChanged.connect(self.update_interval)
        self.interval.setFixedWidth(116)
        grid.addWidget(QLabel('Carrier Update'), 1, 2)
        grid.addWidget(self.interval, 2, 2)
        self.note = QLabel(objectName='muted')
        self.note.setWordWrap(True)
        grid.addWidget(self.note, 3, 0, 1, 3)
        self.preference_label = QLabel('Direction preference • All bands')
        self.preference = Distance()
        self.preference.setRange(0,100)
        self.preference.setDecimals(3)
        self.preference.setSuffix('%')
        self.preference.setKeyboardTracking(False)
        self.preference.setFixedWidth(116)
        self.preference.setAccessibleName('Direction preference for all bands')
        self.preference.setToolTip('Share of picks drawn from preferred sectors. The remainder uses the full band. 0% turns preference off.')
        self.preference.valueChanged.connect(self.set_preference)
        grid.addWidget(self.preference_label, 4, 0, 1, 2)
        grid.addWidget(self.preference, 4, 2)
        layout.addWidget(self.refs)
        for prefix, name in BAND_NAMES:
            row = BandRow(prefix, name, COLORS[name])
            self.rows[prefix] = row
            row.solo.clicked.connect(lambda _, r=row: self.view.setCurrentIndex(
                0 if self.view.currentData()==r.name else self.view.findData(r.name)))
            row.compass.clicked.connect(lambda _, r=row: self.choose_directions(r))
            row.edited.connect(lambda r=row: self.commit(r))
            row.restore.connect(lambda r=row: self.reset(r))
            layout.addWidget(row, 1)
        self.empty = QLabel('No matching distance bands.', objectName='muted')
        layout.addWidget(self.empty)
        self.result_title = QLabel(objectName='metricLabel')
        layout.addWidget(self.result_title)
        self.results = QListWidget()
        self.results.setAccessibleName('In-range mission zones by distance')
        self.results.setMinimumHeight(110)
        self.results.currentItemChanged.connect(self.mark)
        layout.addWidget(self.results, 2)
        layout.setAlignment(Qt.AlignTop)

        chart = QFrame(objectName='panel')
        outer.addWidget(chart, 2)
        panel = QVBoxLayout(chart)
        top = QHBoxLayout()
        panel.addLayout(top)
        top.addWidget(QLabel('MAP RADIUS', objectName='metricLabel'))
        top.addStretch()
        self.zoom = Choice()
        self.zoom.setToolTip('Fit Ranges frames the distance rings once. Fit Zones shows all mission zones. '
                             'Choose a distance for a fixed radius.')
        self.zoom.addItem('Fit Ranges', None)
        self.zoom.addItem('Fit Zones', 0)
        for n in (15, 30, 60, 100, 200, 350):
            self.zoom.addItem(f'{n} NM', n)
        self.zoom.currentIndexChanged.connect(self.choose_scale)
        top.addWidget(self.zoom)
        self.fit_zone = QCheckBox('Fit Zone in View')
        self.fit_zone.setToolTip(
            'Zoom to keep the visible distance rings in view as you edit. '
            'Turn off to keep the map steady. Manual zoom or pan also turns this off.')
        self.fit_zone.toggled.connect(self.toggle_fit)
        panel.addWidget(self.fit_zone)
        self.legend = QLabel()
        self.legend.setWordWrap(True)
        self.legend.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        panel.addWidget(self.legend)
        self.map = ZoneMap()
        top.addWidget(self.map.reset_button())
        self.map.navigated.connect(lambda: self.fit_zone.setChecked(False))
        self.map.reset_requested.connect(self.fit_scale)
        self.map.picked.connect(self.select_zone)
        panel.addWidget(self.map, 1)
        self.info = QLabel('', objectName='muted')
        self.info.setWordWrap(True)
        self.info.setMinimumHeight(40)
        self.info.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        panel.addWidget(self.info)
        self.map.readout.connect(self.info.setText)

    def bind(self, model, rows):
        fields = {f.key: f for f, _, _ in rows}
        new = getattr(self, "model", None) is not model
        self.model = model
        self.fields = fields
        self.selected = None
        # Unknown, incomplete or malformed bands stay editable in the settings table.
        if not fields or len(fields) != len(rows):
            return False
        present = [p for p in self.rows if all(k in fields for k in keys(p))]
        if any(fields[k].kind != ('number' if k == INTERVAL else 'bool')
               for k in fields.keys() & REFERENCE_KEYS):
            return False
        extras = ({direction_key(p) for p in present} | {STRENGTH}) & fields.keys()
        if any(fields[k].kind != ('number' if k==STRENGTH else 'string') for k in extras):
            return False
        if not present or len(present)*3 != len(fields.keys() - REFERENCE_KEYS - extras):
            return False
        changed = model.changes.get(SOURCE, {})
        extra_values = {k:changed.get(fields[k].line,fields[k].value) for k in extras}
        if any(direction_errors(extra_values)):
            return False
        for widget in (self.preference_label,self.preference):
            widget.setVisible(STRENGTH in extras)
        with QSignalBlocker(self.preference):
            self.preference.setValue(float(extra_values.get(STRENGTH,'75')))
        for prefix, row in self.rows.items():
            row.setVisible(prefix in present)
            if prefix not in present:
                continue
            fs = [fields[k] for k in keys(prefix)]
            if [f.kind for f in fs] != ['number', 'number', 'bool']:
                return False
            low, high, skip = [changed.get(f.line, f.value) for f in fs]
            lo, hi = float(low), float(high)
            if not (0 <= lo <= hi <= 1_000_000_000 and round(lo, 3) == lo and round(hi, 3) == hi):
                return False
            with QSignalBlocker(row):
                row.any_zone.setChecked(skip == 'true')
                row.set_distances(lo, hi)
            key = direction_key(prefix)
            row.compass.setVisible(key in extras)
            row.directions = parse(unquote(extra_values.get(key,'"ANY"')))
            self.direction_caption(row)
            if key in extras:
                fs.append(fields[key])
            row.search = ('preferred directions compass ' if key in extras else '') + 'any zone ignore distance band limits ' + ' '.join(' '.join(cols) + ' ' + f.key for f, cols, _ in rows if f in fs).casefold()
        self.active = [self.rows[p] for p in present]
        with QSignalBlocker(self.view):
            previous = None if new else self.view.currentData()
            self.view.clear()
            self.view.addItem('All Bands', None)
            for r in self.active:
                self.view.addItem(r.name, r.name)
            self.view.setCurrentIndex(max(0, self.view.findData(previous)))
        if new:
            self.fit_zone.setChecked(False)
            with QSignalBlocker(self.zoom):
                self.zoom.setCurrentIndex(0)
        self.map.selected = None
        self.map.fixed = (None, None, 'Zone data unavailable')
        self.map.helo = self.map.origin = None
        self.map.points, self.map.fields, self.map.terrain = {}, [], ''
        try:
            self.map.bind(model, current(model))
        except (ValueError, KeyError, IndexError):
            self.map.base = 'Zone data unavailable'
        self.bind_refs()
        self.preview(refit=new)
        self.filter()
        return True

    def field_keys(self, row):
        extra = direction_key(row.prefix)
        return keys(row.prefix) + ((extra,) if extra in self.fields else ())

    def direction_caption(self, row):
        selected = row.directions
        caption = direction_text(selected[:2])
        if any(':' in s for s in selected):
            caption = direction_text(selected) if len(selected)==1 else 'Custom Directions'
        elif len(selected)>2:
            caption += f' +{len(selected)-2}'
        row.compass.setText(caption or 'Any Direction')
        row.compass.setToolTip('Direction is ignored while distance limits are off.' if row.any_zone.isChecked()
            else 'Choose preferred directions • '+(direction_text(selected) or 'Any Direction'))

    def choose_directions(self, row):
        from tti.direction_ui import BandDirections
        dialog = BandDirections(self,row,self.preference.value())
        if dialog.exec():
            if dialog.map.limits != row.values()[:2]:
                row.set_distances(*dialog.map.limits)
            selected = dialog.compass.selection()
            if selected != row.directions:
                row.directions = selected
                f = self.fields[direction_key(row.prefix)]
                value = quote(','.join(selected) or 'ANY')
                try:
                    if selected == parse(unquote(f.value)):
                        value = f.value
                except ValueError:
                    pass
                self.owner.store(SOURCE,f,value)
                self.direction_caption(row)
            self.selected = row
            self.view.setCurrentIndex(self.view.findData(row.name))
            self.preview()
            self.filter()
        dialog.deleteLater()

    def set_preference(self, value):
        self.owner.store(SOURCE,self.fields[STRENGTH],format(value,'g'))
        self.preview()
        self.filter()

    def bind_refs(self):
        changes = self.model.changes.get(SOURCE, {})
        self.values = {k:changes.get(f.line, f.value) for k,f in self.fields.items() if k in REFERENCE_KEYS}
        for prefix, box in zip(GROUPS, self.starts):
            with QSignalBlocker(box):
                box.clear()
                box.addItem('Fixed Airbase', '')
                for key, name in CARRIERS.items():
                    if prefix+key in self.values:
                        box.addItem(name, key)
                choice = selection(self.values, prefix)
                if choice == 'conflict':
                    box.addItem('Multiple selected', 'conflict')
                box.setCurrentIndex(box.findData(choice))
                box.setEnabled(box.count()>1)
        with QSignalBlocker(self.interval):
            self.interval.setEnabled(INTERVAL in self.values)
            self.interval.setValue(float(self.values.get(INTERVAL, '60')))
        self.map.reset_view()
        self.map.references(self.model, self.values)
        self.note.setText(self.map.reference_note)
        self.note.setVisible(bool(self.map.reference_note))

    def set_start(self, prefix, box):
        selected = box.currentData()
        if selected == 'conflict':
            return
        for key in CARRIERS:
            if prefix+key in self.values:
                self.owner.store(SOURCE, self.fields[prefix+key], 'true' if selected==key else 'false')
        self.bind_refs()
        self.preview(refit=True)
        self.filter()

    def update_interval(self, value):
        self.owner.store(SOURCE, self.fields[INTERVAL], self.interval.textFromValue(value))
        self.filter()

    def reset_refs(self):
        for key in (self.values.keys() | ({STRENGTH} & self.fields.keys())):
            reset_field(self.model, SOURCE, self.fields[key])
        self.owner.refresh_page()

    def fit_scale(self):
        radius = self.zoom.currentData()
        self.map.radius = self.map.auto_radius() if radius is None else radius
        self.map.update()

    def choose_scale(self):
        if not hasattr(self, 'active'):
            return
        if self.zoom.currentData() is not None:
            self.fit_zone.setChecked(False)
        self.map.reset_view()
        self.preview(refit=True)

    def toggle_fit(self, enabled):
        if enabled:
            with QSignalBlocker(self.zoom):
                self.zoom.setCurrentIndex(0)
            self.choose_scale()

    def change_view(self):
        if not hasattr(self, 'active'):
            return
        self.map.reset_view()
        self.map.selected = None
        with QSignalBlocker(self.zoom):
            self.zoom.setCurrentIndex(0)
        self.scroll.verticalScrollBar().setValue(0)
        self.preview(refit=True)
        self.filter()

    def mark(self, item):
        self.map.selected = item.data(Qt.UserRole) if item else None
        if item and self.map.selected not in self.map.hits:
            self.map.view_center = self.map.points.get(self.map.selected)
        self.map.update()

    def select_zone(self, number):
        with QSignalBlocker(self.results):
            for i in range(self.results.count()):
                if self.results.item(i).data(Qt.UserRole) == number:
                    self.results.setCurrentRow(i)
                    return
            self.results.setCurrentRow(-1)

    def commit(self, row):
        self.selected = row
        self.direction_caption(row)
        lo, hi, skip = row.values()
        for key, value in zip(keys(row.prefix), (row.low.textFromValue(lo), row.high.textFromValue(hi),
                                                 'true' if skip else 'false')):
            field = self.fields[key]
            if self.model.changes.get(SOURCE, {}).get(field.line, field.value) != value:
                self.owner.store(SOURCE, field, value)
        self.preview()
        self.filter()

    def filter(self):
        search = self.owner.search.text().casefold()
        refs_dirty = any(different(self.model, SOURCE, self.fields[k]) for k in self.values)
        if STRENGTH in self.fields:
            refs_dirty |= different(self.model,SOURCE,self.fields[STRENGTH])
        self.restore_refs.setEnabled(refs_dirty)
        ref_words = 'starting references carrier airbase helicopter update cvn lha tarawa kuznetsov essex direction preference missiondirectionpreference ' + ' '.join(self.values).casefold()
        self.refs.setVisible((bool(self.values) or STRENGTH in self.fields) and search in ref_words and (refs_dirty or not self.owner.modified.isChecked()))
        visible = False
        for row in self.active:
            dirty = any(different(self.model, SOURCE, self.fields[k]) for k in self.field_keys(row))
            row.reset.setEnabled(dirty)
            show = search in (row.name.casefold() + ' ' + row.search) and (dirty or not self.owner.modified.isChecked())
            show = show and self.view.currentData() in (None, row.name)
            row.solo.setText('All Bands' if self.view.currentData() else 'Focus')
            row.setVisible(show)
            visible |= show
        if self.selected and self.selected.isHidden():
            self.selected = None
        self.empty.setVisible(not visible and self.refs.isHidden())
        show_results = visible and bool(self.map.solo) and self.map.solo in self.map.visible_bands
        self.result_title.setVisible(show_results)
        self.results.setVisible(show_results and self.results.count()>0)

    def focus_key(self, key):
        if key == STRENGTH:
            self.scroll.ensureWidgetVisible(self.refs)
            self.preference.setFocus()
            return
        if key in self.values:
            self.scroll.ensureWidgetVisible(self.refs)
            target = self.interval if key == INTERVAL else self.starts[int(key.startswith(GROUPS[1]))]
            target.setFocus()
            return
        for row in self.active:
            if key in self.field_keys(row):
                if self.view.currentData() and self.view.currentData()!=row.name:
                    self.view.setCurrentIndex(self.view.findData(row.name))
                self.selected = row
                self.scroll.ensureWidgetVisible(row)
                control = (row.low, row.high, row.any_zone, row.compass)[self.field_keys(row).index(key)]
                (control if control.isEnabled() else row.any_zone).setFocus()
                return

    def reset(self, row=None):
        row = row or self.selected
        if row and row in self.active:
            for key in self.field_keys(row):
                reset_field(self.model, SOURCE, self.fields[key])
            self.owner.refresh_page()
            self.owner.notice.showMessage(row.name + ' restored to imported settings')

    def preview(self, *, refit=False):
        solo = self.view.currentData()
        self.map.solo = solo
        self.map.preferred = next((r.directions for r in self.active if r.name==solo and self.preference.value()>0),())
        self.map.overview = not solo and self.zoom.currentData() == 0
        self.map.centered = not self.map.overview
        self.map.bands = [(row.name, *row.values()) for row in self.active]
        self.map.visible_bands = {name for name,_,_,skip in self.map.bands
                                  if not skip and solo in (None,name) and self.map.anchor(name)}
        for row in self.active:
            count = len(self.map.zones_in_band(row.name))
            row.count.setText('' if row.any_zone.isChecked() or not self.map.anchor(row.name)
                              else zones_in_range(count))
        # A range edit changes the geometry, not the camera, unless explicitly linked.
        if refit or self.fit_zone.isChecked():
            self.fit_scale()
        hits = self.map.highlights()
        self.result_title.setText('IN RANGE   /   NEAREST FIRST' if hits else
                                  'No zones in range. TTI may use any unused zone.')
        with QSignalBlocker(self.results):
            self.results.clear()
            for number, distance in sorted(hits.items(), key=lambda item: item[1]):
                item = QListWidgetItem(f'MissionZone-{number}      {distance:.1f} NM', self.results)
                item.setData(Qt.UserRole, number)
            self.select_zone(self.map.selected)
        if solo and solo in self.map.visible_bands:
            self.legend.setText(f'■  {len(hits)} of {len(self.map.points)} in range   •   Gray dots outside')
            if self.map.preferred:
                n = sum(preferred(self.map.center(),self.map.points[i],self.map.preferred) for i in hits)
                self.legend.setText(f'{n} preferred (gold) • {len(hits)} in range • Gray outside')
            self.legend.setStyleSheet('color:'+IN_RANGE+';font-weight:600')
        else:
            self.legend.setStyleSheet('color:#b2d1ea')
            self.legend.setText('Distance band limits ignored' if solo and self.map.center()
                                else '■  Zone center     ◆  Start     Focus shows one range.')
        self.info.setText('No starting reference found. Distance rings are unavailable.' if not self.map.center()
                          else 'Drag to pan • Scroll to zoom • Hover to measure distance.')
        self.map.update()
