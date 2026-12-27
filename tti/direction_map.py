"""Direct manipulation for the compass previews. One drawing unit is 45°."""
import math

from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from tti.directions import NM, SECTORS, spans
from tti.zone_map import ZoneMap


def arcs(selection):
    """Return contiguous runs with the north crossing kept intact."""
    for start,width in spans(selection):
        yield start/45+.5, width/45


def bearings(first, width):
    a, b = (round(value*45, 3) % 360 for value in (first, first+width))
    return f'{a:g}:{b:g}'


def offset(angle, radius):
    a = angle * math.pi / 4
    return QPointF(math.sin(a)*radius, -math.cos(a)*radius)


class DirectionMap(ZoneMap):
    selection_changed = Signal(tuple)
    distance_changed = Signal(float, float)

    def __init__(self):
        super().__init__()
        self.limits = (0, 0)
        self.edit_range = False
        self.free_angles = False
        self.gesture = None
        self.removal_preview = None
        self.setToolTip('Click or sweep to select. Right-click a gold area to remove it. '
                        'Drag gold to rotate, round handles to widen or narrow, '
                        'and blue squares to change distance. Shift + drag to pan. Scroll to zoom.')

    def geometry_nm(self):
        (x, y), scale = self.frame()
        n, e = self.center()
        at = QPointF(self.width()/2+(e-y)*scale, self.height()/2-(n-x)*scale)
        return at, scale*NM

    def handles(self):
        center, scale = self.geometry_nm()
        lo, hi = (n*scale for n in self.limits)
        for start, length in arcs(self.preferred):
            crowded = abs(math.sin(length*math.pi/8))*hi < 13
            for mode, angle in [('left', start-.5), ('right', start+length-.5)]:
                radius = max(0,hi-23) if crowded and mode == 'left' else hi
                yield mode, start, length, center + offset(angle, radius)
            if self.edit_range:
                mid = start + (length-1)/2
                # Separate the handles even if the near and far radii are equal.
                shift = .18 if hi-lo < 24 else 0
                if length < .35:
                    mid += .32
                yield 'far', start, length, center + offset(mid+shift, hi)
                yield 'near', start, length, center + offset(mid-shift, max(17, lo))

    def hit(self, pos, *, handles=True):
        if not self.center() or not self.limits[1]:
            return None
        def distance(handle):
            delta = pos-handle[-1]
            return math.hypot(delta.x(),delta.y())
        nearest = min(self.handles(), key=distance, default=None) if handles else None
        if nearest and distance(nearest) <= 11:
            return nearest[:3]
        center, scale = self.geometry_nm()
        d = pos - center
        radius = math.hypot(d.x(), d.y())
        if not max(12, self.limits[0]*scale) <= radius <= self.limits[1]*scale:
            return None
        index = (math.atan2(d.x(), -d.y())*4/math.pi + .5) % 8
        for start, length in arcs(self.preferred):
            if (index-start) % 8 < length:
                return 'turn', start, length
        return 'draw', math.floor(index), 1

    def remove_direction(self, start, width):
        """Remove one visible area, keeping the other compass and bearing values intact."""
        remaining = []
        for token in self.preferred:
            # Each token lies inside one merged area, even when it crosses north.
            (a, span), = spans((token,))
            if (a + span/2 - start) % 360 >= width:
                remaining.append(token)
        if len(remaining) != len(self.preferred):
            self.selection_changed.emit(tuple(remaining))

    def preview_removal(self, area=None):
        self.removal_preview = area
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.center() or not self.limits[1]:
            return
        center, scale = self.geometry_nm()
        lo, hi = (n*scale for n in self.limits)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        # Ground bands are already shaded by ZoneMap. CAP has no band layer.
        if not self.bands:
            p.setPen(QPen(QColor(204,228,231,130), 1, Qt.DashLine))
            for r in (lo, hi):
                if r:
                    p.drawEllipse(center, r, r)
        for start, width in spans(self.preferred):
            path = QPainterPath(center + offset(start/45, hi))
            for r, angle, span in ((hi, start, -width), (lo, start+width, width)):
                if r:
                    path.arcTo(QRectF(center.x()-r, center.y()-r, 2*r, 2*r), 90-angle, span)
                else:
                    path.lineTo(center)
            path.closeSubpath()
            if not self.bands:
                p.fillPath(path, QColor(254,197,73,49))
            if self.removal_preview == (start, width):
                p.fillPath(path, QColor(255,115,83,65))
                p.setPen(QPen(QColor('#ffad94'), 3))
            else:
                p.setPen(QPen(QColor('#ffd579'), 1.6))
            p.drawPath(path)
        for mode, _, _, point in self.handles():
            p.setPen(QPen(QColor('#112334'), 2))
            if mode in ('left','right'):
                p.setBrush(QColor('#ffd579'))
                p.drawEllipse(point, 7, 7)
            else:
                p.setBrush(QColor('#86e1ff'))
                p.drawRoundedRect(QRectF(point.x()-6, point.y()-6,12,12), 2, 2)
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton and not self.gesture and not self.drag:
            hit = self.hit(event.position(), handles=False)
            if hit and hit[0] == 'turn':
                _, start, length = hit
                self.remove_direction((start-.5)*45, length*45)
                self.setCursor(Qt.CrossCursor)
            return
        if event.button() != Qt.LeftButton:
            return
        hit = self.hit(event.position())
        if not hit or event.modifiers() & Qt.ShiftModifier:
            return super().mousePressEvent(event)
        mode, start, length = hit
        center, scale = self.geometry_nm()
        d = event.position() - center
        angle = math.atan2(d.x(), -d.y())*4/math.pi
        self.gesture = (mode, start, length, self.preferred, center, angle,
                        math.hypot(d.x(), d.y()), scale, self.limits)
        self.sweep = 0
        self.setCursor(Qt.ClosedHandCursor)
        self.adjust(event.position())

    def adjust(self, pos):
        mode, start, length, selection, center, angle, radius, scale, limits = self.gesture
        d = pos - center
        r = math.hypot(d.x(), d.y())
        if mode in ('near', 'far'):
            lo, hi = limits
            delta = round((r-radius)/scale)
            minimum, maximum = (0, 1_000_000_000) if self.bands else (1, 1000)
            if mode == 'near':
                lo = min(hi,max(minimum,lo+delta))
            else:
                hi = max(lo,1,min(maximum,hi+delta))
            if (lo,hi) != self.limits:
                self.distance_changed.emit(lo, hi)
            return
        if r < 8:
            return
        current = math.atan2(d.x(), -d.y())*4/math.pi
        # Unwrap across north and south, including sweeps over 180 degrees.
        self.sweep += (current-angle-self.sweep+4) % 8 - 4
        if self.free_angles:
            # Recompute from the press, never from the last rounded cursor position.
            if mode != 'draw' and abs(self.sweep) < 1e-8:
                if self.preferred != selection:
                    self.selection_changed.emit(selection)
                return
            untouched = [bearings(a-.5,n) for a,n in arcs(selection)
                         if mode=='draw' or (a,n)!=(start,length)]
            first = start-.5
            width = length
            if mode=='turn':
                first += self.sweep
            elif mode=='draw':
                if abs(self.sweep)*radius*math.pi/4 < 4:
                    first, width = angle-.5, 1
                else:
                    width = min(359.9/45,max(.1/45,abs(self.sweep)))
                    first = angle-width if self.sweep<0 else angle
            elif mode=='left':
                width = min(359.9/45,max(.1/45,length-self.sweep))
                first += length-width
            else:
                width = min(359.9/45,max(.1/45,length+self.sweep))
            updated = tuple(untouched+[bearings(first,width)])
            if updated != self.preferred:
                self.selection_changed.emit(updated)
            return
        steps = round(self.sweep)
        start, length = round(start), round(length)
        remaining = set(selection) - {SECTORS[i % 8] for i in range(start,start+length)}
        if mode == 'turn':
            start += steps
        elif mode == 'draw':
            steps = round(angle+self.sweep) - round(angle)
            start += min(0, steps)
            length = min(7, abs(steps)+1)
        elif mode == 'left':
            width = max(1,min(7, length-steps))
            start, length = start+length-width, width
        else:
            length = max(1,min(7, length+steps))
        remaining.update(SECTORS[i % 8] for i in range(start,start+length))
        updated = tuple(k for k in SECTORS if k in remaining)
        if updated != self.preferred:
            self.selection_changed.emit(updated)

    def mouseMoveEvent(self, event):
        if self.gesture:
            return self.adjust(event.position())
        if not self.drag:
            hit = self.hit(event.position())
            self.setCursor(Qt.OpenHandCursor if not hit or hit[0]=='turn' else
                           Qt.CrossCursor if hit[0]=='draw' else Qt.SizeAllCursor)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if not self.gesture or event.button()!=Qt.LeftButton:
            return super().mouseReleaseEvent(event)
        self.adjust(event.position())
        self.gesture = None
        self.setCursor(Qt.OpenHandCursor)

    def wheelEvent(self, event):
        if not self.gesture:
            super().wheelEvent(event)
