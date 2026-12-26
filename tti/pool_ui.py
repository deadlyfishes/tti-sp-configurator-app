"""Filters are view state. Only explicit add and review actions edit the mission."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QPushButton, QVBoxLayout, QCheckBox, QSizePolicy)
from tti.dropdowns import MenuCombo
from tti.pool_tools import (MARKINGS, apply_rosters, availability, matches, metadata,
                            opposition, parts, skin_matches)
from tti.rosters import pool_name


def hint(text):
    label = QLabel(text, objectName='muted')
    label.setWordWrap(True)
    return label


def buttons(dialog, layout, title):
    row = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    row.accepted.connect(dialog.accept)
    row.rejected.connect(dialog.reject)
    layout.addWidget(row)
    ok = row.button(QDialogButtonBox.Ok)
    ok.setText(title)
    return ok


def choice(parent, title, values, selected):
    dialog = QDialog(parent)
    dialog.setWindowTitle(title)
    layout = QVBoxLayout(dialog)
    layout.addWidget(hint('Check one or more. Leave everything unchecked to show all.'))
    search = QLineEdit(placeholderText='Find…')
    search.setClearButtonEnabled(True)
    layout.addWidget(search)
    view = QListWidget()
    layout.addWidget(view)
    items = []
    for value in values:
        item = QListWidgetItem(value,view)
        item.setCheckState(Qt.Checked if value in selected else Qt.Unchecked)
        items.append(item)
    def filter_items(text):
        for item in items:
            item.setHidden(text.casefold() not in item.text().casefold())
    search.textChanged.connect(filter_items)
    clear = QPushButton('Clear Selection')
    clear.clicked.connect(lambda: [item.setCheckState(Qt.Unchecked) for item in items])
    layout.addWidget(clear)
    buttons(dialog,layout,'Show Matches')
    dialog.resize(355,465 if len(items)>5 else 270)
    result = {i.text() for i in items if i.checkState()==Qt.Checked} if dialog.exec() else selected
    dialog.deleteLater()
    return result


class PoolFilters:
    def __init__(self, owner, layout):
        self.owner = owner
        self.eras = set()
        self.nations = set()
        row = QHBoxLayout()
        layout.addLayout(row)
        row.addWidget(QLabel('Available Units',objectName='metricLabel'))
        self.era = QPushButton('All Eras')
        self.era.clicked.connect(self.pick_eras)
        self.mode = MenuCombo()
        self.mode.addItems(['Origin','DCS Use','Origin or Use'])
        self.mode.setAccessibleName('Country matching')
        self.mode.setToolTip('Origin uses the TTI catalogue. DCS Use checks simulator country lists, which may be incomplete and include nonhistorical units.')
        self.mode.currentIndexChanged.connect(owner.refresh_roster)
        self.country = QPushButton('All Countries')
        self.country.clicked.connect(self.pick_countries)
        self.clear = QPushButton('Clear Filters')
        self.clear.clicked.connect(lambda: self.reset())
        self.preview = QPushButton('Set Opposition…')
        self.preview.clicked.connect(lambda: owner.run(self.review))
        for widget in (self.era,self.mode,self.country,owner.class_filter,self.clear,self.preview):
            row.addWidget(widget)
        self.era.setAccessibleName("Recommended eras for available units")
        self.country.setAccessibleName("Countries for available units")
        self.era.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
        self.country.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
        row.setStretch(1,3)
        row.setStretch(3,4)
        self.add = QPushButton('Add All Shown')
        self.add.setToolTip('Add every visible available unit to this pool. Existing entries stay in place.')
        self.add.clicked.connect(lambda: owner.run(self.add_visible))

    def reset(self, refresh=True):
        self.eras.clear()
        self.nations.clear()
        for combo in (self.mode,self.owner.class_filter):
            combo.blockSignals(True)
            combo.setCurrentIndex(0)
            combo.blockSignals(False)
        self.labels()
        if refresh:
            self.owner.refresh_roster()

    def labels(self):
        for btn,values,title in [(self.country,self.nations,'Countries'),(self.era,self.eras,'Eras')]:
            btn.setText(next(iter(values)) if len(values)==1 else f'{len(values)} {title}' if values else 'All '+title)
            btn.setToolTip(', '.join(sorted(values)) or ('TTI recommended eras. The destination pool era above stays unchanged.' if btn==self.era else 'Select one or more countries.'))
        self.preview.setVisible(self.owner.nav.currentRow() in (4,5))
        self.preview.setEnabled(bool(self.eras or self.nations))
        self.preview.setToolTip('Choose eras or countries, then review changes to Red pools in this section. Type, search and Modified Only are ignored.')

    def pick_eras(self):
        self.eras = choice(self.owner,'Recommended Eras',['Modern','Cold War','Korean War','WWII'],self.eras)
        self.owner.refresh_roster()

    def pick_countries(self):
        values = set(self.nations)
        if self.mode.currentText() != 'Origin':
            values.update(c for names in availability().values() for c in names)
        if self.mode.currentText() != 'DCS Use':
            for key in self.owner.model.database:
                values.update(parts(metadata(self.owner,key)[3]))
        values.discard('Not catalogued')
        self.nations = choice(self.owner,'Countries • '+self.mode.currentText(),sorted(values),self.nations)
        self.owner.refresh_roster()

    def accepts(self,info):
        kind = self.owner.class_filter
        return matches(info,self.eras,self.nations,self.mode.currentText(),kind.currentText() if kind.currentIndex() else '')

    def add_visible(self):
        w = self.owner
        keys = {w.available.item(i).data(Qt.UserRole) for i in range(w.available.count())}
        if keys:
            before = w.model.roster(w.roster_source,w.pool.currentData())
            self.commit([(w.pool.currentData(),before,before|keys)])

    def commit(self,changes):
        w = self.owner
        w.capture_edits()
        apply_rosters(w.model,w.roster_source,changes)
        w.capture_edits()
        w.refresh_roster()

    def review(self):
        w = self.owner
        if not (self.eras or self.nations):
            return
        dialog = QDialog(w)
        dialog.setWindowTitle('Set Opposition • '+w.section.currentText())
        layout = QVBoxLayout(dialog)
        summary = '  •  '.join([w.era.currentText()+' pools', 'Recommended eras: '+(', '.join(sorted(self.eras)) or 'All'),
                               self.mode.currentText()+': '+(', '.join(sorted(self.nations)) or 'All countries')])
        layout.addWidget(hint(summary))
        layout.addWidget(hint('Only checked Red pools change. Empty pools and pools without matches stay unchanged. Search, type and Modified Only do not apply. DCS availability does not verify historical service.'))
        expand = QCheckBox('Include eligible units outside each current roster')
        layout.addWidget(expand)
        layout.addWidget(hint('Leave unchecked to preserve difficulty choices. Adding outside units can make Easy and Hard identical.'))
        view = QListWidget()
        layout.addWidget(view)
        detail = hint('')
        layout.addWidget(detail)
        ok = buttons(dialog,layout,'Apply to Checked Pools')
        changes = {}
        def update():
            ok.setEnabled(any(view.item(i).checkState()==Qt.Checked for i in changes))
        def refresh():
            changes.clear()
            view.clear()
            tables = [w.pool.itemData(i) for i in range(w.pool.count())]
            for table,before,after in opposition(w,w.roster_source,tables,self.eras,self.nations,self.mode.currentText(),expand.isChecked()):
                status = 'No matches • kept' if not after else 'Unchanged' if after==before else f'{len(before)} → {len(after)}    +{len(after-before)} / −{len(before-after)}'
                item = QListWidgetItem(pool_name(table)+'    '+status,view)
                if after and before!=after:
                    changes[view.row(item)] = (table,before,after)
                    item.setCheckState(Qt.Checked)
                names = sorted({metadata(w,k)[1] for k in after or before})
                item.setToolTip('\n'.join(names))
            detail.setText('Hover over a row to see the resulting units.' if changes else 'No Red pools would change. Try another era or country.')
            update()
        view.itemChanged.connect(update)
        expand.toggled.connect(refresh)
        dialog.resize(650,550)
        refresh()
        if dialog.exec():
            self.commit([edit for i,edit in changes.items() if view.item(i).checkState()==Qt.Checked])
        dialog.deleteLater()


def review_skins(panel):
    skins = panel.skins
    keys = [panel.list.item(i).data(Qt.UserRole) for i in range(panel.list.count())]
    dialog = QDialog(panel)
    dialog.setWindowTitle('Match Liveries • '+panel.side.currentText())
    layout = QVBoxLayout(dialog)
    layout.addWidget(hint('Only visible AI entries with a country or service name in the livery catalogue are suggested. Review the markings before applying. Unmatched and locked entries stay unchanged.'))
    nation = MenuCombo()
    nation.addItems(sorted(set(MARKINGS) | {c for names in availability().values() for c in names}))
    nation.setCurrentText('United States' if panel.side.currentText()=='Blue' else 'Russia')
    layout.addWidget(nation)
    view = QListWidget()
    layout.addWidget(view)
    ok = buttons(dialog,layout,'Apply Checked Liveries')
    def update():
        ok.setEnabled(any(view.item(i).checkState()==Qt.Checked for i in range(view.count())))
    def refresh():
        view.clear()
        for key,options in skin_matches(skins,keys,nation.currentText()):
            ident = options[0]
            assignment = key.split('_',1)[1].removesuffix('_livery_id').replace('_',' ')
            title = skins.catalogue(key)[ident]
            display = f'{title} ({ident})' if title.casefold()!=ident.casefold() else ident
            item = QListWidgetItem(f'{assignment}    {skins.value(key)} → {display}',view)
            item.setToolTip(key+'\n'+skins.catalogue(key)[ident])
            item.setData(Qt.UserRole,(key,ident))
            item.setCheckState(Qt.Unchecked if key in skins.changes else Qt.Checked)
        if not view.count():
            QListWidgetItem('No matching changes for the visible aircraft.',view)
        update()
    view.itemChanged.connect(update)
    view.setWordWrap(True)
    view.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    nation.currentIndexChanged.connect(refresh)
    refresh()
    dialog.resize(720,490)
    if dialog.exec():
        edits = [view.item(i).data(Qt.UserRole) for i in range(view.count()) if view.item(i).checkState()==Qt.Checked]
        for key,ident in edits:
            skins.check(key,ident)
        for key,ident in edits:
            skins.set(key,ident)
        panel.refresh()
        if panel.window.model and panel.window.model.liveries is skins:
            panel.window.capture_edits()
    dialog.deleteLater()
