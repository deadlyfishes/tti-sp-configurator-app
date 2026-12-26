"""Copy TTI map commands without modifying the loaded mission."""
import re
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QColor, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (QApplication, QAbstractItemView, QCheckBox, QFrame,
    QHeaderView, QHBoxLayout, QLabel, QLineEdit, QPushButton, QTableWidget,
    QTableWidgetItem, QTabBar, QVBoxLayout, QWidget)
from tti.classification import artwork_class, classify
from tti.unit_icons import unit_pixmap
from tti.dropdowns import MenuCombo
from tti.identity import ERAS,current_era
from tti.zeus import inspect_mission, catalogue, actions, matches


class ZeusPanel(QWidget):
    def __init__(self):
        super().__init__()
        self.model = None
        self.history = []
        self.visible = []
        self.commands = []
        root = QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.tabs = QTabBar()
        self.tabs.setExpanding(False)
        for tab in ('Aircraft','Helicopters','Ground','Ships','All units','Map commands','Recent'):
            self.tabs.addTab(tab)
        root.addWidget(self.tabs)
        filters = QHBoxLayout()
        root.addLayout(filters)
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        filters.addWidget(self.search,1)
        self.side = MenuCombo()
        self.side.addItems(['Both Sides','Blue','Red'])
        filters.addWidget(self.side)
        self.pool = QCheckBox('Era Pool Only')
        filters.addWidget(self.pool)
        self.kind = MenuCombo()
        self.kind.addItems(['All Commands','Missions','Support','Signals','JTAC','Airbases','Area Effects','Help'])
        filters.addWidget(self.kind)
        self.code_label = QLabel('JTAC code')
        filters.addWidget(self.code_label)
        self.code = QLineEdit()
        self.code.setFixedWidth(75)
        self.code.setMaxLength(12)
        filters.addWidget(self.code)
        self.count = QLabel()
        filters.addWidget(self.count)
        self.table = QTableWidget(0,5)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setIconSize(QSize(29,26))
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(37)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignLeft|Qt.AlignVCenter)
        self.table.setWordWrap(False)
        root.addWidget(self.table,1)
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        root.addWidget(self.hint)
        tray = QFrame(objectName='panel')
        row = QHBoxLayout(tray)
        self.feedback = QLabel('Select a row')
        row.addWidget(self.feedback)
        self.preview = QLineEdit()
        self.preview.setReadOnly(True)
        self.preview.setStyleSheet('font-family:Consolas,monospace;color:#88e4f2;')
        row.addWidget(self.preview,1)
        self.copy_button = QPushButton('Copy Command',objectName='primary')
        row.addWidget(self.copy_button)
        root.addWidget(tray)
        self.tabs.currentChanged.connect(self.change_tab)
        self.search.textChanged.connect(self.filter)
        self.side.currentIndexChanged.connect(self.filter)
        self.pool.toggled.connect(self.filter)
        self.kind.currentIndexChanged.connect(self.filter)
        self.code.textChanged.connect(self.update_actions)
        self.table.currentCellChanged.connect(self.select)
        self.table.cellClicked.connect(self.copy)
        self.table.cellActivated.connect(self.copy)
        self.search.returnPressed.connect(self.copy)
        self.copy_button.clicked.connect(lambda:self.copy())
        shortcut=QShortcut(QKeySequence.Copy,self.table)
        shortcut.setContext(Qt.WidgetShortcut)
        shortcut.activated.connect(self.copy)

    def bind(self,model,pack):
        if self.model is not model:
            self.model = model
            self.metadata = inspect_mission(model)
            self.history.clear()
            match = re.search(r'(?m)^jtac_default_laser_code_zeus\s*=\s*(\d{4})',self.metadata[0])
            self.code.blockSignals(True)
            self.code.setText(match[1] if match else '')
            self.code.blockSignals(False)
            self.search.clear()
            self.side.setCurrentIndex(0)
            self.pool.setChecked(False)
            self.kind.setCurrentIndex(0)
            self.tabs.setCurrentIndex(0)
        self.pack=pack
        self.units = sorted(catalogue(model,pack,self.metadata),key=lambda e:(e.name.casefold(),e.side,e.role))
        self.commands = list(actions(model,self.metadata[0],self.code.text()))
        self.filter()

    def update_actions(self):
        self.commands = list(actions(self.model,self.metadata[0],self.code.text()))
        self.filter()

    def change_tab(self):
        self.search.clear()
        self.filter()
        self.search.setFocus()

    def filter(self,*_):
        if not self.model or not hasattr(self,'units'):
            return
        tab = self.tabs.tabText(self.tabs.currentIndex())
        other = tab=='Map commands'
        recent = tab=='Recent'
        for widget in (self.code,self.code_label,self.kind):
            widget.setVisible(other)
        self.side.setVisible(not other and not recent)
        self.pool.setVisible(not other and not recent)
        self.search.setPlaceholderText('Search commands, e.g. smoke, convoy, JTAC…' if other else
                                       'Search by unit, role or template, e.g. F-16, Viper, CAP…')
        if recent:
            lookup = {e.text:e for e in self.units+self.commands}
            # Retain previous valid codes when the user changes the input.
            for key in self.history:
                if key.startswith('-change_jtac_code ') and key not in lookup:
                    lookup.update((e.text,e) for e in actions(self.model,self.metadata[0],key.split()[-1])
                                  if e.text==key)
            items = [lookup[key] for key in self.history if key in lookup]
        elif other:
            items = [e for e in self.commands if not self.kind.currentIndex() or e.category==self.kind.currentText()]
        else:
            items = [e for e in self.units if (tab=='All units' or e.category==tab)
                     and (not self.side.currentIndex() or e.side==self.side.currentText())
                     and (not self.pool.isChecked() or e.note=='Era pool')]
        self.visible = [e for e in items if matches(e,self.search.text())]
        self.count.setText('1 result' if len(self.visible)==1 else f'{len(self.visible)} results')
        self.table.blockSignals(True)
        self.table.setUpdatesEnabled(False)
        self.table.setRowCount(0)
        self.table.setHorizontalHeaderLabels(['Action','Category','Role','Marker text','Effect'] if other
                else ['Unit / action','Side','Role','Marker text','Source'])
        header=self.table.horizontalHeader()
        self.table.setColumnHidden(2,other)
        for col,width in enumerate((245,108,112,320,175)):
            stretch = col==3 or (col==4 and other)
            header.setSectionResizeMode(col,QHeaderView.Stretch if stretch else QHeaderView.Interactive)
            if not stretch:self.table.setColumnWidth(col,width)
        self.table.setRowCount(len(self.visible))
        for r,e in enumerate(self.visible):
            labels = [e.name,e.side or e.category,e.role,e.text,e.blocked or e.note]
            for c,value in enumerate(labels):
                cell=QTableWidgetItem(value)
                cell.setToolTip('\n'.join(filter(None,(e.name,e.keywords,e.text,e.blocked or e.note))))
                if c==0 and e.role:
                    meta=self.pack.get('units',{}).get(e.keywords,{})
                    cls=classify(meta.get('role',e.role),'air' if e.category in ('Aircraft','Helicopters') else 'ground',e.text,meta.get('classification',''),e.keywords)
                    cell.setIcon(QIcon(unit_pixmap(artwork_class(cls,e.keywords),26)))
                if e.blocked:
                    cell.setForeground(QColor('#95a4b8'))
                elif e.category=='Area Effects':
                    cell.setForeground(QColor('#ffb375'))
                elif c==1 and e.side:
                    cell.setForeground(QColor('#6cc8ff' if e.side=='Blue' else '#ff9494'))
                elif c==3:
                    cell.setForeground(QColor('#8ce5de'))
                self.table.setItem(r,c,cell)
        if self.visible:
            self.table.setCurrentCell(0,0)
        self.table.scrollToTop()
        self.table.setUpdatesEnabled(True)
        self.table.blockSignals(False)
        self.select()

    def select(self,*_):
        row = self.table.currentRow()
        e = self.visible[row] if 0<=row<len(self.visible) else None
        self.copy_button.setEnabled(bool(e and not e.blocked))
        self.feedback.setText('Unavailable' if e and e.blocked else 'Preview')
        self.preview.setText(e.text if e and not e.blocked else '')
        self.preview.setCursorPosition(0)
        if not self.metadata[0]:
            hint='No supported zeus_markers.lua found in this MIZ.'
        elif not e:
            hint='No matching commands. Try another filter or copy a command first.'
        elif e.blocked:
            hint=e.blocked
        elif not e.role:
            hint=e.note
        else:
            era=ERAS[current_era(self.model)]
            hint=f'{era} • Era pool follows your edited rosters. Other templates require registration in the running mission.'
            if self.model.use_saved:
                hint+=' External Lua settings may differ.'
        self.hint.setText(hint)

    def copy(self,*_):
        row=self.table.currentRow()
        if not 0<=row<len(self.visible):
            return
        e=self.visible[row]
        if e.blocked:
            return
        QApplication.clipboard().setText(e.text)
        self.feedback.setText('Copied ✓')
        self.history=([e.text]+[key for key in self.history if key!=e.text])[:20]
