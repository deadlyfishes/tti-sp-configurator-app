"""Windows CI. Use an isolated copy, real helper, real GUI and local test ZIPs only."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile, ZIP_DEFLATED

from tti.compatibility import VERSION
from tti.install import DATA, EXE, HELPER, PREFIX, STAMP, metadata, sha, extract, preserve, swap


def await_file(path, timeout=70):
    end = time.monotonic() + timeout
    while not path.exists():
        if time.monotonic() > end:
            error = path.parent / 'error'
            raise TimeoutError(error.read_text() if error.exists() else str(path))
        time.sleep(.15)


def test_reserved_name():
    # Exercise the frozen helper, which runs its own bundled Python runtime.
    build = Path('build') / EXE[:-4]
    with tempfile.TemporaryDirectory(prefix='TTI path test ') as temp:
        root = Path(temp)
        (root / DATA).mkdir()
        for name in (EXE, DATA + '/' + HELPER, DATA + '/' + STAMP):
            shutil.copy2(build / name, root / name)
        work = Path(tempfile.mkdtemp(dir=root, prefix=PREFIX))
        shutil.copy2(root / DATA / HELPER, work / HELPER)
        archive = work / 'update.zip'
        with ZipFile(archive, 'w') as z:
            # A flat package is identified by the top-level executable.
            z.writestr(EXE, b'MZfixture')
            z.writestr(DATA + '/valid.txt', 'ok')
            z.writestr(DATA + '/NUL.txt', 'invalid')
        result = subprocess.run([str(work / HELPER), '0', '999.0', sha(archive)],
                                cwd=work, timeout=60)
        assert result.returncode == 1
        error = (work / 'error').read_text(encoding='utf-8')
        assert error == 'Unsafe path in the update ZIP.', error
        assert (work / 'new' / DATA / 'valid.txt').read_text() == 'ok'
        assert not (work / 'prepared').exists()
    print('Packaged helper accepted a normal path and blocked a reserved device name.')


def test_build(damaged):
    build = Path('build') / EXE[:-4]
    with tempfile.TemporaryDirectory(prefix='TTI test ') as temp:
        root = Path(temp) / 'Test app'
        shutil.copytree(build, root)
        work = Path(tempfile.mkdtemp(dir=root, prefix=PREFIX))
        archive = work / 'update.zip'
        pack = root / DATA / 'TTI-data.json'
        pack.write_bytes(pack.read_bytes() + b'\n')
        pack_hash = sha(pack)
        # Test a future release with an executable Windows cannot start.
        if damaged:
            import json
            future = '999.0'
            with ZipFile(archive, 'w', ZIP_DEFLATED) as z:
                for f in build.rglob('*'):
                    if f.is_file() and f.name not in (EXE, STAMP):
                        z.write(f, f.relative_to(build))
                z.writestr(EXE, b'MZbroken')
                z.writestr(DATA + '/' + STAMP, json.dumps(dict(metadata(build), version=future)))
            shutil.copy2(root / DATA / HELPER, work / HELPER)
            parent = subprocess.Popen([sys.executable, '-c', 'import time;time.sleep(90)'])
            helper = subprocess.Popen([str(work / HELPER), str(parent.pid), future, sha(archive)], cwd=work)
            try:
                await_file(work / 'prepared')
                (work / 'proceed').touch()
            finally:
                parent.terminate()
                parent.wait(10)
            assert helper.wait(90) == 1 and (work / 'error').exists()
            await_file(work / 'restored')
        else:
            shutil.copy2(build.with_name(build.name + '-Windows.zip'), archive)
            shutil.copy2(root / DATA / HELPER, work / HELPER)
            (work / 'proceed').touch()
            extract(archive, work / 'new', VERSION, sha(archive))
            preserve(root, work / 'new')
            swap(root, work, VERSION)
            assert (work / 'ready').read_text() == VERSION
        pid = int((work / 'started').read_text())
        try:
            assert sha(root / EXE) == sha(build / EXE)
            assert sha(pack) == pack_hash
        finally:
            subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'], check=True)
            time.sleep(1)


if __name__ == '__main__':
    app = Path('build') / EXE[:-4] / EXE
    subprocess.run([str(app), '--tti-package-check'], check=True, timeout=60)
    print('Packaged image decoders, Qt and Python TLS support and window rendering passed.')
    test_reserved_name()
    test_build(False)
    test_build(True)
    print('Packaged startup, user data, failed installation and rollback passed.')
