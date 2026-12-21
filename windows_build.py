"""Build and package the same portable app locally and in GitHub Actions."""
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED
from tti.compatibility import VERSION
from tti.install import DATA, EXE, HELPER, stamp


def freeze(name, *args):
    subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean',
                    '--windowed', '--workpath', '.venv/pyinstaller-work', '--distpath',
                    'build', '--icon', 'assets/brand/tti.ico', '--name', name, *args], check=True)


def build():
    root = Path('build') / EXE[:-4]
    freeze(root.name, '--contents-directory', DATA, '--add-data', 'TTI-data.json;.',
           '--add-data', 'store-catalog.json;.', '--add-data', 'reference;reference',
           '--add-data', 'assets;assets', 'app.py')
    freeze(HELPER[:-4], '--onefile', 'update_helper.py')
    shutil.move(root.parent / HELPER, root / DATA / HELPER)
    shutil.copy2('README.pdf', root)
    stamp(root, VERSION)
    package = root.with_name(root.name + '-Windows.zip')
    temp = package.with_suffix('.tmp')
    with ZipFile(temp, 'w', ZIP_DEFLATED) as z:
        for p in sorted(root.rglob('*')):
            if p.is_file():
                z.write(p, p.relative_to(root.parent))
    with ZipFile(temp) as z:
        if z.testzip():
            raise ValueError('ZIP integrity check failed.')
    temp.replace(package)
    print('Ready to share', package)


if __name__ == '__main__':
    build()
