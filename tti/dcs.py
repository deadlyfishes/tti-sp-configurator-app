"""Optional, user-selected DCS installation. Independent from Saved Games."""
from pathlib import Path
import subprocess

from PySide6.QtWidgets import QFileDialog, QMessageBox

FOLDER = 'dcs/installFolder'


def executable(folder):
    if not folder:
        return None
    root = Path(folder)
    if not root.is_absolute() or str(root).startswith(('\\\\', '//')):
        return None
    for directory in ('bin', 'bin-mt', ''):
        candidate = root / directory / 'DCS.exe'
        if candidate.is_file():
            return candidate


def choose(parent, current):
    folder = QFileDialog.getExistingDirectory(parent, 'Choose the DCS World installation folder or its bin folder', current)
    if folder and not executable(folder):
        QMessageBox.warning(parent, 'DCS.exe Not Found',
                            'Choose your DCS World installation folder or the bin folder containing DCS.exe.')
        return ''
    return folder


def launch(window):
    settings = window.deck.settings
    folder = settings.value(FOLDER, '', type=str)
    exe = executable(folder)
    if not exe:
        if folder:
            QMessageBox.information(window, 'DCS World', 'DCS.exe is missing from the saved location. Choose your installation folder again.')
        folder = choose(window, folder)
        if not folder:
            return
        exe = executable(folder)
        if not exe:
            return
        settings.setValue(FOLDER, folder)
    try:
        subprocess.Popen([str(exe)], cwd=str(exe.parent))
    except OSError as exc:
        QMessageBox.warning(window, 'Could Not Launch DCS', f'{exc}\n\nCheck the DCS folder in App Settings.')
        return
    window.notice.showMessage('Starting DCS World. Open your exported mission in My Missions.', 7000)
