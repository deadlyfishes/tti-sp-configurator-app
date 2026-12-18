"""Read mission identity without executing Lua or extracting archive paths."""
import re, zipfile, pathlib
from tti.core import ROOT,fields,unquote
ERAS={'modern':'Modern','cold_war':'Cold War','korean_war':'Korean War','ww2':'WW2'}
def era_field(model):
    return next((n,f) for n,s in model.scripts.items() for f in fields(s) if f.key=='mission_era')
def current_era(model):
    n,f=era_field(model)
    return unquote(model.changes.get(n,{}).get(f.line,f.value))
def identity(model):
    stem=model.path.stem
    v=re.search(r'(?i)(?<!\w)v(\d+(?:\.\d+)+(?:[a-z])?)(?=$|[^a-z0-9])',stem)
    t=re.search(r'(?m)^\s*\["theatre"\]\s*=\s*"([^"]+)"',model.m)
    return (stem[:v.start()].strip(' -_') if v else stem, 'v'+v[1] if v else 'Unknown',t[1] if t else 'Unknown')
def briefing(model):
    keys=[]
    for match in re.finditer(r'\["pictureFileName[BNR]"\]\s*=\s*\{([^}]+)\}',model.m):
        keys.extend(re.findall(r'"([^"]+)"',match[1]))
    with zipfile.ZipFile(model.path) as z:
        for resource in sorted((n for n in z.namelist() if n.endswith('/mapResource')),key=lambda n:('DEFAULT' not in n,n)):
            mapping=dict(re.findall(r'\["([^"]+)"\]\s*=\s*"([^"]+)"',z.read(resource).decode('utf-8',errors='replace')))
            for key in keys:
                name=resource.rsplit('/',1)[0]+'/'+mapping.get(key,key)
                if name in z.namelist() and name.lower().endswith(('.png','.jpg','.jpeg','.bmp','.webp')) and z.getinfo(name).file_size<=12_000_000:
                    return z.read(name),name
    return None,None
def fallback(terrain):
    path=ROOT/'assets'/'terrain'/(''.join(c for c in terrain.lower() if c.isalnum())+'.svg')
    return path if path.exists() else ROOT/'assets'/'terrain'/'generic.svg'
