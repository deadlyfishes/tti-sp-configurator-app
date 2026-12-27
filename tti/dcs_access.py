"""Explicit, reversible file access for a user-selected local DCS installation."""
from dataclasses import dataclass
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess
from tempfile import NamedTemporaryFile

from PySide6.QtCore import QStandardPaths, Qt
from PySide6.QtWidgets import (QCheckBox, QDialog, QHBoxLayout, QLabel, QMessageBox,
                               QPushButton, QVBoxLayout)
from tti import dcs
from tti.install import linked

MARK = b'-- TTI SP: '
CALL = re.compile(rb"""^([ \t]*)(-- TTI SP: |--[ \t]*)?(sanitizeModule[ \t]*\([ \t]*(['"])(io|lfs)\4[ \t]*\)[ \t]*;?[ \t]*(?:--[^\r\n]*)?)\r?$""", re.M)


def script_path(folder):
    exe = dcs.executable(folder)
    if not exe:
        raise ValueError('Choose your DCS installation in App Settings first.')
    root = exe.parent
    if root.name.lower() in ('bin','bin-mt'):
        root = root.parent
    target = root/'Scripts'/'MissionScripting.lua'
    if any(linked(p) for p in (root, target.parent, target)):
        raise ValueError('The selected installation uses a linked path. Open the original folder instead.')
    if not target.is_file() or target.stat().st_size > 256*1024 or target.stat().st_nlink != 1:
        raise ValueError('Could not verify Scripts\\MissionScripting.lua in this DCS installation.')
    return target


def dcs_running():
    if os.name != 'nt':
        return False
    result = subprocess.run([str(Path(os.environ['SystemRoot'])/'System32'/'tasklist.exe'),
                             '/NH','/FO','CSV'], capture_output=True, check=True, timeout=6,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    if b'","' not in result.stdout:
        raise ValueError('Could not check whether DCS is running. Close DCS and try again.')
    return bool(re.search(rb'(?im)^"(?:DCS|DCS_server|DCS_updater)\.exe",',result.stdout))


@dataclass(frozen=True)
class Access:
    folder: str
    path: Path
    data: bytes
    backup: Path
    original: bytes
    enabled: frozenset

    @property
    def managed(self):
        return self.data != self.original


def inspect_access(folder, storage=None):
    path = script_path(folder)
    data = path.read_bytes()
    calls = list(CALL.finditer(data))
    if (len(calls)!=2 or {m[5] for m in calls}!={b'lfs', b'io'} or
            not re.search(rb'(?m)^[ \t]*local function sanitizeModule\(',data) or
            not re.search(rb"""(?m)^[ \t]*sanitizeModule\(['"]os['"]\)""",data) or
            data.count(MARK)!=sum(m[2]==MARK for m in calls) or b'\0' in data):
        raise ValueError('Unrecognized or customized DCS scripting file. No changes were made.')
    original = CALL.sub(lambda m: m[0].replace(MARK,b'',1) if m[2]==MARK else m[0], data)
    if storage is None:
        storage = Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))/'DCS Backups'
    storage = storage.resolve()
    if storage.is_relative_to(path.parent.parent.resolve()):
        raise ValueError('The backup must be outside the DCS installation.')
    key = sha256(os.fsencode(os.path.normcase(path)) + b'\0' + original).hexdigest()
    backup = storage / ('MissionScripting-'+key+'.lua.bak')
    if linked(backup) or ((data!=original or backup.exists()) and
            (not backup.is_file() or backup.stat().st_size!=len(original) or backup.read_bytes()!=original)):
        raise ValueError('The scripting file changed or the matching backup is unavailable. No files were replaced.')
    return Access(folder,path,data,backup,original,frozenset(m[5] for m in calls if m[2]))


