"""Build and package the same portable app locally and in GitHub Actions."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED
from installer.build import build_setup
from tti.compatibility import VERSION
from tti.install import DATA, EXE, HELPER, STAMP, linked, metadata, preserve, sha, stamp
from tti.manuals import DOCS, MANUALS


APP = Path('build') / EXE[:-4]
STATE = APP.parent / '.tti-build.json'
DATA_FILES = ('data/TTI-data.json', 'data/store-catalog.json')
BUNDLES = ('reference', 'assets')


def input_digest():
    """Compare content, including names, across pulls and branch switches."""
    files = [Path(p) for p in ('app.py', 'requirements.txt', 'scripts/windows_build.py',
                               'scripts/update_helper.py', *DATA_FILES)]
    files.extend(Path(DOCS) / name for name in MANUALS)
    files.extend(Path('tti').rglob('*.py'))
    files.extend(Path('installer').glob('*.py'))
    files.extend(Path('installer').glob('*.cs'))
    for folder in BUNDLES:
        files.extend(p for p in Path(folder).rglob('*') if p.is_file())
    digest = hashlib.sha256()
    for p in sorted(files):
        digest.update(p.as_posix().encode('utf-8') + b'\0')
        digest.update(sha(p).encode('ascii'))
    return digest.hexdigest()


def rebuild_reason():
    if not (APP / EXE).is_file():
        return 'No local executable found'
    try:
        state = json.loads(STATE.read_text(encoding='utf-8'))
        files = state['files']
        if not isinstance(files, dict) or f'{DATA}/{STAMP}' not in files or not state.get('inputs'):
            return 'Incomplete build record'
        if state['exe'] != sha(APP / EXE):
            return 'Local executable changed'
        for name, size in files.items():
            if (APP / name).stat().st_size != size:
                return 'Local build incomplete'
    except (OSError, ValueError, KeyError, TypeError):
        return 'Missing or incomplete build record'
    return 'Build inputs changed' if state['inputs'] != input_digest() else None


def build_record(inputs, root):
    if input_digest() != inputs:
        raise RuntimeError('Source files changed during the build. Run again to pick up the changes.')
    files = {p.relative_to(root).as_posix(): p.stat().st_size for p in root.rglob('*') if p.is_file()}
    return json.dumps({'inputs': inputs, 'exe': sha(root / EXE), 'files': files})


def freeze(dist, name, *args):
    subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean',
                    '--windowed', '--workpath', '.venv/pyinstaller-work', '--distpath',
                    str(dist), '--icon', 'assets/brand/tti.ico', '--name', name, *args], check=True)


def trim_runtime(data):
    # This is a raster Qt Widgets app. The virtual keyboard plugin pulls in
    # Quick/QML, and the PDF image decoder pulls in a separate rendering engine.
    # Windows Schannel handles Qt HTTPS. Keep Python's SSL libraries intact.
    optional = (
        'PySide6/plugins/platforminputcontexts/qtvirtualkeyboardplugin.dll',
        'PySide6/Qt6VirtualKeyboard.dll', 'PySide6/Qt6Quick.dll',
        'PySide6/Qt6Qml*.dll', 'PySide6/Qt6OpenGL.dll', 'PySide6/opengl32sw.dll',
        'PySide6/plugins/imageformats/qpdf.dll', 'PySide6/Qt6Pdf.dll',
        'PySide6/plugins/platforms/qdirect2d.dll',
    )
    if (data/'PySide6/plugins/tls/qschannelbackend.dll').exists() and (data/'libssl-3.dll').exists():
        optional += ('PySide6/plugins/tls/qopensslbackend.dll','libssl-3-x64.dll','libcrypto-3-x64.dll')
    # Use Qt's Windows Media Foundation backend for the local H.264 intro.
    # Keep Qt's FFmpeg backend on builds without the Windows plugin.
    if (data/'PySide6/plugins/multimedia/windowsmediaplugin.dll').exists():
        optional += ('PySide6/plugins/multimedia/ffmpegmediaplugin.dll',
                     'PySide6/avcodec-*.dll', 'PySide6/avformat-*.dll', 'PySide6/avutil-*.dll',
                     'PySide6/swresample-*.dll', 'PySide6/swscale-*.dll')
    removed = 0
    for pattern in optional:
        for path in data.glob(pattern):
            removed += path.stat().st_size
            path.unlink()
    print('Omitted optional runtime files:', removed, 'bytes')


def build_package(dist):
    setup_tests = build_setup()
    root = dist / APP.name
    data_args = []
    for path in DATA_FILES:
        data_args.extend(('--add-data', f'{path};.'))
    for folder in BUNDLES:
        data_args.extend(('--add-data', f'{folder};{folder}'))
    freeze(dist, root.name, '--contents-directory', DATA, *data_args, 'app.py')
    # Version comparison alone is needed in the updater. Do not bundle the GUI twice.
    freeze(dist, HELPER[:-4], '--onefile', '--exclude-module', 'tti.core', '--exclude-module', 'PySide6', '--paths', '.', 'scripts/update_helper.py')
    shutil.move(root.parent / HELPER, root / DATA / HELPER)
    (root / DOCS).mkdir()
    for name in MANUALS:
        shutil.copy2(Path(DOCS) / name, root / DOCS)
    trim_runtime(root / DATA)
    stamp(root, VERSION)
    package = root.with_name(root.name + '-Windows.zip')
    with ZipFile(package, 'w', ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(root.rglob('*')):
            if p.is_file():
                z.write(p, p.relative_to(root.parent))
    with ZipFile(package) as z:
        if z.testzip():
            raise ValueError('ZIP integrity check failed.')
    subprocess.run([str(setup_tests), str(package), 'v' + VERSION], check=True)
    return package


def publish_local(package, inputs):
    """Swap verified components without deleting a folder held open by Explorer."""
    root = package.parent / APP.name
    APP.mkdir(exist_ok=True)
    if linked(APP) or any(linked(APP / name) for name in (DATA, DOCS, EXE)):
        raise ValueError('The build target must be a local folder without linked components.')
    keep_backup = False
    if (APP / DATA).exists() or (APP / DOCS).exists():
        try:
            info = metadata(APP)
            if not isinstance(info['files'], list) or not info['default_pack']:
                raise ValueError('Incomplete metadata')
        except (OSError, ValueError, TypeError, KeyError):
            keep_backup = True
        else:
            # Carry additions into the local copy only, never the verified ZIP.
            preserve(APP, root)
            for icon in Path('assets/unit-icons').glob('*'):
                if icon.is_file():
                    shutil.copy2(icon, root / DATA / icon)
    record = build_record(inputs, root)
    backup = package.parent / 'previous'
    backup.mkdir()
    moved, installed = [], []
    try:
        for src in (root / EXE, root / DATA, root / DOCS, package):
            dest = (APP.parent if src == package else APP) / src.name
            if dest.exists():
                dest.rename(backup / dest.name)
                moved.append(dest)
            src.rename(dest)
            installed.append((src, dest))
        STATE.write_text(record, encoding='utf-8')
    except OSError:
        for src, dest in reversed(installed):
            dest.rename(src)
        for dest in reversed(moved):
            (backup / dest.name).rename(dest)
        raise
    return keep_backup


def build():
    inputs = input_digest()
    APP.parent.mkdir(exist_ok=True)
    STATE.unlink(missing_ok=True)
    dist = Path(tempfile.mkdtemp(prefix='.tti-stage-', dir=APP.parent))
    try:
        package = build_package(dist)
        keep_backup = publish_local(package, inputs)
    except Exception:
        print('Build stopped. Staging files retained at', dist, flush=True)
        raise
    if keep_backup:
        print('Incomplete previous build saved at', dist / 'previous', flush=True)
    elif dist.resolve().parent == APP.parent.resolve():
        # The verified app and ZIP are already installed. Windows can still
        # hold a DLL in the previous build open while the new app starts.
        try:
            shutil.rmtree(dist)
        except OSError as exc:
            print(f'Warning: could not clean up the old build at {dist}: {exc}', flush=True)
    print('Ready to share', APP.parent / package.name, flush=True)


def run(args):
    source = args[:1] == ['--source']
    reason = 'Running from source' if source else rebuild_reason()
    if reason:
        print(reason + ('.' if source else '. Building the Configurator...'), flush=True)
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'], check=True)
        if source:
            return subprocess.call([sys.executable, 'app.py', *args[1:]])
        build()
    else:
        print('Local build is up to date.', flush=True)
    print('Starting', APP / EXE, flush=True)
    command = [str((APP / EXE).resolve()), *args]
    if args == ['--tti-package-check']:
        return subprocess.call(command)
    subprocess.Popen(command)
    return 0


def main(args):
    if args[:2] == ['--run', '--source']:
        return run(args[1:])
    import msvcrt
    APP.parent.mkdir(exist_ok=True)
    with (APP.parent / '.tti-build.lock').open('wb') as lock:
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            print('A Configurator build is already running. Let it finish before trying again.')
            return 1
        if args[:1] == ['--run']:
            return run(args[1:])
        build()
        return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
