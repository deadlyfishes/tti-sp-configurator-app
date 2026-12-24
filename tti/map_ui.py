"""Mission map panel for the TTI Configurator."""
import math
from PySide6.QtCore import Qt, QPointF, QSignalBlocker
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QWidget, QLabel, QHBoxLayout, QVBoxLayout, QPushButton,
                               QScrollArea, QComboBox, QMessageBox)
from tti.bullseye_ui import BullseyeMap
from tti.inputs import Choice, DecimalField
from tti.map_plan import MapPlan, TANKERS, MAIN, HELO
from tti.navigation import formats

AIR = 'Move aircraft to airbase'
TYPES = 'Tanker aircraft types'
WARNING = ('For mission distance band spawning, it is best to spawn near the main Blue airbase. '
           'Check enemy aircraft spawn zones before choosing a parking position.')


class Canvas(BullseyeMap):
    def __init__(self):
        super().__init__()
        self.setAccessibleName('Mission objects and routes')
        self.markers = {}
        self.lines = []
        self.extra = []
        self.focus = None

    def frame_points(self):
        return super().frame_points()+self.extra

    def paintEvent(self,event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        for path in self.lines:
            p.setPen(QPen(QColor('#74d5ff'),2,Qt.DashLine))
            for a,b in zip(path,path[1:]):
                def drawn(xy):
                    if self.target and self.markers.get(self.focus)==xy:
                        return self.screen(self.target)
                    return self.screen(xy)
                p.drawLine(drawn(a),drawn(b))
        for key,pos in self.markers.items():
            point = self.screen(pos)
            if not self.rect().contains(point.toPoint()):
                continue
            color = '#ff7979' if str(key).startswith(('CPS','a2a_')) else '#8deaff'
            if key=='ATIS relay':
                color = '#c697ff'
            p.setBrush(QColor(color))
            p.setPen(QPen(QColor('#081929'),1))
            p.drawEllipse(point,4,4)
            if key==self.focus or key==MAIN or key=='Current slot' and pos==self.target:
                continue
            label = str(key) if not isinstance(key,tuple) else 'WP '+str(key[1])
            if len(self.markers)>10 and label.startswith('CPS'):
                continue
            p.setPen(QColor(color))
            p.drawText(point+QPointF(7,-6),label.replace('tanker_','').replace('a2a_bombing_',''))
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


class MapEditor(QScrollArea):
    def __init__(self):
        super().__init__()
        self.plan = None
        self.setWidgetResizable(True)
        body=QWidget()
        self.setWidget(body)
        layout=QVBoxLayout(body)
        top=QHBoxLayout()
        layout.addLayout(top)
        self.layer=combo()
        self.layer.setAccessibleName('Map layer')
        top.addWidget(self.layer,1)
        self.item=combo()
        self.item.setAccessibleName('Object or aircraft')
        top.addWidget(self.item,1)
        self.undo=QPushButton('Undo')
        top.addWidget(self.undo)
        self.view=Canvas()
        reset=self.view.reset_button()
        reset.setToolTip('Fit all points on this layer')
        top.addWidget(reset)
        row=QHBoxLayout()
        layout.addLayout(row,1)
        row.addWidget(self.view,1)
        controls=QWidget()
        controls.setFixedWidth(324)
        row.addWidget(controls)
        side=QVBoxLayout(controls)
        side.setContentsMargins(5,0,0,0)
        self.hint=QLabel()
        self.hint.setWordWrap(True)
        side.addWidget(self.hint)
        self.airport=combo()
        self.airport.setAccessibleName('Airfield')
        self.stand=combo()
        self.stand.setAccessibleName('Parking stand')
        self.plane=combo()
        self.plane.setEditable(True)
        self.plane.setAccessibleName('DCS tanker type ID')
        for widget in (self.airport,self.stand,self.plane):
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
        side.addStretch()
        self.apply=QPushButton('Apply position')
        side.addWidget(self.apply)
        self.status=QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.layer.currentIndexChanged.connect(self.select_layer)
        self.item.currentIndexChanged.connect(self.select_item)
        self.airport.currentIndexChanged.connect(self.select_airport)
        self.stand.currentIndexChanged.connect(self.select_stand)
        self.view.placed.connect(self.place)
        self.apply.clicked.connect(self.commit)
        self.undo.clicked.connect(self.revert)

    def bind(self,model):
        old = self.layer.currentText()
        try:
            if model.map_plan is None:
                model.map_plan=MapPlan(model)
            self.plan=p=model.map_plan
        except (ValueError,KeyError,IndexError,TypeError) as exc:
            self.plan=None
            self.widget().setEnabled(False)
            self.view.hide()
            self.status.setText('Map unavailable for this mission: '+str(exc))
            return
        self.widget().setEnabled(True)
        self.view.show()
        layers=list(p.layers)+p.carrier_names()+[AIR]
        if p.types:
            layers.append(TYPES)
        fill(self.layer,[(k,k) for k in layers],old)
        self.select_layer()

    def select_layer(self,*args):
        if not self.plan:
            return
        name=self.layer.currentText()
        p=self.plan
        if name==AIR:
            items=[(g.name,g.gid) for g in sorted(p.eligible(),key=lambda g:g.name)]
        elif name==TYPES:
            items=[(TANKERS[k],k) for k in p.types]
        elif name in p.carriers:
            items=[('Ship position' if i==1 else 'Waypoint '+str(i),(name,i)) for i in sorted(p.carriers[name].route)]
        else:
            items=[(k,k) for k in p.layers[name]]
        fill(self.item,items)
        self.select_item()

    def select_item(self,*args):
        p=self.plan
        name=self.layer.currentText()
        key=self.item.currentData()
        view=self.view
        view.terrain=p.terrain
        view.fields=airfields_for(p)
        view.origin=p.position(MAIN) if MAIN in p.zones else None
        view.base='Main Blue'
        view.points={}
        view.markers={}
        view.extra=[]
        view.lines=[]
        view.focus=key
        self.undo.setEnabled(bool(p.undo_stack))
        self.status.setText(f'{p.count()} map edits staged. Click or drag the target. Drag the background to pan and scroll to zoom.')
        self.info.clear()
        self.airport.setVisible(key==MAIN or name==AIR)
        self.stand.setVisible(name==AIR)
        self.plane.setVisible(name==TYPES)
        for field in self.axes:
            field.setVisible(name not in (AIR,TYPES) and key!=MAIN)
        self.apply.setEnabled(key is not None)
        view.setEnabled(key is not None)
        self.apply.setText('Apply position')
        view.target=None
        self.pending=None
        if key is None:
            self.hint.setText('Select an enabled single-aircraft land slot. Carrier and mixed groups are excluded.')
            view.reset_view()
            return
        if name==AIR:
            self.status.setText('Choose a stand or click near an eligible airfield. Check for conflicts with scenery and other aircraft.')
            self.apply.setText('Move aircraft to airbase…')
            self.hint.setText('Choose a Blue or neutral field and a free ramp stand. Red dots mark enemy spawns. Confirm parking in DCS.')
            view.markers={k:p.position(k) for k in p.zones if k.startswith('CPS')}
            view.extra=[p.groups[key].xy()]
            view.markers['Current slot']=tuple(p.aircraft[key][1][2:4]) if key in p.aircraft else p.groups[key].xy()
        elif name in p.carriers:
            group=p.carriers[name]
            view.markers={(name,i):p.route(name,i) for i in sorted(group.route)}
            view.lines=[list(view.markers.values())]
            self.hint.setText('The first point moves the ship, escorts and linked deck starts. Other waypoints stay fixed. Check water depth, land and wind-over-deck routing in DCS.')
        elif name==TYPES:
            self.status.setText('The track is shown for reference. Use the Tankers layer to move the route.')
            self.apply.setText('Apply tanker type')
            options=['KC130','KC135MPRS','S-3B Tanker','IL-78M'] if 'mprs' in key else ['KC-135']
            fill(self.plane,[(s,s) for s in options])
            self.plane.setEditText(p.tankers.get(key,p.types[key]))
            self.hint.setText('Change the dedicated support aircraft type. Type a custom DCS ID only for an installed, compatible mod. Custom types retain the existing fuel value. Check speed and payload in DCS.')
            self.info.setText('Original type: '+p.types[key]+'\nDatabase aircraft and carrier recovery tanker stay unchanged.')
            route={'tanker_kc135_fast_type':'tanker_boom_fast','tanker_kc135_slow_type':'tanker_boom_slow','tanker_135mprs_type':'tanker_basket'}[key]
            view.markers={k:p.position(k) for k in p.zones if k.startswith(route)}
            view.lines=[list(view.markers.values())]
            view.extra.extend(view.markers.values())
            view.reset_view()
            return
        else:
            view.markers={k:p.position(k) for k in p.layers[name]}
            self.hint.setText('Move the selected trigger zone. Its name, size and shape stay unchanged.')
            if name=='Blue bases':
                if p.relay:
                    view.markers['ATIS relay']=p.relay
                self.hint.setText('The main base snaps to Blue airfields. Moving the helo reference carries its FARP offset. Select the FARP to fine-tune it. Carrier references can override land starts.')
            elif name in ('Tankers','AWACS'):
                prefix=key.rsplit('_',1)[0]
                view.lines=[[p.position(k) for k in sorted(view.markers) if k.startswith(prefix+'_')]]
            elif name=='Enemy bombers':
                view.lines=[[p.position(k) for k in sorted(view.markers,key=lambda k:('target' in k,k)) if k.startswith('a2a_')]]
        view.extra.extend(view.markers.values())
        if key==MAIN or name==AIR:
            choices=sorted([(p.fields[i][0]+' • '+side,i) for i,side in p.owners.items() if name==AIR or side=='Blue'])
            base=p.position(MAIN) if key==MAIN else p.groups[key].xy()
            default=min(choices,key=lambda item:math.dist(base,p.fields[item[1]][1]))[1] if choices else None
            if name==AIR and key in p.aircraft:
                default=p.aircraft[key][0]
            fill(self.airport,choices,default)
            self.select_airport()
            if key==MAIN and self.airport.currentData() is not None:
                self.status.setText('Preview of the selected field center. Apply moves the reference only. ATIS and player slots stay in place.')
        else:
            self.set_pos(view.markers[key])
        view.reset_view()

    def select_airport(self,*args):
        p=self.plan
        airport=self.airport.currentData()
        if airport is None:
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
        else:
            self.set_pos(p.fields[airport][1])
            self.view.reset_view()

    def select_stand(self,*args):
        stand=self.stand.currentData()
        self.apply.setEnabled(bool(stand))
        if not stand:
            self.info.setText('No free compatible stands or unknown aircraft size. Choose another field.')
            if self.airport.currentData() is not None:
                self.view.target=self.plan.fields[self.airport.currentData()][1]
        else:
            self.set_pos(tuple(stand[2:4]))
        self.view.reset_view()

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
        if self.layer.currentText()=='Blue bases':
            lines.append(p.atis_note(pos))
            if p.pad=='farpNoFarp-1':
                lines.append('Legacy farpNoFarp-1 name preserved. Verify CTLD support in DCS.')
        self.info.setText('\n'.join(lines))

    def manual(self,*args):
        self.set_pos(tuple(f.value() for f in self.axes))

    def place(self,x,y):
        if self.item.currentData() is None:
            return
        if self.layer.currentText()==AIR or self.item.currentData()==MAIN:
            if self.airport.count():
                i=min(range(self.airport.count()),key=lambda j:math.dist((x,y),self.plan.fields[self.airport.itemData(j)][1]))
                self.airport.setCurrentIndex(i)
        elif self.layer.currentText()!=TYPES:
            self.set_pos((round(x,3),round(y,3)))

    def commit(self):
        key=self.item.currentData()
        name=self.layer.currentText()
        p=self.plan
        try:
            if name==AIR:
                message=(WARNING+'\n\n'+self.item.currentText()+' → '+self.airport.currentText()+
                         '\n'+self.stand.currentText()+'\nThis changes the start to ramp parking. The hot/cold setting stays the same. Continue?')
                if QMessageBox.question(self,'Move aircraft to airbase',message,QMessageBox.Yes|QMessageBox.Cancel,QMessageBox.Cancel)!=QMessageBox.Yes:
                    return
                p.park(key,self.airport.currentData(),self.stand.currentData())
            elif name==TYPES:
                p.set_type(key,self.plane.currentText().strip())
            else:
                p.move(key,self.pending)
            self.select_item()
            self.status.setText('Applied to this mission. Export MIZ saves a new copy. Undo reverses the last map edit.')
        except ValueError as exc:
            QMessageBox.warning(self,'Map edit unavailable',str(exc))

    def revert(self):
        self.plan.undo()
        self.select_item()


def airfields_for(plan):
    return [(i,n,*xy,'-') for i,(n,xy) in plan.fields.items()]
