"""Non-executing, MIZ-only map edits. All source spans refer to the original mission."""
import gzip
import json
import math
import re
from functools import lru_cache
from zipfile import ZipFile
from tti.core import ROOT, TOKEN, patches, quote, unquote
from tti.zones import (tables, VALUE, zone_span, ZoneList, Zone, CONVOY,
                       convoy_number, convoy_zone, zone_table)
from tti.weather import AIRFIELDS
from tti.band_references import CARRIERS
from tti.kneeboard import direct, inputs, airfield, carrier_theatre, map_flags

MAIN = 'mainBlueAirbase'
AIR = 'Move Aircraft to Airbase'
TYPES = 'Tanker Aircraft Types'
HELO = MAIN + '_helo'
RELAY = 'Radio Relay Main'
PADS = ('farpNoPad-1', 'noFarp-1', 'farpNoFarp-1')
TANKERS = {'tanker_kc135_fast_type':'Boom • fast', 'tanker_kc135_slow_type':'Boom • slow',
           'tanker_135mprs_type':'Drogue • basket'}
FUEL = {'KC-135':90700, 'KC135MPRS':90700, 'KC130':30000, 'IL-78M':112000, 'S-3B Tanker':6887}
CATEGORIES = {
    'Enemy CAP':r'CPS(?:-\d+)?|a2a_wpt_(?:init|\d+)',
    'Enemy Helicopters':r'CPS_HELO|a2a_helo_wpt_\d+',
    'Enemy Bombers':r'CPS_bomb\d+|a2a_bombing_(?:target|wpt)_\d+',
    'AWACS':r'awacs_\d+_(?:init|wpt\d*)',
    'Tankers':r'tanker_(?:basket|boom_fast|boom_slow)_\d+_(?:init|wpt\d*)',
    'Blue Bases':r'mainBlueAirbase(?:_helo)?|(?:farpNoPad|noFarp|farpNoFarp)-1',
}


@lru_cache(maxsize=1)
def catalogue():
    with gzip.open(ROOT/'assets/reference/parking.json.gz', 'rt', encoding='utf8') as f:
        return json.load(f)


def fields_at(source, a, b):
    fields = {}
    depth = 0
    for token in TOKEN.finditer(source, a, b):
        if token[0] == '{':
            depth += 1
        elif token[0] == '}':
            depth -= 1
        elif depth == 1 and token[0].startswith('"'):
            match = VALUE.match(source, token.end())
            if match:
                key = unquote(token[0])
                if key in fields:
                    raise ValueError('Ambiguous group field '+key)
                fields[key] = match
    return fields


class Record:
    def __init__(self, source, a, b):
        self.at = a+1
        self.fields = fields_at(source, a, b)
        self.data = {k:m[1].strip('"') for k,m in self.fields.items()}

    def xy(self):
        return tuple(float(self.data[k]) for k in ('x','y'))

    def changes(self, **values):
        extra = ''
        for k,v in values.items():
            if k in self.fields:
                yield (*self.fields[k].span(1), str(v))
            else:
                extra += f'["{k}"] = {v}, '
        if extra:
            yield self.at,self.at,extra

    def translate(self, delta):
        x,y = self.xy()
        return self.changes(x=x+delta[0], y=y+delta[1])


class Group(Record):
    def __init__(self, source, a, b, kind):
        super().__init__(source,a,b)
        self.gid = int(self.data['groupId'])
        self.name = self.data.get('name','')
        self.kind = kind
        self.units, self.route = {}, {}
        for path,i,j in tables(source[a:b]):
            if path[1:-1] in (('units',), ('route','points')) and path[-1].isdigit():
                index = int(path[-1])
                group = self.units if path[1]=='units' else self.route
                if index in group:
                    raise ValueError('Duplicate unit or waypoint in '+self.name)
                group[index] = Record(source,a+i,a+j)
        self.first = self.route.get(1)
        self.link = self.first and self.first.data.get('linkUnit')


def delta(xy, old):
    return tuple(a-b for a,b in zip(xy,old))


