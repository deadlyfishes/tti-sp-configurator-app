from tti.inputs import IntegerField
from PySide6.QtCore import Qt,QUrl,QPointF,QTimer
from PySide6.QtGui import QColor,QDesktopServices
from tti.zone_map import ZoneMap,NM
import math
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,
    QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,
    QMessageBox,QFileDialog,QLineEdit)
from tti.zones import current,apply,PREFIX

HELP = """Use General Mission Settings → Mission Map in the Configurator for bases, enemy air spawns and support tracks. Check ground mission coverage and numbering here. To move or reshape a numbered MissionZone, open the exported copy in the DCS Mission Editor and select Trigger Zones. Choose usable terrain for the units you expect to spawn.

Keep the names consecutive from MissionZone-1. For example, a set ending at MissionZone-100 must include MissionZone-65. The order in the file does not matter.

For a complete overhaul, keep MissionZone-1 and remove the rest. Move that zone to your first location. Copy and paste it in DCS to create more zones. DCS normally increments the suffix automatically. Save the MIZ, reopen it here and verify the numbering.

Repair fills internal gaps through the highest existing number. It copies the nearest numbered zone, preferring the lower number on ties. Check every new position in DCS. The preview cannot check roads, water, slopes or custom trigger references.

Sidebar Undo and Redo restore staged zone edits without removing backup files. Before every change, the configurator saves a separate MIZ backup. Open the backup to recover the previous layout. Export New MIZ writes your new layout to another file. Presets and Saved Games settings do not store zone edits."""


