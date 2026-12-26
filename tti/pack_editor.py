from tti.dropdowns import MenuCombo
from PySide6.QtWidgets import *
from PySide6.QtCore import Qt
from tti.core import SEQUENCE_KEYS
from tti.datapack import COLS,defaults,merge,load,save,validate
from tti.photos import MANIFEST
from tti.classification import CLASSES
from tti.custom_images import choose_photo,PREFIX
import copy
class PackEditor(QDialog):
    def __init__(self,parent,model,index,pack):
        super().__init__(parent);self.setWindowTitle('TTI Data Pack Editor');self.resize(1100,680)
        self.pack=merge(defaults(model,index),copy.deepcopy(pack)); layout=QVBoxLayout(self)
        layout.addWidget(QLabel('Edit presentation fields only. Blank era = use TTI defaults. Photo = catalogue image or imported local photo.'))
        self.tabs=QTabWidget();layout.addWidget(self.tabs);self.tables={}
        self.search=QLineEdit();self.search.setPlaceholderText('Search all data pack fields…');layout.insertWidget(1,self.search);self.search.textChanged.connect(self.filter)
        for section,cols in COLS.items():
            t=QTableWidget();t.setColumnCount(len(cols)+1);t.setHorizontalHeaderLabels(['Stable ID',*cols]);self.tables[section]=t;self.tabs.addTab(t,section.title())
            t.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive);t.horizontalHeader().setStretchLastSection(True);t.setColumnWidth(0,280)
        self.populate()
        row=QHBoxLayout();layout.addLayout(row)
        for title,fn in [('Import photo for selected unit',self.import_photo),('Import JSON',self.import_pack),('Export JSON',self.export_pack),('Apply to app',self.apply),('Cancel',self.reject)]:
            b=QPushButton(title);b.clicked.connect(fn);row.addWidget(b)
    def populate(self):
        for section,cols in COLS.items():
            # Preserve custom labels in older packs without exposing retired controls in search.
            rows = [(key, row) for key, row in sorted(self.pack[section].items())
                    if section != 'settings' or key.partition('::')[2] not in SEQUENCE_KEYS]
            t=self.tables[section];t.setRowCount(len(rows))
            for i,(key,r) in enumerate(rows):
                item=QTableWidgetItem(key);item.setFlags(Qt.ItemIsEnabled|Qt.ItemIsSelectable);t.setItem(i,0,item)
                for j,c in enumerate(cols,1):
                    if c=='classification':
                        combo=MenuCombo(); combo.addItem('Automatic / Inferred',''); [combo.addItem(x,x) for x in CLASSES]; combo.setCurrentIndex(max(0,combo.findData(r.get(c,'')))); t.setCellWidget(i,j,combo)
                    elif c=='photo':
                        combo=MenuCombo();combo.addItem('Automatic / Default','');v=r.get(c,'')
                        for name in sorted(MANIFEST):combo.addItem(name,name)
                        if v and combo.findData(v)<0:combo.addItem('Custom Uploaded Photo' if v.startswith(PREFIX) else v,v)
                        combo.setCurrentIndex(max(0,combo.findData(v)));t.setCellWidget(i,j,combo)
                    else:t.setItem(i,j,QTableWidgetItem(r.get(c,'')))
        self.filter(self.search.text())
    def collect(self):
        for section,cols in COLS.items():
            t=self.tables[section]
            for i in range(t.rowCount()):
                self.pack[section][t.item(i,0).text()]={c:t.cellWidget(i,j).currentData() if c in ('photo','classification') else t.item(i,j).text() for j,c in enumerate(cols,1)}
        return validate(self.pack)
    def filter(self,s):
        for t in self.tables.values():
            for i in range(t.rowCount()):
                text=' '.join(t.item(i,j).text() for j in range(t.columnCount()) if t.item(i,j))
                t.setRowHidden(i,s.casefold() not in text.casefold())
    def import_photo(self):
        t=self.tables['units']; i=t.currentRow()
        if i<0 or self.tabs.currentWidget()!=t:
            QMessageBox.information(self,'Select a unit','Select a row in the Units tab first.');return
        try:
            value=choose_photo(self)
            if value is not None:
                combo=t.cellWidget(i,len(COLS['units']))
                combo.addItem('Custom Uploaded Photo',value);combo.setCurrentIndex(combo.count()-1)
        except Exception as e:QMessageBox.critical(self,'Photo import',str(e))
    def import_pack(self):
        p,_=QFileDialog.getOpenFileName(self,'Import data pack','','JSON (*.json)')
        if p:
            try:self.pack=merge(self.collect(),load(p));self.populate()
            except Exception as e:QMessageBox.critical(self,'Invalid data pack',str(e))
    def export_pack(self):
        p,_=QFileDialog.getSaveFileName(self,'Export data pack','TTI-data.json','JSON (*.json)')
        if p:
            try:save(p,self.collect())
            except Exception as e:QMessageBox.critical(self,'Export error',str(e))
    def apply(self):self.collect();self.accept()
