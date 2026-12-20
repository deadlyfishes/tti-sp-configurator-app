from PySide6.QtCore import Qt,QUrl,QPointF,QTimer
from PySide6.QtGui import QColor,QDesktopServices,QPainter,QPen
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,
    QSpinBox,QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,
    QMessageBox,QFileDialog,QLineEdit)
from tti.zones import current,apply,PREFIX

HELP = """Open a copy of the MIZ in the DCS Mission Editor and select Trigger Zones. Move a zone anywhere on the map, resize it or adjust its shape. Choose usable terrain for the units you expect to spawn.

Keep the names consecutive from MissionZone-1. For example, a set ending at MissionZone-100 must include MissionZone-65. The order in the file does not matter.

For a complete overhaul, keep MissionZone-1 and remove the rest. Move that zone to your first location. Copy and paste it in DCS to create more zones. DCS normally increments the suffix automatically. Save the MIZ, reopen it here and verify the numbering.

Repair fills internal gaps through the highest existing number. It copies the nearest numbered zone, preferring the lower number on ties. Check every new position in DCS. The preview cannot check roads, water, slopes or custom trigger references.

Map edits cannot be undone individually. Before every change, the configurator saves a separate MIZ backup. Open the backup to recover the previous layout. Export MIZ writes your new layout to another file. Presets and Saved Games settings do not store zone edits."""


