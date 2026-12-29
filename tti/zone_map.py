"""Offline DCS grid map. All mission distances use original DCS metres."""
import json
import math
from tti.inputs import Choice
from tti import relief
from PySide6.QtCore import QPointF,QRectF,Qt,Signal
from PySide6.QtGui import QColor,QPainter,QPainterPath,QPen,QPolygonF
from PySide6.QtWidgets import (QWidget,QDialog,QVBoxLayout,QHBoxLayout,QLabel,
    QCheckBox,QPushButton)
from tti.core import ROOT, fields
from tti.band_references import CARRIERS, GROUPS, selection, ship_positions
from tti.weather import AIRFIELDS,start_fields
from tti.zones import current

def zones_in_range(count):
    return f"{count} {'Zone' if count == 1 else 'Zones'} in Range"


NM=1852
IN_RANGE = '#8de4aa'
OUTSIDE = '#8195a5'
from tti.bands import COLORS, HELO_BANDS, BAND_NAMES
from tti.directions import preferred, spans, STRENGTH, direction_key, parse
COASTS=json.loads((ROOT/'assets/terrain/coasts.json').read_text(encoding='utf8'))

def scale_bar_nm(scale):
    """Distance on the lower-left map scale, in nautical miles."""
    steps = (0.1,.25,.5,1,2,5,10,20,25,50,100,200,500,1000)
    return min(steps,key=lambda n:abs(n*scale*NM-76))


