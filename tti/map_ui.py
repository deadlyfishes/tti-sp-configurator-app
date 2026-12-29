"""Mission Map panel for the TTI Configurator."""
import math
from PySide6.QtCore import Qt, QPointF, QRectF, QSignalBlocker, QSettings, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (QWidget, QLabel, QHBoxLayout, QVBoxLayout, QPushButton,
                               QScrollArea, QComboBox, QMessageBox, QCheckBox, QTabBar)
from tti import dcs
from tti.zones import CONVOY
from tti.roads import SEARCH
from tti.road_ui import RoadLayer, draw_search
from tti.zone_map import scale_bar_nm
from tti.bullseye_ui import Bullseye, BullseyeMap
from tti.inputs import Choice, DecimalField
from tti.map_plan import MapPlan, TANKERS, MAIN, HELO, AIR, TYPES
from tti.navigation import formats, zone_points

LAYOUT_NOTE = ('The mission designer placed zones and support assets around the original Blue airbase. '
               'Moving your start can change flight times and bring you closer to enemy spawns.')
WARNING = (LAYOUT_NOTE + '\n\nMoving this slot leaves Main Blue and its distance bands in place. '
           'Stay near Main Blue for the intended mission distances. Check enemy aircraft spawn zones before moving.')


def _count_label(count, noun):
    return f"{count} {noun}" if count == 1 else f"{count} {noun}s"


def track_paths(markers):
    groups={}
    for key in markers:
        prefix,part=key.rsplit('_',1)
        order=-1 if part=='init' else int(part[3:] or 0)
        groups.setdefault(prefix,[]).append((order,key))
    return [[key for _,key in sorted(group)] for group in groups.values()]


def bomber_paths(markers):
    # The Lua bombing task is attached to WP1. The target is not a third waypoint.
    waypoints=sorted((k for k in markers if k.startswith('a2a_bombing_wpt_')),
                     key=lambda k:int(k.rsplit('_',1)[1]))
    if not waypoints:
        return [],[]
    paths=[[k,waypoints[0]] for k in markers if k.startswith('CPS_bomb')]
    targets=[[waypoints[0],k] for k in markers if k.startswith('a2a_bombing_target_')]
    return paths+[waypoints],targets


