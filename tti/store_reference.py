"""Read-only cross-aircraft reference, independent of station compatibility."""
from PySide6.QtCore import Qt, QSortFilterProxyModel
from PySide6.QtGui import QStandardItem, QStandardItemModel, QKeySequence, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QDialog, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QPushButton, QTableView, QVBoxLayout)
from tti.ai_loadouts import stations
from tti.store_catalog import label


def entries(model):
    catalog = model.catalog
    ids = set(catalog['names'])
    for pylons in catalog['aircraft'].values():
        for stores in pylons.values():
            ids.update(stores)
    original = {code for t in model.templates.values() for code in stations(t.payload).values()}
    current = {code for payload in model.changes.values() for code in stations(payload).values()}
    for code in sorted(filter(None, ids | original | current)):
        name = label(code, catalog)
        if name.startswith('Unidentified simulator store '):
            name = 'Unidentified store'
        source = 'Mission' if code in original else 'Catalogue' if code in ids else 'Manual'
        yield name, code, source


class StoreReference(QDialog):
    def __init__(self, panel):
        super().__init__(panel)
        self.panel = panel
        self.setWindowTitle('TTI  /  CLSID reference')
        self.resize(960, 580)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)
        layout.addWidget(QLabel('CLSID reference', objectName='missionHeading'))
        warning = QLabel('All aircraft • Compatibility is unchecked. A mismatched store may fail to load in DCS.')
        warning.setWordWrap(True)
        warning.setStyleSheet('color:#ffcb80')
        layout.addWidget(warning)
        self.search = QLineEdit()
        self.search.setPlaceholderText('Search by store name, exact ID or source…')
        self.search.setClearButtonEnabled(True)
        layout.addWidget(self.search)
        self.data_model = QStandardItemModel(self)
        self.data_model.setHorizontalHeaderLabels(['Store', 'Simulator CLSID', 'Source'])
        self.proxy = QSortFilterProxyModel(self)
        self.proxy.setSourceModel(self.data_model)
        self.proxy.setFilterCaseSensitivity(Qt.CaseInsensitive)
        self.proxy.setSortCaseSensitivity(Qt.CaseInsensitive)
        self.proxy.setFilterKeyColumn(-1)
        self.table = QTableView()
        self.table.setModel(self.proxy)
        self.table.setSortingEnabled(True)
        self.table.sortByColumn(0, Qt.AscendingOrder)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.setColumnWidth(1, 400)
        self.table.setColumnWidth(2, 106)
        layout.addWidget(self.table, 1)
        self.exact = QLineEdit()
        self.exact.setReadOnly(True)
        self.exact.setAccessibleName('Selected CLSID')
        layout.addWidget(self.exact)
        bar = QHBoxLayout()
        layout.addLayout(bar)
        self.status = QLabel()
        bar.addWidget(self.status, 1)
        self.copy = QPushButton('Copy CLSID', objectName='primary')
        self.copy.setDefault(True)
        self.copy.clicked.connect(self.copy_id)
        bar.addWidget(self.copy)
        close = QPushButton('Close')
        close.setAutoDefault(False)
        close.clicked.connect(self.close)
        bar.addWidget(close)
        self.search.textChanged.connect(self.filter_rows)
        self.table.selectionModel().selectionChanged.connect(self.selection)
        self.table.doubleClicked.connect(self.copy_id)
        self.shortcut = QShortcut(QKeySequence.Copy, self.table, context=Qt.WidgetShortcut)
        self.shortcut.activated.connect(self.copy_id)

    def reload(self, model):
        self.data_model.setRowCount(0)
        self.proxy.setDynamicSortFilter(False)
        for row in entries(model):
            items = [QStandardItem(text) for text in row]
            for item in items:
                item.setToolTip(item.text())
            self.data_model.appendRow(items)
        self.proxy.setDynamicSortFilter(True)
        self.filter_rows(self.search.text())

    def filter_rows(self, text):
        self.proxy.setFilterFixedString(text.strip())
        if self.proxy.rowCount():
            self.table.selectRow(0)
            self.table.scrollToTop()
        self.selection()

    def selection(self):
        rows = self.table.selectionModel().selectedRows(1)
        self.exact.setText(rows[0].data() if rows else '')
        self.copy.setEnabled(bool(rows))
        self.status.setText(f'{self.proxy.rowCount():,} of {self.data_model.rowCount():,}   •   Double-click or press Ctrl+C to copy')

    def copy_id(self):
        if self.exact.text():
            QApplication.clipboard().setText(self.exact.text())
            self.status.setText('Copied. Choose Manual CLSID Entry on a pylon to paste.')
