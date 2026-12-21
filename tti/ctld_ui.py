"""CTLD menu authoring with a searchable picker scoped to the loaded mission."""
from dataclasses import replace
from PySide6.QtCore import Qt, QSize
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)
from tti.catalog import unit, unit_type
from tti.ctld import LIMIT, Item
from tti.datapack import decorate
from tti.dropdowns import MenuCombo
from tti.inputs import IntegerField


def table(headers):
    grid = QTableWidget(0,len(headers))
    grid.setHorizontalHeaderLabels(headers)
    grid.setSelectionBehavior(QAbstractItemView.SelectRows)
    grid.setSelectionMode(QAbstractItemView.SingleSelection)
    grid.setEditTriggers(QAbstractItemView.NoEditTriggers)
    grid.setAlternatingRowColors(True)
    grid.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
    grid.verticalHeader().hide()
    grid.setWordWrap(False)
    return grid


class UnitPicker(QDialog):
    def __init__(self, panel, current=None):
        super().__init__(panel)
        self.setWindowTitle('Choose a Blue ground unit')
        self.resize(850,570)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel('Blue ground units', objectName='heading'))
        filters = QHBoxLayout()
        layout.addLayout(filters)
        self.search = QLineEdit(placeholderText='Search by unit, type, country or template ID…')
        filters.addWidget(self.search,1)
        self.kind = MenuCombo()
        self.kind.addItems(['All types'] + sorted({v[1] for v in panel.units.values()}))
        filters.addWidget(self.kind)
        self.grid = grid = table(['Unit','Type','Origin','Template ID'])
        grid.horizontalHeader().setSectionResizeMode(0,QHeaderView.Stretch)
        grid.setColumnWidth(1,130)
        grid.setColumnWidth(2,145)
        grid.setColumnWidth(3,260)
        grid.verticalHeader().setDefaultSectionSize(39)
        grid.setIconSize(QSize(30,26))
        layout.addWidget(grid)
        grid.setRowCount(len(panel.units))
        self.contents = []
        for n,(key,(name,kind,origin,icon)) in enumerate(sorted(panel.units.items(),
                key=lambda kv: (kv[1][0].casefold(),kv[0]))):
            self.contents.append((' '.join([name,kind,origin,key,unit_type(panel.owner.model,key)]).casefold(),kind))
            for c,text in enumerate((name,kind,origin,key)):
                cell=QTableWidgetItem(text)
                cell.setToolTip(text)
                if c==0:
                    cell.setIcon(icon)
                grid.setItem(n,c,cell)
            if key==current:
                grid.selectRow(n)
        foot=QHBoxLayout()
        layout.addLayout(foot)
        self.count = QLabel(objectName='muted')
        foot.addWidget(self.count,1)
        cancel=QPushButton('Cancel')
        cancel.clicked.connect(self.reject)
        foot.addWidget(cancel)
        self.select = QPushButton('Use selected unit',objectName='primary')
        self.select.setDefault(True)
        self.select.clicked.connect(self.accept)
        foot.addWidget(self.select)
        grid.cellDoubleClicked.connect(lambda *_: self.accept())
        self.search.textChanged.connect(self.filter)
        self.kind.currentIndexChanged.connect(self.filter)
        self.filter()
        if current and grid.currentRow()>=0:
            grid.scrollToItem(grid.item(grid.currentRow(),0))
        self.search.setFocus()

    def filter(self):
        shown=[]
        for n,(text,kind) in enumerate(self.contents):
            match=(not self.kind.currentIndex() or self.kind.currentText()==kind) and all(
                term in text for term in self.search.text().casefold().split())
            self.grid.setRowHidden(n,not match)
            if match:
                shown.append(n)
        self.count.setText(f'{len(shown)} of {len(self.contents)} Blue ground templates')
        self.select.setEnabled(bool(shown))
        if shown and self.grid.currentRow() not in shown:
            self.grid.selectRow(shown[0])

    def selected(self):
        n=self.grid.currentRow()
        if n>=0 and not self.grid.isRowHidden(n):
            return self.grid.item(n,3).text()


