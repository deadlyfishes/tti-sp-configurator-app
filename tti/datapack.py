"""Presentation-only data pack. Never contains mission values or Lua."""
import json
from pathlib import Path
from tti.core import fields
from tti.carrier_settings import DESCRIPTIONS as CARRIER_HELP, LABELS as CARRIER_LABELS
from tti import tic
from tti.catalog import unit,unit_type,player_info,player_era
from tti.player_names import PLAYER_NAMES, SHARED_NAMES
from tti.presentation import human
from tti.photos import MANIFEST,photo
from tti.custom_images import embedded_bytes,cached_photo
from tti.classification import CLASSES

COLS={'settings':('name','description'),'units':('name','role','origin','era','classification','photo')}
def empty():return {'schema':1,'settings':{},'units':{}}
def validate(data):
    if not isinstance(data,dict) or data.get('schema')!=1 or not {'schema','settings','units'}<=set(data)<= {'schema','settings','units','mission_images'}:raise ValueError('Unsupported data pack schema')
    for section,cols in COLS.items():
        if not isinstance(data[section],dict):raise ValueError('Invalid section '+section)
        for key,row in data[section].items():
            if not isinstance(key,str) or not isinstance(row,dict) or not set(row)<=set(cols) or any(not isinstance(v,str) for v in row.values()):raise ValueError('Invalid record: '+str(key))
            if section=="units" and row.get("classification","") not in ("",*CLASSES):raise ValueError("Unknown classification: "+key)
            if section=="units" and row.get("photo","").startswith("data:"):
                if embedded_bytes(row["photo"]) is None:raise ValueError("Unsupported embedded image")
    if not isinstance(data.get('mission_images',{}),dict):raise ValueError('Invalid mission images')
    for key,value in data.get('mission_images',{}).items():
        if not isinstance(key,str) or not isinstance(value,str) or embedded_bytes(value) is None:raise ValueError('Invalid mission image')
    return data
def load(path):
    data = validate(json.loads(Path(path).read_text(encoding='utf-8-sig')))
    # Earlier packs had a placeholder for the unhyphenated player ID.
    kiowa = data['units'].get('OH58D', {})
    if kiowa.get('origin') == 'Not catalogued':
        kiowa['origin'] = 'United States'
    return data
def save(path,data):Path(path).write_text(json.dumps(validate(data),indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def defaults(model,index):
    d=empty()
    for n,script in model.scripts.items():
        for f in fields(script):
            if f.kind!='pool':
                name,desc=setting(empty(),n,f.key,human(f.key),f.context)
                d['settings'][n+'::'+f.key]={'name':name,'description':desc}
    keys=set(model.database)|{f.key for script in model.scripts.values() for f in fields(script) if f.kind=="pool"}
    for key in sorted(keys):
        name,role,origin,era,domain=unit(model,key,index);typ=unit_type(model,key)
        _,entry=photo(typ,domain)
        d['units'].setdefault(typ,{'name':name,'role':role.replace(' • template unavailable',''),'origin':origin,'era':'','photo':next((k for k,v in MANIFEST.items() if v==entry),'')})
    for s in model.slots:
        name,role,origin=player_info(s);_,entry=photo(s.aircraft,'air')
        d['units'].setdefault(s.aircraft,{'name':name,'role':role,'origin':origin,'era':'','photo':next((k for k,v in MANIFEST.items() if v==entry),'')})
    return d
def merge(base,overrides):
    for section in COLS:
        for k,row in overrides[section].items():base[section].setdefault(k,{}).update(row)
    if overrides.get("mission_images"):base.setdefault("mission_images",{}).update(overrides["mission_images"])
    return base
def setting(pack,source,key,name,description):
    if key in tic.CONTROLS:
        name,description=tic.CONTROLS[key][1:3]
    elif key in CARRIER_HELP:
        name,description=CARRIER_LABELS[key],CARRIER_HELP[key]
    r=pack['settings'].get(source+'::'+key,{})
    return r.get('name',name),r.get('description',description)
def decorate(pack,typ,name,role,origin,era):
    r=pack['units'].get(typ,{})
    return r.get('name') or name,r.get('role') or role,r.get('origin') or origin,r.get('era') or era

def player_details(pack, slot, era=''):
    """Use the player label for stock data packs, retaining custom unit metadata."""
    name, role, origin = player_info(slot)
    if not pack:
        return name, role, origin, era
    typ = slot.aircraft
    label, role, origin, era = decorate(pack, typ, name, role, origin, era)
    if typ in PLAYER_NAMES and label == SHARED_NAMES.get(typ, typ):
        label = name
    return label, role, origin, era

def picture(pack,typ,domain):
    from tti.photos import ROOT
    key=pack['units'].get(typ,{}).get('photo')
    if key and key.startswith("data:"):
        p=cached_photo(key)
        if p:return p,{"custom":True}
    if key and key in MANIFEST:
        p=ROOT/MANIFEST[key]['file']
        if p.is_file():return p,MANIFEST[key]
    return photo(typ,domain)
