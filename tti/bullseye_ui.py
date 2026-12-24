"""Offline placement of the Blue reference in DCS metres."""
import math

from PySide6.QtCore import QPointF, Qt, Signal, QSignalBlocker
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QWidget, QLabel, QHBoxLayout, QVBoxLayout, QPushButton,
                               QScrollArea, QComboBox)
from tti.inputs import Choice, DecimalField
from tti.navigation import original, zone_points, formats, start, AIRFIELDS
from tti.zone_map import ZoneMap, NM


class BullseyeMap(ZoneMap):
    placed = Signal(float, float)

    def __init__(self):
        super().__init__()
        self.show_home_line = True
        self.show_crosshair = True
        self.target = None
        self.fitted = None
        self.moving = False
        self.setMinimumSize(290, 310)
        self.setAccessibleName('Blue bullseye placement map')

    def frame_points(self):
        points = super().frame_points()
        if self.fitted:
            points.append(self.fitted)
        return points

    def reset_view(self):
        # Freeze framing during placement, even beyond the previous bounds.
        self.fitted = getattr(self, 'target', None)
        self.moving = False
        super().reset_view()
        self.setCursor(Qt.CrossCursor)

    def screen(self, xy):
        (x, y), scale = self.frame()
        return QPointF(self.width()/2 + (xy[1]-y)*scale, self.height()/2 - (xy[0]-x)*scale)

    def world(self, pos):
        (x, y), scale = self.frame()
        return x - (pos.y()-self.height()/2)/scale, y + (pos.x()-self.width()/2)/scale

    def paintEvent(self, event):
        super().paintEvent(event)
        self.paint_tracks()
        if not self.target or not self.show_crosshair:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        point = self.screen(self.target)
        if self.origin and self.show_home_line:
            p.setPen(QPen(QColor('#ffcf78'), 1.5, Qt.DashLine))
            p.drawLine(self.screen(self.origin), point)
        p.setBrush(QColor('#112337'))
        for color, width in [('#061929', 5), ('#ff9850', 2)]:
            p.setPen(QPen(QColor(color), width))
            p.drawEllipse(point, 14, 14)
            for offset in (QPointF(20, 0), QPointF(0, 20)):
                p.drawLine(point-offset, point+offset)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor('#ff9850'))
        p.drawEllipse(point, 5, 5)
        p.end()

    def paint_tracks(self):
        pass

    def near_target(self, pos):
        return self.target and (self.screen(self.target)-pos).manhattanLength() <= 22

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.target:
            super().mousePressEvent(event)
            self.moving = self.near_target(event.position())

    def mouseMoveEvent(self, event):
        if self.drag:
            if self.moving:
                self.placed.emit(*self.world(event.position()))
            else:
                self.pan(event.position())
        else:
            self.setCursor(Qt.OpenHandCursor if self.near_target(event.position()) else Qt.CrossCursor)

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.LeftButton or not self.drag:
            return
        pos = event.position()
        if not self.moving:
            self.pan(pos)
        if not self.panning and (not self.moving or pos != self.drag[0]):
            self.placed.emit(*self.world(pos))
        self.drag = None
        self.moving = False
        self.setCursor(Qt.CrossCursor)

    def mouseDoubleClickEvent(self, event):
        # A second click places the point, never resets the viewport.
        self.mousePressEvent(event)


