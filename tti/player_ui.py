"""Mission Editor properties for the selected player slot."""
import json
import re
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,
    QTableWidget,QTableWidgetItem,QHeaderView,QPushButton,QMessageBox,QAbstractItemView,
    QDialogButtonBox,QComboBox,QFileDialog,QCheckBox)
from tti.aircraft_profile import profile,differences,preselect
from tti.datapack import player_details
from tti.inputs import Choice
from tti.player_options import options


class ReviewProfile(QDialog):
    def __init__(self,parent,changes,skipped):
        super().__init__(parent)
        self.setWindowTitle('Review Aircraft Profile')
        self.resize(820,540)
        layout=QVBoxLayout(self)
        hint=QLabel(f'{len(changes)} differences for {parent.aircraft_name}. Select the values to copy. '
                    'Check mission-specific IDs, flight settings and radio channels before applying.')
        hint.setWordWrap(True)
        layout.addWidget(hint)
        if skipped:
            note=QLabel(f'Skipped {len(skipped)} missing or incompatible fields. Hover for details.')
            note.setToolTip('\n'.join(skipped))
            layout.addWidget(note)
        t=self.table=QTableWidget(len(changes),4)
        t.setHorizontalHeaderLabels(['Copy Section / Field','Property','Current','Profile'])
        t.verticalHeader().hide()
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        for row,(i,value) in enumerate(changes):
            o=parent.options[i]
            current=parent.value(i)
            for col,text in enumerate((o.section,o.name,o.display(current),o.display(value))):
                item=QTableWidgetItem(text)
                item.setToolTip(text)
                if col==0:
                    item.setCheckState(Qt.Checked if preselect(o) else Qt.Unchecked)
                t.setItem(row,col,item)
        layout.addWidget(t)
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText('Copy Selected Values')
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        for title,state in [('Select all',Qt.Checked),('Clear selection',Qt.Unchecked)]:
            button=buttons.addButton(title,QDialogButtonBox.ActionRole)
            button.clicked.connect(lambda _,state=state:self.select_all(state))
        layout.addWidget(buttons)

    def select_all(self,state):
        for row in range(self.table.rowCount()):
            self.table.item(row,0).setCheckState(state)


