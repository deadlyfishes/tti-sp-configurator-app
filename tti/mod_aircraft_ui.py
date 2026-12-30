"""Add a player slot and optional AI candidates. Mod installation is a separate action."""
from html import escape
from pathlib import Path
from zipfile import BadZipFile

from PySide6.QtCore import Qt, QSignalBlocker
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout, QFrame,
    QHBoxLayout, QLabel, QLineEdit, QPushButton, QSpinBox, QVBoxLayout)

from tti.dropdowns import MenuCombo
from tti.mod_aircraft import ERAS, ROLES, Mod
from tti.mod_package import inspect_package
from tti.mod_reference import read_reference


def dropped_mod(event):
    urls = event.mimeData().urls()
    if len(urls) == 1 and urls[0].isLocalFile():
        path = Path(urls[0].toLocalFile())
        if path.is_dir() or path.suffix.lower() in ('.zip', '.lua', '.miz'):
            return path
    return None


FALLBACK = ('If the mod works in DCS, open your exported MIZ in the Mission Editor, add a Blue '
            'aircraft with skill set to Client and save a copy. This adds a player slot only.')


class AddModAircraft(QDialog):
    def __init__(self, parent, model):
        super().__init__(parent)
        self.model = model
        self.setWindowTitle('Add Mod Aircraft')
        self.setMinimumWidth(660)
        self.setAcceptDrops(True)
        self.package = None
        self.reference = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(12)

        def note(text):
            label = QLabel(text)
            label.setWordWrap(True)
            label.setTextFormat(Qt.PlainText)
            return label

        layout.addWidget(note('Drop a mod ZIP, aircraft folder or reference MIZ here. You can also open a UnitPayloads file or enter the exact DCS type below.'))
        row = QHBoxLayout()
        layout.addLayout(row)
        browse = QPushButton('Open ZIP or Loadout…')
        browse.setToolTip('Read aircraft data without installing files or executing scripts.')
        browse.clicked.connect(self.browse)
        row.addWidget(browse)
        folder = QPushButton('Open Folder…')
        folder.clicked.connect(self.browse_folder)
        row.addWidget(folder)
        reference = QPushButton('Import Reference MIZ…')
        reference.setToolTip('Use an aircraft you set up in the DCS Mission Editor. The current TTI mission stays open.')
        reference.clicked.connect(self.browse_reference)
        row.addWidget(reference)
        self.install = QPushButton('Install to Saved Games…')
        self.install.clicked.connect(self.install_mod)
        self.install.setEnabled(False)
        self.install.setToolTip('Available for a complete aircraft package containing entry.lua.')
        self.status = note('')
        self.status.hide()
        layout.addWidget(self.status)

        frame = QFrame(objectName='panel')
        self.form = form = QFormLayout(frame)
        form.setContentsMargins(16, 14, 16, 14)
        form.setVerticalSpacing(9)
        form.setHorizontalSpacing(18)
        form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        layout.addWidget(frame)
        self.source = MenuCombo()
        self.source.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.source.addItem('Enter manually', '')
        form.addRow('Aircraft', self.source)
        self.aircraft = QLineEdit()
        self.aircraft.setAcceptDrops(False)
        self.aircraft.setMaxLength(80)
        self.aircraft.setPlaceholderText('DCS unit type, including punctuation')
        self.kind = MenuCombo()
        self.kind.addItems(list(ROLES))
        self.era = MenuCombo()
        self.era.addItems(list(ERAS))
        self.fuel = QSpinBox()
        self.fuel.lineEdit().setAcceptDrops(False)
        self.fuel.setRange(0, 250000)
        self.fuel.setSuffix(' kg')
        self.fuel.setSpecialValueText('Enter fuel in kg')
        self.loadout = MenuCombo()
        for title, field in [('DCS type', self.aircraft), ('Aircraft role', self.kind),
                             ('Recommended era', self.era), ('Internal fuel', self.fuel),
                             ('Loadout', self.loadout)]:
            form.addRow(title, field)
        self.loadout.setToolTip('Applies to the new player slot and AI candidates. Check that the mod supports this loadout.')
        self.source.currentIndexChanged.connect(self.choose)

        self.player = QCheckBox('Player slot')
        self.blue = QCheckBox('Blue pools')
        self.red = QCheckBox('Red pools')
        self.pickers = {}
        for box, title in [(self.player, 'Player template'), (self.blue, 'Blue AI template'), (self.red, 'Red AI template')]:
            combo = MenuCombo()
            combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            combo.setMinimumContentsLength(24)
            combo.currentIndexChanged.connect(lambda _, menu=combo: menu.setToolTip(
                menu.currentData(Qt.ToolTipRole) or ''))
            box.toggled.connect(combo.setEnabled)
            form.addRow(title, combo)
            self.pickers[box] = combo
        choices = QHBoxLayout()
        layout.addLayout(choices)
        for option in (self.player, self.blue, self.red):
            option.setChecked(True)
            choices.addWidget(option)
        self.info = note('')
        layout.addWidget(self.info)
        for option in (self.player, self.blue, self.red):
            option.toggled.connect(self.describe)
        self.kind.currentTextChanged.connect(self.describe)
        self.describe()
        self.error = note('')
        self.error.setStyleSheet('color: #ffac90')
        self.error.hide()
        layout.addWidget(self.error)
        actions = QHBoxLayout()
        layout.addLayout(actions)
        fallback = QPushButton('Mission Editor Fallback', objectName='photoControl')
        fallback.setToolTip(FALLBACK)
        fallback.clicked.connect(self.fallback)
        actions.addWidget(fallback)
        actions.addWidget(self.install)
        actions.addStretch()
        cancel = QPushButton('Cancel')
        cancel.clicked.connect(self.reject)
        actions.addWidget(cancel)
        self.add = QPushButton('Add Aircraft', objectName='primary')
        self.add.setDefault(True)
        self.add.clicked.connect(self.submit)
        actions.addWidget(self.add)
        self.choose()

    def fallback(self):
        self.error.hide()
        self.status.setText(FALLBACK)
        self.status.show()

    def dragEnterEvent(self, event):
        if dropped_mod(event):
            event.setDropAction(Qt.CopyAction)
            event.accept()

    def dropEvent(self, event):
        if path := dropped_mod(event):
            event.setDropAction(Qt.CopyAction)
            event.accept()
            self.read_package(path)

    def describe(self):
        hints = []
        if self.player.isChecked():
            hints.append('The Blue player starts airborne near the main Blue base.')
        if self.blue.isChecked() or self.red.isChecked():
            where = {'Transport': 'large aircraft traffic', 'Helicopter': 'helicopter'}.get(
                self.kind.currentText(), 'air combat and fighter traffic')
            hints.append(f'Add the aircraft to compatible {where} pools from Available Units. '
                         'Existing lineups stay unchanged. The mod must support AI.')
        self.info.setText(' '.join(hints))
        if hasattr(self, 'add'):
            self.add.setEnabled(bool(hints))

    def choose(self):
        typ = self.source.currentData()
        use_reference = bool(typ and self.reference)
        was_reference = self.form.isRowVisible(self.pickers[self.player])
        for field in (self.aircraft, self.fuel, self.loadout):
            self.form.setRowVisible(field, not use_reference)
        for combo in self.pickers.values():
            self.form.setRowVisible(combo, use_reference)
        self.kind.setEnabled(True)
        self.kind.model().item(self.kind.findText('Helicopter')).setEnabled(True)
        self.aircraft.setText(typ)
        self.aircraft.setReadOnly(bool(typ))
        self.error.hide()
        if use_reference:
            self.choose_reference(typ)
            self.resize(self.sizeHint())
            return
        if was_reference:
            for box in self.pickers:
                box.setChecked(True)
            self.kind.setCurrentIndex(0)
        defaults = self.package.defaults.get(typ, {}) if self.package else {}
        self.fuel.setValue(defaults.get('fuel', 0))
        self.loadout.clear()
        self.loadout.addItem('Clean • no external stores', ())
        presets = self.package.presets.get(typ, {}) if self.package else {}
        for name, stores in presets.items():
            self.loadout.addItem(name, stores)
        self.loadout.setEnabled(bool(presets))
        if typ:
            message = 'Check the role, era and fuel.' if defaults.get('fuel') else 'Enter fuel in kg and check the role and era.'
            self.status.setText(f'{self.package.source.name}  •  {len(presets)} loadouts. {message}')
            self.status.show()
        else:
            self.status.hide()
        if not typ:
            self.aircraft.setFocus()
        self.resize(self.sizeHint())

    def choose_reference(self, typ):
        ref = self.reference
        samples = ref.examples[typ]
        players = [i for i, item in enumerate(samples) if item.player]
        ai = [i for i, item in enumerate(samples) if not item.player]
        self.kind.setCurrentText(ref.roles[typ])
        self.kind.setEnabled(ref.roles[typ] != 'Helicopter')
        self.kind.model().item(self.kind.findText('Helicopter')).setEnabled(ref.roles[typ] == 'Helicopter')
        for box, menu in self.pickers.items():
            menu.clear()
            for index, item in enumerate(samples):
                fit = item.loadout
                menu.addItem(item.label())
                details = [item.label(), 'Livery • ' + (fit.livery or 'Default'),
                           f'{len(fit.properties)} module options']
                details.extend(f'Station {n} • {store}' for n, store in fit.stores if store != '<CLEAN>')
                menu.setItemData(index, '<p>' + '<br>'.join(map(escape, details)) + '</p>', Qt.ToolTipRole)
            if box is self.player:
                choices = players
            else:
                side = 'red' if box is self.red else 'blue'
                choices = [i for i in ai if samples[i].side == side] or ai
            menu.setCurrentIndex(choices[0] if choices else 0)
            menu.setToolTip(menu.currentData(Qt.ToolTipRole))
            box.setChecked(bool(choices))
            menu.setEnabled(box.isChecked())
        summary = f'{ref.source.name}  •  {len(players)} player, {len(ai)} AI'
        if ref.skipped:
            summary += f'  •  {ref.skipped} unsupported aircraft skipped'
        self.status.setText(summary + '\nChoose a source for each template. Hover over a selection to see its stores and livery.')
        self.status.show()

    def browse(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Open Mod ZIP or UnitPayloads File', '', 'DCS aircraft (*.zip *.lua)')
        if path:
            self.read_package(path)

    def browse_folder(self):
        path = QFileDialog.getExistingDirectory(self, 'Select the aircraft folder containing entry.lua')
        if path:
            self.read_package(path)

    def browse_reference(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Import Reference MIZ', '', 'DCS mission (*.miz)')
        if path:
            self.read_package(path)

    def read_package(self, path):
        self.package = None
        self.reference = None
        self.install.setEnabled(False)
        with QSignalBlocker(self.source):
            self.source.clear()
            self.source.addItem('Enter manually', '')
        self.choose()
        try:
            if Path(path).suffix.lower() == '.miz' and not Path(path).is_dir():
                self.reference = read_reference(path)
                existing = {s.aircraft.casefold() for s in getattr(self.model, 'slots', ())}
                existing.update(t.casefold() for t in getattr(self.model, 'mod_types', {}))
                types = sorted(self.reference.examples, key=lambda t: (
                    t.casefold() in existing, not any(row.player for row in self.reference.examples[t]), t.casefold()))
            else:
                self.package = inspect_package(path)
                types = self.package.presets
        except (ValueError, OSError, BadZipFile, RuntimeError, KeyError, IndexError) as exc:
            self.error.setText(str(exc) + '\n\n' + FALLBACK)
            self.error.show()
            return
        self.install.setEnabled(bool(self.package and self.package.folder))
        with QSignalBlocker(self.source):
            for i, typ in enumerate(types):
                self.source.insertItem(i, typ, typ)
            self.source.setCurrentIndex(0)
        self.choose()

    def install_mod(self):
        from tti.mod_install_ui import InstallMod
        dialog = InstallMod(self, self.package)
        if dialog.exec():
            self.status.setText(f'Installed in {dialog.target}')
            self.install.setEnabled(False)
        dialog.deleteLater()

    def submit(self):
        try:
            typ = self.source.currentData()
            if typ and self.reference:
                samples = self.reference.examples[typ]

                def chosen(box):
                    return samples[self.pickers[box].currentIndex()] if box.isChecked() else None

                self.mod = self.reference.mod(typ, self.kind.currentText(), self.era.currentText(),
                                               chosen(self.player), chosen(self.blue), chosen(self.red))
            else:
                extra = {}
                if typ:
                    extra = dict(self.package.defaults.get(typ, {}), module=self.package.module)
                    extra.pop('fuel', None)
                self.mod = Mod(self.aircraft.text().strip(), self.kind.currentText(), self.era.currentText(),
                               self.fuel.value(), self.player.isChecked(), self.blue.isChecked(),
                               self.red.isChecked(), stores=tuple(self.loadout.currentData()), **extra)
            self.model.add_mod(self.mod)
        except (ValueError, OSError, BadZipFile) as exc:
            self.error.setText(str(exc))
            self.error.show()
            return
        self.accept()