def deck_offsets(model, plan):
    """Convert only the verified TTI parking 1 template, in the ship's local frame."""
    from tti.carrier_types import CVN, carrier_era
    ship = model.us_carrier
    if (not ship or not ship.changed or 'Forrestal' not in (ship.original, ship.selected)
            or model.compatibility.version != '2.9.2a' or not carrier_era(model)):
        return
    # TTI 2.9.2a CVN-72/73 and Heatblur F-14A Bone Strike (hot) and
    # Heatblurring the Lines (cold). All four TTI clients share the same stand.
    nimitz, forrestal = (59.954, 18.020), (82.414, 13.907)
    old, new = (forrestal, nimitz) if ship.original == 'Forrestal' else (nimitz, forrestal)
    group = plan.carriers.get(CVN) if plan else None
    if group is None:
        group = Group(model.m, *model._cvn_groups[0], 'ship')
    deck = group.units.get(1)
    if (group.name != CVN or deck is None or not {'type','heading','x','y','unitId'} <= deck.data.keys()
            or deck.fields['type'].span(1) != ship.span):
        raise ValueError('Cannot identify the original CVN-7X deck.')
    heading = float(deck.data['heading'])
    if not math.isfinite(heading):
        raise ValueError('Invalid CVN-7X heading.')
    c, s = math.cos(heading), math.sin(heading)

    def rotate(x, y):
        return c*x - s*y, s*x + c*y

    for slot in model.slots:
        gid = slot.group_id
        if (model.deck_slots.get(gid) != CVN or gid in model.disabled or slot.pending
                or not slot.safe or (plan and gid in plan.aircraft)):
            continue
        g = plan.groups[gid] if plan else Group(
            model.m, model.m.index('{', slot.start, slot.end), slot.end, 'plane')
        if (g.link != deck.data['unitId'] or g.first.data.get('helipadId') != g.link
                or g.first.data.get('type') not in ('TakeOffParking', 'TakeOffParkingHot')
                or set(g.units) != {1}):
            continue
        unit = g.units[1]
        if (unit.data.get('type') not in ('F-14A-135-GR', 'F-14B', 'F-14BU', 'FA-18C_hornet')
                or unit.data.get('parking') != '1' or unit.data.get('parking_id') != '1'):
            continue
        if all({'x','y'} <= r.data.keys() and math.dist(delta(r.xy(), deck.xy()), rotate(*old)) < 0.05
               for r in (g, g.first, unit)):
            yield g, rotate(*delta(new, old))


def linked_start_edits(model, plan=None, links=None):
    """Combine route translation and parking conversion before writing each coordinate once."""
    moves = {}
    if links:
        moves = {g.gid: (g, links[g.link]) for g in plan.groups.values()
                 if g.link in links and g.gid not in model.disabled and g.gid not in plan.aircraft}
    for g, shift in deck_offsets(model, plan):
        if g.gid in moves:
            dx, dy = moves[g.gid][1]
            shift = (dx + shift[0], dy + shift[1])
        moves[g.gid] = (g, shift)
    for g, shift in moves.values():
        for record in (g, g.first, *g.units.values()):
            yield from record.translate(shift)


def moved(zone, xy):
    dx,dy = delta(xy, zone.xy())
    edits = []
    for point in [zone.fields,*zone.points]:
        for key,offset in [('x',dx),('y',dy)]:
            edits.append((*point[key].span(1), str(float(point[key][1])+offset)))
    return patches(zone.raw, edits)


def tanker_source(source, changes):
    for key,typ in changes.items():
        if key not in TANKERS or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_ .+()/-]{0,79}',typ):
            raise ValueError('Enter a DCS aircraft type ID, not a Lua expression.')

        pattern = re.compile(r'(?m)^([ \t]*'+key+r'[ \t]*=[ \t]*)"([^"\r\n]+)"')
        matches = list(pattern.finditer(source))
        if len(matches)!=1:
            raise ValueError('Missing or ambiguous tanker type '+key)
        if matches[0][2]==typ:
            continue
        if typ in FUEL and (typ=='KC-135') != ('boom' in TANKERS[key].lower()):
            raise ValueError('This tanker uses the other refuelling system.')
        source = pattern.sub(lambda m:m[1]+quote(typ),source)
        # Change only the dedicated tanker spawn. Never replace a database template.
        unit = re.compile(r'\["type"\]\s*=\s*'+key+r'\s*,')
        uses = list(unit.finditer(source))
        if len(uses)!=1:
            raise ValueError('Unrecognized tanker spawn. Check the air script.')
        at = uses[0].start()
        start = source.rfind('["livery_id"]',max(0,at-480),at)
        end = source.find('["heading"]',at,at+1800)
        if start<0 or end<0:
            raise ValueError('Unrecognized tanker loadout. Original script retained.')
        block = source[start:end]
        block,n = re.subn(r'(\["livery_id"\]\s*=\s*)\w+\s*,',r'\g<1>nil,',block,count=1)
        if not n:
            raise ValueError('Cannot safely clear the old tanker livery.')
        if typ in FUEL:
            block,n = re.subn(r'(\["fuel"\]\s*=\s*)\d+\s*,',lambda m:m[1]+str(FUEL[typ])+',',block,count=1)
            if not n:
                raise ValueError('Cannot identify the tanker fuel field.')
        source = source[:start]+block+source[end:]
    return source


