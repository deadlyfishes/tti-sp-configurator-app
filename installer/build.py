"""Build the small Windows downloader with the .NET Framework included in Windows."""
import os
from pathlib import Path
import struct
import subprocess


def small_icon(target):
    # Keep the original small icon frames without the two large bitmaps.
    data = Path('assets/brand/tti.ico').read_bytes()
    frames = []
    for n in range(struct.unpack_from('<H', data, 4)[0]):
        frame = data[6 + n*16:22 + n*16]
        length, pos = struct.unpack_from('<II', frame, 8)
        if 0 < frame[0] <= 48:
            frames.append((frame[:12], data[pos:pos+length]))
    offset = 6 + 16 * len(frames)
    header = struct.pack('<HHH', 0, 1, len(frames))
    for frame, image in frames:
        header += frame + struct.pack('<I', offset)
        offset += len(image)
    target.write_bytes(header + b''.join(image for _, image in frames))


def build_setup():
    compiler = Path(os.environ['SystemRoot'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    if not compiler.is_file():
        raise RuntimeError('Windows .NET Framework 4.x compiler not found.')
    out = Path('build')
    out.mkdir(exist_ok=True)
    work = out / '.setup-work'
    work.mkdir(exist_ok=True)
    icon = work / 'setup.ico'
    small_icon(icon)
    common = [str(compiler), '/nologo', '/optimize+', '/platform:x64', '/warn:3',
              '/resource:assets/wallpapers/FA-18.jpg,hornet.jpg',
              '/r:System.IO.Compression.dll', '/r:System.Web.Extensions.dll',
              '/r:System.Drawing.dll', '/r:System.Windows.Forms.dll', '/r:Microsoft.CSharp.dll']
    sources = [str(Path(__file__).with_name(name)) for name in
               ('Package.cs','Locations.cs','LauncherStyle.cs','Setup.cs','MissionUpdates.cs','MissionWindow.cs')]
    setup = out / 'TTI-Mission-Configurator-Launcher.exe'
    subprocess.run([*common, '/target:winexe', '/win32icon:'+str(icon), '/out:'+str(setup), *sources], check=True)
    tests = work / 'Tests.exe'
    subprocess.run([*common, '/target:exe', '/out:'+str(tests), '/main:Tests', *sources, str(Path(__file__).with_name('Tests.cs'))], check=True)
    print('Setup size:', setup.stat().st_size, 'bytes')
    return tests


if __name__ == '__main__':
    build_setup()
