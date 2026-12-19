"""Locate the active TTI Lua resources. Never execute code from a MIZ."""
import re
from pathlib import PureWindowsPath
from tti.core import fields, unquote, edit_script, quote

PREFIX = 'l10n/DEFAULT/'
SELECTOR = 'Mission Settings Load Setting.lua'
LOADER = 'Load from Saved Games.lua'
SETTING = 'mission_settings_load_from'
FOLDER = 'TTI SP Mission Settings'
MODES = ('missioneditor', 'savedgamesfolder')


def selector(text):
    hits = [f for f in fields(text) if f.key == SETTING]
    if len(hits) != 1 or unquote(hits[0].value) not in MODES:
        raise ValueError('Missing or unsupported TTI settings source')
    return hits[0]


def switch(text, saved):
    return edit_script(text, {selector(text).line: quote(MODES[int(saved)])})


class SettingsSource:
    def __init__(self, archive, mission, names, tokens):
        self.paths = {}
        self.boms = set()
        self.folder = FOLDER
        self.manual = ''
        self.issue = ''
        resources = PREFIX + 'mapResource'
        mapping = archive.read(resources).decode('utf-8-sig') if resources in archive.namelist() else ''
        required = set(names.values()) | {LOADER, SELECTOR}
        used = set(re.findall(r"ResKey_Action_[0-9]+", mission))
        keys = {name:key for key,name in re.findall(r'\["([^"]+)"\]\s*=\s*"([^"]+)"', mapping)
                if name in required and key in used}

        def read(name):
            path = PREFIX + name
            if name not in keys or path not in archive.namelist():
                raise ValueError('Missing TTI script or trigger reference: '+name)
            data = archive.read(path)
            if data.startswith(b'\xef\xbb\xbf'):
                self.boms.add(name)
            return data.decode('utf-8-sig')

        self.scripts = {}
        for anchor,name in names.items():
            hits = tokens.get(anchor, [])
            if hits:
                if len(hits)!=2 or hits[0][2]!=hits[1][2]:
                    raise ValueError('Inconsistent trigger copies: '+name)
                self.scripts[name] = hits[0][2]
            else:
                self.scripts[name] = read(name)
                self.paths[name] = PREFIX+name

        hits = tokens.get(SETTING, [])
        if hits:
            if len(hits)!=2 or hits[0][2]!=hits[1][2]:
                raise ValueError('Inconsistent TTI settings source triggers')
            self.source = hits[0][2]
        else:
            self.source = read(SELECTOR)
            self.paths[SELECTOR] = PREFIX+SELECTOR
        self.original = unquote(selector(self.source).value) == MODES[1]
        try:
            loader = read(LOADER)
            values = {f.key:unquote(f.value) if f.kind=='string' else f.value for f in fields(loader)}
            folder = values.get('tti_dir','')
            if (not folder or PureWindowsPath(folder).name != folder or folder in ('.','..')
                    or any(c in folder for c in ':<>|?*"') or folder.endswith((' ','.'))):
                raise ValueError('Unsupported TTI settings folder in '+LOADER)
            self.folder = folder
            if values.get('enable_tti_dir_manual') == 'true':
                self.manual = values.get('tti_dir_manual','')
                if not self.manual:
                    raise ValueError('Missing manual directory in '+LOADER)
            files = re.search(r'local\s+filenames\s*=\s*\{([^}]*)\}',loader,re.S)
            if not files or set(re.findall(r'"([^"]+\.lua)"',files[1])) != set(self.scripts):
                raise ValueError('The Saved Games loader expects a different set of Lua files.')
        except ValueError as exc:
            self.issue = str(exc)

    @property
    def directory(self):
        return str(PureWindowsPath(self.manual or r'%USERPROFILE%\Saved Games\DCS') / self.folder)

    def replacements(self, edited, saved):
        for name,path in self.paths.items():
            original = self.source if name==SELECTOR else self.scripts[name]
            current = switch(original,saved) if name==SELECTOR else edited[name]
            if current != original:
                yield path,current.encode('utf-8-sig' if name in self.boms else 'utf-8')
