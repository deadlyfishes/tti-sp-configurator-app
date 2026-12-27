"""Direction previews for band selection and one-time CAP placement."""
import math
from PySide6.QtCore import Qt, Signal, QPointF, QSignalBlocker
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QCheckBox, QDialog, QHBoxLayout, QLabel, QMenu,
                                QPushButton, QVBoxLayout, QWidget, QMessageBox)
from tti.directions import SECTORS, NM, CPS, sector, cap_layout, apply_cap, preferred, spans, caption
from tti.inputs import IntegerField, DecimalField
from tti.map_plan import MAIN
from tti.direction_map import DirectionMap
from tti.zones import current
from tti import relief


class Compass(QWidget):
    changed = Signal()

    def __init__(self, selected=()):
        super().__init__()
        self.setFixedSize(284, 252)
        self.buttons = {}
        self.custom = tuple(s for s in selected if ':' in s)
        for i, name in enumerate(SECTORS):
            angle = math.radians(45*i)
            btn = QPushButton(name, self)
            btn.setCheckable(True)
            btn.setChecked(name in selected)
            btn.setAutoDefault(False)
            btn.setGeometry(round(110+108*math.sin(angle)),round(105-103*math.cos(angle)),64,42)
            btn.setToolTip(f'{name} • {i*45:03d}° grid ±22.5°')
            btn.clicked.connect(self.sync)
            self.buttons[name] = btn
        self.any = QPushButton('Any Direction', self)
        self.any.setCheckable(True)
        self.any.setAutoDefault(False)
        self.any.setGeometry(72,105,140,42)
        self.any.clicked.connect(self.clear)
        self.setStyleSheet('QPushButton{padding:1px;font-size:13px;}'
            'QPushButton:checked{background:#1b584b;color:#bcffe6;border:2px solid #80dfb5;font-weight:bold;}')
        self.sync()

    def selection(self):
        return tuple(s for s,btn in self.buttons.items() if btn.isChecked()) + self.custom

    def clear(self):
        self.select(())

    def select(self, names):
        self.custom = tuple(s for s in names if ':' in s)
        for name, b in self.buttons.items():
            b.setChecked(name in names)
        self.sync()

    def sync(self):
        if spans(self.selection()) == ((0,360),):
            self.clear()
            return
        self.any.setChecked(not self.selection())
        self.changed.emit()


def text(label='', muted=False):
    w=QLabel(label)
    w.setWordWrap(True)
    if muted:
        w.setObjectName('muted')
    return w