class Canvas(BullseyeMap):
    select_marker = Signal(str)
    max_zoom = 4096

    def __init__(self):
        super().__init__()
        self.setAccessibleName('Mission objects and routes')
        self.markers = {}
        self.lines = []
        self.attacks = []
        self.show_home_line = False
        self.extra = []
        self.focus = None
        self.spawns = {}
        self.destinations = {}
        self.selected_airport = None
        self.convoy = False
        self.limit_roads = False
        self.roads = RoadLayer(self)
        self.candidate = None
        self.setMouseTracking(True)

    def paint_underlay(self, painter, center, scale):
        if self.roads_visible(scale):
            self.roads.paint(painter,self.size(),center,scale)
        if self.convoy and self.target:
            candidate = self.screen(self.candidate) if self.candidate else None
            draw_search(painter,self.screen(self.target),SEARCH*scale,candidate)

    def roads_visible(self,scale):
        return not self.limit_roads or scale_bar_nm(scale) <= 5

    def reset_view(self):
        super().reset_view()
        if getattr(self,'limit_roads',False):
            self.navigated.emit()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if self.limit_roads:
            self.navigated.emit()

    def marker_at(self, pos):
        if not self.convoy or self.focus is None:
            return None
        return min((k for k in self.markers if k!=self.focus and
                    (self.screen(self.markers[k])-pos).manhattanLength()<=13),
                   key=lambda k:(self.screen(self.markers[k])-pos).manhattanLength(), default=None)

    def mousePressEvent(self, event):
        if event.button()==Qt.LeftButton and not self.near_target(event.position()):
            key = self.marker_at(event.position())
            if key:
                self.select_marker.emit(key)
        super().mousePressEvent(event)

    def frame_points(self):
        return super().frame_points()+self.extra+list(self.spawns.values())+[xy for _,xy in self.destinations.values()]

    def hit(self,pos):
        # A spawn is a warning, even when a destination is close by.
        def distance(xy):
            offset=self.screen(xy)-pos
            return math.hypot(offset.x(),offset.y())
        for key,xy in self.spawns.items():
            if distance(xy)<=10:
                return key,None
        if self.destinations:
            distances=[(distance(xy),i) for i,(_,xy) in self.destinations.items()]
            nearest,i=min(distances)
            if nearest<=14:
                return None,i
        return None,None

    def near_target(self,pos):
        return self.show_crosshair and super().near_target(pos)

    def mouseMoveEvent(self,event):
        super().mouseMoveEvent(event)
        if self.drag:
            return
        if self.convoy:
            key = self.marker_at(event.position())
            if key:
                self.setCursor(Qt.OpenHandCursor)
            self.setToolTip(key or '')
            return
        spawn,airport=self.hit(event.position())
        if self.destinations:
            self.setCursor(Qt.PointingHandCursor if airport is not None else Qt.OpenHandCursor)
        self.setToolTip('Enemy Air Spawn • '+spawn if spawn else
                        self.destinations[airport][0] if airport is not None else '')

    def draw_context(self,p,used):
        if not self.spawns and not self.destinations:
            return
        visible=lambda pt:self.rect().contains(pt.toPoint())
        red=QColor('#ff7979')
        sky=QColor('#69d7ff')
        gold=QColor('#ffcf68')
        ink=QColor('#081d30')
        labels=[]
        def reserve(pt,r):
            used.append(QRectF(pt.x()-r,pt.y()-r,r*2,r*2))
        if self.origin:
            pt=self.screen(self.origin)
            used.append(QRectF(pt.x()-10,pt.y()-11,108,24))
        for key in self.markers:
            reserve(self.screen(self.position(key)),10)
        for key,xy in self.spawns.items():
            pt=self.screen(xy)
            if not visible(pt):
                continue
            reserve(pt,10)
            p.setPen(QPen(red,2))
            p.setBrush(QColor(57,18,28,215))
            p.drawEllipse(pt,8,8)
            p.setBrush(red)
            p.setPen(Qt.NoPen)
            p.drawEllipse(pt,3,3)
            labels.append((pt,'Enemy Air Spawn',red))
        for i,(title,xy) in sorted(self.destinations.items(),key=lambda pair:pair[0]==self.selected_airport):
            pt=self.screen(xy)
            if not visible(pt):
                continue
            reserve(pt,13)
            color=gold if i==self.selected_airport else sky
            p.setBrush(ink)
            p.setPen(QPen(color,2))
            p.drawRect(QRectF(pt.x()-10,pt.y()-10,20,20))
            p.setBrush(color)
            p.setPen(Qt.NoPen)
            p.drawPolygon(QPolygonF([pt+QPointF(x,y) for x,y in
                [(0,-8),(2,-3),(8,1),(8,3),(2,1),(1,5),(4,7),(-4,7),(-1,5),(-2,1),(-8,3),(-8,1),(-2,-3)]]))
            labels.insert(0,(pt,title,color))
        if self.destinations and self.target and self.selected_airport in self.destinations:
            center=self.screen(self.destinations[self.selected_airport][1])
            pt=self.screen(self.target)
            if (pt-center).manhattanLength()>24:
                p.setPen(QPen(ink,2))
                p.setBrush(gold)
                p.drawEllipse(pt,5,5)
                reserve(pt,6)
        p.save()
        font=p.font()
        font.setPixelSize(12)
        p.setFont(font)
        h=p.fontMetrics().height()+3
        # One key for the entire threat layer leaves room for the route legs.
        # On the airfield picker keep the explicit warnings at each possible conflict.
        if self.spawns and not self.destinations:
            labels = []
            title='Enemy Air Spawn'
            width=p.fontMetrics().horizontalAdvance(title)+32
            key=QRectF(self.width()-width-6,5,width,h+6)
            if not any(key.intersects(area) for area in used):
                p.fillRect(key,QColor(18,28,33,230))
                p.setPen(QPen(red,1.5))
                p.setBrush(QColor(57,18,28))
                dot=QPointF(key.left()+12,key.center().y())
                p.drawEllipse(dot,6,6)
                p.setBrush(red)
                p.drawEllipse(dot,1.6,1.6)
                p.drawText(key.adjusted(24,0,0,0),Qt.AlignVCenter,title)
        for pt,title,color in labels:
            w=p.fontMetrics().horizontalAdvance(title)+8
            r=11 if color==red else 14
            for dx,dy in [(r,-h/2),(-r-w,-h/2),(-w/2,r),(-w/2,-r-h),(r,-h-r),(-w-r,r)]:
                box=QRectF(pt.x()+dx,pt.y()+dy,w,h)
                if not QRectF(self.rect()).contains(box) or any(box.intersects(b) for b in used):
                    continue
                used.append(box)
                p.fillRect(box,QColor(7,21,34,225))
                p.setPen(color)
                p.drawText(box,Qt.AlignCenter,title)
                break
        p.restore()

    def position(self,key):
        return self.target if key==self.focus and self.target else self.markers[key]

    def paint_tracks(self):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        for path in self.lines+self.attacks:
            attack=path in self.attacks
            active=self.focus in path or self.focus not in self.markers
            color='#ffb36c' if attack else '#89ecff' if active else '#4cb6d3'
            for a,b in zip(path,path[1:]):
                start,end=self.screen(self.position(a)),self.screen(self.position(b))
                style=Qt.DashLine if attack else Qt.SolidLine
                p.setPen(QPen(QColor('#0b2031'),4,style))
                p.drawLine(start,end)
                p.setPen(QPen(QColor(color),2.5 if active else 1.8,style))
                p.drawLine(start,end)
        used=[QRectF(self.screen(xy)-QPointF(10,10),self.screen(xy)+QPointF(10,10))
              for xy in self.spawns.values()]
        for key in self.markers:
            pos=self.screen(self.position(key))
            size=18 if key==self.focus else 5
            used.append(QRectF(pos.x()-size,pos.y()-size,2*size,2*size))
        if self.origin:
            pos=self.screen(self.origin)
            used.append(QRectF(pos.x()-10,pos.y()-11,108,24))
        for key,pos in self.markers.items():
            point = self.screen(self.position(key))
            if not self.rect().contains(point.toPoint()):
                continue
            color = '#ff7979' if str(key).startswith(('CPS','a2a_')) else '#8deaff'
            if key=='ATIS relay':
                color = '#c697ff'
            if key==self.focus:
                continue
            p.setBrush(QColor(color))
            p.setPen(QPen(QColor('#081929'),1))
            p.drawRect(QRectF(point.x()-4,point.y()-4,8,8))
            if key=='ATIS relay':
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(color),2))
                # Keep the relay visible beneath the Main Blue crosshair at wide zoom.
                p.drawEllipse(point,23,23)
            if key==MAIN or key=='Current slot' and pos==self.target:
                continue
            label = str(key) if not isinstance(key,tuple) else 'WP '+str(key[1])
            if self.convoy:
                label = label.removeprefix('convoyPoint-')
            if len(self.markers)>10 and label.startswith('CPS'):
                continue
            label=label.replace('tanker_','').replace('a2a_bombing_','').replace('_',' ')
            if str(key).startswith('tanker_'):
                # The selector retains the exact Lua ID. Keep chart labels short.
                label=label.replace('boom fast','Fast boom').replace('boom slow','Slow boom').replace('basket','Drogue')
                label=label.replace(' 01 init','').replace(' 01 wpt',' WP')
            width=p.fontMetrics().horizontalAdvance(label)
            # Put labels outside the track, especially for parallel tanker legs.
            prefer_left=any(key in path and len(path)>1 and
                            self.screen(self.position(path[-1] if key==path[0] else path[0])).x()>point.x()
                            for path in self.lines) if str(key).startswith(('tanker_', 'awacs_')) else False
            left=point.x()+(26 if key=='ATIS relay' else 8)
            if (prefer_left and point.x()>width+10) or left+width+2>self.width():
                left=point.x()-width-8
            top=point.y()-6 if point.y()>22 else point.y()+18
            right=point.x()+8
            other=right if left<point.x() else point.x()-width-8
            metrics=p.fontMetrics()
            for offset in (0,18,-18,36,-36):
                for x in (left,other):
                    box=QRectF(x-2,top+offset-metrics.ascent(),width+4,metrics.height())
                    if not QRectF(self.rect()).contains(box) or any(box.intersects(b) for b in used):
                        continue
                    used.append(box)
                    if abs(offset)>18:
                        p.setPen(QPen(QColor(color),.8))
                        p.drawLine(point,QPointF(box.right() if x<point.x() else box.left(),box.center().y()))
                    p.fillRect(box,QColor(13,27,34,222))
                    p.setPen(QColor(color))
                    p.drawText(QPointF(x,top+offset),label)
                    break
                else:
                    continue
                break
        self.draw_context(p,used)
        p.end()


