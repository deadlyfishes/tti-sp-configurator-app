"""Portable Windows update transaction. Runs outside the live application tree."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import time
from zipfile import ZipFile


EXE = 'TTI-Mission-Configurator.exe'
DATA = 'tti_configurator_data'
HELPER = 'TTI-Updater.exe'
STAMP = 'release.json'
from tti.manuals import DOCS, MANUALS
PARTS = (DATA, DOCS, EXE)
LEGACY = (DATA, 'README.pdf', EXE)


def parts(root):
    return PARTS if (root / DOCS / MANUALS[0]).is_file() else LEGACY
PACK = 'TTI-data.json'
PREFIX = '.tti-update-'
LIMIT = 1024**3


def sha(path):
    with path.open('rb') as fp:
        digest = hashlib.sha256()
        while block := fp.read(512 * 1024):
            digest.update(block)
        return digest.hexdigest()


def stamp(root, version):
    """Called once by the Windows build after bundling both executables."""
    data = root / DATA
    files = sorted(p.relative_to(data).as_posix() for p in data.rglob('*')
                   if p.is_file() and p != data / STAMP)
    (data / STAMP).write_text(json.dumps(dict(version=version, files=files,
        default_pack=sha(data / PACK)), indent=2), encoding='utf-8')


def metadata(root):
    return json.loads((root / DATA / STAMP).read_text(encoding='utf-8'))


# Always validate Windows names, even in cross-platform tests. Python 3.12
# lacks ntpath.isreserved and newer releases removed PurePath.is_reserved.
try:
    from ntpath import isreserved as reserved_name
except ImportError:
    _DEVICES = {'CON', 'PRN', 'AUX', 'NUL', 'CONIN$', 'CONOUT$'}
    _DEVICES.update(prefix + n for prefix in ('COM', 'LPT') for n in '123456789¹²³')

    def reserved_name(part):
        return part.partition('.')[0].rstrip(' ').upper() in _DEVICES


def safe_parts(name):
    parts = name.rstrip('/').split('/')
    for part in parts:
        if (not part or part in ('.', '..') or part[-1] in '. ' or
                re.search(r'[\x00-\x1f\\:*?"<>|]', part) or reserved_name(part)):
            raise ValueError('Unsafe path in the update ZIP.')
    return parts


def extract(archive, dest, tag, digest):
    if sha(archive) != digest:
        raise ValueError('The staged download failed verification.')
    dest.mkdir()
    with ZipFile(archive) as z:
        if len(z.infolist()) > 12000 or sum(i.file_size for i in z.infolist()) > LIMIT:
            raise ValueError('The update exceeds the installation limits.')
        prefix = EXE[:-4] + '/' if EXE not in z.namelist() else ''
        seen = set()
        for entry in z.infolist():
            if not entry.filename.startswith(prefix) or stat.S_ISLNK(entry.external_attr >> 16):
                raise ValueError('Unexpected layout in the update ZIP.')
            if prefix and entry.filename == prefix:
                continue
            parts = safe_parts(entry.filename[len(prefix):])
            key = '/'.join(parts).casefold()
            doc = (parts[0] == DOCS and (entry.is_dir() and len(parts)==1 or
                    len(parts)==2 and parts[1] in MANUALS))
            if key in seen or not (doc or parts[0] == DATA or (len(parts)==1 and parts[0] in LEGACY)):
                raise ValueError('Duplicate or unexpected file in the update ZIP.')
            seen.add(key)
            if entry.is_dir():
                continue
            target = dest.joinpath(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(entry) as src, target.open('xb') as out:
                shutil.copyfileobj(src, out)
    for path in (dest / EXE, dest / DATA / HELPER):
        with path.open('rb') as f:
            if f.read(2) != b'MZ':
                raise ValueError('Invalid Windows executable.')
    info = metadata(dest)
    legacy = (dest / 'README.pdf').is_file()
    if (legacy == (dest / DOCS).exists() or
            (not legacy and not all((dest / DOCS / name).is_file() for name in MANUALS)) or
            info['version'].lower() != tag.lstrip('vV').lower() or
            sha(dest / DATA / PACK) != info['default_pack']):
        raise ValueError('The Windows package does not match this release.')


def linked(path):
    return path.is_symlink() or getattr(path, 'is_junction', lambda: False)()


def preserve(root, new):
    old, target = root / DATA, new / DATA
    info = metadata(root)
    shipped = set(info['files'])
    docs = root / DOCS
    if docs.exists() and (not docs.is_dir() or linked(docs) or
            any(p.name not in MANUALS or linked(p) or not p.is_file() for p in docs.iterdir())):
        raise ValueError('Move personal files out of Documentation before updating.')
    # Keep local additions, replacement icons and customized photo packs. Never
    # bring obsolete DLLs or Python modules into the new runtime.
    for base, dirs, files in os.walk(old, onerror=raise_io_error):
        folder = Path(base)
        if any(linked(folder / d) for d in dirs):
            raise ValueError('Move linked folders outside the app before updating.')
        for name in files:
            p = folder / name
            rel = p.relative_to(old).as_posix()
            if linked(p):
                raise ValueError('Move linked files outside the app before updating.')
            if rel == STAMP:
                continue
            if rel == PACK:
                if sha(p) == info['default_pack']:
                    continue
            elif rel.startswith('assets/unit-icons/') and p.suffix.lower() in ('.png', '.svg', '.webp'):
                pass
            elif rel in shipped:
                continue
            elif p.suffix.lower() in ('.dll', '.exe', '.pyd', '.py', '.pyc'):
                raise ValueError(f'Move the extra program file {rel} outside the app before updating.')
            elif (target / rel).exists():
                raise ValueError(f'Move your local file {rel} outside the app before updating.')
            (target / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, target / rel)


def raise_io_error(error):
    raise error


def launch(root, work, flag):
    env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT='1')
    return subprocess.Popen([str(root / EXE), flag, work.name], cwd=root, env=env)


def restart(root, work, tag, timeout=60):
    process = launch(root, work, '--tti-updated')
    deadline = time.monotonic() + timeout
    ready = work / 'ready'
    while process.poll() is None and time.monotonic() < deadline:
        if ready.exists() and ready.read_text().strip().lower() == tag.lstrip('vV').lower():
            return
        time.sleep(0.2)
    if process.poll() is None:
        process.terminate()
        process.wait(10)
    raise RuntimeError('The new version did not start correctly.')


def move(src, dest):
    # Virus scanners and the Windows loader can briefly hold a file open.
    for attempt in range(31):
        try:
            src.rename(dest)
            return
        except PermissionError:
            if attempt == 30:
                raise
            time.sleep(0.15)


def swap(root, work, tag):
    new, backup = work / 'new', work / 'previous'
    backup.mkdir()
    moved, installed = [], []
    try:
        for name in reversed(parts(root)):
            if (root / name).exists():
                move(root / name, backup / name)
                moved.append(name)
        for name in parts(new):
            move(new / name, root / name)
            installed.append(name)
        restart(root, work, tag)
    except Exception:
        for name in reversed(installed):
            move(root / name, new / name)
        for name in reversed(moved):
            move(backup / name, root / name)
        raise