class DirectionDialog(QDialog):
    def __init__(self, parent, title, selected, preview):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(938,602)
        layout=QVBoxLayout(self)
        main=QHBoxLayout()
        layout.addLayout(main,1)
        options=QWidget()
        options.setFixedWidth(314)
        main.addWidget(options)
        self.left=QVBoxLayout(options)
        self.left.setContentsMargins(3,0,5,0)
        self.title=text(title)
        self.title.setObjectName('missionHeading')
        self.left.addWidget(self.title)
        self.compass=Compass(selected)
        self.left.addWidget(self.compass,0,Qt.AlignHCenter)
        self.compass.changed.connect(self.update_preview)
        self.angles=QWidget()
        bearings=QHBoxLayout(self.angles)
        bearings.setContentsMargins(0,0,0,0)
        self.edges=[]
        for name in ('From','To'):
            edge=DecimalField()
            edge.setDecimals(3)
            edge.setRange(0,359.999)
            edge.setWrapping(True)
            edge.setPrefix(name+' ')
            edge.setSuffix('°')
            edge.setAccessibleName(name+' grid bearing in degrees')
            edge.setKeyboardTracking(False)
            edge.valueChanged.connect(self.set_edges)
            self.edges.append(edge)
            bearings.addWidget(edge)
        self.left.addWidget(self.angles)
        self.summary=text()
        self.summary.setStyleSheet('color:#96e3bc;font-weight:600')
        self.left.addWidget(self.summary)
        self.detail=text()
        self.left.addWidget(self.detail)
        self.map=preview
        self.map.selection_changed.connect(self.compass.select)
        self.map.distance_changed.connect(self.set_range)
        self.map.setMinimumSize(368,330)
        self.map.centered=True
        main.addWidget(self.map,1)
        self.caption=text('Right-click a gold area to remove it. Drag gold to rotate, round handles for width or blue squares for distance. Shift + drag to pan.',True)
        layout.addWidget(self.caption)
        self.actions=QHBoxLayout()
        layout.addLayout(self.actions)
        self.actions.addWidget(self.map.reset_button())
        self.remove=QPushButton('Remove Direction')
        self.remove.setAutoDefault(False)
        self.remove.setToolTip('Remove one gold area. You can also right-click it on the map.')
        self.remove.clicked.connect(self.choose_removal)
        self.actions.addWidget(self.remove)
        self.remove_menu=QMenu(self.remove)
        self.remove_menu.hovered.connect(lambda action: self.map.preview_removal(tuple(action.data())))
        self.remove_menu.aboutToHide.connect(self.map.preview_removal)
        self.remove_menu.triggered.connect(lambda action: self.map.remove_direction(*action.data()))
        self.actions.addStretch()
        cancel=QPushButton('Cancel')
        cancel.clicked.connect(self.reject)
        self.actions.addWidget(cancel)
        self.apply=QPushButton('Apply Directions',objectName='primary')
        self.apply.clicked.connect(self.accept)
        self.actions.addWidget(self.apply)

    def choose_removal(self):
        ranges=spans(self.compass.selection())
        if len(ranges)==1:
            self.map.remove_direction(*ranges[0])
        elif ranges:
            self.remove_menu.clear()
            for start,width in ranges:
                label=f'{start:g}° → {(start+width)%360:g}°'
                self.remove_menu.addAction(label).setData((start,width))
            self.remove_menu.popup(self.remove.mapToGlobal(self.remove.rect().bottomLeft()))

    def show_edges(self):
        ranges=spans(self.compass.selection())
        self.remove.setEnabled(bool(ranges))
        self.remove.setText('Remove Direction…' if len(ranges)>1 else 'Remove Direction')
        self.angles.setVisible(self.map.free_angles and len(ranges)==1)
        if len(ranges)==1:
            start,width=ranges[0]
            for box,val in zip(self.edges,(start,(start+width)%360)):
                with QSignalBlocker(box):
                    box.setValue(val)
                box.setToolTip(f'Clockwise span {width:g}° from grid north. Use Any Direction for 360°.')

    def set_edges(self):
        a,b=(box.value() for box in self.edges)
        if a==b:
            self.show_edges()
        else:
            self.compass.select((f'{a:g}:{b:g}',))