class ZonePanel(QWidget):
    def __init__(self):
        super().__init__()
        self.model=None
        self.folder=None
        self.reveal_timer=QTimer(self,singleShot=True)
        self.reveal_timer.timeout.connect(self.reveal)
        layout=QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        top=QHBoxLayout()
        layout.addLayout(top)
        self.summary=QLabel()
        top.addWidget(self.summary,1)
        self.verify=QPushButton('Verify Numbering')
        self.verify.clicked.connect(self.refresh)
        top.addWidget(self.verify)
        guide=QPushButton('How to Edit Ground Mission Zones…')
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
        self.map_title=QLabel('Zone Centers',objectName='muted')
        self.preview=ZoneMap()
        map_controls=QHBoxLayout()
        map_controls.addWidget(self.map_title,1)
        map_controls.addWidget(self.preview.reset_button())
        right.addLayout(map_controls)
        self.preview.picked.connect(self.locate)
        right.addWidget(self.preview,1)
        self.detail=QLabel()
        self.detail.setWordWrap(True)
        right.addWidget(self.detail)
        tools=QHBoxLayout()
        layout.addLayout(tools)
        self.repair=QPushButton('Add Missing Zones…',objectName='primary')
        self.repair.setStyleSheet('QPushButton:disabled {background:#192b3d;color:#7c96ae;border:1px solid #344d64;}')
        self.repair.clicked.connect(lambda:self.confirm(None))
        tools.addWidget(self.repair)
        tools.addStretch()
        self.count=IntegerField()
        self.count.setMinimumWidth(85)
        self.count.setWrapping(False)
        tools.addWidget(QLabel('Zones to delete'))
        self.count.setAccessibleName('Number of zones to delete')
        self.count.valueChanged.connect(self.preview_deletion)
        tools.addWidget(self.count)
        self.delete=QPushButton('Delete Zones…')
        self.delete.clicked.connect(lambda:self.confirm(self.count.value()))
        tools.addWidget(self.delete)
        self.keep=QPushButton('Delete All Except MissionZone-1…')
        self.keep.clicked.connect(lambda:self.confirm(len(self.zones.by_number)-1))
        tools.addWidget(self.keep)
        self.deletion=QLabel()
        self.deletion.setWordWrap(True)
        layout.addWidget(self.deletion)
        warning=QLabel('Undo restores staged zones. A backup MIZ is saved before each change.')
        warning.setStyleSheet('color:#ffcb8a')
        warning.setWordWrap(True)
        layout.addWidget(warning)
        bottom=QHBoxLayout()
        layout.addLayout(bottom)
        self.backup=QLabel()
        self.backup.setMinimumWidth(0)
        bottom.addWidget(self.backup,1)
        choose=QPushButton('Choose Backup Folder…')
        choose.clicked.connect(self.choose)
        bottom.addWidget(choose)
        self.open=QPushButton('Show Last Backup')
        self.open.clicked.connect(lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.model.zone_backup.parent))))
        bottom.addWidget(self.open)

    def choose(self):
        name=QFileDialog.getExistingDirectory(self,'Choose Backup Folder',str(self.folder.parent))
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
        self.preview.origin=None
        self.preview.fields=[]
        self.preview.terrain=''
        self.map_title.setText('Zone Centers')
        self.preview.update()
        self.detail.clear()
        self.deletion.clear()
        for b in (self.delete,self.keep,self.count,self.repair):
            b.setEnabled(False)
        try:
            z=self.zones=current(self.model)
        except (ValueError,KeyError,IndexError) as exc:
            self.summary.setText('Zone check unavailable')
            self.status.setText(str(exc))
            return
        self.preview.bind(self.model,z)
        self.map_title.setText(self.preview.base+'   •   Approximate map')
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
        self.preview_deletion()
        rows=sorted([*z.by_number,*z.missing])
        self.table.setRowCount(len(rows))
        for row,i in enumerate(rows):
            zone=z.by_number.get(i)
            shape=('Polygon' if zone.points else 'Circle') if zone else 'N/A'
            state='Missing' if not zone else 'Keep' if i==1 else 'Present'
            for col,text in enumerate([PREFIX+str(i),shape,str(zone.uid) if zone else 'N/A',state]):
                item=QTableWidgetItem(text)
                item.setData(Qt.UserRole,i)
                if not zone:
                    item.setForeground(QColor('#ffbe65'))
                self.table.setItem(row,col,item)
        if rows:
            self.table.setCurrentCell(rows.index(z.missing[0]) if z.missing else 0,0)
            self.reveal_timer.start(0)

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

    def locate(self,number):
        self.search.clear()
        for row in range(self.table.rowCount()):
            if self.table.item(row,0).data(Qt.UserRole)==number:
                self.table.setCurrentCell(row,0)
                self.reveal()
                break

    def select(self,row,*_):
        item=self.table.item(row,0)
        self.detail.clear()
        self.preview.selected=None
        if item:
            i=item.data(Qt.UserRole)
            if i in self.preview.points and not self.zones.issues:
                self.preview.selected=i
                if self.preview.view_center and i not in self.preview.hits:
                    self.preview.view_center=self.preview.points[i]
                x,y=self.preview.points[i]
                zone=self.zones.by_number[i]
                size=f'{len(zone.points)} vertices' if zone.points else f'Radius {zone.extent():,.0f} m'
                distance=f'   •   {math.dist(self.preview.origin,(x,y))/NM:.1f} NM' if self.preview.origin else ''
                self.detail.setText(f'{zone.name}   •   {size}{distance}\nX {x:,.0f} m    Y {y:,.0f} m')
            elif i in self.zones.missing and not self.zones.issues:
                nearest=min(self.zones.by_number,key=lambda k:(abs(i-k),k))
                self.preview.selected=nearest
                self.detail.setText(f'Repair places {PREFIX}{i} near {PREFIX}{nearest}. Review terrain in DCS.')
        self.preview.update()

    def preview_deletion(self):
        self.deletion.clear()
        if not self.count.isEnabled() or not self.count.value():
            return
        numbers = sorted(self.zones.by_number)[-self.count.value():]
        names = [f'{PREFIX}{i}' for i in numbers]
        preview = ', '.join(names) if len(names)<=3 else f'{names[0]} … {names[-1]} ({len(names)} zones)'
        self.deletion.setText('Will delete ' + preview)
        self.deletion.setToolTip(', '.join(names))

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
            box.setInformativeText(f'{detail}\n\nYou can undo this change during this session. {advice}\n\nA backup MIZ will be saved in\n{self.folder}')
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
