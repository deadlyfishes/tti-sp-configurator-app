"""Release checks use GitHub only. No user data is sent to the server."""
from pathlib import Path
from queue import Empty, SimpleQueue
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QApplication, QCheckBox, QDialog, QHBoxLayout,
    QLabel, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QVBoxLayout)

from tti import releases
from tti.compatibility import VERSION
from tti.install import DATA, EXE, HELPER, PREFIX, linked, metadata

AUTO = 'updates/checkOnStartup'
AUTO_LABEL = 'Check for mission and Configurator updates at startup'
AUTO_TIP = 'Set both checks together. Change them individually in Edit → App Settings → General.'
SKIP = 'updates/skip'


def installed():
    return sys.platform == 'win32' and getattr(sys, 'frozen', False)


def stage(release, send, cancelled):
    root = Path(sys.executable).resolve().parent
    if not installed() or Path(sys.executable).name != EXE or metadata(root)['version'] != VERSION:
        raise ValueError('Extract the full Windows ZIP to a writable folder and use its original EXE.')
    work = Path(tempfile.mkdtemp(prefix=PREFIX, dir=root))
    helper = None

    def progress(count, total):
        if cancelled.is_set():
            raise InterruptedError()
        send(('progress', (count, total)))

    try:
        releases.download(release, work / 'update.zip', progress)
        send(('verifying', None))
        shutil.copy2(root / DATA / HELPER, work / HELPER)
        helper = subprocess.Popen([str(work / HELPER), str(os.getpid()), release.tag, release.digest],
            cwd=work, env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT='1'))
        deadline = time.monotonic() + 120
        while not (work / 'prepared').exists():
            if helper.poll() is not None:
                error = work / 'error'
                raise ValueError(error.read_text(encoding='utf-8') if error.exists() else
                                 'The updater could not prepare the package.')
            if cancelled.is_set() or time.monotonic() > deadline:
                raise InterruptedError('Preparation cancelled or timed out.')
            time.sleep(.1)
        if cancelled.is_set():
            raise InterruptedError()
        return work
    except Exception:
        (work / 'cancel').touch()
        if helper:
            helper.wait(timeout=30)
        shutil.rmtree(work, ignore_errors=True)
        raise


def startup(window, args):
    """Run once per app launch, never on mission unload or UI reconstruction."""
    window.header_updates.startup()
    if installed() and len(args) == 2 and args[0] in ('--tti-updated', '--tti-restored'):
        if not re.fullmatch(re.escape(PREFIX) + r'[a-z0-9_]{8}', args[1]):
            return
        work = Path(sys.executable).resolve().parent / args[1]
        if not (work / 'proceed').is_file() or linked(work) or not (work / HELPER).is_file():
            return
        ok = args[0] == '--tti-updated'

        def ready():
            (work / 'started').write_text(str(os.getpid()))
            (work / ('ready' if ok else 'restored')).write_text(VERSION)
            QTimer.singleShot(15000, lambda: shutil.rmtree(work, ignore_errors=True))
            if ok:
                window.notice.showMessage(f'Updated to v{VERSION}', 12000)
            else:
                QMessageBox.warning(window, 'Update rolled back',
                    'The new version could not start. Your previous installation has been restored.')
        QTimer.singleShot(500, ready)
    elif installed() and window.deck.settings.value(AUTO, True, type=bool):
        def check_app():
            if window.deck.settings.value(AUTO, True, type=bool):
                show_updates(window, automatic=True)
        QTimer.singleShot(1800, check_app)


def show_updates(window, automatic=False, offer=None):
    dialog = getattr(window, 'update_dialog', None)
    if dialog is not None:
        if not automatic:
            dialog.automatic = False
            dialog.show()
            dialog.raise_()
        return
    dialog = window.update_dialog = UpdateDialog(window, automatic, offer)
    dialog.setWindowModality(Qt.WindowModal)
    if not automatic:
        dialog.show()


