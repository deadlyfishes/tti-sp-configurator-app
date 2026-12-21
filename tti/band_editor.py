"""Distance bands in nautical miles, with a shared DCS zone preview."""
import math

from PySide6.QtCore import Qt, QPointF, QRectF, Signal, QSignalBlocker, QLocale
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QWidget, QFrame, QLabel, QCheckBox, QDoubleSpinBox, QPushButton, QComboBox,
    QHBoxLayout, QVBoxLayout, QScrollArea, QSizePolicy,
)
from tti.qol import different, reset_field
from tti.recap import BAND_NAMES
from tti.zone_map import ZoneMap, COLORS, NM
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
        p.setRenderHint(QPainter.Antialiasing)
        tint = self.color if self.isEnabled() else QColor('#708397')
        y = 13
        left, right = self.x(self.low), self.x(self.high)
        p.setPen(QPen(QColor('#364e66'), 6, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(self.x(0), y), QPointF(self.x(self.limit), y))
        p.setPen(QPen(tint, 6, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(left, y), QPointF(right, y))
        font = p.font()
        font.setPixelSize(11)
        p.setFont(font)
        ticks = 5 if self.width() > 330 else 2
        for i in range(ticks + 1):
            value = self.limit * i / ticks
            x = self.x(value)
            p.setPen(QColor('#a8bfd5'))
            p.drawLine(QPointF(x, 19), QPointF(x, 22))
            p.drawText(QRectF(x-23, 23, 46, 18), Qt.AlignCenter, f'{value:g}')
        for i, x in enumerate((left, right)):
            p.setPen(QPen(tint, 2.5))
            p.setBrush(QColor('#ffffff') if self.drag in (i, 2) else QColor('#11243a'))
            p.drawEllipse(QPointF(x, y), 7, 7)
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

    def mouseMoveEvent(self, event):
        x = event.position().x()
        if self.drag is None:
            self.setCursor(Qt.OpenHandCursor if self.hit(x) == 2 else Qt.SizeHorCursor)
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


class Distance(QDoubleSpinBox):
    def textFromValue(self, value):
        return f'{value:.3f}'.rstrip('0').rstrip('.')

    def wheelEvent(self, event):
        if self.hasFocus():
            super().wheelEvent(event)
        else:
            event.ignore()


class BandRow(QFrame):
    edited = Signal()
    restore = Signal()

    def __init__(self, prefix, name, color):
        super().__init__()
        self.prefix, self.name = prefix, name
        self.setObjectName('panel')
        self.setMaximumHeight(118)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(13, 8, 13, 6)
        layout.setSpacing(3)
        header = QHBoxLayout()
        layout.addLayout(header)
        title = QLabel(name)
        title.setStyleSheet(f'font-size:15px; font-weight:700; color:{color}')
        header.addWidget(title)
        header.setSpacing(10)
        self.count = QLabel('', objectName='muted')
        header.addWidget(self.count)
        header.addStretch()
        self.any_zone = QCheckBox('Any zone')
        self.any_zone.setAccessibleName(name + ' • Any zone')
        self.any_zone.setToolTip('Ignore both limits and keep their values for later.')
        self.any_zone.toggled.connect(self.update_values)
        header.addWidget(self.any_zone)
        self.reset = QPushButton('Reset', objectName='photoControl')
        self.reset.setToolTip('Restore both distances and the Any zone setting from the imported mission.')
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
        outer.addWidget(self.scroll, 6)
        cards = QWidget()
        self.scroll.setWidget(cards)
        layout = QVBoxLayout(cards)
        layout.setContentsMargins(0, 0, 4, 0)
        layout.setSpacing(7)
        for index, (prefix, name) in enumerate(BAND_NAMES):
            row = BandRow(prefix, name, COLORS[index])
            self.rows[prefix] = row
            row.edited.connect(lambda r=row: self.commit(r))
            row.restore.connect(lambda r=row: self.reset(r))
            layout.addWidget(row, 1)
        self.empty = QLabel('No matching distance bands.', objectName='muted')
        layout.addWidget(self.empty)
        layout.setAlignment(Qt.AlignTop)

        chart = QFrame(objectName='panel')
        outer.addWidget(chart, 5)
        panel = QVBoxLayout(chart)
        top = QHBoxLayout()
        panel.addLayout(top)
        top.addWidget(QLabel('MAP RADIUS', objectName='metricLabel'))
        top.addStretch()
        self.zoom = QComboBox()
        self.zoom.addItem('All ranges', None)
        self.zoom.addItem('Fit zones', 0)
        for n in (15, 30, 60, 100, 200, 350):
            self.zoom.addItem(f'{n} NM', n)
        self.zoom.currentIndexChanged.connect(self.preview)
        top.addWidget(self.zoom)
        self.map = ZoneMap()
        self.map.centered = True
        panel.addWidget(self.map, 1)
        self.info = QLabel('', objectName='muted')
        self.info.setWordWrap(True)
        self.info.setMinimumHeight(40)
        self.info.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        panel.addWidget(self.info)
        self.map.readout.connect(self.info.setText)

    def bind(self, model, rows):
        fields = {f.key: f for f, _, _ in rows}
        self.model = model
        self.fields = fields
        self.selected = None
        # Unknown, incomplete or malformed bands stay editable in the settings table.
        if not fields or len(fields) != len(rows):
            return False
        present = [p for p in self.rows if all(k in fields for k in keys(p))]
        if len(present)*3 != len(fields):
            return False
        changed = model.changes.get(SOURCE, {})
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
            row.search = 'any zone ' + ' '.join(' '.join(cols) + ' ' + f.key for f, cols, _ in rows if f in fs).casefold()
        self.active = [self.rows[p] for p in present]
        if getattr(self, '_last_path', None) != model.path:
            with QSignalBlocker(self.zoom):
                self.zoom.setCurrentIndex(0)
            self._last_path = model.path
        self.map.selected = None
        self.map.helo = self.map.origin = None
        self.map.points, self.map.fields, self.map.terrain = {}, [], ''
        try:
            self.map.bind(model, current(model))
        except (ValueError, KeyError, IndexError):
            self.map.base = 'Zone data unavailable'
        self.preview()
        self.filter()
        return True

    def commit(self, row):
        self.selected = row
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
        visible = False
        for row in self.active:
            dirty = any(different(self.model, SOURCE, self.fields[k]) for k in keys(row.prefix))
            row.reset.setEnabled(dirty)
            show = search in (row.name.casefold() + ' ' + row.search) and (dirty or not self.owner.modified.isChecked())
            row.setVisible(show)
            visible |= show
        if self.selected and self.selected.isHidden():
            self.selected = None
        self.empty.setVisible(not visible)

    def focus_key(self, key):
        for row in self.active:
            if key in keys(row.prefix):
                self.selected = row
                self.scroll.ensureWidgetVisible(row)
                control = (row.low, row.high, row.any_zone)[keys(row.prefix).index(key)]
                (control if control.isEnabled() else row.any_zone).setFocus()
                return

    def reset(self, row=None):
        row = row or self.selected
        if row and row in self.active:
            for key in keys(row.prefix):
                reset_field(self.model, SOURCE, self.fields[key])
            self.owner.refresh_page()
            self.owner.statusBar().showMessage(row.name + ' restored to imported settings')

    def preview(self):
        bands = []
        for row in self.active:
            lo, hi, skip = row.values()
            bands.append((row.name, lo, hi, skip))
            anchor = self.map.anchor(row.name)
            text = ''
            if not skip and anchor and self.map.points:
                count = sum(lo <= math.dist(anchor, xy)/NM <= hi for xy in self.map.points.values())
                text = f'{count} zone' + ('' if count == 1 else 's')
            row.count.setText(text)
        self.map.bands = bands
        self.map.visible_bands = {name for name, _, _, skip in bands if not skip}
        radius = self.zoom.currentData()
        if radius is None:
            radius = max((hi for _, _, hi, skip in bands if not skip), default=0)
        self.map.radius = radius
        self.info.setText('Zone counts use center points. Hover to check overlap.' if self.map.origin
                          else 'No starting reference found. Distance rings are unavailable.')
        self.map.update()
