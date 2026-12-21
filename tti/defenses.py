"""Single-template home defenses. Browsing the pool never changes mission era."""
from PySide6.QtCore import Qt, QSize, QSignalBlocker
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QFrame, QHBoxLayout,
    QHeaderView, QLabel, QPushButton, QScrollArea,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)
from tti.catalog import unit, unit_type
from tti.core import quote, unquote
from tti.dropdowns import MenuCombo
from tti.identity import current_era
from tti.qol import different

SOURCE = 'Mission Settings.lua'
ERAS = {'modern': ('Modern', 'Modern'), 'cold_war': ('Cold War', 'ColdWar'),
        'korean_war': ('Korean War', 'KoreanWar'), 'ww2': ('WWII', 'WW2')}


def switch(slot):
    return f'enable_friendly_airbase_aa_{slot}'


def assignment(era, slot):
    return f'mainAirbaseAntiAirType_{era}_{slot}'


class Position(QFrame):
    def __init__(self, pool, number):
        super().__init__(objectName='panel')
        self.pool, self.number = pool, number
        body = QVBoxLayout(self)
        body.setContentsMargins(14, 10, 14, 12)
        head = QHBoxLayout()
        self.enabled = QCheckBox(f'Position {number}')
        self.enabled.setStyleSheet('font-size:15px;font-weight:600')
        self.enabled.setToolTip('Enable or disable this position for all four eras.')
        self.enabled.toggled.connect(lambda on: pool.write(switch(number), 'true' if on else 'false'))
        head.addWidget(self.enabled)
        head.addStretch()
        self.status = QLabel()
        head.addWidget(self.status)
        body.addLayout(head)
        body.addStretch()
        row = QHBoxLayout()
        self.icon = QLabel()
        row.addWidget(self.icon)
        self.name = QLabel()
        self.name.setWordWrap(True)
        self.name.setTextFormat(Qt.PlainText)
        self.name.setStyleSheet('font-size:17px;font-weight:600')
        row.addWidget(self.name, 1)
        body.addLayout(row)
        self.identifier = QLabel(objectName='muted')
        self.identifier.setTextFormat(Qt.PlainText)
        self.identifier.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.identifier.setWordWrap(True)
        body.addWidget(self.identifier)
        body.addStretch()
        buttons = QHBoxLayout()
        self.assign = QPushButton(f'Assign to {number}', objectName='primary')
        self.assign.clicked.connect(self.apply)
        self.reset = QPushButton('Restore')
        self.reset.setToolTip('Restore the imported unit for this era. Leave the enable switch unchanged.')
        self.reset.clicked.connect(lambda: pool.write(self.key, pool.fields[self.key].value))
        buttons.addWidget(self.assign, 1)
        buttons.addWidget(self.reset)
        body.addLayout(buttons)

    @property
    def key(self):
        return assignment(self.pool.era.currentData(), self.number)

    def apply(self):
        key = self.pool.selected()
        if self.enabled.isChecked() and key in self.pool.units:
            self.pool.write(self.key, quote(key))

    def refresh(self):
        pool = self.pool
        active = pool.value(switch(self.number)) == 'true'
        with QSignalBlocker(self.enabled):
            self.enabled.setChecked(active)
        self.status.setText('Enabled' if active else 'Disabled')
        self.status.setStyleSheet('color:' + ('#69efac' if active else '#a5b5ca'))
        key = unquote(pool.value(self.key))
        self.current = key
        name, category, _ = pool.units.get(key, ('Unavailable in this mission', 'Other', ''))
        self.name.setText(name)
        self.identifier.setText(key)
        self.icon.setPixmap(pool.owner.unit_icon(category, '').pixmap(36, 36))
        dirty = different(pool.model, SOURCE, pool.fields[self.key])
        self.reset.setEnabled(dirty)
        self.update_action()

    def update_action(self):
        selected = self.pool.selected()
        enabled = self.enabled.isChecked()
        same = selected == self.current
        self.assign.setEnabled(bool(selected) and enabled and not same)
        self.assign.setText('Assigned' if same else f'Assign to {self.number}')
        self.assign.setToolTip('Enable this position first.' if not enabled else
                               self.pool.units[selected][0] if selected else 'Select a unit from the pool.')


