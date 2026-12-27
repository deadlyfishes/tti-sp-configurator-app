"""Compare local mission labels with the public TTI SP changelog on request."""
from pathlib import Path
from queue import Empty, SimpleQueue
from threading import Event, Thread

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QFileDialog, QHBoxLayout,
    QHeaderView, QLabel, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout)

from tti import mission_releases as missions
from tti.welcome import MISSIONS

FOLDER = 'dcs/missionFolder'


class MissionUpdates(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle('TTI SP Mission Updates')
        self.resize(890, 540)
        self.settings = parent.deck.settings
        self.opened = None
        if parent.model:
            self.opened = missions.label(Path(parent.model.path).resolve(), parent.model.compatibility)
        self.cancelled = Event()
        self.events = SimpleQueue()
        self.timer = QTimer(self, interval=90)
        self.timer.timeout.connect(self.poll)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(10)
        layout.addWidget(QLabel('TTI SP MISSION UPDATES', objectName='kicker'))
        self.title = QLabel(objectName='heading')
        self.title.setWordWrap(True)
        layout.addWidget(self.title)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        source = QHBoxLayout()
        layout.addLayout(source)
        self.folder = QLabel(objectName='muted')
        self.folder.setTextFormat(Qt.PlainText)
        self.folder.setWordWrap(True)
        source.addWidget(self.folder, 1)
        self.defaults = QPushButton('Saved Games')
        self.defaults.setToolTip('Return to the DCS and DCS.openbeta Missions folders in Saved Games.')
        self.defaults.clicked.connect(lambda: self.select(''))
        self.browse = QPushButton('Choose Folder…')
        self.browse.clicked.connect(self.choose)
        source.addWidget(self.defaults)
        source.addWidget(self.browse)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(('Mission File', 'Local Version', 'Status'))
        self.table.setAccessibleName('Local TTI SP missions')
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setWordWrap(False)
        self.table.verticalHeader().hide()
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setMinimumSectionSize(130)
        layout.addWidget(self.table, 1)
        note = QLabel('Only the public changelog is requested. Your files stay on this PC. '
                      'Keep your customized copies when downloading new missions.', objectName='muted')
        note.setWordWrap(True)
        layout.addWidget(note)
        buttons = QHBoxLayout()
        layout.addLayout(buttons)
        for caption, url in [('View Changelog', missions.CHANGELOG), ('Download Missions', MISSIONS)]:
            button = QPushButton(caption)
            button.clicked.connect(lambda _, target=url: parent.deck.open_link(target))
            buttons.addWidget(button)
        buttons.addStretch()
        self.refresh = QPushButton('Check Again')
        self.refresh.clicked.connect(self.check)
        buttons.addWidget(self.refresh)
        close = QPushButton('Close', objectName='primary')
        close.clicked.connect(self.accept)
        buttons.addWidget(close)
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(False)
        self.check()

    def choose(self):
        path = QFileDialog.getExistingDirectory(self, 'Choose a Missions folder to check',
                                                self.settings.value(FOLDER, '', type=str))
        if path:
            self.select(path)

    def select(self, folder):
        if folder:
            self.settings.setValue(FOLDER, folder)
        else:
            self.settings.remove(FOLDER)
        self.check()

    def check(self):
        custom = self.settings.value(FOLDER, '', type=str)
        roots = (Path(custom),) if custom else missions.defaults()
        self.folder.setText(custom or 'Saved Games   /   DCS and DCS.openbeta   /   Missions')
        self.folder.setToolTip('\n'.join(map(str, roots)))
        self.title.setText('Checking TTI SP missions…')
        self.summary.setText('Reading local labels and checking the public changelog.')
        self.table.setRowCount(0)
        self.refresh.setEnabled(False)
        self.defaults.setEnabled(False)
        self.browse.setEnabled(False)
        self.custom = custom
        self.results = {}
        events, stop, opened = self.events, self.cancelled, self.opened

        def worker(key, fn, *args):
            try:
                result = fn(*args)
            except Exception:
                result = None
            if not stop.is_set():
                events.put((key, result))

        # The web request has no path or mission arguments and can fail independently.
        Thread(target=worker, args=('local', missions.scan, roots, stop, opened), daemon=True).start()
        Thread(target=worker, args=('site', missions.latest), daemon=True).start()
        self.timer.start()

    def poll(self):
        try:
            key, result = self.events.get_nowait()
        except Empty:
            return
        self.results[key] = result
        if key == 'site':
            self.parent().header_updates.mission_result(result)
        if len(self.results) == 2:
            self.timer.stop()
            self.browse.setEnabled(True)
            self.defaults.setEnabled(bool(self.custom))
            self.refresh.setEnabled(True)
        if 'local' in self.results:
            self.display(self.results['local'], self.results.get('site'), 'site' not in self.results)

    def display(self, report, latest, waiting=False):
        if report is None:
            self.title.setText('Could not read local missions')
            self.summary.setText('Check the folder or select another one.')
            return
        remote = 'checking…' if waiting else 'v'+latest if latest else 'unavailable'
        local = 'v'+report.newest if report.newest else 'unverified'
        self.title.setText(f'TTI website   {remote}     •     Newest local release   {local}')
        self.table.setRowCount(len(report.items))
        older = 0
        for row, entry in enumerate(report.items):
            state = 'Checking…' if waiting and not entry.note else entry.status(latest)
            older += state == 'Update available'
            name = ('Open   •   ' if entry == self.opened else '') + entry.path.name
            for col, value in enumerate((name, 'v'+entry.version if entry.version else 'Unknown', state)):
                item = QTableWidgetItem(value)
                item.setToolTip(str(entry.path))
                if col == 2 and state in ('Update available', 'Up to date'):
                    dark = self.table.palette().base().color().lightness() < 145
                    colors = ('#ffbf65','#8be4bc') if dark else ('#974600','#006746')
                    item.setForeground(QColor(colors[state == 'Up to date']))
                self.table.setItem(row, col, item)
        if not report.folders:
            text = 'Missions folder not found. Choose the folder where you keep your .miz files.'
        elif not report.items:
            text = 'No TTI SP missions found. Choose a different folder or download a mission.'
        elif waiting:
            text = 'Local scan complete. Waiting for the website.'
        elif not latest:
            text = 'Could not verify the public release. Local versions are shown below.'
        elif not report.newest:
            text = 'No verified releases to compare. Test builds and filename-only labels are listed separately.'
        elif older:
            text = f'{older} older mission file{"s" if older != 1 else ""} found. Check for another copy before replacing a custom mission.'
        else:
            text = 'No newer public release found for the verified missions.'
        if report.skipped:
            text += f' Skipped unreadable items ({report.skipped}).'
        self.summary.setText(text)

    def done(self, result):
        self.cancelled.set()
        self.timer.stop()
        super().done(result)