class PlayerOptions(QDialog):
    def __init__(self,parent,model,slot):
        super().__init__(parent)
        self.setWindowTitle('Player Aircraft Options')
        self.resize(900,640)
        self.model=model
        self.slot=slot
        self.aircraft_name=player_details(getattr(parent,'pack',None),slot)[0]
        layout=QVBoxLayout(self)
        heading=QLabel(self.aircraft_name+'   /   '+slot.name,objectName='heading')
        heading.setToolTip('DCS type: '+slot.aircraft)
        heading.setWordWrap(True)
        layout.addWidget(heading)
        hint=QLabel('Changes apply only to this slot in the exported MIZ. Hover over a choice to see its DCS value. '
                    'Check callsign IDs against the display name, radio bands, store compatibility and payload limits in DCS.')
        hint.setWordWrap(True)
        layout.addWidget(hint)
        profiles=QHBoxLayout()
        layout.addLayout(profiles)
        for title,action in [('Load Aircraft Profile…',self.load_profile),('Save Aircraft Profile…',self.save_profile)]:
            button=QPushButton(title)
            button.clicked.connect(action)
            tip = ('Save options for this aircraft type to reuse in another mission. Slot availability, location and start type stay separate.'
                   if action == self.save_profile else 'Preview options from a matching aircraft profile before applying them to this slot.')
            button.setToolTip(tip)
            button.setAccessibleDescription(tip)
            profiles.addWidget(button)
        self.only_edits=QCheckBox('Save Only Edited Values')
        profiles.addWidget(self.only_edits)
        profiles.addStretch()
        bar=QHBoxLayout()
        layout.addLayout(bar)
        self.search=QLineEdit()
        self.search.setPlaceholderText('Search properties, choices, radio channels or original values…')
        self.section=Choice()
        bar.addWidget(self.section)
        bar.addWidget(self.search,1)
        self.table=t=QTableWidget(0,4)
        t.setHorizontalHeaderLabels(['Section','Property','Original','New Value'])
        t.verticalHeader().hide()
        t.verticalHeader().setDefaultSectionSize(39)
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.setSelectionBehavior(QAbstractItemView.SelectRows)
        t.horizontalHeader().setSectionResizeMode(3,QHeaderView.Stretch)
        t.setColumnWidth(0,140)
        t.setColumnWidth(1,222)
        t.setColumnWidth(2,178)
        layout.addWidget(t,1)
        self.options=options(model,slot)
        self.widgets=[]
        previous={(o.start,o.end,o.station):v for o,v in model.player_options.get(slot.group_id,[])}
        t.setRowCount(len(self.options))
        self.section.addItem('All Options')
        self.section.addItems(sorted({o.section for o in self.options}))
        for i,o in enumerate(self.options):
            old=o.value()
            for j,title in enumerate([o.section,o.name,o.display(old)]):
                item=QTableWidgetItem(title)
                item.setToolTip(o.name+'  ·  '+o.display(old)+'\n'+o.key+' = '+old)
                t.setItem(i,j,item)
            if o.choices:
                widget=Choice()
                widget.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
                widget.setMinimumContentsLength(10)
                for value,text in o.choices.items():
                    widget.addItem(text,value)
                    widget.setItemData(widget.count()-1,text+'\nDCS value: '+value,Qt.ToolTipRole)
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
        buttons.button(QDialogButtonBox.Save).setText('Apply to Aircraft')
        buttons.accepted.connect(self.apply)
        buttons.rejected.connect(self.reject)
        restore=buttons.addButton('Restore All Values',QDialogButtonBox.ResetRole)
        restore.clicked.connect(self.restore)
        layout.addWidget(buttons)

    def save_profile(self):
        values=self.validated()
        if values is None:
            return
        doc=profile(self.slot.aircraft,self.options,values,self.only_edits.isChecked())
        if not doc['fields']:
            QMessageBox.information(self,'Aircraft profile','No values to save. Uncheck Save Only Edited Values to save the full setup.')
            return
        name=re.sub(r'[^A-Za-z0-9_.-]','_',self.slot.aircraft)+'-aircraft.json'
        path,_=QFileDialog.getSaveFileName(self,'Save Aircraft Profile',name,'Aircraft profile (*.json)')
        if path:
            try:
                Path(path).write_text(json.dumps(doc,indent=2),encoding='utf8')
            except OSError as exc:
                QMessageBox.warning(self,'Aircraft profile',str(exc))

    def load_profile(self):
        path,_=QFileDialog.getOpenFileName(self,'Load Aircraft Profile','','Aircraft profile (*.json)')
        if not path:
            return
        try:
            changes,skipped=differences(path,self.slot.aircraft,self.options,
                                        [self.value(i) for i in range(len(self.options))])
        except (ValueError,OSError,RecursionError) as exc:
            QMessageBox.warning(self,'Aircraft profile',str(exc))
            return
        if not changes:
            QMessageBox.information(self,'Aircraft profile',f'No compatible differences. Skipped {len(skipped)} missing or incompatible fields.')
            return
        review=ReviewProfile(self,changes,skipped)
        if review.exec():
            self.section.setCurrentIndex(0)
            self.search.clear()
            for row,(i,value) in enumerate(changes):
                if review.table.item(row,0).checkState()==Qt.Checked:
                    self.put(i,value)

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
            labels=o.choices.values() if o.choices and not o.station and o.key!='livery_id' else ()
            match=query in ' '.join([o.name,o.section,o.key,o.value(),o.display(o.value()),*labels]).casefold()
            self.table.setRowHidden(i,not match or bool(self.section.currentIndex() and o.section!=self.section.currentText()))

    def validated(self):
        values=[]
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
            values.append(value)
        return values

    def apply(self):
        values=self.validated()
        if values is None:
            return
        changes=[(o,v) for o,v in zip(self.options,values) if v!=o.value()]
        if changes:
            self.model.player_options[self.slot.group_id]=changes
        else:
            self.model.player_options.pop(self.slot.group_id,None)
        self.accept()
