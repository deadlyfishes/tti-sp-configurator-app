"""Find, pin and understand settings without changing the active mission."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLineEdit, QTabBar,
    QPushButton, QListWidget, QListWidgetItem, QLabel, QPlainTextEdit)
from tti.edit_session import AREAS, readable
from tti.qol import location, advanced


def favorite_id(ref):
    return '::'.join(ref)


class SettingFinder(QDialog):
    def __init__(self, owner, selected=None):
        super().__init__(owner)
        self.owner = owner
        self.session = session = owner.session
        self.setWindowTitle('Find Settings and Help')
        self.resize(790, 590)
        layout = QVBoxLayout(self)
        self.tabs = QTabBar()
        for title in ('All settings', 'Favorites', 'Recently changed'):
            self.tabs.addTab(title)
        self.hidden_edits = [] if owner.advanced.isChecked() else list(session.hidden_advanced())
        if self.hidden_edits:
            self.tabs.addTab(f'Hidden edits ({len(self.hidden_edits)})')
        layout.addWidget(self.tabs)
        self.query = QLineEdit()
        self.query.setPlaceholderText('Search settings, descriptions or Lua keys…')
        layout.addWidget(self.query)
        self.results = QListWidget()
        self.results.setAccessibleName('Matching settings')
        layout.addWidget(self.results, 2)
        self.empty = QLabel()
        self.empty.setWordWrap(True)
        layout.addWidget(self.empty)
        self.help = QPlainTextEdit()
        self.help.setReadOnly(True)
        self.help.setAccessibleName('Setting details and requirements')
        layout.addWidget(self.help, 1)
        row = QHBoxLayout()
        layout.addLayout(row)
        self.pin = QPushButton()
        self.pin.setAutoDefault(False)
        self.pin.clicked.connect(self.toggle)
        row.addWidget(self.pin)
        row.addStretch()
        self.go = QPushButton('Go to Setting', objectName='primary')
        self.go.setDefault(True)
        self.go.clicked.connect(self.accept)
        row.addWidget(self.go)
        self.entries = {}
        for ref, field in session.index.items():
            page, section = location(*ref)
            name, desc = session.describe(ref, owner.pack)
            self.entries[ref] = (name, desc, page, section)
        for i, unit in enumerate(owner.model.ctld.rows):
            self.entries['CTLD', str(i)] = (unit.name, unit.summary(), 8, 'CTLD Buildables')
        self.results.currentItemChanged.connect(self.explain)
        self.results.itemActivated.connect(lambda _: self.accept())
        self.query.textChanged.connect(self.populate)
        self.tabs.currentChanged.connect(self.populate)
        self.populate(selected=selected)
        self.query.setFocus()

    def ref(self):
        item = self.results.currentItem()
        return tuple(item.data(Qt.UserRole)) if item else None

    def populate(self, *args, selected=None):
        self.results.clear()
        tab = self.tabs.currentIndex()
        query = self.query.text().strip().casefold()
        choices = {2:self.session.recent, 3:self.hidden_edits}.get(tab, self.entries)
        for ref in choices:
            pinned = favorite_id(ref) in self.owner.pins
            if tab == 1 and not pinned:
                continue
            if ref[0] == '':
                name, page = AREAS[ref[1]]
                desc, section = 'Open the workspace to review this change.', ''
            else:
                name, desc, page, section = self.entries[ref]
            trail = self.owner.nav.item(page).text()
            if section and section.casefold() != trail.casefold():
                trail += ' / ' + section
            if query not in ' '.join((name, desc, trail, ref[1])).casefold():
                continue
            item = QListWidgetItem(('★  ' if pinned else '') + name + '   •   ' + trail)
            item.setData(Qt.UserRole, ref)
            self.results.addItem(item)
            if ref == selected:
                self.results.setCurrentItem(item)
        if self.results.count() and not self.results.currentItem():
            self.results.setCurrentRow(0)
        self.empty.setVisible(not self.results.count())
        self.empty.setText('No matches. Try a shorter search.' if query else
            'Choose a setting in All settings and select Add to favorites.' if tab == 1 else
            'Settings you edit in this mission will appear here.')
        self.explain()

    def explain(self, *args):
        ref = self.ref()
        self.go.setEnabled(ref is not None)
        self.pin.setEnabled(ref in self.session.index)
        self.pin.setText('Remove from favorites' if ref and favorite_id(ref) in self.owner.pins else 'Add to favorites')
        self.go.setText('Open Workspace' if ref and not ref[0] else 'Go to Setting')
        if ref is None:
            self.help.clear()
        elif ref not in self.session.index:
            self.help.setPlainText(self.entries[ref][1] if ref[0] else 'Open the workspace to review this change.')
        else:
            name, desc, page, section = self.entries[ref]
            field = self.session.index[ref]
            lines = [name, desc, '', f'Current   {readable(self.session.value(ref), field.key)}      Imported   {readable(field.value, field.key)}']
            for requirement in self.session.requirements(ref, self.owner.pack):
                lines.append('Requires   ' + requirement)
            if advanced(ref[1]) and page not in (8, 13):
                lines.append('Advanced setting • Opening it reveals the control.')
            lines.append('Lua key   ' + ref[1])
            self.help.setPlainText('\n'.join(lines))

    def toggle(self):
        ref = self.ref()
        if ref in self.session.index:
            self.owner.toggle_pin(ref)
            self.populate(selected=ref)

    def accept(self):
        if self.ref():
            super().accept()
