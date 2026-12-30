"""Explicit installation is independent of adding an aircraft to a mission."""
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (QDialog, QFileDialog, QHBoxLayout, QLabel, QProgressBar,
                               QPushButton, QVBoxLayout)
from tti.dropdowns import MenuCombo
from tti.mission_releases import defaults
from tti.mod_package import destination, install


class CopyMod(QThread):
    percent = Signal(int)

    def __init__(self, parent, package, profile):
        super().__init__(parent)
        self.package, self.profile = package, profile
        self.error = ''
        self.last = -1

    def progress(self, done, total):
        if self.isInterruptionRequested():
            raise InterruptedError('Installation canceled.')
        percent = int(done * 100 / total)
        if percent != self.last:
            self.percent.emit(percent)
            self.last = percent

    def run(self):
        try:
            install(self.package, self.profile, self.progress)
        except Exception as exc:
            self.error = str(exc) or 'Could not install this mod.'


class InstallMod(QDialog):
    def __init__(self, owner, package):
        super().__init__(owner)
        self.setWindowTitle('Install to Saved Games')
        self.setMinimumWidth(520)
        self.package = package
        self.worker = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)
        self.summary = QLabel(f'Copy {package.folder}  •  {package.size / 1024**2:,.1f} MB')
        self.summary.setTextFormat(Qt.PlainText)
        layout.addWidget(self.summary)
        line = QHBoxLayout()
        layout.addLayout(line)
        self.profiles = MenuCombo()
        for missions in defaults():
            if missions.parent.is_dir():
                self.profiles.addItem(missions.parent.name, str(missions.parent))
        if self.profiles.count() != 1:
            self.profiles.insertItem(0, 'Choose a DCS profile…', '')
            self.profiles.setCurrentIndex(0)
        line.addWidget(self.profiles, 1)
        self.browse = QPushButton('Browse…')
        self.browse.clicked.connect(self.pick_profile)
        line.addWidget(self.browse)
        self.path = QLabel()
        self.path.setTextFormat(Qt.PlainText)
        self.path.setWordWrap(True)
        layout.addWidget(self.path)
        warning = QLabel('Close DCS first. Only install mods you trust. DCS can run code included with a mod. '
                         'Only the aircraft folder will be copied. Existing folders and the original download stay intact. '
                         'Undo in the Configurator applies to mission edits only.')
        warning.setWordWrap(True)
        layout.addWidget(warning)
        self.progress = QProgressBar()
        self.progress.hide()
        layout.addWidget(self.progress)
        line = QHBoxLayout()
        line.addStretch()
        self.cancel = QPushButton('Cancel')
        self.cancel.clicked.connect(self.reject)
        self.cancel.setDefault(True)
        line.addWidget(self.cancel)
        self.copy = QPushButton('Install Mod', objectName='primary')
        self.copy.setAutoDefault(False)
        self.copy.clicked.connect(self.start)
        line.addWidget(self.copy)
        layout.addLayout(line)
        self.profiles.currentIndexChanged.connect(self.preview)
        self.preview()

    def pick_profile(self):
        folder = QFileDialog.getExistingDirectory(self, 'Choose DCS profile in Saved Games',
                                                   str(defaults()[0].parent.parent))
        if folder:
            self.profiles.addItem(Path(folder).name, folder)
            self.profiles.setCurrentIndex(self.profiles.count()-1)

    def preview(self):
        self.copy.setEnabled(False)
        profile = self.profiles.currentData()
        if not profile:
            self.path.setText('Select a profile to see the destination.')
            return
        try:
            self.target = destination(self.package, profile)
        except (ValueError, OSError) as exc:
            self.path.setText(str(exc))
            return
        self.path.setText(str(self.target))
        self.copy.setEnabled(True)

    def start(self):
        self.profiles.setEnabled(False)
        self.browse.setEnabled(False)
        self.copy.setEnabled(False)
        self.progress.setValue(0)
        self.progress.show()
        self.worker = CopyMod(self, self.package, self.target.parents[2])
        self.worker.percent.connect(self.progress.setValue)
        self.worker.finished.connect(self.finished_copy)
        self.worker.start()

    def finished_copy(self):
        if self.worker.error:
            self.progress.hide()
            self.profiles.setEnabled(True)
            self.browse.setEnabled(True)
            self.preview()
            self.path.setText(self.worker.error)
        else:
            self.accept()

    def reject(self):
        if self.worker and self.worker.isRunning():
            self.worker.requestInterruption()
        else:
            super().reject()