class DefensePool(QWidget):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.model = None
        self.era = MenuCombo()
        self.era.setAccessibleName('Airfield defense era')
        self.era.setToolTip('Browse assignments without changing the mission era.')
        for label, suffix in ERAS.values():
            self.era.addItem(label, suffix)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        left = QVBoxLayout()
        layout.addLayout(left, 2)
        top = QHBoxLayout()
        self.count = QLabel(objectName='metricLabel')
        top.addWidget(self.count)
        top.addStretch()
        self.kind = MenuCombo()
        self.kind.setAccessibleName('Filter air defense type')
        self.kind.addItems(['All types', 'AAA', 'SAM', 'EWR'])
        top.addWidget(self.kind)
        left.addLayout(top)
        self.table = QTableWidget(0, 4)
        self.table.setAccessibleName('Blue air defense templates')
        self.table.setHorizontalHeaderLabels(['Unit', 'Type', 'Origin', 'Position'])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(42)
        self.table.setAlternatingRowColors(True)
        self.table.setIconSize(QSize(36, 30))
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.setColumnWidth(1, 72)
        self.table.setColumnWidth(2, 194)
        self.table.setColumnWidth(3, 98)
        self.table.sortItems(0, Qt.AscendingOrder)
        self.table.setSortingEnabled(True)
        self.table.itemSelectionChanged.connect(self.selection)
        left.addWidget(self.table, 1)
        self.detail = QLabel(objectName='muted')
        self.detail.setTextFormat(Qt.PlainText)
        self.detail.setTextInteractionFlags(Qt.TextSelectableByMouse)
        left.addWidget(self.detail)
        right = QVBoxLayout()
        layout.addLayout(right, 1)
        self.heading = QLabel(objectName='metricLabel')
        self.heading.setMinimumHeight(self.kind.sizeHint().height())
        right.addWidget(self.heading)
        scroll = QScrollArea()
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setMinimumWidth(306)
        right.addWidget(scroll, 1)
        cards = QWidget()
        scroll.setWidget(cards)
        column = QVBoxLayout(cards)
        column.setContentsMargins(0, 0, 4, 0)
        self.positions = [Position(self, n) for n in (1, 2)]
        for card in self.positions:
            column.addWidget(card, 1)
        right.addWidget(QLabel('Enable switches apply to all eras.', objectName='muted'))
        self.era.currentIndexChanged.connect(self.refresh)
        self.kind.currentIndexChanged.connect(self.filter)

    def bind(self, model, rows):
        fields = {field.key: field for field, _, _ in rows}
        expected = {switch(n): 'bool' for n in (1, 2)}
        expected.update({assignment(s, n): 'string' for _, s in ERAS.values() for n in (1, 2)})
        if len(rows) != len(expected) or {k:f.kind for k,f in fields.items()} != expected:
            return False
        mission_era = current_era(model)
        if self.model is not model or self.mission_era != mission_era:
            with QSignalBlocker(self.era), QSignalBlocker(self.kind):
                self.era.setCurrentIndex(list(ERAS).index(mission_era) if mission_era in ERAS else 0)
                self.kind.setCurrentIndex(0)
        self.model, self.mission_era, self.fields = model, mission_era, fields
        self.units = {}
        for key in model.airbase_defenses():
            name, _, country, _, _ = unit(model, key, self.owner.era_index)
            meta = self.owner.pack['units'].get(unit_type(model, key), {})
            kind = key.split('_')[2].upper()
            if kind != 'SAM':
                name = meta.get('name') or name
            if key == 'blue_aa_sam_sa5':
                name = 'S-200 (SA-5)'
            self.units[key] = name, kind, meta.get('origin') or country
        self.filter()
        return True

    def value(self, key):
        field = self.fields[key]
        return self.model.changes.get(SOURCE, {}).get(field.line, field.value)

    def write(self, key, value):
        self.owner.store(SOURCE, self.fields[key], value)
        self.refresh()

    def selected(self):
        items = self.table.selectedItems()
        return items[0].data(Qt.UserRole) if items else None

    def selection(self):
        key = self.selected()
        self.detail.setText(key or 'Select a unit to assign it.' if self.table.rowCount() else 'No matching Blue templates.')
        for card in self.positions:
            card.update_action()

    def filter(self):
        if not self.model:
            return
        selected = self.selected()
        terms = self.owner.search.text().casefold().split()
        with QSignalBlocker(self.table):
            self.table.setSortingEnabled(False)
            self.table.setRowCount(0)
            for key, (name, kind, country) in self.units.items():
                if self.kind.currentIndex() and self.kind.currentText() != kind:
                    continue
                text = ' '.join((name, kind, country, key, unit_type(self.model, key))).casefold()
                if not all(term in text for term in terms):
                    continue
                row = self.table.rowCount()
                self.table.insertRow(row)
                for col, value in enumerate((name, kind, country, '')):
                    item = QTableWidgetItem(value)
                    item.setData(Qt.UserRole, key)
                    item.setToolTip(name+'\n'+key+'\n'+unit_type(self.model, key))
                    if col == 0:
                        item.setIcon(self.owner.unit_icon('SAM' if kind=='EWR' else kind, ''))
                    elif col == 2:
                        item.setIcon(self.owner.flag_icon(country))
                    else:
                        item.setTextAlignment(Qt.AlignCenter)
                    self.table.setItem(row, col, item)
            self.table.setSortingEnabled(True)
            self.table.resizeRowsToContents()
            for row in range(self.table.rowCount()):
                if self.table.item(row, 0).data(Qt.UserRole) == selected:
                    self.table.selectRow(row)
                    break
        self.count.setText(f'BLUE DEFENSE POOL   /   {self.table.rowCount()} OF {len(self.units)}')
        self.refresh()

    def refresh(self):
        if not self.model:
            return
        self.heading.setText('ASSIGNMENTS   /   '+self.era.currentText().upper())
        for card in self.positions:
            card.refresh()
        with QSignalBlocker(self.table):
            self.table.setSortingEnabled(False)
            for row in range(self.table.rowCount()):
                item = self.table.item(row, 3)
                slots = [str(c.number) + ('' if c.enabled.isChecked() else ' off')
                         for c in self.positions if item.data(Qt.UserRole) == c.current]
                item.setText(' / '.join(slots) or '–')
                item.setForeground(QColor('#77dcff' if slots else '#839ab2'))
            self.table.setSortingEnabled(True)
        self.selection()