class ZoneMap(QWidget):
    picked=Signal(int)
    navigated=Signal()
    reset_requested=Signal()
    readout=Signal(str)

    def __init__(self):
        super().__init__()
        self.setMinimumSize(235,145)
        self.setMouseTracking(True)
        self.points={}
        self.selected=None
        self.origin=self.helo=None
        self.base='No reference'
        self.fields=[]
        self.terrain=''
        self.map_background=relief.DEFAULT
        self.bands=[]
        self.visible_bands=set()
        self.overview=False
        self.radius=0
        self.hits={}
        self.centered=False
        self.solo=None
        self.preferred=()
        self.helo_label='Helicopter start'
        self.reference_note=''
        self.fixed=(None, None, 'No reference')

        self.reset_view()

    def reset_view(self):
        self.hovered=None
        self.view_center=None
        self.zoom_factor=1.0
        self.drag=None
        self.setCursor(Qt.OpenHandCursor)
        self.update()

    def reset_button(self):
        button=QPushButton('Reset View',objectName='photoControl')
        button.setToolTip('Restore map framing. Drag to pan, scroll to zoom or double-click to reset.')
        button.clicked.connect(self.reset_view)
        button.clicked.connect(lambda: self.reset_requested.emit())
        return button

    def bind(self,model,zones):
        self.reset_view()
        self.terrain=model.weather.theatre
        self.fields=AIRFIELDS.get(self.terrain,[])
        refs={z.name:z for z in zones.all if z.name in ('mainBlueAirbase','mainBlueAirbase_helo')}
        def coord(key):
            try:
                return refs[key].xy()
            except (KeyError,ValueError):
                return None
        self.origin=coord('mainBlueAirbase')
        self.helo=coord('mainBlueAirbase_helo')
        self.base='mainBlueAirbase'
        if self.origin is None:
            starts=start_fields(model)
            field=next((f for f in self.fields if f[1] in starts),None)
            if field:
                self.origin=tuple(field[2:4])
                self.base=field[1]+' (player start estimate)'
            else:
                self.base='No starting reference'
        elif self.fields:
            near=min(self.fields,key=lambda f:math.dist(self.origin,f[2:4]))
            if math.dist(self.origin,near[2:4])<5000:
                self.base=near[1]
        self.fixed=(self.origin, self.helo, self.base)
        self.points={}
        for i,z in zones.by_number.items():
            try:
                xy=z.xy()
                if all(map(math.isfinite,xy)):
                    self.points[i]=xy
            except (KeyError,ValueError):
                continue
        self.update()

    def references(self, model, values):
        self.origin, self.helo, self.base = self.fixed
        self.helo_label = 'Helicopter start'
        self.reference_note = ''
        self.missing_helo = False
        choices = [selection(values, key) for key in GROUPS]
        if 'conflict' in choices:
            self.reference_note = 'Multiple carriers selected for one start. TTI uses fixed starts.'
            return
        if not any(choices):
            return
        notes = []
        ships = ship_positions(model)
        for index, key in enumerate(choices):
            if not key:
                continue
            group = CARRIERS[key]
            xy = ships.get(group)
            if xy is None:
                notes.append(group + ' unavailable')
            if index:
                self.helo, self.helo_label = xy, group
                self.missing_helo = xy is None
            else:
                self.origin, self.base = xy, group
        self.reference_note = ' • '.join(notes) if notes else 'Carrier positions at mission start. References move in flight.'

    def anchor(self,name):
        if name in HELO_BANDS:
            return None if getattr(self, 'missing_helo', False) else self.helo or self.origin
        return self.origin

    def center(self):
        if self.solo:
            return self.anchor(self.solo)
        return self.origin

    def center_label(self):
        return self.helo_label if self.solo in HELO_BANDS and self.helo else self.base

    def zones_in_band(self, name):
        anchor = self.anchor(name)
        if anchor:
            for band, lo, hi, skip in self.bands:
                if band == name and not skip and 0 <= lo <= hi:
                    return {i: dist for i, xy in self.points.items()
                            if lo <= (dist := math.dist(anchor, xy)/NM) <= hi}
        return {}

    def highlights(self):
        return self.zones_in_band(self.solo) if self.solo in self.visible_bands else {}

    def auto_radius(self):
        center = self.center()
        if not center:
            return 0
        return max((hi + math.dist(center, self.anchor(name))/NM
                    for name, lo, hi, skip in self.bands
                    if not skip and name in self.visible_bands and self.anchor(name) and 0 <= lo <= hi),
                   default=0)

    def matches(self,xy):
        return [name for name,lo,hi,random in self.bands if name in self.visible_bands
                and not random and self.anchor(name) and 0<=lo<=math.dist(self.anchor(name),xy)/NM<=hi]

    def frame_points(self):
        return list(self.points.values())

    def paint_underlay(self, painter, center, scale):
        """Optional terrain detail below labels and mission objects."""
        pass

    def frame(self):
        coords=self.frame_points()
        origin = self.center()
        if origin:
            coords.append(origin)
        if not coords:
            return (0,0),1
        xs,ys=zip(*coords)
        cx,cy=(max(xs)+min(xs))/2,(max(ys)+min(ys))/2
        if self.centered and origin:
            cx,cy=origin
        x=max(1000,max(abs(i-cx) for i in xs))
        y=max(1000,max(abs(i-cy) for i in ys))
        if self.radius:
            x=y=self.radius*NM
        scale=min((self.height()-54)/(2*x),(self.width()-60)/(2*y))
        return self.view_center or (cx,cy),scale*self.zoom_factor

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(),QColor('#152b39'))
        w,h=self.width(),self.height()
        (cx,cy),s=self.frame()
        def at(x,y):
            return QPointF(w/2+(y-cy)*s,h/2-(x-cx)*s)
        shaded = (self.map_background == 'relief' and
                  relief.draw(p,self.terrain,self.rect(),(cx,cy),s))
        if not shaded:
            land=QPainterPath()
            for ring in COASTS.get(self.terrain,[]):
                land.addPolygon(QPolygonF([at(*point) for point in ring]))
            # A narrow water-side keyline keeps the coast distinct from the survey grid.
            p.setPen(QPen(QColor('#234353'),5))
            p.setBrush(Qt.NoBrush)
            p.drawPath(land)
            p.setBrush(QColor('#36443f'))
            p.setPen(QPen(QColor('#93a79e'),1))
            p.drawPath(land)
        self.paint_underlay(p,(cx,cy),s)
        step=scale_bar_nm(s)
        pixels=step*NM*s
        p.setPen(QPen(QColor(183,205,212,25),1))
        if pixels>4:
            x=(w/2-cy*s)%pixels
            while x<w:
                p.drawLine(int(x),0,int(x),h)
                x+=pixels
            y=(h/2+cx*s)%pixels
            while y<h:
                p.drawLine(0,int(y),w,int(y))
                y+=pixels
        def badge(point,text,color):
            rect=QRectF(point.x(),point.y(),p.fontMetrics().horizontalAdvance(text)+12,20)
            rect.moveLeft(max(1,min(rect.left(),w-rect.width()-1)))
            rect.moveTop(max(1,min(rect.top(),h-21)))
            p.fillRect(rect,QColor(7,21,34,226))
            p.setPen(QColor(color))
            p.drawText(rect,Qt.AlignCenter,text)
            return rect
        labels=[]
        # Fit Zones hides range rings to make individual zone centers easier to pick.
        for name,lo,hi,random in self.bands:
            if self.overview:
                continue
            ref=self.anchor(name)
            if not ref or random or name not in self.visible_bands or not 0<=lo<=hi:
                continue
            center=at(*ref)
            tint=QColor(COLORS[name])
            tint.setAlpha(24 if self.solo else 0)
            path=QPainterPath()
            edge=math.hypot(max(abs(center.x()),abs(w-center.x())),max(abs(center.y()),abs(h-center.y())))
            if lo*NM*s>edge:
                continue
            for r in [hi,lo]:
                if r*NM*s>edge:
                    path.addRect(QRectF(self.rect()))
                elif r>0:
                    path.addEllipse(center,r*NM*s,r*NM*s)
            p.fillPath(path,tint)
            if self.solo and self.preferred:
                # Use the same grid-north bearings as SelectMissionZone.
                radius = min(edge+2, hi*NM*s)
                bounds = QRectF(center.x()-radius,center.y()-radius,radius*2,radius*2)
                p.save()
                p.setClipPath(path)
                for start,width in spans(self.preferred):
                    wedge = QPainterPath(center)
                    wedge.arcTo(bounds,90-start,-width)
                    wedge.closeSubpath()
                    p.fillPath(wedge,QColor(254,197,73,58))
                p.restore()
            for r in sorted({lo,hi}):
                if r<=0 or r*NM*s>edge:
                    continue
                pen=QPen(QColor(COLORS[name]),1.5 if self.solo else 1)
                if r == lo and lo != hi:
                    pen.setStyle(Qt.DashLine)
                p.setPen(pen)
                p.setBrush(Qt.NoBrush)
                rp=r*NM*s
                p.drawEllipse(center,rp,rp)
                if 40<rp<h/2-10 and not any(abs(rp-old)<18 for old,_,_ in labels):
                    labels.append((rp,center,r))
        used=[QRectF(0,0,46,34),QRectF(0,h-40,110,40)]
        origin=at(*self.center()) if self.center() else None
        if origin:
            used.append(QRectF(origin.x()-10,origin.y()-20,130,40))
        # Place labels in empty sectors. Zone centers must stay visible and clickable.
        if self.bands:
            for xy in self.points.values():
                pt=at(*xy)
                used.append(QRectF(pt.x()-6,pt.y()-6,12,12))
        for rp,center,r in labels:
            text=f'{r:g} NM'
            width=p.fontMetrics().horizontalAdvance(text)+12
            for degrees in (-90,90,180,0,135,-135,45,-45):
                angle=math.radians(degrees)
                pos=center+QPointF(math.cos(angle)*rp-width/2,math.sin(angle)*rp-10)
                rect=QRectF(pos.x(),pos.y(),width,20)
                if QRectF(self.rect()).contains(rect) and not any(rect.intersects(area) for area in used):
                    used.append(badge(pos,text,'#e2f5ff'))
                    break
        for _,name,x,y,_ in self.fields:
            pt=at(x,y)
            if name==self.center_label() or not (10<pt.x()<w-20 and 25<pt.y()<h-30):
                continue
            rect=QRectF(pt.x()-3,pt.y()-11,p.fontMetrics().horizontalAdvance(name)+14,22)
            if rect.right()>w or any(r.intersects(rect) for r in used):
                continue
            used.append(rect)
            if shaded:
                p.setPen(QColor(5,17,24,215))
                p.drawText(pt+QPointF(8,5),name)
            p.setPen(QColor('#e0e8e6' if shaded else '#c0ccc8'))
            p.drawText(pt+QPointF(7,4),name)
            p.setPen(QPen(QColor('#cad4cf'),2))
            p.drawLine(pt+QPointF(-2,3),pt+QPointF(2,-3))
        self.hits={}
        bright = self.highlights()
        solo = self.solo in self.visible_bands
        for i,xy in sorted(self.points.items(), key=lambda pair: pair[0] in bright):
            pt=at(*xy)
            if self.rect().contains(pt.toPoint()):
                self.hits[i]=pt
                p.setPen(QPen(QColor('#081722'),.8))
                if solo:
                    favored = i in bright and self.preferred and preferred(self.center(),xy,self.preferred)
                    p.setBrush(QColor('#ffce61' if favored else IN_RANGE if i in bright else OUTSIDE))
                    r = 4.4 if i in bright else 2.7
                else:
                    p.setBrush(QColor('#82e8fe' if not self.bands else '#e4f7ff'))
                    r = 2.9
                if solo and i not in bright:
                    p.drawEllipse(pt,r,r)
                else:
                    p.drawRect(QRectF(pt.x()-r,pt.y()-r,2*r,2*r))
        if origin and self.rect().contains(origin.toPoint()):
            p.setBrush(QColor('#ffe08a'))
            p.setPen(QPen(QColor('#0d1723'),1))
            p.drawPolygon(QPolygonF([origin+QPointF(x,y) for x,y in [(0,-8),(8,0),(0,8),(-8,0)]]))
            badge(origin+QPointF(10,-9),self.center_label(),'#ffe08a')
        if self.hovered in self.hits and self.hovered != self.selected:
            pt=self.hits[self.hovered]
            p.setPen(QPen(QColor('#a7edff'),2))
            for dx in (-8,8):
                for dy in (-8,8):
                    corner=pt+QPointF(dx,dy)
                    p.drawLine(corner,corner-QPointF(dx/2,0))
                    p.drawLine(corner,corner-QPointF(0,dy/2))
        if self.selected in self.hits:
            pt=self.hits[self.selected]
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor('#ffac5a'),2))
            p.drawRect(QRectF(pt.x()-7,pt.y()-7,14,14))
            badge(pt+QPointF(-15,-29),'#'+str(self.selected),'#ffc587')
        p.setPen(Qt.NoPen)
        p.setBrush(QColor('#d3e1e5'))
        p.drawPolygon(QPolygonF([QPointF(15,6),QPointF(21,23),QPointF(15,19),QPointF(9,23)]))
        p.setPen(QColor('#d3e1e5'))
        p.drawText(QPointF(25,20),'N')
        if 4<pixels<w-25:
            for n in range(4):
                p.fillRect(QRectF(12+n*pixels/4,h-11,pixels/4,5),QColor('#d5edf5' if n%2==0 else '#15222b'))
            p.setPen(QColor('#d5edf5'))
            p.setBrush(Qt.NoBrush)
            p.drawRect(QRectF(12,h-11,pixels,5))
            badge(QPointF(6,h-31),f'{step:g} NM','#d5edf5')
        if self.bands and s > 0:
            span=w/(NM*s)
            text=(f'{span:,.1f}' if span<100 else f'{span:,.0f}')+' NM across'
            left=w-p.fontMetrics().horizontalAdvance(text)-18
            if left>pixels+20:
                badge(QPointF(left,h-27),text,'#d5edf5')
        p.end()

    def closest(self,pt):
        return min((i for i,p in self.hits.items() if (p-pt).manhattanLength()<12),
                   key=lambda i:(self.hits[i]-pt).manhattanLength(),default=None)

    def wheelEvent(self,event):
        delta=event.angleDelta().y() or event.pixelDelta().y()*2
        if not delta or self.drag or not (self.center() or self.frame_points()):
            return
        # X is north, Y is east. Keep the world point below the cursor fixed.
        (x,y),scale=self.frame()
        pos=event.position()
        self.zoom_factor=max(.1,min(getattr(self,'max_zoom',100),self.zoom_factor*1.25**max(-5,min(5,delta/120))))
        diff=1/scale-1/self.frame()[1]
        self.view_center=(x-(pos.y()-self.height()/2)*diff,y+(pos.x()-self.width()/2)*diff)
        self.hovered=None
        self.navigated.emit()
        self.update()
        event.accept()

    def mouseDoubleClickEvent(self,event):
        if event.button()==Qt.LeftButton:
            self.reset_view()
            self.reset_requested.emit()

    def mousePressEvent(self,event):
        if event.button()==Qt.LeftButton:
            self.drag=(event.position(),self.frame())
            self.panning=False
            self.setCursor(Qt.ClosedHandCursor)

    def pan(self,pos):
        start,((x,y),scale)=self.drag
        offset=pos-start
        if self.panning or offset.manhattanLength()>=4:
            if not self.panning:
                self.hovered=None
                self.navigated.emit()
            self.panning=True
            self.view_center=(x+offset.y()/scale,y-offset.x()/scale)
            self.update()

    def mouseReleaseEvent(self,event):
        if event.button()!=Qt.LeftButton or not self.drag:
            return
        self.pan(event.position())
        self.drag=None
        self.setCursor(Qt.OpenHandCursor)
        if not self.panning:
            i=self.closest(event.position())
            if i is not None:
                self.selected=i
                self.picked.emit(i)
                self.update()

    def leaveEvent(self,event):
        self.hovered=None
        self.update()
        super().leaveEvent(event)

    def mouseMoveEvent(self,event):
        if self.drag:
            self.pan(event.position())
            return
        if not self.center():
            return
        i=self.closest(event.position())
        if self.bands and self.hovered!=i:
            self.hovered=i
            self.update()
        (x,y),s=self.frame()
        pt=event.position()
        xy=self.points[i] if i is not None else (x-(pt.y()-self.height()/2)/s,y+(pt.x()-self.width()/2)/s)
        text=f'{math.dist(xy,self.center())/NM:.1f} NM from {self.center_label()}'
        if not self.solo and self.helo and self.helo!=self.origin and self.bands:
            text+=f'   •   {math.dist(xy,self.helo)/NM:.1f} NM from {self.helo_label}'
        if i is not None:
            text=f'MissionZone-{i}   •   '+text
        hits=self.matches(xy)
        self.readout.emit(text+('   •   '+' + '.join(hits) if hits else ''))


