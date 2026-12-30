"""Inspect mod data without executing it. Installation is a separate, explicit copy."""
from contextlib import nullcontext
from dataclasses import dataclass, field
import os
from pathlib import Path
import re
import shutil
import stat
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from tti.install import linked, safe_parts
from tti.mod_aircraft import TYPE, payloads

MAX_BYTES = 16 * 1024**3
MAX_ENTRIES = 75000
CHUNK = 1024**2


@dataclass
class Package:
    source: Path
    presets: dict = field(default_factory=dict)
    defaults: dict = field(default_factory=dict)
    module: str = ''
    folder: str = ''
    root: tuple = ()
    size: int = 0
    files: tuple = ()


def check_path(name):
    try:
        return tuple(safe_parts(name))
    except ValueError:
        raise ValueError('The mod contains an unsafe file or folder name.') from None


def members(path, archive):
    """Return data files with a snapshot of their sizes and CRCs or timestamps."""
    if archive:
        if len(archive.infolist()) > MAX_ENTRIES:
            raise ValueError('Too many entries in this mod.')
        for item in archive.infolist():
            parts = check_path(item.orig_filename)
            if (item.flag_bits & 1 or item.external_attr & 0x400 or
                    stat.S_IFMT(item.external_attr >> 16) not in (0, stat.S_IFREG, stat.S_IFDIR)):
                raise ValueError('Encrypted files and links are unsupported.')
            if not item.is_dir():
                yield parts, item.file_size, item.CRC
    else:
        def failed(error):
            raise error

        for parent, dirs, files in os.walk(path, onerror=failed):
            here = Path(parent)
            for name in dirs + files:
                if linked(here / name):
                    raise ValueError('Choose the original mod folder without links or junctions.')
            for name in files:
                file = here / name
                info = file.stat()
                if not stat.S_ISREG(info.st_mode):
                    raise ValueError('Only ordinary files can be installed.')
                yield check_path(file.relative_to(path).as_posix()), info.st_size, info.st_mtime_ns


def listing(path, archive):
    seen, result, size = set(), [], 0
    for parts, length, stamp in members(path, archive):
        name = '/'.join(parts).casefold()
        if name in seen:
            raise ValueError('There are duplicate file names in this package.')
        seen.add(name)
        size += length
        if size > MAX_BYTES or len(result) >= MAX_ENTRIES:
            raise ValueError('Select one mod folder with at most 75,000 files and 16 GB of data.')
        result.append((parts, length, stamp))
    return tuple(result)


def open_member(path, archive, parts):
    if archive:
        return archive.open('/'.join(parts))
    file = path.joinpath(*parts)
    if not file.resolve().is_relative_to(path.resolve()) or linked(file):
        raise ValueError('The source folder changed. Select it again.')
    return file.open('rb')


def declarations(text):
    # Only literal declarations. In particular, never load entry.lua in a Lua interpreter.
    text = re.sub(r'--\[\[.*?\]\]|--[^\n]*', '', text, flags=re.S)
    ids = dict(re.findall(r'''^\s*(?:local\s+)?(\w+)\s*=\s*["']([^"'\r\n]+)["']''', text, re.M))
    def names(fn):
        for literal, var in re.findall(r'''\b''' + fn + r'''\s*\(\s*(?:["']([^"'\r\n]+)["']|(\w+))\s*,''', text):
            value = literal or ids.get(var, '')
            if TYPE.fullmatch(value):
                yield value
    return next(names('declare_plugin'), ''), list(dict.fromkeys(names('make_flyable')))


def definition_defaults(text):
    text = re.sub(r'--\[\[.*?\]\]|--[^\n]*', '', text, flags=re.S)
    result = {}
    fuel = re.search(r'\bM_fuel_max\s*=\s*(\d{1,6}(?:\.\d+)?)\s*(\*\s*POUNDS_TO_KG)?\s*[,;}]', text)
    if fuel:
        kg = int(float(fuel[1]) * (0.45359237 if fuel[2] else 1))
        if 1 <= kg <= 250000:
            result['fuel'] = kg
    for key in ('chaff', 'flare'):
        count = re.search(r'\b'+key+r'\s*=\s*\{\s*default\s*=\s*(\d{1,4})\s*[,;}]', text)
        if count:
            result[key] = int(count[1])
    return result