class Bullseye(QScrollArea):
    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        content = QWidget()
        self.setWidget(content)
        layout = QVBoxLayout(content)
        header = QHBoxLayout()
        header.addWidget(QLabel('Blue bullseye', objectName='heading'))
        header.addStretch()
        self.map = BullseyeMap()
        self.map.placed.connect(self.place)
        reset = self.map.reset_button()
        reset.setToolTip('Fit the bullseye, start and mission zones')
        header.addWidget(reset)
        layout.addLayout(header)
        tip = QLabel('Click to place the target. Drag the target to move it, drag the map to pan, or scroll to zoom.')
        tip.setWordWrap(True)
        layout.addWidget(tip)
        row = QHBoxLayout()
        row.setSpacing(16)
        layout.addLayout(row, 1)
        row.addWidget(self.map, 1)
        side = QVBoxLayout()
        side.setSpacing(8)
        row.addLayout(side)
        side.addWidget(QLabel('Position reference'))
        self.choice = Choice()
        self.choice.setAccessibleName('Blue bullseye reference')
        self.choice.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.choice.setMinimumContentsLength(20)
        side.addWidget(self.choice)
        self.distance = QLabel()
        self.distance.setWordWrap(True)
        self.distance.setStyleSheet('color:#ffcf78;font-weight:bold;')
        side.addWidget(self.distance)
        self.preview = QLabel()
        self.preview.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.preview.setStyleSheet('font-size:13px; color:#cce6f8;')
        self.preview.setMinimumWidth(305)
        side.addWidget(self.preview)
        self.axes = []
        for label in ('X  /  North', 'Y  /  East'):
            line = QHBoxLayout()
            line.addWidget(QLabel(label))
            field = DecimalField()
            field.setRange(-5000000, 5000000)
            field.setDecimals(3)
            field.setSuffix(' m')
            field.setAccessibleName(label)
            field.valueChanged.connect(self.manual)
            line.addWidget(field, 1)
            side.addLayout(line)
            self.axes.append(field)
        side.addStretch()
        self.apply = QPushButton('Apply position')
        self.restore = QPushButton('Restore original')
        side.addWidget(self.apply)
        side.addWidget(self.restore)
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.choice.currentIndexChanged.connect(self.choose)
        self.apply.clicked.connect(self.commit)
        self.restore.clicked.connect(self.reset)

    def bind(self, model):
        self.model = model
        self.initial = original(model)
        self.pending = model.bullseye or self.initial
        view = self.map
        view.target = self.pending
        view.terrain = model.weather.theatre
        view.fields = AIRFIELDS.get(view.terrain, [])
        view.base, view.origin = start(model)
        view.base = view.base.split(' / ')[0]
        zones = {k: v for k, v in zone_points(model).items() if k.startswith('MissionZone-')}
        view.points = {i: xy for i, xy in enumerate(zones.values())}
        view.reset_view()
        for widget in [view, self.choice, self.apply, self.restore, *self.axes]:
            widget.setEnabled(bool(self.initial))
        with QSignalBlocker(self.choice):
            self.choice.clear()
            self.choice.addItem('Custom DCS X / Y')
            if self.initial:
                self.choice.addItem('Original Blue bullseye', self.initial)
                if model.bullseye:
                    self.choice.addItem('Edited Blue bullseye', model.bullseye)
                if view.origin:
                    self.choice.addItem('Start  /  '+view.base, view.origin)
                for _, name, x, y, *_ in sorted(view.fields, key=lambda r: r[1]):
                    self.choice.addItem('Airfield  /  '+name, (x, y))
                for name, xy in zones.items():
                    self.choice.addItem(name, xy)
                self.choice.setCurrentIndex(2 if model.bullseye else 1)
        if self.initial:
            self.choose()
        else:
            self.preview.clear()
            self.distance.clear()
            self.set_axes((0, 0))
            self.status.setText('No unambiguous Blue bullseye in this MIZ. Check the point in the DCS Mission Editor.')

    def set_axes(self, xy):
        for field, value in zip(self.axes, xy):
            with QSignalBlocker(field):
                field.setValue(value)

    def choose(self):
        xy = self.choice.currentData()
        if xy:
            self.set_axes(xy)
        self.refresh()
        self.map.reset_view()

    def place(self, x, y):
        self.set_axes((x, y))
        self.manual(reframe=False)

    def manual(self, value=None, *, reframe=True):
        with QSignalBlocker(self.choice):
            self.choice.setCurrentIndex(0)
        self.refresh()
        if reframe:
            self.map.reset_view()

    def refresh(self):
        self.pending = self.choice.currentData() or tuple(field.value() for field in self.axes)
        self.map.target = self.pending
        self.map.update()
        if self.map.origin:
            miles = math.dist(self.pending, self.map.origin)/NM
            self.distance.setText(f'{miles:.1f} NM from {self.map.base}')
        else:
            self.distance.setText('Start position unavailable')
        rows = formats(self.model.weather.theatre, self.pending)
        self.preview.setText('\n'.join(f'{k}    {v}' for k, v in rows))
        changed = self.pending != (self.model.bullseye or self.initial)
        self.apply.setEnabled(changed)
        self.restore.setEnabled(bool(self.model.bullseye) or changed)
        self.status.setText('Preview only. Select Apply position before leaving this section.' if changed else
                            'Position applied. Use Export MIZ to save a new copy.' if self.model.bullseye else
                            'Using the original Blue bullseye.')

    def commit(self):
        self.model.bullseye = None if self.pending == self.initial else self.pending
        self.bind(self.model)

    def reset(self):
        self.model.bullseye = None
        self.bind(self.model)