class MapPlan:
    def __init__(self, model):
        self.model = model
        self.terrain = model.weather.theatre
        self.zone_span = zone_span(model.m)
        a,b = self.zone_span
        original = ZoneList(model.m[a:b])
        self.zones = {}
        self.layers = {}
        self.convoy_issues = original.convoy_issues if model.dynamic_convoys else []
        self.convoy_ids = original.convoy_ids
        self.convoy_originals = {}
        for name,pattern in CATEGORIES.items():
            keys = []
            for z in original.all:
                if re.fullmatch(pattern,z.name,re.I):
                    if z.name in self.zones:
                        raise ValueError('Duplicate map zone '+z.name)
                    self.zones[z.name] = z.xy()
                    keys.append(z.name)
            if keys:
                self.layers[name] = keys
        if model.dynamic_convoys:
            self.convoy_originals = {z.name:z.xy() for _,z in sorted(original.convoys.items())}
            self.zones.update(self.convoy_originals)
            self.layers[CONVOY] = list(self.convoy_originals)
        self.pad = next((k for k in self.zones if k.casefold() in {v.casefold() for v in PADS}),None)
        self.fields = {i:(n,(x,y)) for i,n,x,y,_ in AIRFIELDS.get(self.terrain,[])}
        with ZipFile(model.path) as archive:
            text = archive.read('warehouses').decode('utf-8-sig') if 'warehouses' in archive.namelist() else ''
        self.owners = {}
        for path,a,b in tables(text):
            if len(path)==3 and path[1]=='airports' and path[2].isdigit():
                ident = int(path[2])
                side = direct(text[a:b]).get('coalition','').upper()
                if ident in self.fields and side in ('BLUE','NEUTRAL','NEUTRALS'):
                    self.owners[ident] = 'Blue' if side=='BLUE' else 'Neutral'
        self.groups = {}
        self.carriers = {}
        self.occupied = []
        self.claimed = {}
        relays, copies = [], []
        for path,a,b in tables(model.m):
            if len(path)!=8 or path[1]!='coalition' or path[-2]!='group':
                continue
            kind = path[-3]
            if kind not in ('plane','helicopter','ship','static'):
                continue
            g = Group(model.m,a,b,kind)
            if kind!='ship':
                for u in g.units.values():
                    if {'x','y'}<=u.data.keys():
                        self.occupied.append((g.gid,u.xy()))
                    if g.first and 'airdromeId' in g.first.data and 'parking' in u.data:
                        spot=(g.first.data['airdromeId'],u.data['parking'])
                        self.claimed.setdefault(spot,set()).add(g.gid)
            if path[2]!='blue':
                continue
            if g.gid in self.groups:
                raise ValueError('Duplicate group ID in the Blue coalition')
            self.groups[g.gid] = g
            if kind=='ship' and g.name in CARRIERS.values() and g.first and g.units:
                self.carriers[g.name] = g
            # DCS appended a suffix to the relay unit on NTTR and Syria-Cyprus.
            if kind=='helicopter':
                if any(u.data.get('name')==RELAY for u in g.units.values()):
                    relays.append(g)
                elif g.name==RELAY and any(u.data.get('name') in (RELAY+'-1',RELAY+'-1-1')
                                           for u in g.units.values()):
                    copies.append(g)
        # An existing named unit takes precedence over all copies.
        relays = relays or copies
        self.relay_group = relays[0] if len(relays)==1 else None
        trigger = inputs(model)[0]
        self.map_flags = map_flags(model)
        self.dynamic_atis = 'local tti_airfield_tower_data = {' in trigger
        self.named_relay = bool(re.search(r'atisTTI_Main:SetRadioRelayUnitName\(\s*"Radio Relay Main"\s*\)',trigger))
        self.source = next((k for k in model.ai.sources if k.endswith('/TTI_DatabaseSpawning_Red_Air_SP.lua')),None)
        script = model.ai.sources.get(self.source,'')
        self.types = {}
        for key in TANKERS:
            matches = re.findall(r'(?m)^[ \t]*'+key+r'[ \t]*=[ \t]*"([^"\r\n]+)"',script)
            if len(matches)==1:
                self.types[key]=matches[0]
        self.reset()

    def reset(self):
        self.restore(None)
        self.undo_stack = []

    def state(self):
        return (self.positions, self.routes, self.aircraft, self.tankers,
                self.added_convoys, self.deleted_convoys)

    def restore(self, state):
        (self.positions, self.routes, self.aircraft, self.tankers,
         self.added_convoys, self.deleted_convoys) = state or ({}, {}, {}, {}, {}, set())
        self.sync_convoys()

    def save(self):
        self.undo_stack.append(tuple(d.copy() for d in self.state()))
        self.undo_stack = self.undo_stack[-100:]

    def undo(self):
        if self.undo_stack:
            self.restore(self.undo_stack.pop())

    def count(self):
        return sum(map(len, self.state()))

    def has_zone_edits(self):
        return bool(self.positions or self.added_convoys or self.deleted_convoys)

    def convoy_keys(self):
        return self.layers.get(CONVOY, [])

    def sync_convoys(self):
        if CONVOY in self.layers:
            names = (self.convoy_originals.keys() - self.deleted_convoys) | self.added_convoys.keys()
            self.layers[CONVOY] = sorted(names, key=convoy_number)

    def next_convoy(self):
        # Reserve original IDs, even after deletion. Never renumber surviving starts.
        used = self.convoy_ids | {convoy_number(k) for k in self.added_convoys}
        n = 1
        while n in used:
            n += 1
        return f'convoyPoint-{n}'

    @staticmethod
    def check_position(xy):
        if len(xy)!=2 or not all(math.isfinite(x) and abs(x)<=5000000 for x in xy):
            raise ValueError('Position outside the supported DCS coordinate range.')

    def add_convoy(self, xy):
        if CONVOY not in self.layers:
            raise ValueError('This mission does not support dynamic ground convoy starts.')
        self.check_position(xy)
        key = self.next_convoy()
        self.save()
        self.added_convoys[key] = tuple(xy)
        self.sync_convoys()
        return key

    def delete_convoy(self, key):
        if key not in self.convoy_keys():
            raise ValueError('Select an existing convoy start.')
        self.save()
        if key in self.added_convoys:
            del self.added_convoys[key]
        else:
            self.positions.pop(key, None)
            self.deleted_convoys.add(key)
        self.sync_convoys()

    def convoy_changed(self):
        return bool(self.added_convoys or self.deleted_convoys or
                    self.positions.keys() & self.convoy_originals.keys())

    def reset_convoys(self):
        if self.convoy_changed():
            self.save()
            self.added_convoys.clear()
            self.deleted_convoys.clear()
            for key in self.convoy_originals:
                self.positions.pop(key, None)
            self.sync_convoys()

    def position(self,key):
        if key in self.added_convoys:
            return self.added_convoys[key]
        return self.positions.get(key,self.zones[key])

    def route(self,name,index):
        return self.routes.get((name,index),self.carriers[name].route[index].xy())

    @property
    def relay(self):
        g=self.relay_group
        if g is None:
            return None
        if g.gid in self.aircraft:
            return tuple(self.aircraft[g.gid][1][2:4])
        return g.xy()

    def has_mobile_relay(self):
        g=self.relay_group
        return bool(self.dynamic_atis and self.terrain not in ('Normandy','MarianaIslandsWWII')
                    and g and set(g.units)=={1} and g.first and not g.link
                    and (g.units[1].data.get('name')==RELAY or self.named_relay)
                    and 'helipadId' not in g.first.data
                    and g.first.data.get('type') in ('TakeOffGround','TakeOffParking')
                    and g.units[1].data.get('skill') not in ('Player','Client'))

    def relay_stands(self,airport):
        if not self.has_mobile_relay() or self.owners.get(airport)!='Blue':
            return []
        if self.station_at(self.fields[airport][1])!=self.fields[airport][0]:
            return []
        free=self.free_stands(self.relay_group.gid,airport)
        # Prefer dedicated helicopter pads over shared ramps.
        return sorted(free,key=lambda row:(row[5],math.dist(row[2:4],self.fields[airport][1]),row[0]))

    def move(self,key,xy,relay_stand=None):
        self.check_position(xy)
        if key in self.added_convoys:
            self.save()
            self.added_convoys[key] = tuple(xy)
            return
        if isinstance(key,tuple):
            if key[0] not in self.carrier_names():
                raise ValueError('Carrier unavailable for this mission or disabled in Lua.')
            original = self.carriers[key[0]].route[key[1]].xy()
            self.save()
            if xy==original:
                self.routes.pop(key,None)
            else:
                self.routes[key]=xy
            return
        if key not in self.zones or key in self.deleted_convoys:
            raise ValueError('Select an available map zone.')
        parking=None
        if key==MAIN:
            airport=next((i for i,side in self.owners.items() if side=='Blue' and self.fields[i][1]==xy),None)
            if airport is None:
                raise ValueError('Choose a Blue airfield for the main base.')
            if self.has_mobile_relay():
                free=self.relay_stands(airport)
                if not free:
                    raise ValueError('No compatible free relay stand at this Blue ATIS field. Choose another field or free a stand first.')
                if relay_stand is not None and relay_stand not in free:
                    raise ValueError('Relay stand unavailable. Select another free stand.')
                parking=(airport,relay_stand or free[0])
        if key==HELO and not self.pad:
            raise ValueError('No paired farpNoPad-1 zone found. Check this mission in DCS.')
        changes = {key:xy}
        if key==HELO:
            changes[self.pad] = tuple(v+d for v,d in zip(self.position(self.pad),delta(xy,self.position(key))))
        self.save()
        if parking:
            self.aircraft[self.relay_group.gid]=parking
        for name,pos in changes.items():
            if math.dist(pos,self.zones[name])<.00001:
                self.positions.pop(name,None)
            else:
                self.positions[name]=pos

    def zone_body(self,body):
        if not self.has_zone_edits():
            return body
        edits = []
        for path,a,b in tables(body):
            if len(path)==2:
                z = Zone.read(body[a:b])
                if z.name in self.positions:
                    edits.append((a,b,moved(z,self.positions[z.name])))
        if len(edits)!=len(self.positions):
            raise ValueError('Map zone list changed. Review the mission before export.')
        body = patches(body,edits)
        if not self.added_convoys and not self.deleted_convoys:
            return body
        # Allocate IDs against the final ground-zone table, including gap repairs
        # staged after a convoy edit. DCS array indices are independent of zoneId.
        zones = ZoneList(body)
        records = [z for z in zones.all if z.name not in self.deleted_convoys]
        if len(records) + len(self.deleted_convoys) != len(zones.all):
            raise ValueError('Convoy start list changed. Review Mission Map Editor before exporting.')
        uid = max((z.uid for z in zones.all), default=0)
        for name, pos in self.added_convoys.items():
            if convoy_number(name) in zones.convoy_ids:
                raise ValueError('Duplicate convoy start '+name)
            uid += 1
            records.append(convoy_zone(name, uid, pos))
        return zone_table(records)

    def set_type(self,key,typ):
        if key not in self.types:
            raise ValueError('No dedicated tanker setting in this MIZ.')
        staged = self.tankers.copy()
        if self.types[key]==typ:
            staged.pop(key,None)
        else:
            staged[key]=typ
        tanker_source(self.model.ai.sources[self.source],staged)
        self.save()
        self.tankers = staged

    def eligible(self):
        for slot in self.model.slots:
            g = self.groups.get(slot.group_id)
            if (slot.safe and g and g.gid in self.model.starts and g.gid not in self.model.disabled
                and len(g.units)==1 and 1 in g.units and g.first and not g.link
                and 'helipadId' not in g.first.data and g.kind in ('plane','helicopter')):
                yield g

    def free_stands(self,gid,airport):
        relay=self.has_mobile_relay() and self.relay_group.gid==gid
        if airport not in self.owners or (relay and self.owners[airport]!='Blue'):
            return []
        if not relay and gid not in {g.gid for g in self.eligible()}:
            return []
        g = self.groups[gid]
        stands,sizes = catalogue()
        dims = sizes.get(g.units[1].data['type'])
        if not dims:
            return []
        occupied = [xy for group,xy in self.occupied if group!=gid and group not in self.aircraft]
        occupied += [stand[2:4] for group,(_,stand) in self.aircraft.items() if group!=gid]
        result = []
        for row in stands.get(self.terrain,{}).get(str(airport),[]):
            if self.claimed.get((str(airport),str(row[0])),set()).difference(self.aircraft,{gid}):
                continue
            if not row[4 if g.kind=='helicopter' else 5]:
                continue
            if any(limit is not None and dim>limit for dim,limit in zip(dims,row[6:])):
                continue
            if any(math.dist(xy,row[2:4])<max(16,dims[1]+3) for xy in occupied):
                continue
            result.append(row)
        return result

    def park(self,gid,airport,stand):
        if stand not in self.free_stands(gid,airport):
            raise ValueError('Select a compatible free stand at a Blue or neutral field.')
        self.save()
        self.aircraft[gid]=(airport,stand)

    def edits(self):
        links = {}
        for name,g in self.carriers.items():
            for i,point in g.route.items():
                if (name,i) not in self.routes:
                    continue
                xy = self.routes[name,i]
                yield from point.changes(x=xy[0],y=xy[1])
                if i==1:
                    shift = delta(xy,point.xy())
                    yield from g.translate(shift)
                    for unit in g.units.values():
                        yield from unit.translate(shift)
                        links[unit.data['unitId']]=shift
        yield from linked_start_edits(self.model, self, links)
        for gid,(airport,row) in self.aircraft.items():
            if gid in self.model.disabled:
                continue
            if row not in self.free_stands(gid,airport):
                raise ValueError('Parking conflict for '+self.groups[gid].name)
            g = self.groups[gid]
            idx,label,x,y = row[:4]
            hot = g is not self.relay_group and self.model.start_changes.get(gid,self.model.starts[gid].mode)=='Hot'
            yield from g.changes(x=x,y=y)
            yield from g.first.changes(x=x,y=y,airdromeId=airport,
                type=quote('TakeOffParkingHot' if hot else 'TakeOffParking'),
                action=quote('From Parking Area Hot' if hot else 'From Parking Area'))
            yield from g.units[1].changes(x=x,y=y,parking=quote(str(idx)),parking_id=quote(label))
            if g is self.relay_group and g.units[1].data['name']!=RELAY:
                yield from g.units[1].changes(name=quote(RELAY))


    def summary(self):
        def xy(pos):
            return 'X %.1f  Y %.1f m' % tuple(pos)
        for name,pos in self.positions.items():
            layer = next((k for k,keys in self.layers.items() if name in keys), '')
            yield layer,name,xy(self.zones[name]),xy(pos),name
        for name,pos in self.added_convoys.items():
            yield CONVOY,name,'New start',xy(pos),name
        for name in sorted(self.deleted_convoys, key=convoy_number):
            yield CONVOY,name,xy(self.zones[name]),'Deleted',None
        for (name,index),pos in self.routes.items():
            yield name,f'{name} • point {index}',xy(self.carriers[name].route[index].xy()),xy(pos),(name,index)
        for gid,(airport,stand) in self.aircraft.items():
            g=self.groups[gid]
            if gid not in self.model.disabled:
                yield AIR,g.name,xy(g.xy()),self.fields[airport][0]+' • stand '+stand[1],gid
        for key,typ in self.tankers.items():
            yield TYPES,TANKERS[key],self.types[key],typ,key

    def carrier_names(self):
        from tti.core import fields
        # TTI Global Functions SP.lua gates carrierOpsTheatre before spawning.
        if not carrier_theatre(self.terrain,self.map_flags):
            return []
        settings = self.model.edited().get('Carrier and Airboss Settings.lua','')
        enabled = {f.key for f in fields(settings) if f.value=='true'}
        return [ship for tag,ship in CARRIERS.items() if ship in self.carriers and 'cv_'+tag.lower()+'_enable' in enabled]

    def station_at(self,anchor):
        trigger = inputs(self.model)[0]
        return airfield(trigger,self.terrain,self.map_flags,anchor=anchor,
                        owners=self.owners).get('main_airbase_name','Unknown')

    @property
    def station(self):
        return self.station_at(self.positions.get(MAIN,self.zones.get(MAIN)))

    def atis_note(self,xy,preview_main=False,stand=None):
        if not self.relay or not self.fields or self.terrain in ('Normandy','MarianaIslandsWWII'):
            return 'Main ATIS relay or station unavailable. Moving a reference does not create ATIS.'
        nearest = min(self.fields.values(),key=lambda field:math.dist(field[1],self.relay))
        distance = math.dist(self.relay,xy)/1852
        if self.dynamic_atis:
            name = self.station_at(xy) if preview_main else self.station
            if stand:
                return f'Dynamic ATIS: {name}. Purple marker previews Radio Relay Main at stand {stand[1]}.'
            return f'Dynamic ATIS: {name}. Relay near {nearest[0]}, {distance:.1f} NM from this point.'
        return (f'ATIS station: {self.station}. Radio Relay Main stays near {nearest[0]}, '
                f'{distance:.1f} NM from this point. ATIS only serves its configured airfield.')
