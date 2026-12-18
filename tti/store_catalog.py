"""Local simulator store catalogue; exact identifiers are never normalized."""
import json,re
from pathlib import Path
PATH=Path(__file__).resolve().parent.parent/'store-catalog.json'
def load():
    return json.loads(PATH.read_text(encoding='utf-8'))
def label(value, catalog):
    if value is None:return 'Empty'
    if value=='<CLEAN>':return 'Empty (explicit CLEAN)'
    if value in catalog['names']:return catalog['names'][value]
    if re.fullmatch(r'\{[0-9a-fA-F-]{36}\}',value):return 'Unidentified simulator store '+value
    return value.strip('{}').replace('_',' ')