def apply(state, restore=False, persistence=True):
    if dcs_running():
        raise ValueError('Close DCS and its updater first, then try again.')
    if inspect_access(state.folder,state.backup.parent)!=state:
        raise ValueError('The file changed while this window was open. Reopen DCS File Access to review it.')
    if restore:
        if not state.managed:
            raise ValueError('There are no Configurator changes to restore.')
        replacement = state.original
    else:
        def allow(m):
            if m[2] or (not persistence and m[5]==b'io'):
                return m[0]
            return m[1]+MARK+m[0][len(m[1]):]
        replacement = CALL.sub(allow,state.data)
        if replacement == state.data:
            return state
        state.backup.parent.mkdir(parents=True, exist_ok=True)
        if not state.backup.exists():
            with state.backup.open('xb') as original:
                original.write(state.original)
                original.flush()
                os.fsync(original.fileno())
        if state.backup.read_bytes()!=state.original:
            raise ValueError('The backup could not be verified. DCS was left unchanged.')
    with NamedTemporaryFile(dir=state.path.parent, prefix='.tti-',delete=False) as tmp:
        pending = Path(tmp.name)
    try:
        pending.write_bytes(replacement)
        if pending.read_bytes()!=replacement or inspect_access(state.folder,state.backup.parent)!=state:
            raise ValueError('File verification failed. No changes were applied.')
        os.replace(pending,state.path)
    finally:
        pending.unlink(missing_ok=True)
    return inspect_access(state.folder,state.backup.parent)


class AccessDialog(QDialog):
    def __init__(self, parent, state):
        super().__init__(parent)
        self.setWindowTitle('DCS File Access')
        self.setMinimumWidth(570)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20,18,20,18)
        layout.setSpacing(12)

        def line(value,style=''):
            label=QLabel(value,objectName=style)
            label.setTextFormat(Qt.PlainText)
            label.setWordWrap(True)
            label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            layout.addWidget(label)
            return label

        line('Saved Games and Persistence','missionHeading')
        line(str(state.path),'muted')
        self.status=line('')
        line('Only enable this for trusted missions. This changes file access for every mission in this DCS installation. '
             'Scripts can access files outside Saved Games, and enabling io allows them to read and write files. '
             'Restore the previous settings before multiplayer or running untrusted missions. Integrity Check is not guaranteed.')
        self.persistence=QCheckBox('Include progress saving (io) with Saved Games loading (lfs)')
        self.persistence.setChecked(True)
        layout.addWidget(self.persistence)
        line('Close DCS first. Changes take effect immediately on disk and remain until restored or replaced by a DCS update. '
             'The mission settings for external loading and saving progress are separate.')
        line('Backup folder\n'+str(state.backup.parent),'muted')
        buttons=QHBoxLayout()
        layout.addLayout(buttons)
        self.restore=QPushButton('Restore Backup')
        self.enable=QPushButton('Enable File Access', objectName='primary')
        close=QPushButton('Close')
        close.setDefault(True)
        for button in (self.restore,self.enable):
            button.setAutoDefault(False)
        buttons.addWidget(self.restore)
        buttons.addStretch()
        buttons.addWidget(close)
        buttons.addWidget(self.enable)
        self.restore.clicked.connect(lambda: self.change(True))
        self.enable.clicked.connect(lambda: self.change(False))
        close.clicked.connect(self.accept)
        self.persistence.toggled.connect(self.availability)
        self.show_state(state)

    def show_state(self,state):
        self.state=state
        self.restore.setEnabled(state.managed)
        self.persistence.setEnabled(b'io' not in state.enabled)
        if b'io' in state.enabled:
            self.persistence.setChecked(True)
        access = 'Allowed' if b'lfs' in state.enabled else 'Restricted'
        save = 'Allowed' if len(state.enabled)==2 else 'Restricted'
        self.status.setText(f'Saved Games   {access}      •      Persistence   {save}')
        self.availability()

    def availability(self):
        self.enable.setEnabled(b'lfs' not in self.state.enabled or
                               self.persistence.isChecked() and b'io' not in self.state.enabled)

    def change(self,restore):
        try:
            state=apply(self.state,restore,self.persistence.isChecked())
        except (OSError,ValueError,subprocess.SubprocessError) as exc:
            QMessageBox.warning(self,self.windowTitle(),str(exc))
            return
        self.show_state(state)
        self.status.setText(self.status.text()+('\nBackup restored.' if restore else '\nAccess enabled. Backup verified.'))


def open_access(parent,folder):
    try:
        state = inspect_access(folder)
    except (OSError,ValueError) as exc:
        QMessageBox.warning(parent,'DCS File Access',str(exc))
        return
    dialog = AccessDialog(parent,state)
    dialog.exec()
    dialog.deleteLater()