class UpdateDialog(QDialog):
    def __init__(self, parent, automatic=False, offer=None):
        super().__init__(parent)
        self.window = parent
        self.automatic = automatic
        self.release = None
        self.installing = False
        self.cancelled = threading.Event()
        self.events = SimpleQueue()
        self.settings = parent.deck.settings
        self.setWindowTitle('Configurator Updates')
        self.setMinimumWidth(620)
        self.resize(620, 255)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(12)
        layout.addWidget(QLabel('TTI MISSION CONFIGURATOR    /    WINDOWS', objectName='kicker'))
        self.title = QLabel('Checking for updates…', objectName='heading')
        layout.addWidget(self.title)
        self.status = QLabel(f'Installed v{VERSION}   •   Published GitHub releases only')
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.PlainText)
        layout.addWidget(self.status)
        if parent.model:
            mission = parent.model.compatibility
            info = QLabel(f'Open Mission    {mission.build}    •    {mission.state}')
            info.setTextFormat(Qt.PlainText)
            info.setWordWrap(True)
            layout.addWidget(info)
        self.notes = QPlainTextEdit()
        self.notes.setReadOnly(True)
        self.notes.setMinimumHeight(150)
        self.notes.hide()
        layout.addWidget(self.notes)
        self.bar = QProgressBar()
        self.bar.hide()
        layout.addWidget(self.bar)
        layout.addStretch()
        self.auto = QCheckBox(AUTO_LABEL)
        self.auto.setToolTip(AUTO_TIP)
        mission, app = parent.header_updates.startup_choices()
        if mission != app:
            self.auto.setCheckState(Qt.PartiallyChecked)
        else:
            self.auto.setChecked(app)
        self.auto.clicked.connect(self.set_automatic)
        layout.addWidget(self.auto)
        buttons = QHBoxLayout()
        layout.addLayout(buttons)
        self.link = QPushButton('GitHub Releases')
        self.link.clicked.connect(lambda: parent.deck.open_link(releases.RELEASES))
        buttons.addWidget(self.link)
        buttons.addStretch()
        self.skip = QPushButton('Skip Version')
        self.skip.clicked.connect(self.skip_version)
        self.skip.hide()
        buttons.addWidget(self.skip)
        self.later = QPushButton('Close')
        self.later.clicked.connect(self.reject)
        buttons.addWidget(self.later)
        self.action = QPushButton('Download && Install')
        self.action.setObjectName('primary')
        self.action.clicked.connect(self.install)
        self.action.hide()
        buttons.addWidget(self.action)
        for b in (self.skip, self.action, self.link):
            b.setAutoDefault(False)
        self.timer = QTimer(self, interval=100)
        self.timer.timeout.connect(self.poll)
        if offer:
            self.display(offer)
        else:
            self.run_job('check', lambda: releases.check(require_published=True))

    def set_automatic(self, enabled):
        self.auto.setTristate(False)
        self.window.header_updates.set_auto_updates(enabled)

    def run_job(self, kind, fn):
        events = self.events

        def worker():
            try:
                events.put((kind, fn()))
            except Exception as e:
                events.put(('error', str(e)))
        threading.Thread(target=worker, daemon=True).start()
        self.timer.start(100)

    def poll(self):
        while True:
            try:
                kind, result = self.events.get_nowait()
            except Empty:
                return
            if kind == 'progress':
                count, total = result
                self.bar.setValue(int(count * 100 / total))
                self.status.setText(f'{count / 1048576:.1f} of {total / 1048576:.1f} MB')
                continue
            if kind == 'verifying':
                self.title.setText('Preparing update…')
                self.status.setText('Verifying the Windows package and preserving your local files.')
                self.bar.setRange(0, 0)
                continue
            self.timer.stop()
            if kind == 'prepared':
                if self.cancelled.is_set():
                    (result / 'cancel').touch()
                    self.installing = False
                    self.reject()
                    QTimer.singleShot(5000, lambda: shutil.rmtree(result, ignore_errors=True))
                    return
                try:
                    (result / 'proceed').touch()
                except OSError as e:
                    (result / 'cancel').touch()
                    self.failed(str(e))
                    return
                self.settings.remove(SKIP)
                self.settings.sync()
                self.window.weather_panel.cancel()
                self.accept()
                QApplication.quit()
            elif kind == 'error':
                if self.cancelled.is_set():
                    self.installing = False
                    self.reject()
                else:
                    self.failed(result)
            else:
                self.display(result)
            return

    def failed(self, reason):
        if not self.installing:
            self.window.header_updates.app_result(None, verified=False)
        if self.automatic:
            self.reject()
            return
        self.installing = False
        self.title.setText('Update Unavailable')
        self.status.setText('Your installation is unchanged. Close this window and try again later.\n' + reason[:280])
        self.bar.hide()
        self.action.hide()
        self.later.setEnabled(True)
        self.later.setText('Close')

    def display(self, release):
        if not self.automatic or self.settings.value(AUTO, True, type=bool):
            self.window.header_updates.app_result(release)
        if self.automatic:
            if (self.window.model or not release or not release.url or self.settings.value(SKIP) == release.tag or
                    not self.settings.value(AUTO, True, type=bool)):
                self.reject()
                return
            if QApplication.activeModalWidget():
                self.events.put(('check', release))
                self.timer.start(1500)
                return
            self.automatic = False
            self.show()
        if not release:
            self.title.setText('No newer release available')
            return
        self.release = release
        self.title.setText('Update the Configurator?')
        version = f"v{VERSION}   →   v{release.tag.lstrip('vV')}"
        self.notes.setPlainText(release.notes)
        self.notes.show()
        if not release.url:
            self.status.setText(version + '\nNo verifiable Windows ZIP is attached to this release.')
            return
        self.status.setText(version + f'    •    {release.size / 1048576:.1f} MB\nThe app will restart after installation.')
        if not installed():
            self.status.setText(self.status.text() + '\nSource builds can download the Windows app from GitHub Releases.')
            return
        self.action.show()
        self.skip.show()
        self.later.setText('Remind Me Later')
        for button in (self.skip, self.action, self.link, self.later):
            button.ensurePolished()
            button.setMinimumWidth(button.sizeHint().width() + 6)
        self.adjustSize()

    def skip_version(self):
        self.settings.setValue(SKIP, self.release.tag)
        self.window.header_updates.refresh()
        self.reject()

    def confirm(self):
        w = self.window
        if w.has_pending_edits():
            answer = QMessageBox.question(self, 'Save mission edits',
                'Updating restarts the app. Export your edited mission to a new MIZ first?',
                QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel, QMessageBox.Save)
            if answer == QMessageBox.Cancel or (answer == QMessageBox.Save and not w.export()):
                return False
        if w.pack != w.saved_pack:
            answer = QMessageBox.question(self, 'Save data pack and photos',
                'Save your edited data pack and custom photos before restarting?',
                QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel, QMessageBox.Save)
            if answer == QMessageBox.Cancel or (answer == QMessageBox.Save and not w.save_pack()):
                return False
        return True

    def install(self):
        if self.installing or not installed() or not self.confirm():
            return
        self.installing = True
        self.title.setText('Downloading update…')
        self.status.setText('The configurator will restart when the download is verified.')
        self.bar.show()
        self.later.setMinimumWidth(145)
        self.later.setText('Cancel')
        self.skip.hide()
        self.action.hide()
        self.link.hide()
        release, send, cancelled = self.release, self.events.put, self.cancelled
        self.run_job('prepared', lambda: stage(release, send, cancelled))

    def reject(self):
        if self.installing:
            self.cancelled.set()
            self.later.setEnabled(False)
            self.later.setText('Cancelling…')
            return
        super().reject()

    def done(self, result):
        self.timer.stop()
        self.window.update_dialog = None
        super().done(result)
        self.deleteLater()
