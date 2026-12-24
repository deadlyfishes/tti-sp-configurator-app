"""Local simulator store catalogue; exact identifiers are never normalized."""
import json,re
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parent.parent
PATH = (ROOT if getattr(sys, 'frozen', False) else ROOT/'data') / 'store-catalog.json'
def load():
    catalog = json.loads(PATH.read_text(encoding='utf-8'))
    reference = ROOT / 'assets' / 'reference' / 'stores.json'
    if reference.is_file():
        names = json.loads(reference.read_text(encoding='utf-8'))
        catalog['names'] = {**names, **catalog['names']}
    return catalog
def label(value, catalog):
    if value is None:return 'Empty'
    if value=='<CLEAN>':return 'Empty (explicit CLEAN)'
    if value in catalog['names']:return catalog['names'][value]
    if re.fullmatch(r'\{[0-9a-fA-F-]{36}\}',value):return 'Unidentified simulator store '+value
    return value.strip('{}').replace('_',' ')