class BandDialog(QDialog):
    def __init__(self,parent,bands,solo=None):
        super().__init__(parent)
        self.setWindowTitle('Ground Mission Distance Bands')
        self.resize(1030,685)
        layout=QVBoxLayout(self)
        self.map=ZoneMap()
        self.map.map_background = relief.preference(parent.deck.settings)
        m=parent.model
        try:
            self.map.bind(m,current(m))
        except (ValueError,KeyError,IndexError):
            self.map.base='Zone data unavailable'
        self.map.centered=True
        self.map.bands=bands
        source = 'Mission Settings.lua'
        self.map.references(m, {f.key:m.changes.get(source,{}).get(f.line,f.value) for f in fields(m.scripts[source])})
        values={f.key:m.changes.get(source,{}).get(f.line,f.value) for f in fields(m.scripts[source])}
        self.preferences={}
        if float(values.get(STRENGTH,'75'))>0:
            for prefix, name in BAND_NAMES:
                try:
                    self.preferences[name]=parse(values.get(direction_key(prefix),'"ANY"')[1:-1])
                except ValueError:
                    pass
        self.map.solo=solo
        self.map.setMinimumSize(430,350)
        self.title=QLabel(objectName='heading')
        layout.addWidget(self.title)
        row=QHBoxLayout()
        layout.addLayout(row,1)
        row.addWidget(self.map,1)
        side=QVBoxLayout()
        row.addLayout(side)
        side.addWidget(QLabel('MAP RADIUS',objectName='muted'))
        self.zoom=Choice()
        full=max([hi for _,lo,hi,skip in bands if not skip and 0<=lo<=hi]+[1])
        self.zoom.addItem('Fit Selected Ranges',None)
        self.zoom.addItem('Fit Mission Zones',0)
        for n in (15,30,60,100,200,350):
            self.zoom.addItem(f'{n} NM',n)
        self.zoom.currentIndexChanged.connect(self.zoom_changed)
        self.zoom.setCurrentIndex(0 if full>1 else 1)
        side.addWidget(self.zoom)
        side.addWidget(self.map.reset_button())
        self.boxes={}
        side.addSpacing(12)
        side.addWidget(QLabel('SHOW RANGES',objectName='muted'))
        for name,lo,hi,skip in bands:
            enabled=bool(not skip and 0<=lo<=hi and self.map.anchor(name))
            status='Limits ignored' if skip else 'Invalid' if not 0<=lo<=hi else f'{lo:g}–{hi:g} NM'
            box=QCheckBox(f'{name}   {status}')
            box.setStyleSheet('color:'+ (COLORS[name] if enabled else '#a0afbe'))
            box.setEnabled(enabled)
            self.boxes[name]=box
            box.setChecked(enabled and (not solo or solo==name))
            if box.isChecked():
                self.map.visible_bands.add(name)
            box.toggled.connect(lambda on,k=name:self.toggle(k,on))
            side.addWidget(box)
        self.summary=QLabel()
        self.summary.setWordWrap(True)
        self.summary.setFixedWidth(245)
        self.summary.setStyleSheet('color:'+IN_RANGE+';font-weight:600')
        side.addWidget(self.summary)
        side.addStretch()
        legend=QLabel('◆  Starting reference\n■  Mission zone center\n\nDrag to pan. Scroll to zoom. Hover to see overlapping ranges. Click a marker to mark a zone.\n\n'+
                      (self.map.reference_note or ('Helicopter and infantry use the helicopter reference.' if self.map.helo else 'Using the main reference for all ranges.'))+
                      '\n\nApproximate coastline where available. Distances use DCS coordinates.')
        legend.setWordWrap(True)
        legend.setFixedWidth(245)
        side.addWidget(legend)
        close=QPushButton('Close')
        close.clicked.connect(self.accept)
        side.addWidget(close)
        self.info=QLabel('Move over the map to measure distance.' if self.map.origin else 'No starting reference found. Distance rings are unavailable.')
        self.info.setWordWrap(True)
        self.map.readout.connect(self.info.setText)
        layout.addWidget(self.info)
        self.refresh()

    def refresh(self):
        selected = self.map.visible_bands
        self.map.solo = next(iter(selected)) if len(selected)==1 else None
        self.map.preferred = self.preferences.get(self.map.solo,())
        self.title.setText(self.map.center_label()+'   /   '+(self.map.solo or 'Distance Bands'))
        self.summary.setText(f'■  {zones_in_range(len(self.map.highlights()))}   •   Gray dots outside'
                             if self.map.solo else 'Show one range to highlight matching zones.')
        if self.map.preferred:
            self.summary.setText(self.summary.text()+' • Gold preferred')
        self.info.setText('Hover over a zone to measure distance.')
        self.zoom_changed()

    def zoom_changed(self):
        self.map.reset_view()
        radius = self.zoom.currentData()
        self.map.radius = self.map.auto_radius() if radius is None else radius
        self.map.update()

    def toggle(self,name,enabled):
        if enabled:
            self.map.visible_bands.add(name)
        else:
            self.map.visible_bands.discard(name)
        self.refresh()