class BandDirections(DirectionDialog):
    def __init__(self, parent, row, chance):
        super().__init__(parent,row.name+' • Preferred Directions',row.directions,DirectionMap())
        self.chance=chance
        self.title.setText(f'{row.name} • {row.low.value():g}–{row.high.value():g} NM')
        self.left.insertWidget(1,text('Click or drag on the map to select directions. Compass numbers show zone counts.',True))
        name=row.name
        self.map.solo=name
        src=parent.map
        for attr in ('origin','helo','base','helo_label','terrain','points','fields','map_background'):
            setattr(self.map,attr,getattr(src,attr))
        self.map.missing_helo=getattr(src,'missing_helo',False)
        self.map.bands=[(name,*row.values())]
        self.map.limits=row.values()[:2]
        self.map.edit_range=True
        self.map.free_angles=parent.model.free_angles
        self.map.visible_bands={name} if self.map.anchor(name) else set()
        self.map.radius=row.high.value()*1.05
        self.left.addWidget(text(f'{chance:g}% of picks draw from your preferred sectors when available. Other picks use the full band.',True))
        self.left.addStretch()
        self.map.reset_requested.connect(self.fit_range)
        self.update_preview()

    def fit_range(self):
        self.map.radius=self.map.limits[1]*1.05
        self.map.update()

    def set_range(self, lo, hi):
        self.map.limits=(lo,hi)
        self.map.bands=[(self.map.solo,lo,hi,False)]
        self.title.setText(f'{self.map.solo} • {lo:g}–{hi:g} NM')
        self.update_preview()

    def update_preview(self):
        selected=self.compass.selection()
        self.show_edges()
        origin=self.map.center()
        self.map.preferred=selected
        self.map.update()
        counts=dict.fromkeys(SECTORS,0)
        hits=self.map.highlights()
        for i in hits:
            k=sector(origin,self.map.points[i])
            if k:
                counts[k]+=1
        for k,b in self.compass.buttons.items():
            b.setText(k+'  '+str(counts[k]))
            b.setAccessibleName(f'{k}, {counts[k]} zones')
        n=sum(preferred(origin,self.map.points[i],selected) for i in hits)
        self.summary.setText(f'{n} of {len(hits)} zones preferred' if selected else f'Any direction • {len(hits)} in range')
        if not origin:
            detail='No reference available for preview.'
        elif not hits:
            detail='Empty band. TTI can fall back to any available zone.'
        elif selected and n:
            probability=self.chance+(100-self.chance)*n/len(hits)
            detail=f'About {probability:.0f}% of initial picks in these sectors from {self.map.center_label()}.'
        elif selected:
            detail='No matching zones. TTI will use the full band.'
        else:
            detail='Every available zone in the band has the same chance.'
        self.detail.setText(detail)


class CapMap(DirectionMap):
    def __init__(self, editor):
        super().__init__()
        self.free_angles=True
        plan=editor.plan
        self.origin=plan.position(MAIN)
        self.base='Main Blue'
        self.terrain=plan.terrain
        self.fields=editor.view.fields
        self.map_background=editor.view.map_background
        self.original={k:plan.position(k) for k in CPS}
        self.proposal=self.original

    def frame_points(self):
        return list(self.original.values())+list(self.proposal.values())

    def paintEvent(self,event):
        super().paintEvent(event)
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        (x,y),s=self.frame()
        def at(pt):
            return QPointF(self.width()/2+(pt[1]-y)*s,self.height()/2-(pt[0]-x)*s)
        for k in CPS:
            a,b=at(self.original[k]),at(self.proposal[k])
            if (a-b).manhattanLength()>4:
                p.setPen(QPen(QColor('#bbc6d4'),1,Qt.DashLine))
                p.drawLine(a,b)
                p.drawEllipse(a,4,4)
        for i,k in enumerate(CPS,1):
            b=at(self.proposal[k])
            p.setPen(QPen(QColor('#ff928d'),1.8))
            p.setBrush(QColor('#421d28'))
            p.drawEllipse(b,10,10)
            p.setPen(QColor('#fff2e7'))
            p.drawText(round(b.x()-11),round(b.y()-10),22,20,Qt.AlignCenter,str(i))
        p.end()