def combo():
    box = Choice()
    box.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    box.setMinimumContentsLength(15)
    return box


def fill(box, items, selected=None):
    with QSignalBlocker(box):
        box.clear()
        for text,data in items:
            box.addItem(text,data)
            if data==selected:
                box.setCurrentIndex(box.count()-1)


class MapLayers(QTabBar):
    """One tab per task. Only support flights and ships need a second choice."""
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.setAccessibleName('Mission Map layers')
        self.setObjectName('workspaceTabs')
        self.setExpanding(False)
        self.setDrawBase(False)
        self.choice = combo()
        self.choice.setAccessibleName('Map layer')
        self.currentChanged.connect(self.select_tab)
        self.choice.currentIndexChanged.connect(lambda _: self.changed.emit())

    def bind(self, plan, previous):
        support = [name for name in ('Tankers','AWACS') if name in plan.layers]
        if plan.types:
            support.append(TYPES)
        def available(name):
            return [name] if name in plan.layers else []
        groups = [
            ('Blue Bases', available('Blue Bases')),
            ('Player Aircraft', [AIR]),
            ('Blue Bullseye', ['Blue Bullseye']),
            ('Enemy CAP', available('Enemy CAP')),
            ('Bombers', available('Enemy Bombers')),
            ('Helos', available('Enemy Helicopters')),
            ('Convoys', available(CONVOY)),
            ('Support Aircraft', support),
            ('Carriers', plan.carrier_names()),
        ]
        with QSignalBlocker(self):
            while self.count():
                self.removeTab(0)
            for title, names in groups:
                if not names:
                    continue
                index = self.addTab(title)
                self.setTabData(index, names)
                self.setTabToolTip(index, ' • '.join(names))
        self.setCurrentText(previous or 'Enemy CAP', default=True)

    def currentText(self):
        return self.choice.currentText()

    def setCurrentText(self, name, default=False):
        for index in range(self.count()):
            if name in self.tabData(index) or self.tabText(index) == name:
                break
        else:
            if not default:
                return
            index = 0
        with QSignalBlocker(self):
            self.setCurrentIndex(index)
        self.select_tab(index, name)

    def select_tab(self, index, name=None):
        layers = self.tabData(index)
        fill(self.choice, [(k,k) for k in layers], name)
        self.choice.setVisible(len(layers)>1 or self.tabText(index) in ('Support Aircraft','Carriers'))
        self.changed.emit()


