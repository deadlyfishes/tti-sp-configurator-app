"""Offline browsing and opt-in roster changes. Keep metadata separate from eligibility."""
import json
import re
from functools import lru_cache
from tti.catalog import unit, unit_type
from tti.core import ROOT, fields
from tti.datapack import decorate
from tti.rosters import pool_side


@lru_cache(maxsize=1)
def availability():
    return json.loads((ROOT/'assets/reference/unit-countries.json').read_text(encoding='utf8'))


def countries(typ):
    # A mixed group must be available as a whole.
    return set.intersection(*(set(availability().get(part.strip(), ())) for part in typ.split(' / ')))


def parts(value):
    return {part.strip() for part in value.split('/') if part.strip()}


def metadata(owner, key):
    typ = unit_type(owner.model,key)
    name,role,origin,era,domain = unit(owner.model,key,owner.era_index)
    name,role,origin,era = decorate(owner.pack,typ,name,role,origin,era)
    kind = owner.unit_class(typ,role,domain,key)
    return typ,name,role,origin,era,kind


def matches(info, eras, nations, mode, kind=''):
    typ,_,_,origin,era,cls = info
    if kind and cls != kind:
        return False
    if eras and not eras.intersection(parts(era.replace('World War II','WWII').replace('WW2','WWII'))):
        return False
    if not nations:
        return True
    choices = parts(origin) if mode != 'DCS Use' else set()
    if mode != 'Origin':
        choices.update(countries(typ))
    return bool(nations & choices)


def opposition(owner, source, tables, eras, nations, mode, expand=False, force=None):
    """One entry per Red pool. No matches means keep the entire pool."""
    model = owner.model
    originals = list(fields(model.scripts[source]))
    enabled = list(fields(model.edited()[source]))
    cache = {}
    for table in tables:
        keys = [f.key for f in originals if f.kind=='pool' and f.table==table]
        if pool_side(table,keys) != 'red':
            continue
        before = {f.key for f in enabled if f.kind=='pool' and f.table==table and f.value=='true'}
        if not before:
            continue
        eligible = model.roster_candidates(source,table)
        selected = set()
        for key in eligible if expand else eligible & before:
            if key not in cache:
                cache[key] = metadata(owner,key)
            if force is not None:
                if cache[key][0] in force.types:
                    selected.add(key)
            elif matches(cache[key],eras,nations,mode):
                selected.add(key)
        yield table,before,selected


def apply_rosters(model, source, edits):
    """Apply once, restoring earlier edits if a later template fails validation."""
    from copy import deepcopy
    saved = deepcopy((model.changes,model.additions))
    try:
        for table,before,after in edits:
            if not after:
                continue
            for key in sorted(after ^ before):
                model.set_roster_unit(source,table,key,key in after)
        model.edited()
    except Exception:
        model.changes,model.additions = saved
        raise


# Only match explicit national markings in the actual aircraft's catalogue.
MARKINGS = {
    'United States': ('USAF','US Air Force','US Navy','USMC','US Army','United States','USN'),
    'United Kingdom': ('RAF','Royal Air Force','Royal Navy','United Kingdom'),
    'Soviet Union': ('USSR','Soviet'),
    'Russia': ('Russia','Russian','VVS Russia'),
    'France': ('France','French'),
    'Germany': ('Germany','German','Luftwaffe'),
    'Canada': ('Canada','Canadian','RCAF'),
    'Iran': ('Iran','Iranian','IRIAF'),
    'Israel': ('Israel','Israeli'),
    'Ukraine': ('Ukraine','Ukrainian'),
    'China': ('China','Chinese','PLAAF'),
    'Japan': ('Japan','Japanese','JASDF'),
    'Turkey': ('Turkey','Turkish','Türkiye'),
    'Poland': ('Poland','Polish'),
    'Australia': ('Australia','Australian','RAAF'),
    'Italy': ('Italy','Italian'),
    'Spain': ('Spain','Spanish'),
}


def skin_matches(skins, keys, country):
    terms = MARKINGS.get(country,(country,))
    pattern = re.compile(r'\b(?:'+'|'.join(map(re.escape,terms))+r')\b',re.I)
    for key in keys:
        if key in skins.blank:
            continue
        options = []
        for ident,title in skins.catalogue(key).items():
            text = (title+' '+ident).replace('_',' ')
            if ident.strip().casefold() not in ('','default','default livery') and pattern.search(text) and not re.search(
                    r'\b(fictional|fiction|aggressor\w*|captured|fake|what.if|demo|display|knights|falcons of russia|aeroflot|aerobatic\w*|thunderbirds?|blue angels|team|civilian)\b',text,re.I):
                options.append(ident)
        current = skins.value(key)
        if options and current not in options and not pattern.search(current.replace('_',' ')):
            def rank(ident):
                label = (ident+' '+skins.catalogue(key)[ident]).casefold().replace('_',' ')
                return (not any(word in label for word in ('standard','air force','navy','army','default')),ident.casefold())
            yield key,sorted(options,key=rank)
