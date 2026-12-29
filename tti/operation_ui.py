from tti.dropdowns import MenuCombo
from pathlib import Path
from tti.inputs import DecimalField
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QVBoxLayout, QHBoxLayout,
    QFormLayout, QPushButton, QLabel, QCheckBox, QComboBox,
    QLineEdit, QListWidget, QListWidgetItem, QFileDialog, QMessageBox)
from tti.core import fields, unquote
from tti.carrier_settings import EXTRA_TARGETS, WIND_LABELS
from tti.operations import (CARRIER, DEFAULTS, apply_native_wind, SKINS, skin_type, validate_wind,
                            wind_values)


def note(text):
    label = QLabel(text)
    label.setWordWrap(True)
    return label


class WindDialog(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.model = m = window.model
        self.setWindowTitle('Carrier Settings • Wind over Deck')
        self.resize(540, 410)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel('Wind over Deck', objectName='missionHeading'))
        current = wind_values(m.edited()[CARRIER])
        if EXTRA_TARGETS.keys() & current.keys():
            layout.addWidget(note('Set the target airflow over each flight deck. Each carrier adjusts its course and speed '
                                  'for local wind. All decks share the ship speed limits and travel leg.'))
        else:
            layout.addWidget(note('CVN-7X adjusts course and speed to meet the target when safe. '
                                  'The existing player proximity hold still applies.'))
        self.inputs = {}
        form = QFormLayout()
        layout.addLayout(form)
        for key,title in WIND_LABELS.items():
            if key in EXTRA_TARGETS and key not in current:
                continue
            if key == 'carrier_wod_enable':
                widget = QCheckBox()
                widget.setChecked(current.get(key,'false')=='true')
            else:
                widget = DecimalField()
                widget.setRange(0, 10000)
                widget.setValue(float(current[key] if key in current else DEFAULTS[key]))
            self.inputs[key] = widget
            form.addRow(title,widget)
        if m.controller == 'legacy':
            layout.addWidget(note('Applying these settings upgrades the original AIRBOSS script '
                                  'in your exported MIZ. Restore Imported Settings to cancel the upgrade.'))
        elif m.controller!='native':
            layout.addWidget(note('This mission has no recognized AIRBOSS controller. '
                                  'Install the supplied wind-capable script in the mission first.'))
        reset = QPushButton('Restore Imported Settings')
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
            if f.key in self.inputs:
                self.model.changes.get(CARRIER,{}).pop(f.line,None)
        self.accept()

    def apply(self):
        data = {k:('true' if w.isChecked() else 'false') if isinstance(w,QCheckBox)
                else format(w.value(),'.2f').rstrip('0').rstrip('.') for k,w in self.inputs.items()}
        try:
            validate_wind(data)
            m = self.model
            if m.controller == 'native' and apply_native_wind(m.scripts[CARRIER], m.changes, data):
                m.wind.clear()
            else:
                m.wind = data
        except ValueError as exc:
            QMessageBox.warning(self,'Wind settings',str(exc))
            return
        self.accept()


