"""Shared names and paths for offline PDFs and the Windows package."""
import sys
from pathlib import Path

DOCS = 'Documentation'
MANUALS = ('Quick Start Guide.pdf', 'TTI-SP-Mission-Features-Guide.pdf', 'Setup and Configuration Guide.pdf')


def document(name):
    if name not in MANUALS:
        raise ValueError('Unknown manual')
    root = Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent.parent
    path = root / DOCS / name
    if path.is_file():
        return path
    # Earlier updaters accept only the original three top-level entries.
    return root / ('README.pdf' if name == MANUALS[0] else 'tti_configurator_data/Documentation/' + name)
