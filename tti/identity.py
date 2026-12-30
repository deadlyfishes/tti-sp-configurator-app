"""Read mission identity without executing Lua or extracting archive paths."""
import re, zipfile, pathlib
from tti.core import ROOT, STR, fields, unquote, quote
ERAS={'modern':'Modern','cold_war':'Cold War','korean_war':'Korean War','ww2':'WW2'}
def era_field(model):
    return next((n,f) for n,s in model.scripts.items() if 'mission_era' in s
                for f in fields(s) if f.key=='mission_era')
def current_era(model):
    n,f=era_field(model)
    return unquote(model.changes.get(n,{}).get(f.line,f.value))


def tag_sortie(data, archive, replacements, era):
    """Update the displayed DCS sortie title, leaving the localization key intact."""
    mission = data.decode('utf-8')
    sortie = re.search(r'(?m)^[ \t]*\["sortie"\]\s*=\s*('+STR+r')', mission)
    if not sortie or era not in ERAS:
        return data

    def tagged(text, match):
        title = unquote(match[1]).rstrip()
        if not title:
            return text
        title = re.sub(r'(?:\s*-\s*\[(?:MODERN|COLD WAR|KOREAN WAR|WW2|WWII)\])+$', '', title, flags=re.I)
        return text[:match.start(1)] + quote(f'{title} - [{ERAS[era].upper()}]') + text[match.end(1):]

    key = unquote(sortie[1])
    if not key.startswith('DictKey_'):
        return tagged(mission, sortie).encode('utf-8')
    pattern = re.compile(r'(?m)^[ \t]*\['+re.escape(sortie[1])+r'\]\s*=\s*('+STR+r')')
    for path in archive.namelist():
        if re.fullmatch(r'l10n/[^/]+/dictionary', path):
            text = archive.read(path).decode('utf-8')
            if match := pattern.search(text):
                replacements[path] = tagged(text, match).encode('utf-8')
    return data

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
