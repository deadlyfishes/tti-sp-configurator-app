"""On-demand, read-only TTI SP mission checks. No mission data goes online."""
from dataclasses import dataclass, field
from html.parser import HTMLParser
import os
from pathlib import Path
import re
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zipfile import BadZipFile, ZipFile
from zlib import error as ZipError

from tti.compatibility import SETTINGS, VERSION, inspect, version_key
from tti.install import linked

CHANGELOG = 'https://throughtheinferno.com/tti-sp-changelog/'
MAX_PAGE = 2 * 1024**2
MAX_SETTINGS = 1024**2
PREFIX = 'l10n/DEFAULT/'


class _Headings(HTMLParser):
    """Use only the first TTI SP heading. Ignore historical references in body copy."""
    heading = None
    title = None

    def handle_starttag(self, tag, attrs):
        if self.title is None and tag in ('h1', 'h2', 'h3', 'h4'):
            self.heading = []

    def handle_data(self, data):
        if self.heading is not None:
            self.heading.append(data)

    def handle_endtag(self, tag):
        if self.heading is not None and tag in ('h1', 'h2', 'h3', 'h4'):
            title = ''.join(self.heading).strip()
            if re.match(r'TTI\s+SP\b', title, re.I):
                self.title = title
            self.heading = None


def published(html):
    headings = _Headings()
    headings.feed(html)
    title = headings.title or ''
    match = re.match(r'TTI\s+SP\s+v([\da-z.]+)(?=$|[\s|:–—-])', title, re.I)
    if not match or re.search(r'\b(test|beta|preview|draft|unreleased|rc\d*)\b', title, re.I):
        return None
    try:
        version_key(match[1])
    except ValueError:
        return None
    return match[1]


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def latest():
    request = Request(CHANGELOG, headers={'User-Agent': 'TTI-Mission-Configurator/' + VERSION})
    # A redirect to a different page cannot confirm a release.
    with build_opener(_NoRedirect()).open(request, timeout=10) as response:
        raw = response.read(MAX_PAGE + 1)
        if response.status == 200 and len(raw) <= MAX_PAGE:
            return published(raw.decode('utf-8', errors='replace'))


def defaults():
    root = Path.home() / 'Saved Games'
    if os.name == 'nt':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r'Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders') as k:
                value = winreg.QueryValueEx(k, '{4C5C32FF-BB9D-43b0-B5B4-2D72E54EAAA4}')[0]
                resolved = Path(os.path.expandvars(value))
                if resolved.is_absolute():
                    root = resolved
        except OSError:
            pass
    return tuple(root / profile / 'Missions' for profile in ('DCS', 'DCS.openbeta'))


@dataclass(frozen=True)
class Local:
    path: Path
    version: str = ''
    note: str = ''

    def status(self, remote):
        if self.note:
            return self.note
        if not remote:
            return 'Website unavailable'
        here, there = version_key(self.version), version_key(remote)
        return 'Update available' if here < there else 'Up to date' if here == there else 'Newer than website'


def label(path, info):
    if info.version:
        return Local(path, info.version, f'Test build {info.revision}' if info.status == 'TEST' else '')
    if info.state == 'Invalid metadata':
        return Local(path, note='Unverified label')
    # Some older TTI missions only have a version in their filename.
    hint = re.search(r'\bv(\d+\.\d+(?:\.\d+)?[a-z]?)(?=$|[\s_-])', path.stem, re.I)
    return Local(path, hint[1], 'Filename only') if hint else Local(path, note='No version label')


def read_mission(path):
    with ZipFile(path) as archive:
        names = archive.namelist()
        known = PREFIX + 'TTI_DatabaseSpawning_Blue_Air_SP.lua' in names
        key = PREFIX + SETTINGS
        source = ''
        if key in names:
            if names.count(key) != 1 or archive.getinfo(key).file_size > MAX_SETTINGS:
                raise BadZipFile('Invalid settings entry')
            source = archive.read(key).decode('utf-8-sig', errors='replace')
        if known or 'tti_mission_version' in source:
            return label(path, inspect(source))


@dataclass
class Report:
    items: list = field(default_factory=list)
    skipped: int = 0
    folders: int = 0

    @property
    def newest(self):
        return max((item.version for item in self.items if not item.note), key=version_key, default='')


def scan(roots, stop, opened=None):
    report = Report()
    opened_path = None
    if opened:
        report.items.append(opened)
        # Match the resolved scan root even for Windows short names or a relative path.
        try:
            opened_path = opened.path.resolve()
        except (OSError, RuntimeError):
            opened_path = opened.path

    def skipped(_):
        report.skipped += 1

    for root in roots:
        if not root.is_dir():
            continue
        report.folders += 1
        for folder, dirs, files in os.walk(root.resolve(), onerror=skipped):
            if stop.is_set():
                return report
            base = Path(folder)
            dirs[:] = [d for d in dirs if not linked(base / d)]
            for name in files:
                if stop.is_set():
                    return report
                if not name.lower().endswith('.miz'):
                    continue
                path = base / name
                if path == opened_path:
                    continue
                try:
                    if not linked(path) and (item := read_mission(path)):
                        report.items.append(item)
                except (BadZipFile, ZipError, OSError, EOFError, RuntimeError, ValueError):
                    report.skipped += 1
    report.items.sort(key=lambda m: (m != opened, m.path.name.casefold()))
    return report
