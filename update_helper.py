"""Frozen as a small standalone EXE and run from a unique staging directory."""
import ctypes
from ctypes import wintypes
from pathlib import Path
import sys
import time

from tti.compatibility import version_key, VERSION
from tti.install import (DATA, EXE, HELPER, PARTS, LEGACY, PREFIX, extract, launch,
                         linked, metadata, preserve, swap)


def wait_for_exit(pid, work):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        (work / 'prepared').touch()
        for _ in range(600):
            if (work / 'cancel').exists():
                return False
            status = kernel.WaitForSingleObject(handle, 100)
            if status == 0:
                return (work / 'proceed').is_file()
            if status != 258:  # WAIT_TIMEOUT
                break
        return False
    finally:
        kernel.CloseHandle(handle)


def main():
    work = Path(sys.executable).resolve().parent
    root = work.parent
    if not getattr(sys, 'frozen', False) or not work.name.startswith(PREFIX) or len(sys.argv) != 4:
        return 2
    pid, tag, digest = sys.argv[1:]
    try:
        if (any(linked(root / name) for name in PARTS + LEGACY) or
                not (root / EXE).is_file() or not (root / DATA / HELPER).is_file() or
                metadata(root)['version'] != VERSION or version_key(tag) <= version_key(VERSION)):
            raise ValueError('This installation changed. Restart the configurator and check again.')
        extract(work / 'update.zip', work / 'new', tag, digest)
        preserve(root, work / 'new')
        # Never replace a live installation. Require both explicit consent and exit.
        if not wait_for_exit(int(pid), work):
            return 1
    except Exception as exc:
        (work / 'error').write_text(str(exc), encoding='utf-8')
        return 1
    try:
        swap(root, work, tag)
    except Exception as exc:
        (work / 'error').write_text(str(exc), encoding='utf-8')
        backup = work / 'previous'
        if backup.exists() and any(backup.iterdir()):
            ctypes.windll.user32.MessageBoxW(None, f'Could not restore all files. Keep the backup in {backup}', 'TTI update', 16)
            return 1
        launch(root, work, '--tti-restored')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