class BuildablesPanel(QWidget):
    def __init__(self, owner):
        super().__init__()
        self.owner=owner
        body=QVBoxLayout(self)
        body.setContentsMargins(0,0,0,0)
        head=QHBoxLayout()
        body.addLayout(head)
        self.count=QLabel(objectName='kicker')
        head.addWidget(self.count,1)
        self.add=QPushButton('+ Add buildable',objectName='primary')
        self.add.clicked.connect(lambda: self.choose(None))
        head.addWidget(self.add)
        self.grid=grid=table(['#','Menu name','Blue ground unit','Crates','kg / crate','Stock','Order / remove'])
        grid.horizontalHeader().setSectionResizeMode(2,QHeaderView.Stretch)
        grid.horizontalHeader().setMinimumSectionSize(35)
        for c,width in enumerate([38,180,210,85,106,120,155]):
            grid.setColumnWidth(c,width)
        grid.verticalHeader().setDefaultSectionSize(46)
        body.addWidget(grid,1)
        self.message=QLabel(objectName='muted')
        self.message.setWordWrap(True)
        self.message.setTextFormat(Qt.PlainText)
        body.addWidget(self.message)

    def bind(self):
        w=self.owner
        self.menu=w.model.ctld
        self.units={}
        for k in self.menu.units:
            typ=unit_type(w.model,k)
            name,role,origin,era,domain=unit(w.model,k,w.era_index)
            name,role,origin,_=decorate(w.pack,typ,name,role,origin,era)
            kind=w.unit_class(typ,role,domain,k)
            self.units[k]=(name,kind,origin,w.unit_icon(kind,''))
        self.refresh()

    def status(self, error=''):
        n=len(self.menu.rows)
        self.count.setText(f'F10 MENU    /    {n} OF {LIMIT}'+('    •    MODIFIED' if self.menu.changed else ''))
        self.add.setEnabled(n<LIMIT and bool(self.units) and not self.menu.issue)
        self.add.setToolTip('Remove an entry to free a slot.' if n>=LIMIT else 'Choose a Blue unit.')
        error=error or self.menu.issue
        if not error and not self.units:
            error='No Blue ground units were found in this mission.'
        if not error:
            try:
                self.menu.validate(self.menu.rows)
            except ValueError as e:
                error=str(e)
        self.message.setStyleSheet('color:#ffbf72' if error else '')
        self.message.setText(error or 'Click a unit to replace it. Stock uses Unlimited for Lua nil. Zero means no stock. FARP, FOB and repair have separate settings.')

    def refresh(self):
        grid=self.grid
        grid.setRowCount(0)
        grid.setRowCount(len(self.menu.rows))
        for n,row in enumerate(self.menu.rows):
            cell=QTableWidgetItem(str(n+1))
            cell.setTextAlignment(Qt.AlignCenter)
            grid.setItem(n,0,cell)
            name=QLineEdit(row.name)
            name.setAccessibleName(f'Menu name {n+1}')
            name.editingFinished.connect(lambda n=n,field=name: self.rename(n,field))
            grid.setCellWidget(n,1,name)
            label,kind,origin,icon=self.units.get(row.template,(row.template,'Unknown','',None))
            button=QPushButton(label.replace('&','&&')+'  ▾')
            button.setStyleSheet('text-align:left;padding:4px 7px')
            button.setToolTip(f'{label}\n{kind} • {origin}\n{row.template}')
            if icon:
                button.setIcon(icon)
                button.setIconSize(QSize(29,25))
            button.clicked.connect(lambda _,n=n: self.choose(n))
            grid.setCellWidget(n,2,button)
            for c,(key,minimum) in enumerate((('crates',1),('kg',0),('stock',-1)),3):
                field=IntegerField()
                field.setRange(minimum,2147483647)
                field.setAccessibleName(f'{key} {n+1}')
                if key=='stock':
                    field.setSpecialValueText('Unlimited')
                    field.setToolTip('Step below 0 for unlimited supply.')
                value=getattr(row,key)
                field.setValue(-1 if value is None else value)
                field.valueChanged.connect(lambda x,n=n,k=key:self.change(n,**{k:None if x<0 else x}))
                grid.setCellWidget(n,c,field)
            actions=QWidget()
            layout=QHBoxLayout(actions)
            layout.setContentsMargins(2,2,2,2)
            layout.setSpacing(3)
            for text,delta in [('↑',-1),('↓',1),('Remove',0)]:
                b=QPushButton(text)
                b.setStyleSheet('padding:5px 7px')
                b.setAccessibleName(f'{text} entry {n+1}')
                b.setEnabled(0<=n+delta<len(self.menu.rows))
                b.clicked.connect(lambda _,n=n,d=delta:self.move(n,d))
                layout.addWidget(b)
            grid.setCellWidget(n,6,actions)
        self.status()

    def rename(self,n,field):
        if self.grid.cellWidget(n,1) is not field:
            return
        name=field.text().strip()
        if not name or any(i!=n and item.name.strip().casefold()==name.casefold()
                           for i,item in enumerate(self.menu.rows)):
            field.setText(self.menu.rows[n].name)
            self.status('Name restored. Enter a unique, nonempty menu name.')
            return
        field.setText(name)
        self.change(n,name=name)

    def change(self,n,**changes):
        self.menu.rows[n]=replace(self.menu.rows[n],**changes)
        self.status()

    def move(self,n,delta):
        rows=self.menu.rows
        if delta:
            rows[n],rows[n+delta]=rows[n+delta],rows[n]
        else:
            rows.pop(n)
        self.refresh()

    def choose(self,n):
        if n is None and len(self.menu.rows)>=LIMIT:
            return
        picker=UnitPicker(self,self.menu.rows[n].template if n is not None else None)
        try:
            if not picker.exec() or not (key:=picker.selected()):
                return
            if n is None:
                base=name=self.units[key][0]
                index=2
                while any(row.name.casefold()==name.casefold() for row in self.menu.rows):
                    name=f'{base} {index}'
                    index+=1
                self.menu.rows.append(Item(name,key))
            else:
                self.change(n,template=key)
            self.refresh()
        finally:
            picker.deleteLater()
