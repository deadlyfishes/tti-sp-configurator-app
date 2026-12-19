from tti.dropdowns import MenuCombo
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QVBoxLayout, QHBoxLayout,
    QFormLayout, QPushButton, QLabel, QCheckBox, QDoubleSpinBox, QComboBox,
    QLineEdit, QListWidget, QListWidgetItem, QFileDialog, QMessageBox)
from tti.core import fields, unquote
from tti.operations import (CARRIER, DEFAULTS, WIND, SKINS, skin_type, validate_wind,
                            wind_values)


def note(text):
    label = QLabel(text)
    label.setWordWrap(True)
    return label


class WindDialog(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.model = m = window.model
        self.setWindowTitle('Carrier settings • Wind over deck')
        self.resize(540, 410)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel('Wind over deck', objectName='missionHeading'))
        layout.addWidget(note('CVN-7X adjusts course and speed to meet the target when safe. '
                              'The existing player proximity hold still applies.'))
        current = wind_values(m.edited()[CARRIER])
        self.inputs = {}
        form = QFormLayout()
        layout.addLayout(form)
        for key,title in WIND.items():
            if key == 'carrier_wod_enable':
                widget = QCheckBox()
                widget.setChecked(current.get(key,'false')=='true')
            else:
                widget = QDoubleSpinBox()
                widget.setRange(0, 10000)
                widget.setValue(float(current.get(key, DEFAULTS[key])))
            self.inputs[key] = widget
            form.addRow(title,widget)
        if m.controller == 'legacy':
            layout.addWidget(note('Applying these settings upgrades the original AIRBOSS script '
                                  'in your exported MIZ. Restore imported settings to cancel the upgrade.'))
        elif m.controller!='native':
            layout.addWidget(note('This mission has no recognized AIRBOSS controller. '
                                  'Install the supplied wind-capable script in the mission first.'))
        reset = QPushButton('Restore imported settings')
        reset.clicked.connect(self.restore)
        layout.addWidget(reset)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setEnabled(m.controller in ('legacy','native'))
        buttons.accepted.connect(self.apply)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def restore(self):
        self.model.wind.clear()
        for f in fields(self.model.scripts[CARRIER]):
            if f.key in WIND:
                self.model.changes.get(CARRIER,{}).pop(f.line,None)
        self.accept()

    def apply(self):
        data = {k:('true' if w.isChecked() else 'false') if isinstance(w,QCheckBox)
                else format(w.value(),'.2f').rstrip('0').rstrip('.') for k,w in self.inputs.items()}
        try:
            validate_wind(data)
        except ValueError as exc:
            QMessageBox.warning(self,'Wind settings',str(exc))
            return
        m = self.model
        native = wind_values(m.scripts[CARRIER])
        if native.keys()==WIND.keys() and m.controller=='native':
            for f in fields(m.scripts[CARRIER]):
                if f.key in WIND:
                    if f.value == data[f.key]:
                        m.changes.get(CARRIER,{}).pop(f.line,None)
                    else:
                        m.changes.setdefault(CARRIER,{})[f.line] = data[f.key]
        else:
            m.wind = data
        self.accept()


class LiveryDialog(QDialog):
    def __init__(self, window, standalone=None):
        super().__init__(window)
        self.setWindowTitle('AI liveries • Blue and Red')
        self.resize(750, 560)
        self.skins = standalone or window.model.liveries
        self.window = window
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel('AI liveries', objectName='missionHeading'))
        layout.addWidget(note('Changes apply to every AI template using the selected Lua variable. '
                              'Templates with fixed liveries and player slots are unchanged.'))
        if not self.skins.path:
            layout.addWidget(note('Standalone editor • Use Export Lua to save. Edits here do not change the mission.'))
        row = QHBoxLayout()
        layout.addLayout(row)
        self.side = MenuCombo()
        self.side.addItems(['Blue','Red'])
        self.side.setCurrentText(window.ai_panel.side.currentText())
        row.addWidget(self.side)
        self.search = QLineEdit()
        self.search.setPlaceholderText('Search aircraft, variable or livery…')
        self.search.setClearButtonEnabled(True)
        row.addWidget(self.search,1)
        self.modified = QCheckBox('Modified only')
        row.addWidget(self.modified)
        self.list = QListWidget()
        layout.addWidget(self.list,1)
        self.variable = QLabel()
        layout.addWidget(self.variable)
        self.choice = MenuCombo()
        self.choice.setEditable(True)
        self.choice.setInsertPolicy(QComboBox.NoInsert)
        layout.addWidget(self.choice)
        layout.addWidget(note('Choose a TTI suggestion or type an exact installed livery name. '
                              'DCS installation and country availability are unchecked.'))
        actions = QHBoxLayout()
        layout.addLayout(actions)
        self.apply_button = QPushButton('Apply livery')
        self.apply_button.setObjectName('primary')
        self.reset = QPushButton('Restore original')
        export = QPushButton('Export Lua…')
        close = QPushButton('Close')
        for button,fn in [(self.apply_button,self.apply),(self.reset,self.restore),
                          (export,self.export),(close,self.accept)]:
            actions.addWidget(button)
            button.setAutoDefault(False)
            button.clicked.connect(fn)
        self.side.currentIndexChanged.connect(self.refresh)
        self.search.textChanged.connect(self.refresh)
        self.modified.toggled.connect(self.refresh)
        self.list.currentItemChanged.connect(self.select)
        self.choice.lineEdit().returnPressed.connect(self.apply)
        self.refresh()

    def refresh(self):
        old = getattr(self,'key',None)
        self.list.clear()
        self.select(None)
        for key in sorted(self.skins.entries,key=str.casefold):
            if not key.startswith(self.side.currentText().lower()+'_'):
                continue
            if self.modified.isChecked() and key not in self.skins.changes:
                continue
            name = key.split('_',1)[1].removesuffix('_livery_id').replace('_','-')
            name = self.window.pack['units'].get(self.skins.types.get(key,''),{}).get('name') or name
            text = ('●  ' if key in self.skins.changes else '')+name+'    /    '+self.skins.value(key)
            if self.search.text().casefold() not in (text+' '+key).casefold():
                continue
            item = QListWidgetItem(text)
            item.setData(Qt.UserRole,key)
            item.setToolTip(key)
            self.list.addItem(item)
            if key==old:
                self.list.setCurrentItem(item)
        if not self.list.currentItem():
            self.list.setCurrentRow(0)

    def select(self,item):
        self.key = item.data(Qt.UserRole) if item else None
        for widget in (self.choice,self.apply_button,self.reset):
            widget.setEnabled(bool(item))
        self.variable.setText(self.key or 'No matching variables')
        if self.key in self.skins.blank:
            self.variable.setText(self.key+'   •   TTI requires this to stay blank')
            self.choice.setEnabled(False)
            self.apply_button.setEnabled(False)
        self.choice.clear()
        if item:
            values = self.skins.options[skin_type(self.key)] | {self.skins.value(self.key)}
            self.choice.addItems(sorted(values,key=str.casefold))
            self.choice.setEditText(self.skins.value(self.key))

    def restore(self):
        self.skins.changes.pop(self.key,None)
        self.refresh()

    def apply(self):
        if not self.key:
            return
        try:
            self.skins.set(self.key,self.choice.currentText())
        except ValueError as exc:
            QMessageBox.warning(self,'Livery name',str(exc))
            return
        self.refresh()

    def export(self):
        path,_ = QFileDialog.getSaveFileName(self,'Export AI liveries',SKINS,'Lua (*.lua)')
        if path:
            self.window.run(lambda: Path(path).write_bytes(self.skins.render()))