class MapEditor(QWidget):
    edited = Signal()

    def __init__(self):
        super().__init__()
        self.plan = None
        self.adding = False
        self.before_add = None
        self.road_folder = ''
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0,0,0,0)
        outer.setSpacing(16)
        self.layer = MapLayers()
        outer.addWidget(self.layer)
        self.map_error = QLabel()
        self.map_error.setTextFormat(Qt.PlainText)
        self.map_error.setWordWrap(True)
        self.map_error.hide()
        outer.addWidget(self.map_error)
        self.bullseye = Bullseye()
        self.bullseye.hide()
        outer.addWidget(self.bullseye,1)
        self.editor = QScrollArea()
        self.editor.setFrameShape(QScrollArea.NoFrame)
        self.editor.setWidgetResizable(True)
        outer.addWidget(self.editor,1)
        body=QWidget()
        self.editor.setWidget(body)
        layout=QVBoxLayout(body)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(12)
        top=QHBoxLayout()
        top.setSpacing(8)
        layout.addLayout(top)
        top.addWidget(self.layer.choice,1)
        self.item=combo()
        self.item.setAccessibleName('Object or aircraft')
        top.addWidget(self.item,1)
        self.roads=QCheckBox('DCS Roads')
        self.roads.setChecked(True)
        self.roads.setToolTip('Preview roads from your local DCS terrain. Uncheck to cancel loading. '
                              'Choose the installation folder in App Settings.')
        top.addWidget(self.roads)
        self.undo=QPushButton('Undo Map Move', objectName='mapUndo')
        self.undo.setToolTip('Revert the latest map edit. Undo and Redo in the Edit menu cover the whole mission.')
        top.addWidget(self.undo)
        self.view=Canvas()
        reset=self.view.reset_button()
        reset.setToolTip('Fit all points on this layer')
        top.addWidget(reset)
        row=QHBoxLayout()
        row.setSpacing(16)
        layout.addLayout(row,1)
        row.addWidget(self.view,1)
        controls=QWidget()
        controls.setFixedWidth(324)
        row.addWidget(controls)
        side=QVBoxLayout(controls)
        side.setContentsMargins(0,0,0,0)
        side.setSpacing(8)
        self.hint=QLabel()
        self.hint.setWordWrap(True)
        side.addWidget(self.hint)
        self.convoy_tools = QWidget()
        tools = QVBoxLayout(self.convoy_tools)
        tools.setContentsMargins(0,0,0,0)
        self.issues = QLabel()
        self.issues.setTextFormat(Qt.PlainText)
        self.issues.setWordWrap(True)
        self.issues.setStyleSheet('color:#ffcf78')
        tools.addWidget(self.issues)
        actions = QHBoxLayout()
        self.add_point = QPushButton('Add Point')
        self.delete_point = QPushButton('Delete Point')
        self.reset_points = QPushButton('Reset Points')
        self.reset_points.setToolTip('Restore imported convoy starts. Other Mission Map edits stay in place.')
        actions.addWidget(self.add_point,1)
        actions.addWidget(self.delete_point,1)
        tools.addLayout(actions)
        self.zoom_point = QPushButton('Zoom to Point')
        view_actions = QHBoxLayout()
        view_actions.addWidget(self.zoom_point,1)
        view_actions.addWidget(self.reset_points,1)
        tools.addLayout(view_actions)
        side.addWidget(self.convoy_tools)
        self.arrange = QPushButton('Arrange CPS Zones…')
        self.arrange.clicked.connect(self.arrange_cap)
        side.addWidget(self.arrange)
        self.layout_note=QLabel()
        self.layout_note.setWordWrap(True)
        self.layout_note.setStyleSheet('color:#ffcf78;font-size:13px')
        side.addWidget(self.layout_note)
        self.airport=combo()
        self.airport.setAccessibleName('Airfield')
        self.stand=combo()
        self.stand.setAccessibleName('Parking stand')
        self.relay_stand=combo()
        self.relay_stand.setAccessibleName('ATIS relay parking stand')
        self.plane=combo()
        self.plane.setEditable(True)
        self.plane.setAccessibleName('DCS tanker type ID')
        for widget in (self.airport,self.stand,self.relay_stand,self.plane):
            side.addWidget(widget)
        self.axes=[]
        for label in ('X north','Y east'):
            field=DecimalField()
            field.setRange(-5000000,5000000)
            field.setDecimals(3)
            field.setPrefix(label+'    ')
            field.setSuffix(' m')
            field.valueChanged.connect(self.manual)
            side.addWidget(field)
            self.axes.append(field)
        self.info=QLabel()
        self.info.setWordWrap(True)
        self.info.setStyleSheet('color:#aeddf9;font-size:13px')
        self.info.setTextInteractionFlags(Qt.TextSelectableByMouse)
        side.addWidget(self.info)
        self.road_limit = QCheckBox('Show roads only at 5 NM or closer')
        self.road_limit.setToolTip('Use the scale bar at the lower left. Nearest-road distance and snapping work at every zoom.')
        self.road_limit.hide()
        side.addWidget(self.road_limit)
        self.road_info = QLabel()
        self.road_info.setWordWrap(True)
        self.road_info.setTextFormat(Qt.PlainText)
        side.addWidget(self.road_info)
        self.choose_roads = QPushButton('Choose DCS Folder…')
        side.addWidget(self.choose_roads)
        self.snap = QPushButton('Snap to Road', objectName='mapSnap')
        self.snap.setToolTip('Preview the closest road position. Choose Apply Position to stage it.')
        side.addWidget(self.snap)
        side.addStretch()
        self.apply=QPushButton('Apply Position', objectName='mapApply')
        side.addWidget(self.apply)
        self.status=QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.layer.changed.connect(self.select_layer)
        self.item.currentIndexChanged.connect(self.select_item)
        self.airport.currentIndexChanged.connect(self.select_airport)
        self.stand.currentIndexChanged.connect(self.select_stand)
        self.relay_stand.currentIndexChanged.connect(self.preview_relay)
        self.view.placed.connect(self.place)
        self.view.select_marker.connect(self.pick_marker)
        self.view.roads.changed.connect(self.road_preview)
        self.view.navigated.connect(self.road_preview)
        self.view.reset_requested.connect(self.road_preview)
        self.roads.toggled.connect(self.toggle_roads)
        self.road_limit.toggled.connect(self.limit_road_zoom)
        self.choose_roads.clicked.connect(self.choose_folder)
        self.add_point.clicked.connect(self.begin_add)
        self.delete_point.clicked.connect(self.delete_convoy)
        self.reset_points.clicked.connect(self.reset_convoys)
        self.zoom_point.clicked.connect(self.zoom_convoy)
        self.snap.clicked.connect(self.snap_to_road)
        self.apply.clicked.connect(self.commit)
        self.undo.clicked.connect(self.revert)

    def bind(self,model):
        old = self.layer.currentText()
        if not self.plan or self.plan.model is not model:
            self.view.roads.stop(clear=True)
            old = ''
        try:
            if model.map_plan is None:
                model.map_plan=MapPlan(model)
            self.plan=p=model.map_plan
        except (ValueError,KeyError,IndexError,TypeError) as exc:
            # Bullseye reads the coalition reference independently of the map layers.
            self.plan=None
            self.layer.hide()
            self.editor.hide()
            self.map_error.setText('Only Blue Bullseye is available. Could not load the other map layers. '+str(exc))
            self.map_error.show()
            self.bullseye.bind(model)
            self.bullseye.show()
            return
        self.map_error.hide()
        self.layer.show()
        if self.isVisible() and self.roads.isChecked() and not self.view.roads.enabled:
            self.toggle_roads(True)
        self.layer.bind(p,old)

    def description(self):
        if not self.plan:
            return 'Move Blue Bullseye. Save with Export New MIZ.'
        tabs = {self.layer.tabText(i) for i in range(self.layer.count())}
        def sentence(verb, items):
            labels = [label for tab, label in items if tab in tabs]
            if not labels:
                return ''
            if len(labels) > 2:
                labels[-1] = 'and ' + labels[-1]
            return verb + ' ' + (', ' if len(labels) > 2 else ' and ').join(labels) + '. '
        return (sentence('Move', [('Blue Bases', 'bases'), ('Player Aircraft', 'aircraft'), ('Enemy CAP', 'enemy spawns')])
                + sentence('Edit', [('Support Aircraft', 'support tracks'), ('Carriers', 'carrier routes'),
                                    ('Convoys', 'convoy starting points')])
                + 'Save with Export New MIZ.')

    def select_layer(self,*args):
        if not self.plan:
            return
        name=self.layer.currentText()
        p=self.plan
        self.adding = False
        bullseye = name == 'Blue Bullseye'
        self.editor.setVisible(not bullseye)
        self.bullseye.setVisible(bullseye)
        if bullseye:
            self.bullseye.bind(p.model)
            return
        if name==CONVOY:
            self.refresh_convoys(self.item.currentData())
            return
        self.item.setEnabled(True)
        if name==AIR:
            items=[(g.name,g.gid) for g in sorted(p.eligible(),key=lambda g:g.name)]
        elif name==TYPES:
            items=[(TANKERS[k],k) for k in p.types]
        elif name in p.carriers:
            items=[('Ship position' if i==1 else 'Waypoint '+str(i),(name,i)) for i in sorted(p.carriers[name].route)]
        else:
            items=[(f'Enemy CAP spawn {k[4:]} ({k})' if name=='Enemy CAP' and k.upper().startswith('CPS-') else k,k)
                   for k in p.layers[name]]
        fill(self.item,items,MAIN if name=='Blue Bases' else None)
        self.select_item()

    def select_item(self,*args):
        p=self.plan
        name=self.layer.currentText()
        key=self.item.currentData()
        view=self.view
        view.convoy = name==CONVOY
        view.candidate = None
        self.convoy_tools.setVisible(view.convoy)
        self.snap.setVisible(view.convoy)
        self.undo.setText('Undo Map Edit' if view.convoy else 'Undo Map Move')
        self.arrange.setVisible(name=='Enemy CAP')
        view.terrain=p.terrain
        view.show_crosshair=name!=AIR
        view.destinations={}
        view.selected_airport=None
        view.setToolTip('')
        view.fields=[] if name==AIR else airfields_for(p)
        view.spawns={}
        if name in (AIR,'Tankers',TYPES):
            view.spawns={k:p.position(k) for k in p.zones if k.startswith('CPS') and
                         (name==AIR or k in p.layers.get('Enemy CAP',[]))}
        view.origin=p.position(MAIN) if MAIN in p.zones else None
        view.base='Main Blue'
        view.show_home_line=isinstance(key,str) and key.startswith('CPS')
        view.points={}
        if name in ('Tankers',TYPES):
            view.points={i:xy for i,(k,xy) in enumerate(zone_points(p.model).items()) if k.startswith('MissionZone-')}
        view.attacks=[]
        view.markers={}
        view.extra=[]
        view.lines=[]
        view.focus=key
        self.undo.setEnabled(bool(p.undo_stack))
        edits = _count_label(p.count(), 'map edit')
        self.status.setText(f'{edits} staged. Click or drag the target. Drag the background to pan and scroll to zoom.')
        self.info.clear()
        self.layout_note.setVisible(key is not None and (name==AIR or key in (MAIN,HELO)))
        if name==AIR:
            self.layout_note.setText(LAYOUT_NOTE+' Moving a slot leaves the distance reference in place.')
        elif key in (MAIN,HELO):
            self.layout_note.setText('TTI missions are designed around the original Blue airbase. Moving this reference can change which zones qualify, how far you fly and when you encounter enemies. Player aircraft stay in place.')
        self.airport.setVisible(key==MAIN or name==AIR)
        self.stand.setVisible(name==AIR)
        self.relay_stand.setVisible(key==MAIN and p.has_mobile_relay())
        self.relay_preview=None
        self.plane.setVisible(name==TYPES)
        for field in self.axes:
            field.setVisible(name not in (AIR,TYPES) and key!=MAIN)
        self.apply.setEnabled(key is not None)
        view.setEnabled(key is not None)
        self.apply.setText('Apply Position')
        view.target=None
        self.pending=None
        if view.convoy:
            self.show_convoys(key)
            return
        self.road_preview()
        if key is None:
            self.hint.setText('Select an enabled single-aircraft land slot. Carrier and mixed groups are excluded.')
            view.reset_view()
            return
        if name==AIR:
            self.status.setText('Click a plane icon to select an airfield. Zoom in to separate nearby icons. Check for conflicts with scenery and other aircraft.')
            self.apply.setText('Move Aircraft to Airbase…')
            self.hint.setText('Plane icons mark Blue or neutral airfields. Gold marks your selection. Red rings mark Enemy Air Spawn points. Choose a free ramp stand before applying.')
            view.destinations={i:p.fields[i] for i in p.owners}
            view.extra=[p.groups[key].xy()]
            view.markers['Current slot']=tuple(p.aircraft[key][1][2:4]) if key in p.aircraft else p.groups[key].xy()
        elif name in p.carriers:
            group=p.carriers[name]
            view.markers={(name,i):p.route(name,i) for i in sorted(group.route)}
            view.lines=[list(view.markers)]
            self.hint.setText('The first point moves the ship, escorts and linked deck starts. Other waypoints stay fixed. Check water depth, land and wind-over-deck routing in DCS.')
        elif name==TYPES:
            self.status.setText('The track is shown for reference. Use the Tankers layer to move the route.')
            self.apply.setText('Apply Tanker Type')
            options=['KC130','KC135MPRS','S-3B Tanker','IL-78M'] if 'mprs' in key else ['KC-135']
            fill(self.plane,[(s,s) for s in options])
            self.plane.setEditText(p.tankers.get(key,p.types[key]))
            self.hint.setText('Change the dedicated support aircraft type. Type a custom DCS ID only for an installed, compatible mod. Custom types retain the existing fuel value. Check speed and payload in DCS.')
            self.info.setText('Original type: '+p.types[key]+'\nDatabase aircraft and carrier recovery tanker stay unchanged.')
            route={'tanker_kc135_fast_type':'tanker_boom_fast','tanker_kc135_slow_type':'tanker_boom_slow','tanker_135mprs_type':'tanker_basket'}[key]
            view.markers={k:p.position(k) for k in p.zones if k.startswith(route)}
            view.lines=track_paths(view.markers)
            view.extra.extend(view.markers.values())
            view.reset_view()
            return
        else:
            view.markers={k:p.position(k) for k in p.layers[name]}
            self.hint.setText('Move the selected trigger zone. Its name, size and shape stay unchanged.')
            if name=='Blue Bases':
                if p.relay:
                    view.markers['ATIS relay']=p.relay
                self.hint.setText('The main base snaps to Blue airfields. Moving the helo reference carries its FARP offset. Select the FARP to fine-tune it. Carrier references can override land starts.')
                if key==MAIN and p.has_mobile_relay():
                    self.hint.setText('Apply moves Main Blue and its ATIS relay together. Use Auto or pick a free helicopter stand. The helo base and FARP stay separate.')
            elif name=='Enemy CAP':
                from tti.directions import cap_unavailable
                reason=cap_unavailable(p)
                self.arrange.setEnabled(not reason)
                self.hint.setText(reason or 'Move one point or arrange all ten numbered fighter spawns around Main Blue. Patrol waypoints stay separate.')
            elif name in ('Tankers','AWACS'):
                view.lines=track_paths(view.markers)
                if name=='Tankers':
                    self.hint.setText('All tanker tracks are visible. Cyan squares mark ground mission zones. The gold diamond marks Main Blue. Red rings mark Enemy Air Spawn points.')
            elif name=='Enemy Bombers':
                view.lines,view.attacks=bomber_paths(view.markers)
                self.hint.setText('Each possible spawn leads to waypoint 1. The dashed orange line links its bombing task to the target. The flight continues to waypoint 2.')
        view.extra.extend(view.markers.values())
        if key==MAIN or name==AIR:
            choices=sorted([(p.fields[i][0]+' • '+side,i) for i,side in p.owners.items() if name==AIR or side=='Blue'])
            base=p.position(MAIN) if key==MAIN else p.groups[key].xy()
            default=min(choices,key=lambda item:math.dist(base,p.fields[item[1]][1]))[1] if choices else None
            if name==AIR and key in p.aircraft:
                default=p.aircraft[key][0]
            fill(self.airport,choices,default)
            self.select_airport()
        else:
            self.set_pos(view.markers[key])
        view.reset_view()

    def refresh_convoys(self, selected=None, *, keep=False):
        frame = self.view.frame() if keep else None
        names = self.plan.convoy_keys()
        items = [(name,name) for name in names]
        if self.adding:
            items = [('New • '+self.plan.next_convoy(),None)]
        elif not names:
            items = [('No convoy starts',None)]
        fill(self.item,items,selected)
        self.item.setEnabled(bool(names) and not self.adding)
        self.select_item()
        if frame:
            self.view.view_center, scale = frame
            self.view.zoom_factor = scale/self.view.frame()[1]
            if self.adding:
                self.set_pos(frame[0])
            self.road_preview()

    def show_convoys(self,key):
        view,p = self.view,self.plan
        keys = p.convoy_keys()
        view.markers = {k:p.position(k) for k in keys}
        view.extra = list(view.markers.values())
        if not view.extra and not view.origin:
            view.extra = [xy for _,xy in p.fields.values()]
        view.setEnabled(True)
        self.add_point.setText('Cancel Add' if self.adding else 'Add Point')
        self.delete_point.setEnabled(key is not None)
        self.reset_points.setEnabled(p.convoy_changed() or self.adding)
        self.zoom_point.setEnabled(key is not None or self.adding)
        self.apply.setEnabled(key is not None or self.adding)
        self.apply.setText('Add Here' if self.adding else 'Apply Position')
        self.issues.setVisible(bool(p.convoy_issues))
        self.issues.setText((p.convoy_issues[0]+' • Check in DCS') if p.convoy_issues else '')
        self.issues.setToolTip('\n'.join(p.convoy_issues))
        self.hint.setText('Choose a location on the map or enter coordinates. Select Add Here to stage the new start.'
                          if self.adding else
                          'Select a start to move it, or choose Add Point. The ring shows the 500 m road search.'
                          if keys else 'No ground convoy starts. Choose Add Point to place the first one.')
        starts = _count_label(len(keys), 'start')
        edits = _count_label(p.count(), 'map edit')
        self.status.setText(f'{starts}   •   {edits} staged   •   '
                            'TTI chooses a route at runtime. DCS checks which roads the convoy can use.')
        if key or self.adding:
            self.set_pos(view.markers[key] if key else view.frame()[0])
        else:
            for field in self.axes:
                field.hide()
        view.reset_view()
        self.road_preview()

    def pick_marker(self,key):
        self.refresh_convoys(key,keep=True)

    def begin_add(self):
        if not self.adding:
            self.before_add = self.item.currentData()
        self.adding = not self.adding
        self.refresh_convoys(self.before_add,keep=True)

    def delete_convoy(self):
        key = self.item.currentData()
        if key:
            self.plan.delete_convoy(key)
            self.refresh_convoys()
            self.edited.emit()

    def reset_convoys(self):
        self.adding = False
        self.plan.reset_convoys()
        self.refresh_convoys(self.item.currentData())
        self.edited.emit()

    def zoom_convoy(self):
        if not self.pending:
            return
        v = self.view
        v.view_center = self.pending
        v.zoom_factor = 1
        v.zoom_factor = min(v.max_zoom, min(v.width(),v.height()) / (2400*v.frame()[1]))
        self.road_preview()

    def showEvent(self,event):
        super().showEvent(event)
        if self.plan and self.roads.isChecked() and not self.view.roads.enabled:
            self.toggle_roads(True)

    def hideEvent(self,event):
        if self.view.roads.loading:
            self.view.roads.stop()
        super().hideEvent(event)

    def toggle_roads(self,enabled):
        self.road_limit.setVisible(enabled)
        if enabled and self.plan:
            prefs = QSettings('Through The Inferno','Mission Configurator')
            folder = self.road_folder or prefs.value(dcs.FOLDER,'',type=str)
            self.view.roads.start(self.plan.terrain,folder)
        else:
            self.view.roads.stop()
        self.road_preview()

    def limit_road_zoom(self,enabled):
        self.view.limit_roads = enabled
        self.road_preview()

    def choose_folder(self):
        folder = dcs.choose(self,self.road_folder)
        if folder:
            self.road_folder = folder
            self.toggle_roads(True)

    def road_preview(self):
        view = self.view
        layer = view.roads
        view.candidate = None
        self.road_info.setVisible(view.convoy or layer.enabled)
        self.choose_roads.setVisible(bool(layer.error))
        self.road_info.setToolTip(layer.error)
        color = '#aeddf9'
        if not layer.enabled:
            message = 'Turn on DCS Roads to check the nearest road.'
        elif layer.error:
            message = 'Road preview unavailable. Check the DCS folder and installed terrain.'
        elif layer.loading:
            message = f'Loading {layer.terrain} roads • {layer.percent}%\nUncheck DCS Roads to cancel.'
        else:
            message = 'Local road preview'
            if view.convoy and view.target and layer.ready():
                view.candidate, squared = layer.index.nearest(view.target)
                message = f'Nearest road • {math.sqrt(squared):,.1f} m'
                if squared > SEARCH**2:
                    message += '\nOutside the 500 m search radius.'
                    color = '#ffcf78'
                else:
                    color = '#94e8c2'
            if not view.roads_visible(view.frame()[1]):
                message += '\nZoom in until the scale bar reads 5 NM to see roads.'
        self.snap.setEnabled(view.candidate is not None)
        self.road_info.setText(message)
        if self.road_info.styleSheet() != 'color:'+color:
            self.road_info.setStyleSheet('color:'+color)
        view.update()

    def snap_to_road(self):
        if self.view.candidate:
            self.set_pos(self.view.candidate)
            self.zoom_convoy()

    def select_airport(self,*args):
        p=self.plan
        airport=self.airport.currentData()
        self.view.selected_airport=airport
        if airport is None:
            self.relay_stand.clear()
            self.info.setText('No eligible airfields found in this mission’s warehouses.')
            self.apply.setEnabled(False)
            self.view.target=None
            self.view.reset_view()
            return
        if self.layer.currentText()==AIR:
            gid=self.item.currentData()
            free=p.free_stands(gid,airport)
            options=[('Stand '+s[1]+'  /  #'+str(s[0]),s) for s in free]
            fill(self.stand,options,p.aircraft.get(gid,(None,None))[1])
            self.select_stand()
        elif p.has_mobile_relay():
            self.relay_free=p.relay_stands(airport)
            staged=p.aircraft.get(p.relay_group.gid)
            labels=[('ATIS relay • Auto • '+self.relay_free[0][1],None)] if self.relay_free else []
            labels.extend(('Relay stand '+s[1]+'  /  #'+str(s[0]),s) for s in self.relay_free)
            previous=staged[1] if staged and staged[0]==airport and staged[1] in self.relay_free[1:] else None
            fill(self.relay_stand,labels,previous)
            self.preview_relay()
            self.view.reset_view()
        else:
            self.status.setText('The ATIS relay stays in place. Automatic relocation requires a supported Dynamic ATIS mission and a single main relay helicopter.')
            self.set_pos(p.fields[airport][1])
            self.view.reset_view()

    def preview_relay(self,*args):
        airport=self.airport.currentData()
        if airport is None or self.item.currentData()!=MAIN:
            return
        self.apply.setEnabled(bool(self.relay_free))
        self.relay_preview=self.relay_stand.currentData() or (self.relay_free[0] if self.relay_free else None)
        if self.relay_preview:
            self.view.markers['ATIS relay']=tuple(self.relay_preview[2:4])
            self.status.setText('Purple ring = relay stand. Apply Position saves both moves together. Check clearance in DCS.')
        else:
            self.view.markers['ATIS relay']=self.plan.relay
            self.status.setText('No compatible free relay stand at this Blue ATIS field. Choose another field or free a stand first.')
        self.set_pos(self.plan.fields[airport][1])

    def select_stand(self,*args):
        stand=self.stand.currentData()
        self.apply.setEnabled(bool(stand))
        if not stand:
            self.info.setText('No free compatible stands or unknown aircraft size. Choose another field.')
            if self.airport.currentData() is not None:
                self.view.target=self.plan.fields[self.airport.currentData()][1]
        else:
            self.set_pos(tuple(stand[2:4]))
        self.view.update()

    def set_pos(self,pos):
        self.pending=pos
        self.view.target=pos
        if self.item.currentData()==HELO and self.plan.pad:
            from tti.map_plan import delta
            offset = delta(pos,self.plan.position(HELO))
            self.view.markers[self.plan.pad]=tuple(x+d for x,d in zip(self.plan.position(self.plan.pad),offset))
        self.view.update()
        for field,value in zip(self.axes,pos):
            with QSignalBlocker(field):
                field.setValue(value)
        p=self.plan
        lines=[v for k,v in formats(p.terrain,pos) if k in ('DDM','MGRS','DCS X / Y')]
        if self.view.origin:
            lines.append(f'{math.dist(pos,self.view.origin)/1852:.1f} NM from main Blue')
        if self.layer.currentText()=='Blue Bases':
            lines.append(p.atis_note(pos,preview_main=self.item.currentData()==MAIN,stand=self.relay_preview))
            if p.pad=='farpNoFarp-1':
                lines.append('Legacy farpNoFarp-1 name preserved. Verify CTLD support in DCS.')
        self.info.setText('\n'.join(lines))
        if self.view.convoy:
            self.road_preview()

    def manual(self,*args):
        self.set_pos(tuple(f.value() for f in self.axes))

    def place(self,x,y):
        if self.item.currentData() is None and not self.adding:
            return
        if self.layer.currentText()==AIR:
            spawn,airport=self.view.hit(self.view.screen((x,y)))
            if airport is not None:
                self.airport.setCurrentIndex(self.airport.findData(airport))
                self.status.setText('Selected '+self.airport.currentText()+'. Check the stand before applying.')
            elif spawn:
                self.status.setText('Enemy Air Spawn • '+spawn+'. Select a plane icon to choose an airfield.')
            else:
                self.status.setText('Click a plane icon or choose an airfield from the list.')
        elif self.item.currentData()==MAIN:
            if self.airport.count():
                i=min(range(self.airport.count()),key=lambda j:math.dist((x,y),self.plan.fields[self.airport.itemData(j)][1]))
                self.airport.setCurrentIndex(i)
        elif self.layer.currentText()!=TYPES:
            self.set_pos((round(x,3),round(y,3)))

    def arrange_cap(self):
        from tti.direction_ui import CapDirections
        dialog=CapDirections(self)
        if dialog.exec():
            self.select_item()
            self.status.setText('CAP layout applied. Undo Map Move restores the previous positions. Export New MIZ to save.')
        dialog.deleteLater()

    def commit(self):
        key=self.item.currentData()
        name=self.layer.currentText()
        p=self.plan
        try:
            if name==CONVOY:
                if self.adding:
                    key = p.add_convoy(self.pending)
                else:
                    p.move(key,self.pending)
                self.adding = False
                self.refresh_convoys(key, keep=True)
                self.edited.emit()
                return
            if name==AIR:
                message=(WARNING+'\n\n'+self.item.currentText()+' → '+self.airport.currentText()+
                         '\n'+self.stand.currentText()+'\nThis changes the start to ramp parking. The hot/cold setting stays the same. Continue?')
                if QMessageBox.question(self,'Move Aircraft to Airbase',message,QMessageBox.Yes|QMessageBox.Cancel,QMessageBox.Cancel)!=QMessageBox.Yes:
                    return
                p.park(key,self.airport.currentData(),self.stand.currentData())
            elif name==TYPES:
                p.set_type(key,self.plane.currentText().strip())
            else:
                p.move(key,self.pending,relay_stand=self.relay_preview)
            self.select_item()
            self.status.setText('Applied to this mission. Export New MIZ saves a new copy. Undo Map Move reverses the last map edit.')
        except ValueError as exc:
            QMessageBox.warning(self,'Map edit unavailable',str(exc))

    def revert(self):
        self.plan.undo()
        if self.view.convoy:
            self.adding = False
            self.refresh_convoys(self.item.currentData())
            self.edited.emit()
            return
        self.select_item()


def airfields_for(plan):
    return [(i,n,*xy,'-') for i,(n,xy) in plan.fields.items()]
