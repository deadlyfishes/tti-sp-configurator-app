"""Offline DCS start cards. Only the bundled catalog supplies paths and URLs."""
from dataclasses import dataclass
import json
from pathlib import Path

ORIGIN = 'TTI quick start guides are shorthand versions of official DCS and module developer documentation only.'
MAX_PAGES = 3


@dataclass(frozen=True)
class StartPage:
    phase: str
    steps: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class Guide:
    key: str
    title: str
    types: tuple[str, ...]
    pages: tuple[StartPage, ...]
    sources: tuple[tuple[str, str], ...]
    local: tuple[str, ...] = ()
    reference_only: bool = False
    manual: str = ''

    @property
    def manual_label(self):
        if not self.local:
            return self.manual
        pages = self.local[1]
        return 'DCS manual · ' + ('pp. ' if '–' in pages else 'p. ') + pages

    def filename(self, index):
        # Keep the original single-sheet name so old exports upgrade in place.
        # A dot keeps the F-14B pages together ahead of F-14BU in filename order.
        suffix = f'.p{index+1:02}' if index else ''
        return f'KNEEBOARD/IMAGES/INTEL_RADIO_FREQ_SP_3_START_{self.key.upper()}{suffix}.jpg'

    def installed_manual(self, folder):
        if not self.local or not folder:
            return None
        from tti.dcs import executable
        exe = executable(folder)
        if not exe:
            return None
        root = exe.parent
        if root.name.lower() in ('bin', 'bin-mt'):
            root = root.parent
        pdf = root/'Mods'/'aircraft'/self.local[0]
        return pdf if pdf.is_file() else None


def _catalog():
    path = Path(__file__).resolve().parent.parent/'assets'/'kneeboard'/'startup.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    guides = {}
    for key, row in data.items():
        pages = tuple(StartPage(page['phase'], tuple(map(tuple, page['steps'])))
                      for page in row['pages'])
        if not 1 <= len(pages) <= MAX_PAGES or any(not 1 <= len(p.steps) <= 10 for p in pages):
            raise ValueError(f'Invalid start guide layout for {key}')
        guides[key] = Guide(key, row['title'], tuple(row['types']), pages,
                            tuple(map(tuple, row['sources'])), tuple(row.get('local', ())),
                            row.get('reference_only', False), row.get('manual',''))
    return guides


GUIDES = _catalog()
START_PAGES = {g.filename(i): (g, i) for g in GUIDES.values() for i in range(len(g.pages))}


def existing_guides(names):
    paths = {name.replace('\\','/').casefold() for name in names}
    return tuple(key for key, guide in GUIDES.items()
                 if any(guide.filename(i).casefold() in paths for i in range(len(guide.pages))))