class LiveryDialog(QDialog):
    def __init__(self, window, standalone=None):
        super().__init__(window)
        self.setWindowTitle('AI Liveries • Blue and Red')
        self.resize(750, 560)
        self.skins = standalone or window.model.liveries
        self.window = window
        layout = QVBoxLayout(self)
        self.heading = QLabel('AI Liveries', objectName='missionHeading')
        layout.addWidget(self.heading)
        layout.addWidget(note('Changes apply to every AI template using the selected Lua variable. '
                              'Player aircraft keep their own liveries.'))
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
        self.modified = QCheckBox('Modified Only')
        row.addWidget(self.modified)
        from tti.pool_ui import review_skins
        self.match_country = QPushButton('Match Country…')
        self.match_country.setAutoDefault(False)
        self.match_country.clicked.connect(lambda: window.run(lambda: review_skins(self)))
        row.addWidget(self.match_country)
        self.list = QListWidget()
        layout.addWidget(self.list,1)
        self.variable = QLabel()
        layout.addWidget(self.variable)
        self.choice = MenuCombo()
        self.choice.setEditable(True)
        self.choice.completer().setFilterMode(Qt.MatchContains)
        self.choice.completer().setCaseSensitivity(Qt.CaseInsensitive)
        self.choice.setInsertPolicy(QComboBox.NoInsert)
        layout.addWidget(self.choice)
        self.skin_note = note('')
        layout.addWidget(self.skin_note)
        self.choice.editTextChanged.connect(self.show_id)
        help_row = QHBoxLayout()
        help_row.addWidget(note('Search by name or ID, or enter a custom ID. CJTF includes every country.'), 1)
        self.custom_help = QPushButton('Find Custom Livery Names…')
        self.custom_help.setAutoDefault(False)
        self.custom_help.clicked.connect(self.show_custom_help)
        help_row.addWidget(self.custom_help)
        layout.addLayout(help_row)
        actions = QHBoxLayout()
        layout.addLayout(actions)
        self.apply_button = QPushButton('Apply Livery')
        self.apply_button.setObjectName('primary')
        self.reset = QPushButton('Restore Original')
        export = QPushButton('Export Lua…')
        self.close_button = close = QPushButton('Close')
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

    def show_custom_help(self):
        guide = QDialog(self)
        guide.setWindowTitle('Custom Livery Names')
        guide.setMinimumWidth(490)
        layout = QVBoxLayout(guide)
        layout.setSpacing(14)
        layout.addWidget(QLabel('Which name do I enter?', objectName='missionHeading'))
        text = note(
            '<b>1. Find the installed skin</b><br>'
            'Open your DCS folder in Saved Games, then open Liveries and the aircraft folder. '
            'Look for the folder that directly contains <b>description.lua</b>.<br><br>'
            '<b>Example</b><br>'
            r'Saved Games\DCS\Liveries\FA-18C_hornet\<b>TTI_Blue</b>\description.lua'
            '<br><br><b>2. Check the display name</b><br>'
            'Open <b>description.lua</b> in a text editor. A line like '
            '<code>name = "TTI Blue Squadron"</code> sets the name shown in DCS. '
            'If there’s no name, DCS usually displays the folder name.<br><br>'
            '<b>3. Enter the livery ID</b><br>'
            'For a custom skin, paste the folder name into the livery field. '
            'In this example, enter <b>TTI_Blue</b> without quotes or the path. '
            'Keep the spelling and spaces, then click <b>Apply Livery</b>.<br><br>'
            'If you’re unsure, select the skin in the DCS Mission Editor and save a test '
            'mission. The aircraft’s <code>livery_id</code> in the mission file gives the exact ID.')
        text.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
        layout.addWidget(text)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(guide.reject)
        layout.addWidget(buttons)
        guide.exec()
        guide.deleteLater()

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
            name = self.window.pack['units'].get(self.skins.aircraft(key),{}).get('name') or name
            text = ('●  ' if key in self.skins.changes else '')+name+'    /    '+self.skins.value(key)
            if self.search.text().casefold() not in (text+' '+key+' '+self.skins.aircraft(key)).casefold():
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
        if self.key in self.skins.spawn_links:
            self.variable.setText(self.key+'   •   Apply Livery fixes this flight’s skin when you export a new MIZ.')
        if self.key in self.skins.blank:
            self.variable.setText(self.key+'   •   TTI requires this to stay blank')
            self.choice.setEnabled(False)
            self.apply_button.setEnabled(False)
        self.labels = {}
        self.choice.clear()
        self.skin_note.clear()
        if item:
            values = self.skins.options[skin_type(self.key)] | {self.skins.value(self.key)}
            catalogue = self.skins.catalogue(self.key)
            for ident in sorted(values | set(catalogue),key=lambda k: catalogue.get(k,k).casefold()):
                title = catalogue.get(ident,ident)
                display = title+'  ·  '+ident if title!=ident else ident
                self.labels[display] = ident
                self.choice.addItem(display,ident)
            self.choice.setCurrentIndex(self.choice.findData(self.skins.value(self.key)))
            self.show_id(self.choice.currentText())

    def reject(self):
        if self.isWindow():
            super().reject()

    def show_id(self,text):
        if self.key:
            typ = self.skins.aircraft(self.key) or 'TTI'
            value = self.labels.get(text,text)
            self.skin_note.setText(f'{typ}   •   {len(self.labels)} choices   •   ID   {value or "Empty"}')

    def restore(self):
        self.skins.changes.pop(self.key,None)
        self.refresh()

    def apply(self):
        if not self.key:
            return
        try:
            text = self.choice.currentText()
            self.skins.set(self.key,self.labels.get(text,text))
        except ValueError as exc:
            QMessageBox.warning(self,'Livery name',str(exc))
            return
        self.refresh()

    def export(self):
        path,_ = QFileDialog.getSaveFileName(self,'Export AI Liveries',SKINS,'Lua (*.lua)')
        if path:
            self.window.run(lambda: Path(path).write_bytes(self.skins.render()))
