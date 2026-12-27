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


def apply_rosters(model, source, edits, liveries=()):
    """Apply once, restoring earlier edits if a later template fails validation."""
    from copy import deepcopy
    saved = deepcopy((model.changes,model.additions,model.liveries.changes))
    try:
        for table,before,after in edits:
            if not after:
                continue
            for key in sorted(after ^ before):
                model.set_roster_unit(source,table,key,key in after)
        model.edited()
        for key,ident in liveries:
            model.liveries.set(key,ident)
    except Exception:
        model.changes,model.additions,model.liveries.changes = saved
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


# Conservative evidence for batch edits. A base location is not an operator.
SERVICE = {
    'United States': r'USAF|USAAF|USN|USMC|US Army|US Air Force|US Navy|United States',
    'United Kingdom': r'RAF|Royal Air Force|Royal Navy',
    'Germany': r'Luftwaffe|Bundeswehr',
    'Soviet Union': r'USSR|Soviet|VVS USSR',
    'Iran': r'IRIAF|IIAF',
    'Iraq': r'IQAF|IrAF',
    'China': r'PLAAF|PLANAF',
    'Canada': r'RCAF',
    'Australia': r'RAAF',
    'Japan': r'JASDF',
    'South Korea': r'ROKAF',
    'Israel': r'IDF|Israeli',
    'Russia': r'Russian Air Force|Russian Navy|VVS Russia',
    'Ukraine': r'Ukrainian Air Force|Ukrainian Navy',
    'Egypt': r'Egyptian Air Force',
    'Syria': r'Syrian Air Force',
}
REJECT = re.compile(r'\b(?:fiction\w*|ag+ressor\w*|captured|trophy|fake|what.if|demo\w*|display|knights|falcons of russia|aeroflot|aerobatic\w*|thunderbirds?|blue angels|team|civilian|trainer skin|replica)\b',re.I)


@lru_cache(maxsize=8192)
def skin_country(typ, ident, title):
    """Return a unique country only when the catalogue ID or title supports it."""
    text = (ident+' '+title).replace('_',' ')
    if REJECT.search(text):
        return None
    evidence = {c for c,pattern in SERVICE.items() if re.search(r'\b(?:'+pattern+r')\b',text,re.I)}
    if typ in ('Bf-109K-4','FW-190D9','FW-190A8') and re.search(r'\bN?JG\s*\d',text,re.I):
        evidence.add('Germany')
    if re.search(r'\b(?:AB|AFB|air base|based at|stationed|RAF [A-Za-z]+,|ex[- ])',text,re.I):
        return None
    # A plain country name is useful in an ID such as "Iraq - 17th Sqn".
    # Reject two-country credits and place names at the end of a description.
    names = {c for c in country_terms() if country_terms()[c].search(text)}
    if len(names | evidence) != 1:
        return None
    if evidence:
        return next(iter(evidence))
    country = next(iter(names))
    pattern = country_terms()[country]
    if any(pattern.match(s.replace('_',' ').strip()) for s in (ident,title)):
        return country
    if re.search(r'\b(?:Air Force|Navy|Army)\s+'+re.escape(country)+r'\b',text,re.I):
        return country
    return None


@lru_cache(maxsize=1)
def country_terms():
    names = {c for users in availability().values() for c in users} | set(MARKINGS)
    names.discard('Turkey')
    aliases = {'Türkiye':('Turkey','Turkish'), 'Iraq':('Iraqi',), 'Syria':('Syrian',),
               'Egypt':('Egyptian',), 'United States':('USA',), 'United Kingdom':('UK',)}
    return {c:re.compile(r'\b(?:'+'|'.join(map(re.escape,(c,*MARKINGS.get(c,()),*aliases.get(c,()))))+r')\b',re.I)
            for c in names}


def pool_skins(model, templates, nations):
    """Only use direct, editable references from selected Red air groups."""
    from collections import defaultdict
    skins = model.liveries
    if not skins.path or not nations:
        return {}
    refs = defaultdict(set)
    for (_,name),template in model.ai.templates.items():
        if template.livery:
            refs[template.livery].add((name,template.aircraft))
    result = {}
    for key,users in sorted(refs.items()):
        if (not key.startswith('red_') or key not in skins.entries or key in skins.blank
                or key in skins.changes or not any(name in templates for name,_ in users)):
            continue
        typ = skins.aircraft(key)
        if not typ or any(not name.startswith('red_') or aircraft!=typ for name,aircraft in users):
            continue
        catalog = skins.catalogue(key)
        current = skins.value(key)
        if skin_country(typ,current,catalog.get(current,'')) in nations:
            continue
        options = []
        for ident,title in catalog.items():
            if ident.casefold().strip() in ('','default','default livery') or not ident.isprintable():
                continue
            country = skin_country(typ,ident,title)
            if country in nations:
                options.append((country,ident))
        if len({country for country,_ in options}) != 1:
            continue
        country,ident = min(options,key=lambda pair: ('standard' not in pair[1].casefold(),pair[1].casefold()))
        result[key] = country,ident,sorted(name for name,_ in users)
    return result
