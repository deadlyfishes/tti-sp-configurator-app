"""Repack a tested portable build for clients through v0.20f with the old layout."""
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from tti.install import DATA, EXE, STAMP
from tti.manuals import DOCS, MANUALS


def package(source, target):
    with ZipFile(source) as src, ZipFile(target, 'x', ZIP_DEFLATED, compresslevel=6) as dest:
        prefix = '' if EXE in src.namelist() else EXE[:-4] + '/'
        manifest = DATA + '/' + STAMP
        info = json.loads(src.read(prefix+manifest))
        manuals = {DOCS+'/'+name for name in MANUALS}
        for entry in src.infolist():
            if not entry.filename.startswith(prefix):
                raise ValueError('Unexpected ZIP layout')
            name = entry.filename[len(prefix):]
            if entry.is_dir() or name == manifest:
                continue
            if name in manuals:
                manuals.remove(name)
                if name == DOCS+'/'+MANUALS[0]:
                    name = 'README.pdf'
                else:
                    info['files'].append(name)
                    name = DATA+'/'+name
            dest.writestr(name,src.read(entry))
        if manuals:
            raise ValueError('Missing documents')
        dest.writestr(manifest,json.dumps(info,indent=2))
    with ZipFile(target) as final:
        if final.testzip():
            raise ValueError('Damaged compatibility archive')


if __name__ == '__main__':
    import sys
    package(Path(sys.argv[1]),Path(sys.argv[2]))
