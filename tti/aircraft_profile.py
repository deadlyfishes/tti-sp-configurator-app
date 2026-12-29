"""Portable aircraft options keyed by DCS table paths, never MIZ offsets or slot IDs."""
import json
from pathlib import Path


def kind(option):
    if option.raw.startswith('"'):
        return 'text'
    return 'boolean' if option.raw in ('true','false') else 'number'


def profile(aircraft, options, values, edited_only=False):
    fields=[]
    for o,value in zip(options,values,strict=True):
        if edited_only and value==o.value():
            continue
        o.encode(value)
        fields.append(dict(path=list(o.path),kind=kind(o),value=value))
    return dict(format='tti-aircraft',version=1,aircraft=aircraft,fields=fields)


def differences(filename,aircraft,options,values):
    with Path(filename).open('rb') as stream:
        data=stream.read(1048577)
    if len(data)>1048576:
        raise ValueError('Aircraft profiles must be under 1 MB.')
    doc=json.loads(data.decode('utf-8-sig'))
    if not isinstance(doc,dict) or doc.get('format')!='tti-aircraft' or doc.get('version')!=1:
        raise ValueError('Choose a JSON file created with Save Aircraft Profile.')
    if doc.get('aircraft')!=aircraft:
        raise ValueError(f"This profile is for {doc.get('aircraft')}. Select that aircraft type instead of {aircraft}.")
    if not isinstance(doc.get('fields'),list):
        raise ValueError('Missing aircraft fields.')
    index={o.path:i for i,o in enumerate(options)}
    seen=set()
    changes=[]
    skipped=[]
    for field in doc['fields']:
        if (not isinstance(field,dict) or not isinstance(field.get('path'),list)
                or not all(isinstance(k,str) for k in field['path'])
                or not isinstance(field.get('value'),str)):
            raise ValueError('Invalid aircraft field.')
        path=tuple(field['path'])
        if path in seen:
            raise ValueError('Duplicate aircraft field.')
        seen.add(path)
        i=index.get(path)
        if i is None or field.get('kind')!=kind(options[i]):
            skipped.append(' / '.join(path))
            continue
        o=options[i]
        value=field['value']
        try:
            value.encode('utf8')
            if len(value)>32767:
                raise ValueError()
            value=o.choice_code(value)
            o.encode(value)
        except ValueError:
            skipped.append(o.section+' / '+o.name)
            continue
        if value!=values[i]:
            changes.append((i,value))
    return changes,skipped


def preselect(o):
    # Preserve mission-specific identifiers and activation settings unless requested.
    return (o.section not in ('Callsign','Datalink','Flight')
            and o.key not in ('onboard_num','STN_L16','SADL_TN','parking_landing')
            and 'callsign' not in o.key.lower())