class CapDirections(DirectionDialog):
    def __init__(self, editor):
        super().__init__(editor,'Arrange Enemy CAP Spawns',(),CapMap(editor))
        self.plan=editor.plan
        self.extents={z.name:z.extent() for z in current(self.plan.model).all if z.name in CPS}
        self.ranges=QCheckBox('Set a New Distance Range')
        self.left.addWidget(self.ranges)
        line=QHBoxLayout()
        self.left.addLayout(line)
        distances=[math.dist(self.map.origin,pos)/NM for pos in self.map.original.values()]
        self.extent=max(1,math.ceil(max(distances)))
        self.low,self.high=IntegerField(),IntegerField()
        for box,label,d in [(self.low,'Min ',math.floor(min(distances))),(self.high,'Max ',math.ceil(max(distances)))]:
            box.setRange(1,1000)
            box.setValue(d)
            box.setPrefix(label)
            box.setSuffix(' NM')
            box.setKeyboardTracking(False)
            line.addWidget(box)
            box.valueChanged.connect(self.update_preview)
        self.ranges.toggled.connect(self.update_preview)
        self.left.addWidget(text('Only CPS-1 through CPS-10 move. The helicopter zone, bomber zones and patrol waypoints stay in place.',True))
        self.left.addStretch()
        self.ranges.setToolTip('Show blue handles on the map to adjust the minimum and maximum distances.')
        self.map.reset_requested.connect(self.fit_range)
        self.fit_range()
        self.restore=QPushButton('Restore Imported CPS')
        self.restore.setEnabled(any(k in self.plan.positions for k in CPS))
        self.restore.clicked.connect(self.restore_layout)
        self.actions.insertWidget(1,self.restore)
        self.apply.setText('Apply 10 Positions')
        self.update_preview()

    def restore_layout(self):
        self.compass.clear()
        self.map.proposal={k:self.plan.zones[k] for k in CPS}
        self.summary.setText('Restore the ten imported positions')
        self.detail.setText('Apply to replace your current CPS edits.')
        self.apply.setEnabled(True)
        self.map.reset_view()

    def set_range(self,lo,hi):
        self.low.setValue(int(lo))
        self.high.setValue(int(hi))

    def fit_range(self):
        self.map.radius=1.06*max(self.extent,self.map.limits[1])
        self.map.update()

    def update_preview(self):
        selected=self.compass.selection()
        self.show_edges()
        custom=self.ranges.isChecked()
        self.map.preferred=selected
        self.map.edit_range=bool(selected and custom and self.low.value()<=self.high.value())
        self.map.limits=(self.low.value(),self.high.value()) if self.map.edit_range else (0,self.extent)
        self.ranges.setEnabled(bool(selected))
        for box in (self.low,self.high):
            box.setEnabled(custom and bool(selected))
        self.apply.setEnabled(False)
        self.map.proposal=self.map.original
        self.summary.setText('Current positions • No changes')
        self.detail.setText('Click or drag on the map to choose directions from Main Blue. Each spawn keeps its distance unless you set a range.')
        if selected:
            self.summary.setText('10 spawns • '+caption(selected))
            try:
                limits=(self.low.value(),self.high.value()) if custom else None
                proposal=cap_layout(self.plan,selected,limits)
                self.map.proposal=proposal
                theatre='MarianaIslands' if self.map.terrain=='MarianaIslandsWWII' else self.map.terrain
                data=relief.index().get(theatre)
                if data:
                    north,west=data['north'],data['west']
                    if any(not (north-data['height']*data['meters'] <= x <= north and
                                west <= y <= west+data['width']*data['meters']) for x,y in proposal.values()):
                        raise ValueError('Outside map coverage. Shorten the range or choose different sectors.')
                if any(math.dist(proposal[a],proposal[b]) < self.extents[a]+self.extents[b]
                       for i,a in enumerate(CPS) for b in CPS[:i]):
                    raise ValueError('Spawn zones overlap. Widen the range or select more sectors.')
                if any(math.dist(proposal[k],self.map.origin) <= self.extents[k] for k in CPS):
                    raise ValueError('A spawn zone covers Main Blue. Increase the minimum distance.')
                self.detail.setText('Positions stay fixed in the exported MIZ. DCS still picks a random zone for each flight.')
                self.apply.setEnabled(any(math.dist(proposal[k],self.map.original[k])>.001 for k in CPS))
            except ValueError as exc:
                self.detail.setText(str(exc))
        if not self.map.gesture and self.sender() in (self.low,self.high,self.ranges):
            self.fit_range()
        self.map.update()

    def accept(self):
        if not self.apply.isEnabled():
            return
        try:
            apply_cap(self.plan,self.map.proposal)
        except ValueError as exc:
            QMessageBox.warning(self,'Cannot arrange CAP',str(exc))
            return
        super().accept()
