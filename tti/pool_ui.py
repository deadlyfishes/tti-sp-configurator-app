"""Filters are view state. Only explicit add and review actions edit the mission."""
from PySide6.QtCore import Qt, QSignalBlocker
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QPushButton, QVBoxLayout, QCheckBox)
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


class PoolFilters:
    def __init__(self, owner, pool_bar):
        self.owner = owner
        self.eras = set()
        self.nations = set()
        self.mode = 'Origin'
        self.filter_button = QPushButton('Filter Units…')
        self.filter_button.clicked.connect(lambda: self.choose(False))
        self.clear = QPushButton('Clear')
        self.clear.setToolTip('Clear the era, country and unit type filters.')
        self.clear.clicked.connect(lambda: self.reset())
        self.preview = QPushButton('Quick Spawn Pool Filtering Wizard…')
        self.preview.clicked.connect(lambda: owner.run(self.wizard))
        self.preview.setToolTip('Review changes to several enemy pools in this section.')
        pool_bar.addWidget(self.preview)
        self.add = QPushButton('Add All Shown')
        self.add.setToolTip('Add every visible available unit to this pool. Existing entries stay in place.')
        self.add.clicked.connect(lambda: owner.run(self.add_visible))

    def reset(self, refresh=True):
        self.eras.clear()
        self.nations.clear()
        self.mode = 'Origin'
        with QSignalBlocker(self.owner.class_filter):
            self.owner.class_filter.setCurrentIndex(0)
        self.labels()
        if refresh:
            self.owner.refresh_roster()

    def labels(self):
        self.preview.setVisible(self.owner.nav.currentRow() in (4,5))
        kind = self.owner.class_filter
        active = sorted(self.eras)
        if self.nations:
            active.append(self.mode+' • '+', '.join(sorted(self.nations)))
        if kind.currentIndex():
            active.append(kind.currentText())
        self.clear.setVisible(bool(active))
        self.filter_button.setText('Edit Filters…' if active else 'Filter Units…')
        self.filter_button.setToolTip(' / '.join(active) or 'Filter available units by era, country or type.')
        self.owner.available.setToolTip(self.filter_button.toolTip())

    def wizard(self):
        from tti.conflicts import MATCHUPS
        w = self.owner
        era = w.era.currentText()
        choices = MATCHUPS.get(era, ())
        dialog = QDialog(w)
        dialog.setWindowTitle('Quick Spawn Pool Filtering Wizard')
        layout = QVBoxLayout(dialog)
        layout.setSpacing(12)
        layout.addWidget(QLabel('Quick Spawn Pool Filtering Wizard',objectName='missionHeading'))
        era_label = 'WWII' if era == 'WW2' else era
        layout.addWidget(hint(f'{w.section.currentText()}  •  {era_label}  •  Red pools only'))
        layout.addWidget(QLabel('Choose a Conflict or Select Countries Manually'))
        conflict = MenuCombo()
        conflict.setAccessibleName('Historical matchup or manual country selection')
        conflict.addItem('Choose Countries and Eras Manually')
        for title,_,_ in choices:
            conflict.addItem(title)
        layout.addWidget(conflict)
        side = MenuCombo()
        side.setAccessibleName('Opposing countries')
        side_label = QLabel('Opposing Countries')
        layout.addWidget(side_label)
        layout.addWidget(side)
        status = hint('')
        layout.addWidget(status)
        help_text = hint('')
        layout.addWidget(help_text)
        ok = buttons(dialog,layout,'Choose Countries…')
        tables = [w.pool.itemData(i) for i in range(w.pool.count())]

        def selected():
            return choices[conflict.currentIndex()-1][side.currentIndex()+1]

        def counts():
            if not conflict.currentIndex():
                return
            force = selected()
            pools = list(opposition(w,w.roster_source,tables,set(),set(),'',True,force))
            hits = sum(bool(after) for _,_,after in pools)
            existing = sum(bool(before & after) for _,before,after in pools)
            if hits:
                status.setText(f'{existing} of {len(pools)} active Red pools already contain matching units. '
                               f'{hits} can match if you include additional eligible units.')
            else:
                status.setText('No eligible matches in these Red pools. Try the other side, another conflict or manual selection.')
            ok.setEnabled(bool(hits))

        def change():
            index = conflict.currentIndex()
            side.setVisible(bool(index))
            side_label.setVisible(bool(index))
            ok.setEnabled(True)
            if not index:
                ok.setText('Choose Countries…')
                status.setText('Pick one or more countries, eras or both. You can review each pool before applying changes.')
                help_text.setText('For a suggested matchup, open the list above. Suggestions follow Pool Era.')
            else:
                ok.setText('Review Red Pools…')
                with QSignalBlocker(side):
                    side.clear()
                    for force in choices[index-1][1:]:
                        side.addItem(force.countries)
                help_text.setText('These suggestions use representative DCS units. Variants and dates may differ. '
                                  'Pools without matches keep their original units. Blue units and the mission era stay unchanged.')
                counts()
            dialog.adjustSize()

        conflict.currentIndexChanged.connect(change)
        side.currentIndexChanged.connect(counts)
        dialog.setFixedWidth(570)
        change()
        while dialog.exec():
            if not conflict.currentIndex():
                if self.choose(True):
                    break
            elif self.review(set(),set(),'',selected(),conflict.currentText()):
                break
        dialog.deleteLater()

    def choose(self, red):
        w = self.owner
        dialog = QDialog(w)
        dialog.setWindowTitle('Edit Red Pools' if red else 'Filter Available Units')
        layout = QVBoxLayout(dialog)
        layout.setSpacing(10)
        layout.addWidget(QLabel(w.section.currentText()+' • '+w.era.currentText() if red else w.pool.currentText(),
                                objectName='missionHeading'))
        layout.addWidget(hint(
            'Choose the units you want to face. You can review each Red pool before applying changes.'
            if red else 'These filters only change the available list. Use Add Selected or Add All Shown to update this pool.'))
        layout.addWidget(QLabel('Recommended Eras',objectName='metricLabel'))
        line = QHBoxLayout()
        layout.addLayout(line)
        boxes = {}
        for era in ('Modern','Cold War','Korean War','WWII'):
            box = QCheckBox(era)
            box.setChecked(era in self.eras)
            line.addWidget(box)
            boxes[era] = box
        layout.addWidget(hint('Leave all unchecked for any era. The mission era stays the same.'))
        if not red:
            line = QHBoxLayout()
            layout.addLayout(line)
            line.addWidget(QLabel('Unit Type'))
            kind = MenuCombo()
            kind.addItem('All Types')
            for i in range(1,w.class_filter.count()):
                name = w.class_filter.itemText(i)
                kind.addItem('Fighter (CAP)' if name=='CAP' else name)
            kind.setCurrentIndex(w.class_filter.currentIndex())
            line.addWidget(kind,1)
        line = QHBoxLayout()
        layout.addLayout(line)
        line.addWidget(QLabel('Match Countries By'))
        mode = MenuCombo()
        for name,key in [('Country of Origin','Origin'),('DCS Country Availability','DCS Use'),('Origin or DCS Availability','Origin or Use')]:
            mode.addItem(name,key)
        mode.setCurrentIndex(mode.findData(self.mode))
        line.addWidget(mode,1)
        search = QLineEdit(placeholderText='Find a country…')
        search.setClearButtonEnabled(True)
        layout.addWidget(search)
        view = QListWidget()
        view.setStyleSheet('QListWidget::indicator:unchecked {border:1px solid #8199ae;border-radius:3px;width:13px;height:13px;}')
        layout.addWidget(view,1)
        selected = hint('')
        layout.addWidget(selected)
        foot = QHBoxLayout()
        layout.addLayout(foot)
        clear = QPushButton('Clear All')
        foot.addWidget(clear)
        foot.addStretch()
        ok = buttons(dialog,foot,'Review Red Pools…' if red else 'Show Units')
        clear.setAutoDefault(False)
        ok.setDefault(True)
        origins = set()
        for key in w.model.database:
            origins.update(parts(metadata(w,key)[3]))
        origins.discard('Not catalogued')
        users = {c for names in availability().values() for c in names}
        items = {}
        for name in sorted(origins | users | self.nations):
            item = QListWidgetItem(name,view)
            item.setCheckState(Qt.Checked if name in self.nations else Qt.Unchecked)
            items[name] = item

        def choices():
            return ({name for name,box in boxes.items() if box.isChecked()},
                    {name for name,item in items.items() if item.checkState()==Qt.Checked})

        def update():
            eras,nations = choices()
            names = ', '.join(sorted(nations))
            selected.setText((names if len(names)<85 else f'{len(nations)} countries selected') or 'All countries')
            selected.setToolTip(names)
            ok.setEnabled(not red or bool(eras or nations))
            allowed = origins if mode.currentData()=='Origin' else users if mode.currentData()=='DCS Use' else origins | users
            for name,item in items.items():
                item.setHidden((name not in allowed and name not in nations) or search.text().casefold() not in name.casefold())

        def reset():
            for box in boxes.values():
                box.setChecked(False)
            with QSignalBlocker(view):
                for item in items.values():
                    item.setCheckState(Qt.Unchecked)
            search.clear()
            if not red:
                kind.setCurrentIndex(0)
            update()

        for box in boxes.values():
            box.toggled.connect(update)
        mode.currentIndexChanged.connect(update)
        search.textChanged.connect(update)
        view.itemChanged.connect(update)
        clear.clicked.connect(reset)
        update()
        dialog.resize(535,min(565,w.height()-55))
        accepted = False
        if dialog.exec():
            eras,nations = choices()
            if red:
                accepted = self.review(eras,nations,mode.currentData())
            else:
                self.eras,self.nations,self.mode = eras,nations,mode.currentData()
                with QSignalBlocker(w.class_filter):
                    w.class_filter.setCurrentIndex(kind.currentIndex())
                w.refresh_roster()
        dialog.deleteLater()
        return accepted

    def accepts(self,info):
        kind = self.owner.class_filter
        return matches(info,self.eras,self.nations,self.mode,kind.currentText() if kind.currentIndex() else '')

    def add_visible(self):
        w = self.owner
        keys = {w.available.item(i).data(Qt.UserRole) for i in range(w.available.count())}
        if keys:
            before = w.model.roster(w.roster_source,w.pool.currentData())
            self.commit([(w.pool.currentData(),before,before|keys)])

    def commit(self,changes,liveries=()):
        w = self.owner
        w.capture_edits()
        apply_rosters(w.model,w.roster_source,changes,liveries)
        w.capture_edits()
        w.refresh_roster()

    def review(self, eras, nations, mode, force=None, title=None):
        w = self.owner
        if not (eras or nations or force):
            return
        dialog = QDialog(w)
        dialog.setWindowTitle('Review Red Pools • '+w.section.currentText())
        layout = QVBoxLayout(dialog)
        summary = '  •  '.join([w.era.currentText()+' pools', 'Recommended eras: '+(', '.join(sorted(eras)) or 'All'),
                               mode+': '+(', '.join(sorted(nations)) or 'All countries')])
        if force:
            summary = f'{title}  •  Red forces from {force.countries}'
        layout.addWidget(hint(summary))
        layout.addWidget(hint('Check the Red pools you want to edit. Pools without matches keep their current units.'))
        expand = QCheckBox('Include matching units outside each roster')
        expand.setToolTip('Adding units can make Easy and Hard identical. Leave this off to narrow each existing pool.')
        layout.addWidget(expand)
        view = QListWidget()
        layout.addWidget(view,1)
        detail = hint('')
        layout.addWidget(detail)
        requested = set(force.countries.split(' and ')) if force else nations
        paint = QCheckBox('Match Red AI liveries to selected countries')
        paint.setObjectName('matchPoolLiveries')
        paint.setVisible(w.nav.currentRow()==4)
        paint.setEnabled(bool(requested and w.model.liveries.path))
        if not paint.isEnabled():
            paint.setToolTip('Select a country in a mission with editable AI liveries.')
        layout.addWidget(paint)
        note = hint('')
        layout.addWidget(note)
        skins = QListWidget()
        skins.setObjectName('poolLiveries')
        skins.setWordWrap(True)
        skins.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        layout.addWidget(skins,1)
        ok = buttons(dialog,layout,'Apply Changes')
        ok.parentWidget().button(QDialogButtonBox.Cancel).setText('Back')
        changes = {}
        declined = set()

        def checked():
            return [edit for i,edit in changes.items() if view.item(i).checkState()==Qt.Checked]

        def chosen_skins():
            return [skins.item(i).data(Qt.UserRole) for i in range(skins.count())
                    if paint.isChecked() and skins.item(i).checkState()==Qt.Checked]

        def enable():
            ok.setEnabled(any(before!=after for _,before,after in checked()) or bool(chosen_skins()))

        def skin_changed(item):
            key,_ = item.data(Qt.UserRole)
            if item.checkState()==Qt.Checked:
                declined.discard(key)
            else:
                declined.add(key)
            enable()

        def update():
            from tti.pool_tools import pool_skins
            active = paint.isChecked()
            groups = {k for _,_,after in checked() for k in after}
            suggestions = pool_skins(w.model,groups,requested) if active and groups else {}
            note.setVisible(active)
            skins.setVisible(bool(suggestions))
            with QSignalBlocker(skins):
                skins.clear()
                for key,(country,ident,users) in suggestions.items():
                    store = w.model.liveries
                    title = store.catalogue(key)[ident]
                    display = title if title.casefold()==ident.casefold() else f'{title} ({ident})'
                    shared = f'   •   Shared by {len(users)} templates' if len(users)>1 else ''
                    item = QListWidgetItem(f'{store.aircraft(key)}   •   {country}{shared}\n{store.value(key)} → {display}',skins)
                    item.setData(Qt.UserRole,(key,ident))
                    item.setToolTip(key+'\n'+ident+'\n'+'\n'.join(users))
                    item.setCheckState(Qt.Unchecked if key in declined else Qt.Checked)
            if suggestions:
                note.setText('Only checked liveries will change. Hover for the ID and all affected templates, including other pools and eras.')
            else:
                note.setText('No new matches for the checked aircraft. Existing edits and uncertain markings are skipped.' if groups else 'Check a pool to see its livery matches.')
            enable()

        def refresh():
            tables = [w.pool.itemData(i) for i in range(w.pool.count())]
            rows = list(opposition(w,w.roster_source,tables,eras,nations,mode,expand.isChecked(),force))
            with QSignalBlocker(view):
                changes.clear()
                view.clear()
                for table,before,after in rows:
                    status = 'No matches, kept' if not after else 'Unchanged' if after==before else f'{len(before)} → {len(after)}    +{len(after-before)} / −{len(before-after)}'
                    item = QListWidgetItem(pool_name(table)+'    '+status,view)
                    if after and (before!=after or paint.isEnabled()):
                        changes[view.row(item)] = (table,before,after)
                        item.setCheckState(Qt.Checked if before!=after else Qt.Unchecked)
                    names = sorted({metadata(w,k)[1] for k in after or before})
                    item.setToolTip('\n'.join(names))
            detail.setText('Hover over a pool to see the resulting units.' if changes else 'No Red pools would change. Try another era or country.')
            update()

        view.itemChanged.connect(update)
        skins.itemChanged.connect(skin_changed)
        paint.toggled.connect(update)
        expand.toggled.connect(refresh)
        dialog.resize(680,min(620,w.screen().availableGeometry().height()-70))
        refresh()
        accepted = dialog.exec()
        if accepted:
            self.commit(checked(),chosen_skins())
        dialog.deleteLater()
        return accepted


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
