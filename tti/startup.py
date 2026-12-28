"""Offline DCS start cards. Only the bundled catalog supplies paths and URLs."""
from dataclasses import dataclass
import json
from pathlib import Path


@dataclass(frozen=True)
class Guide:
    key: str
    title: str
    types: tuple[str, ...]
    checks: tuple[str, ...]
    sources: tuple[tuple[str, str], ...]
    local: tuple[str, ...] = ()
    reference_only: bool = False

    @property
    def page(self):
        return f'KNEEBOARD/IMAGES/INTEL_RADIO_FREQ_SP_3_START_{self.key.upper()}.jpg'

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
    return {key: Guide(key, row['title'], tuple(row['types']), tuple(row['checks']),
                       tuple(map(tuple, row['sources'])), tuple(row.get('local', ())),
                       row.get('reference_only', False))
            for key, row in data.items()}


GUIDES = _catalog()


def existing_guides(names):
    paths = {name.replace('\\','/').casefold() for name in names}
    return tuple(key for key, guide in GUIDES.items() if guide.page.casefold() in paths)
