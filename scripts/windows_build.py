"""Build and package the same portable app locally and in GitHub Actions."""
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED
from installer.build import build_setup
from tti.compatibility import VERSION
from tti.install import DATA, EXE, HELPER, stamp


def freeze(name, *args):
    subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean',
                    '--windowed', '--workpath', '.venv/pyinstaller-work', '--distpath',
                    'build', '--icon', 'assets/brand/tti.ico', '--name', name, *args], check=True)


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


def build():
    setup_tests = build_setup()
    root = Path('build') / EXE[:-4]
    freeze(root.name, '--contents-directory', DATA, '--add-data', 'data/TTI-data.json;.',
           '--add-data', 'data/store-catalog.json;.', '--add-data', 'reference;reference',
           '--add-data', 'assets;assets', 'app.py')
    # Version comparison alone is needed in the updater. Do not bundle the GUI twice.
    freeze(HELPER[:-4], '--onefile', '--exclude-module', 'tti.core', '--exclude-module', 'PySide6', '--paths', '.', 'scripts/update_helper.py')
    shutil.move(root.parent / HELPER, root / DATA / HELPER)
    from tti.manuals import DOCS, MANUALS
    (root / DOCS).mkdir()
    for name in MANUALS:
        shutil.copy2(Path(DOCS) / name, root / DOCS)
    trim_runtime(root / DATA)
    stamp(root, VERSION)
    package = root.with_name(root.name + '-Windows.zip')
    temp = package.with_suffix('.tmp')
    with ZipFile(temp, 'w', ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(root.rglob('*')):
            if p.is_file():
                z.write(p, p.relative_to(root.parent))
    with ZipFile(temp) as z:
        if z.testzip():
            raise ValueError('ZIP integrity check failed.')
    temp.replace(package)
    subprocess.run([str(setup_tests), str(package), 'v' + VERSION], check=True)
    print('Ready to share', package, package.stat().st_size, 'bytes')


if __name__ == '__main__':
    build()
