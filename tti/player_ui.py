"""Mission Editor properties for the selected player slot."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,
    QTableWidget,QTableWidgetItem,QHeaderView,QPushButton,QMessageBox,QAbstractItemView,
    QDialogButtonBox,QComboBox)
from tti.inputs import Choice
from tti.player_options import options


class PlayerOptions(QDialog):
    def __init__(self,parent,model,slot):
        super().__init__(parent)
        self.setWindowTitle('Player aircraft options')
        self.resize(900,640)
        self.model=model
        self.slot=slot
        layout=QVBoxLayout(self)
        layout.addWidget(QLabel(slot.name+'   /   '+slot.aircraft,objectName='heading'))
        hint=QLabel('Changes apply only to this slot in the exported MIZ. Numeric module codes use DCS values. '
                    'Check callsign IDs against the display name, radio bands, store compatibility and payload limits in DCS.')
        hint.setWordWrap(True)
        layout.addWidget(hint)
        bar=QHBoxLayout()
        layout.addLayout(bar)
        self.search=QLineEdit()
        self.search.setPlaceholderText('Search properties, radio channels or original values…')
        self.section=Choice()
        bar.addWidget(self.section)
        bar.addWidget(self.search,1)
        self.table=t=QTableWidget(0,4)
        t.setHorizontalHeaderLabels(['Section','Property','Original','New value'])
        t.verticalHeader().hide()
        t.verticalHeader().setDefaultSectionSize(39)
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.setSelectionBehavior(QAbstractItemView.SelectRows)
        t.horizontalHeader().setSectionResizeMode(3,QHeaderView.Stretch)
        t.setColumnWidth(0,140)
        t.setColumnWidth(1,212)
        t.setColumnWidth(2,145)
        layout.addWidget(t,1)
        self.options=options(model,slot)
        self.widgets=[]
        previous={(o.start,o.end,o.station):v for o,v in model.player_options.get(slot.group_id,[])}
        t.setRowCount(len(self.options))
        self.section.addItem('All options')
        self.section.addItems(sorted({o.section for o in self.options}))
        for i,o in enumerate(self.options):
            old=o.value()
            for j,title in enumerate([o.section,o.name,(o.choices or {}).get(old,old)]):
                item=QTableWidgetItem(title)
                item.setToolTip(o.key+'   /   '+old)
                t.setItem(i,j,item)
            if o.choices:
                widget=Choice()
                widget.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
                widget.setMinimumContentsLength(10)
                for value,text in o.choices.items():
                    widget.addItem(text,value)
                    widget.setItemData(widget.count()-1,value,Qt.ToolTipRole)
                if o.key=='livery_id':
                    widget.setEditable(True)
                    widget.setInsertPolicy(QComboBox.NoInsert)
            else:
                widget=QLineEdit()
            widget.setAccessibleName(o.section+' '+o.name)
            self.widgets.append(widget)
            self.put(i,previous.get((o.start,o.end,o.station),old))
            t.setCellWidget(i,3,widget)
        self.search.textChanged.connect(self.filter)
        self.section.currentIndexChanged.connect(self.filter)
        buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText('Apply to aircraft')
        buttons.accepted.connect(self.apply)
        buttons.rejected.connect(self.reject)
        restore=buttons.addButton('Restore all values',QDialogButtonBox.ResetRole)
        restore.clicked.connect(self.restore)
        layout.addWidget(buttons)

    def put(self,i,value):
        widget=self.widgets[i]
        if isinstance(widget,Choice):
            n=widget.findData(value)
            widget.setCurrentIndex(n)
            if n<0 and widget.isEditable():
                widget.setEditText(value)
        else:
            widget.setText(value)

    def value(self,i):
        widget=self.widgets[i]
        if isinstance(widget,Choice):
            if widget.isEditable() and widget.currentText()!=widget.itemText(widget.currentIndex()):
                return widget.currentText()
            return widget.currentData()
        return widget.text()

    def restore(self):
        for i,o in enumerate(self.options):
            self.put(i,o.value())

    def filter(self,*args):
        query=self.search.text().casefold()
        for i,o in enumerate(self.options):
            match=query in ' '.join([o.name,o.section,o.key,o.value()]).casefold()
            self.table.setRowHidden(i,not match or bool(self.section.currentIndex() and o.section!=self.section.currentText()))

    def apply(self):
        changes=[]
        for i,o in enumerate(self.options):
            value=self.value(i)
            if value!=o.value():
                try:
                    o.encode(value)
                except ValueError as exc:
                    self.section.setCurrentIndex(0)
                    self.search.clear()
                    self.table.selectRow(i)
                    self.widgets[i].setFocus()
                    QMessageBox.warning(self,o.name,str(exc))
                    return
                changes.append((o,value))
        if changes:
            self.model.player_options[self.slot.group_id]=changes
        else:
            self.model.player_options.pop(self.slot.group_id,None)
        self.accept()