class LayoutPreview(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(235,145)
        self.points={}
        self.selected=None

    def paintEvent(self,event):
        p=QPainter(self)
        p.fillRect(self.rect(),QColor('#0d1b2a'))
        p.setPen(QColor('#1c3144'))
        for x in range(0,self.width(),32):
            p.drawLine(x,0,x,self.height())
        for y in range(0,self.height(),32):
            p.drawLine(0,y,self.width(),y)
        if not self.points:
            p.end()
            return
        p.setRenderHint(QPainter.Antialiasing)
        north,east=zip(*self.points.values())
        scale=min((self.width()-48)/max(1,max(east)-min(east)),
                  (self.height()-52)/max(1,max(north)-min(north)))
        locations={}
        p.setPen(Qt.NoPen)
        p.setBrush(QColor('#62cadf'))
        for i,(x,y) in self.points.items():
            pt=QPointF(self.width()/2+(y-(max(east)+min(east))/2)*scale,
                       self.height()/2-(x-(max(north)+min(north))/2)*scale)
            locations[i]=pt
            p.drawEllipse(pt,3.5,3.5)
        if self.selected in locations:
            pt=locations[self.selected]
            p.setBrush(QColor('#ffbd64'))
            p.setPen(QPen(QColor('#ffdf9d'),2))
            p.drawEllipse(pt,6,6)
            p.drawText(pt+QPointF(-9,-11),str(self.selected))
        p.end()


class ZonePanel(QWidget):
    def __init__(self):
        super().__init__()
        self.model=None
        self.folder=None
        layout=QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        top=QHBoxLayout()
        layout.addLayout(top)
        self.summary=QLabel()
        top.addWidget(self.summary,1)
        self.verify=QPushButton('Verify numbering')
        self.verify.clicked.connect(self.refresh)
        top.addWidget(self.verify)
        guide=QPushButton('How to edit ground mission zones…')
        guide.clicked.connect(lambda:QMessageBox.information(self,'Editing ground mission zones',HELP))
        top.addWidget(guide)
        self.status=QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        content=QHBoxLayout()
        layout.addLayout(content,1)
        left=QVBoxLayout()
        content.addLayout(left,3)
        self.search=QLineEdit(placeholderText='Find a zone number, shape or status…')
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter)
        left.addWidget(self.search)
        self.table=QTableWidget(0,4)
        self.table.setHorizontalHeaderLabels(['Zone','Shape','Zone ID','Status'])
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeToContents)
        self.table.currentCellChanged.connect(self.select)
        left.addWidget(self.table)
        right=QVBoxLayout()
        content.addLayout(right,2)
        right.addWidget(QLabel('Zone centers   •   North up',objectName='muted'))
        self.preview=LayoutPreview()
        right.addWidget(self.preview,1)
        self.detail=QLabel()
        self.detail.setWordWrap(True)
        right.addWidget(self.detail)
        tools=QHBoxLayout()
        layout.addLayout(tools)
        self.repair=QPushButton('Add missing zones…',objectName='primary')
        self.repair.setStyleSheet('QPushButton:disabled {background:#192b3d;color:#7c96ae;border:1px solid #344d64;}')
        self.repair.clicked.connect(lambda:self.confirm(None))
        tools.addWidget(self.repair)
        tools.addStretch()
        self.count=QSpinBox()
        self.count.setAccessibleName('Number of highest zones to delete')
        self.count.setMinimumWidth(85)
        self.count.setWrapping(False)
        tools.addWidget(QLabel('Delete highest'))
        tools.addWidget(self.count)
        self.delete=QPushButton('Delete zones…')
        self.delete.clicked.connect(lambda:self.confirm(self.count.value()))
        tools.addWidget(self.delete)
        self.keep=QPushButton('Delete all except MissionZone-1…')
        self.keep.clicked.connect(lambda:self.confirm(len(self.zones.by_number)-1))
        tools.addWidget(self.keep)
        warning=QLabel('Map edits cannot be undone. A backup MIZ is saved before each change. Use Export MIZ to save a new copy.')
        warning.setStyleSheet('color:#ffcb8a')
        warning.setWordWrap(True)
        layout.addWidget(warning)
        bottom=QHBoxLayout()
        layout.addLayout(bottom)
        self.backup=QLabel()
        self.backup.setMinimumWidth(0)
        bottom.addWidget(self.backup,1)
        choose=QPushButton('Choose backup folder…')
        choose.clicked.connect(self.choose)
        bottom.addWidget(choose)
        self.open=QPushButton('Show last backup')
        self.open.clicked.connect(lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.model.zone_backup.parent))))
        bottom.addWidget(self.open)

    def choose(self):
        name=QFileDialog.getExistingDirectory(self,'Choose backup folder',str(self.folder.parent))
        if name:
            from pathlib import Path
            self.folder=Path(name)
            self.show_path()

    def show_path(self):
        text=str(self.folder)
        self.backup.setText('Backups  •  '+self.backup.fontMetrics().elidedText(text,Qt.ElideMiddle,430))
        self.backup.setToolTip(text)
        self.open.setEnabled(bool(self.model.zone_backup))
        self.open.setToolTip(str(self.model.zone_backup or ''))

    def bind(self,model):
        if self.model is not model:
            self.folder=model.path.parent/'TTI Zone Backups'
            self.model=model
        self.refresh()

    def refresh(self):
        self.show_path()
        self.search.clear()
        self.table.setRowCount(0)
        self.preview.points={}
        self.preview.update()
        self.detail.clear()
        for b in (self.delete,self.keep,self.count,self.repair):
            b.setEnabled(False)
        try:
            z=self.zones=current(self.model)
        except (ValueError,KeyError,IndexError) as exc:
            self.summary.setText('Zone check unavailable')
            self.status.setText(str(exc))
            return
        n=len(z.by_number)
        self.summary.setText(f'{n} numbered zones   •   {len(z.missing)} missing'+
                             ('   •   Pending export' if self.model.zone_edit else ''))
        problems=z.issues.copy()
        if z.missing:
            problems.append('Missing '+', '.join(str(i) for i in z.missing[:12])+('…' if len(z.missing)>12 else ''))
        self.status.setText('  •  '.join(problems[:4]) if problems else f'Numbering verified from MissionZone-1 through MissionZone-{n}.')
        self.status.setStyleSheet('color:'+('#ffca80' if problems else '#74e1c3'))
        self.status.setToolTip('\n'.join(problems))
        self.repair.setEnabled(bool(z.missing) and not z.issues)
        can_delete=not z.issues and n>1 and 1 in z.by_number
        self.count.setRange(1 if can_delete else 0,n-1 if can_delete else 0)
        self.count.setValue(1 if can_delete else 0)
        for b in (self.delete,self.keep,self.count):
            b.setEnabled(can_delete)
        rows=sorted([*z.by_number,*z.missing])
        self.table.setRowCount(len(rows))
        for row,i in enumerate(rows):
            zone=z.by_number.get(i)
            if zone and not z.issues:
                self.preview.points[i]=zone.xy()
            shape=('Polygon' if zone.points else 'Circle') if zone else '—'
            state='Missing' if not zone else 'Keep' if i==1 else 'Present'
            for col,text in enumerate([PREFIX+str(i),shape,str(zone.uid) if zone else '—',state]):
                item=QTableWidgetItem(text)
                item.setData(Qt.UserRole,i)
                if not zone:
                    item.setForeground(QColor('#ffbe65'))
                self.table.setItem(row,col,item)
        if rows:
            self.table.setCurrentCell(rows.index(z.missing[0]) if z.missing else 0,0)
            QTimer.singleShot(0,self.reveal)

    def reveal(self):
        item=self.table.currentItem()
        if item:
            self.table.scrollToItem(item,QAbstractItemView.PositionAtCenter)
        self.preview.update()

    def filter(self,text):
        first=None
        for r in range(self.table.rowCount()):
            show=any(text.casefold() in self.table.item(r,c).text().casefold() for c in range(4))
            self.table.setRowHidden(r,not show)
            if show and first is None:
                first=r
        self.table.setCurrentCell(first if first is not None else -1,0)

    def select(self,row,*_):
        item=self.table.item(row,0)
        self.detail.clear()
        self.preview.selected=None
        if item:
            i=item.data(Qt.UserRole)
            if i in self.preview.points:
                self.preview.selected=i
                x,y=self.preview.points[i]
                zone=self.zones.by_number[i]
                size=f'{len(zone.points)} vertices' if zone.points else f'Radius {zone.extent():,.0f} m'
                self.detail.setText(f'{zone.name}   •   {size}\nX {x:,.0f} m    Y {y:,.0f} m')
            elif i in self.zones.missing and not self.zones.issues:
                nearest=min(self.zones.by_number,key=lambda k:(abs(i-k),k))
                self.preview.selected=nearest
                self.detail.setText(f'Repair places {PREFIX}{i} near {PREFIX}{nearest}. Review terrain in DCS.')
        self.preview.update()

    def confirm(self,count):
        try:
            plan=self.zones.plan(count)
            lines=[f'{PREFIX}{i} near {PREFIX}{source}' if source else PREFIX+str(i) for i,source in plan]
            action='Delete' if count is not None else 'Add'
            info=f'{action} {len(plan)} '+('zone?' if len(plan)==1 else 'zones?')
            detail='\n'.join(lines[:5])+('\n… through '+lines[-1] if len(lines)>5 else '')
            advice=('Check the new locations in DCS before flying.' if count is None else
                    'Check custom trigger references and saved progress before flying.')
            box=QMessageBox(QMessageBox.Warning,'Confirm map edit',info,parent=self)
            box.setInformativeText(f'{detail}\n\nThis map edit cannot be undone. {advice}\n\nA backup MIZ will be saved in\n{self.folder}')
            box.setDetailedText('\n'.join(lines))
            proceed=box.addButton('Back up and '+action.lower(),QMessageBox.AcceptRole)
            cancel=box.addButton(QMessageBox.Cancel)
            box.setDefaultButton(cancel)
            box.exec()
            if box.clickedButton()!=proceed:
                return
            backup=apply(self.model,self.zones,count,self.folder)
        except Exception as exc:
            QMessageBox.warning(self,'No changes made',str(exc))
            return
        self.refresh()
        self.status.setText(self.status.text()+'  •  Backup saved. Review the layout in DCS.')
        if count is None:
            self.table.setCurrentCell(sorted(self.zones.by_number).index(plan[0][0]),0)
        self.open.setToolTip(str(backup))
