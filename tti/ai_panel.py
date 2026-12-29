from tti.dropdowns import MenuCombo
from tti.inputs import DecimalField
from PySide6.QtWidgets import *
from PySide6.QtCore import Qt
from tti.ai_loadouts import values,stations
from tti.presentation import AIRCRAFT
from tti.store_reference import StoreReference
def visible_template(name):
    return not name.casefold().startswith(("a2a_spawn_init", "a2a_init"))

class AIPanel(QWidget):
    def __init__(self,window):
        super().__init__();self.window=window;self.key=None
        l=QVBoxLayout(self)
        l.setContentsMargins(0,0,0,0)
        l.setSpacing(12)
        top=QHBoxLayout();l.addLayout(top)
        top.setSpacing(8)
        self.side=MenuCombo();self.side.addItems(['Blue','Red']);top.addWidget(self.side)
        self.search=QLineEdit();self.search.setPlaceholderText('Search aircraft or template…');top.addWidget(self.search)
        self.order = MenuCombo()
        self.order.addItems(['Default Order', 'Aircraft A–Z', 'Aircraft Z–A'])
        self.order.setAccessibleName('Sort AI aircraft')
        self.order.currentIndexChanged.connect(self.refresh)
        self.order.currentIndexChanged.connect(lambda _: self.list.scrollToTop())
        top.addWidget(self.order)
        self.modified=QCheckBox('Modified Only');top.addWidget(self.modified)
        self.reference = None
        self.reference_button = QPushButton('CLSID Reference…')
        self.reference_button.clicked.connect(self.show_reference)
        top.addWidget(self.reference_button)
        split=QSplitter(Qt.Horizontal);split.setHandleWidth(12);l.addWidget(split,1)
        self.list=QListWidget();self.list.setMinimumWidth(180);split.addWidget(self.list)
        right=QWidget();r=QVBoxLayout(right);r.setContentsMargins(0,0,0,0);split.addWidget(right)
        split.setStretchFactor(0,1);split.setStretchFactor(1,3);split.setSizes([240,720])
        self.title=QLabel('Select a template');self.title.setWordWrap(True);r.addWidget(self.title)
        self.table=QTableWidget();self.table.setColumnCount(2);self.table.setHorizontalHeaderLabels(['Station','Store'])
        self.table.horizontalHeaderItem(1).setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.table.horizontalHeaderItem(1).setToolTip('Choose a compatible store for each station or enter a CLSID manually.')
        self.table.setObjectName('aiStores')
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.verticalHeader().hide();self.table.verticalHeader().setDefaultSectionSize(42)
        self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().geometriesChanged.connect(self.fit_stations)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers);r.addWidget(self.table,1)
        self.extra=QToolButton();self.extra.setText('Aircraft settings · fuel, ammunition and countermeasures');self.extra.setCheckable(True);self.extra.setToolButtonStyle(Qt.ToolButtonTextBesideIcon);self.extra.setArrowType(Qt.RightArrow);r.addWidget(self.extra)
        self.extra_panel=QWidget();self.form=QGridLayout(self.extra_panel);self.form.setContentsMargins(0,0,0,0);self.form.setSpacing(6);r.addWidget(self.extra_panel)
        self.extra_panel.hide();self.extra.toggled.connect(self.extra_panel.setVisible);self.extra.toggled.connect(lambda checked:self.extra.setArrowType(Qt.DownArrow if checked else Qt.RightArrow))
        actions=QHBoxLayout();r.addLayout(actions)
        for label,tip,fn in [('Restore Defaults','Restore the imported template',self.reset),('Copy loadout…','Copy a same-aircraft template',self.copy),('Export databases…','Export both AI Lua databases',self.export)]:
            b=QPushButton(label);b.setToolTip(tip);b.clicked.connect(fn);actions.addWidget(b)
        r.addStretch()
        self.side.currentIndexChanged.connect(self.refresh);self.search.textChanged.connect(self.refresh);self.modified.toggled.connect(self.refresh);self.list.currentItemChanged.connect(self.select)

    def fit_stations(self):
        # A short payload ends at the last station. Long lists scroll within the panel.
        table = self.table
        height = table.horizontalHeader().sizeHint().height() + table.verticalHeader().length() + 2 * table.frameWidth()
        table.setMinimumHeight(min(height, 100))
        table.setMaximumHeight(height)

    def show_reference(self):
        if self.reference is None:
            self.reference = StoreReference(self)
        self.reference.reload(self.model)
        self.reference.show()
        self.reference.raise_()
        self.reference.activateWindow()
        self.reference.search.setFocus()
        self.reference.search.selectAll()

    @property
    def model(self):return self.window.model.ai if self.window.model else None
    def aircraft_name(self,typ):
        return self.window.pack.get("units",{}).get(typ,{}).get("name") or AIRCRAFT.get(typ,(typ,))[0]
    def refresh(self,*args):
        old=self.key;self.list.clear()
        if not self.model:return
        templates = sorted(self.model.templates.items())
        if self.order.currentIndex():
            templates.sort(key=lambda pair: (self.aircraft_name(pair[1].aircraft).casefold(),
                                              pair[1].name.casefold()),
                           reverse=self.order.currentIndex() == 2)
        for k,t in templates:
            if not visible_template(t.name):continue
            if '_'+self.side.currentText()+'_Air_' not in k[0] or self.search.text().lower() not in (t.name+' '+t.aircraft+' '+self.aircraft_name(t.aircraft)).lower() or self.modified.isChecked() and k not in self.model.changes:continue
            i=QListWidgetItem(('● ' if k in self.model.changes else '')+self.aircraft_name(t.aircraft)+'\n'+t.name);i.setData(Qt.UserRole,k);self.list.addItem(i)
            if k==old:self.list.setCurrentItem(i)
        if self.list.count() and not self.list.currentItem():self.list.setCurrentRow(0)
    def select(self,item,*args):
        self.key=tuple(item.data(Qt.UserRole)) if item else None
        self.table.setRowCount(0)
        while self.form.count():
            w=self.form.takeAt(0).widget()
            if w:w.deleteLater()
        if not self.key:
            self.table.hide()
            self.title.setText('Select a template');return
        k=self.key;t=self.model.templates[k];p=self.model.current(k);self.title.setText(self.aircraft_name(t.aircraft)+' • '+t.name)
        station_ids = self.model.station_ids(k)
        self.table.setVisible(bool(station_ids))
        if not station_ids:
            self.title.setText(self.title.text()+'\nNo known pylon stations. Expand Aircraft settings to edit the available quantities.')
        for i in station_ids:
            v=stations(p).get(i)
            row=self.table.rowCount()
            self.table.insertRow(row)
            station=QTableWidgetItem(str(i))
            station.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row,0,station)
            c=MenuCombo()
            c.setAccessibleName(f'Station {i} store')
            known=set(self.model.options(k,i));opts=set(known)
            if v is not None:opts.add(v)
            c.addItem(self.model.store_label(None),None);c.setItemData(0,'No store entry in the exported payload',Qt.ToolTipRole)
            c.addItem('Manual CLSID Entry…');c.setItemData(1,'Enter a user-supplied simulator identifier (compatibility unverified)',Qt.ToolTipRole)
            for opt in sorted(opts,key=self.model.store_label):
                display=self.model.store_label(opt) if opt in known else 'Unverified: '+opt
                c.addItem(display,opt);c.setItemData(c.count()-1,opt,Qt.ToolTipRole)
            c.setEditable(True);c.setInsertPolicy(QComboBox.NoInsert)
            c.completer().setFilterMode(Qt.MatchContains);c.completer().setCaseSensitivity(Qt.CaseInsensitive)
            c.setCurrentIndex(0 if v is None else c.findData(v));c.activated.connect(lambda index,c=c,k=k,i=i:self.change_station(c,k,i,index));self.table.setCellWidget(row,1,c)
        self.fit_stations()
        for j,(field,v) in enumerate(values(p).items()):
            spin=DecimalField();spin.setDecimals(3 if field=='fuel' else 0);spin.setRange(0,max(v,100 if field=='gun' else 1000000));spin.setValue(v);spin.valueChanged.connect(lambda x,k=k,f=field:self.window.run(lambda:self.model.set_values(k,{f:x})));self.form.addWidget(QLabel(field.replace('_',' ').title()),j//3,(j%3)*2);self.form.addWidget(spin,j//3,(j%3)*2+1)
    def change_station(self,combo,key,station,index):
        previous=stations(self.model.current(key)).get(station)
        try:
            if index==1:
                value,ok=QInputDialog.getText(self,'Manual CLSID Entry',
                    'Paste the exact DCS simulator CLSID. Compatibility is unverified.',
                    QLineEdit.Normal,previous or '')
                if ok:self.model.set_manual_station(key,station,value)
            else:
                self.model.set_station(key,station,combo.itemData(index))
        except Exception as exc:
            self.window.error(exc)
        finally:
            # Restore the actual value on cancellation/error; rebuild so custom
            # identifiers have a distinct unverified label after confirmation.
            self.refresh()

    def reset(self):
        if self.key:self.model.reset(self.key);self.refresh()
    def copy(self):
        if not self.key:return
        k=self.key;opts={t.name+' ['+s[0].split('/')[-1]+']':s for s,t in self.model.templates.items() if s!=k and visible_template(t.name) and t.aircraft==self.model.templates[k].aircraft}
        if not opts:return
        name,ok=QInputDialog.getItem(self,'Copy simulator payload','Source template',list(opts),0,False)
        if ok:self.window.run(lambda:self.model.copy(opts[name],k));self.refresh()
    def export(self):
        if self.model:
            p=QFileDialog.getExistingDirectory(self,'Export AI databases to a new folder')
            if p:self.window.run(lambda:self.model.export(p))