def inspect_package(source):
    path = Path(source)
    if linked(path):
        raise ValueError('Choose the original mod folder or ZIP.')
    package = Package(path)
    if path.is_file() and path.suffix.lower() == '.lua':
        if path.stat().st_size > CHUNK:
            raise ValueError('Select a single DCS UnitPayloads file.')
        typ, presets = payloads(path.read_text(encoding='utf-8-sig'))
        package.presets[typ] = presets
        return package
    if not path.is_dir() and path.suffix.lower() != '.zip':
        raise ValueError('Select an aircraft ZIP, a mod folder or a UnitPayloads file.')
    with (nullcontext(None) if path.is_dir() else ZipFile(path)) as archive:
        package.files = listing(path, archive)
        roots = [p[:-1] for p, _, _ in package.files if p[-1].lower() == 'entry.lua']
        if len(roots) > 1:
            raise ValueError('Multiple plugins found. Extract the ZIP and choose one aircraft folder.')
        root = package.root = roots[0] if roots else ()
        files = {}
        for parts, size, _ in package.files:
            if parts[:len(root)] != root:
                continue
            package.size += size
            rel = parts[len(root):]
            if parts[-1].lower().endswith('.lua') and size <= CHUNK:
                files['/'.join(rel).casefold()] = parts

        total = 0
        def read(key):
            nonlocal total
            if key not in files:
                return ''
            with open_member(path, archive, files[key]) as stream:
                raw = stream.read(CHUNK + 1)
            total += len(raw)
            if total > 12 * CHUNK:
                raise ValueError('Too many aircraft definitions. Select one aircraft folder.')
            return raw.decode('utf-8-sig', errors='replace')

        entry = read('entry.lua')
        package.module, types = declarations(entry)
        package.presets = {typ: {} for typ in types}
        for key in files:
            if not (key.startswith('unitpayloads/') or '/unitpayloads/' in key
                    or (path.name.lower() == 'unitpayloads' and '/' not in key)):
                continue
            text = read(key)
            try:
                typ, choices = payloads(text)
            except (IndexError, KeyError, ValueError):
                continue
            package.presets.setdefault(typ, {}).update(choices)
        if not package.presets:
            raise ValueError('No readable aircraft type found in entry.lua or UnitPayloads.')
        for typ in package.presets:
            package.defaults[typ] = definition_defaults(read(typ.casefold()+'.lua'))
        if roots and entry and re.search(r'\bdeclare_plugin\s*\(', entry):
            folder = root[-1] if root else path.name if path.is_dir() else package.module
            if folder and len(check_path(folder)) == 1:
                package.folder = folder
    return package


def destination(package, profile):
    """Only allow a new, direct child of a DCS profile's Mods/aircraft."""
    # DCS profiles can live on a secondary drive via a Saved Games junction.
    # Preview and install against its resolved folder, never a linked child.
    profile = Path(profile).resolve()
    if (not profile.is_dir() or (profile/'bin'/'DCS.exe').exists()
            or not ((profile/'Config').is_dir() or (profile/'Missions').is_dir())):
        raise ValueError('Choose your DCS profile inside Saved Games, containing Config or Missions.')
    if not package.folder or len(check_path(package.folder)) != 1:
        raise ValueError('Installation needs an aircraft folder with entry.lua.')
    parent = profile/'Mods'/'aircraft'
    target = parent/package.folder
    if any(linked(p) for p in (profile/'Mods', parent, target)):
        raise ValueError('The Mods or aircraft folder is linked. Install this mod manually.')
    if target.exists():
        raise FileExistsError(f'{target} already exists. Use that folder or update it manually.')
    if package.source.is_dir() and profile.resolve().is_relative_to(package.source.resolve()):
        raise ValueError('Choose only the extracted aircraft folder as the source.')
    return target


def install(package, profile, progress=None):
    profile = Path(profile).resolve()
    target = destination(package, profile)
    path = package.source
    if linked(path):
        raise ValueError('Select the original package again.')
    if shutil.disk_usage(profile).free < package.size:
        raise ValueError('Not enough free space in Saved Games.')
    done = 0
    with (nullcontext(None) if path.is_dir() else ZipFile(path)) as archive:
        if listing(path, archive) != package.files:
            raise ValueError('The source has changed. Select the mod again.')
        with TemporaryDirectory(prefix='.tti-aircraft-', dir=profile) as temp:
            stage = Path(temp)/'aircraft'
            for parts, size, _ in package.files:
                if parts[:len(package.root)] != package.root:
                    continue
                out = stage.joinpath(*parts[len(package.root):])
                out.parent.mkdir(parents=True, exist_ok=True)
                with open_member(path, archive, parts) as src, out.open('xb') as dst:
                    copied = 0
                    while chunk := src.read(CHUNK):
                        copied += len(chunk)
                        if copied > size:
                            raise ValueError('A mod file changed size during installation.')
                        dst.write(chunk)
                        done += len(chunk)
                        if progress:
                            progress(done, package.size)
                    if copied != size:
                        raise ValueError('Incomplete mod file. Select the package again.')
            if not (stage/'entry.lua').is_file():
                raise ValueError('The staged mod is missing entry.lua.')
            destination(package, profile)
            target.parent.mkdir(parents=True, exist_ok=True)
            stage.rename(target)  # Windows refuses to replace an existing directory.
    return target
