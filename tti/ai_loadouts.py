"""Non-executing editor for literal simulator AI payload definitions."""
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from tti.core import quote,unquote,patches
from tti.store_catalog import load,label
LEX=re.compile(r'--\[(=*)\[.*?\]\1\]|--[^\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[{}]',re.S)
NUM=re.compile(r'\b(fuel|gun|chaff|flare|ammo_type)\s*=\s*(\d+(?:\.\d+)?)(?=\s*[,}])')
STATION=re.compile(r'\[(\d+)\]\s*=\s*\{\s*CLSID\s*=\s*("(?:\\.|[^"\\])*")\s*,?\s*\}\s*,?')
HEAD=re.compile(r'\bTTI_AirUnits\s*\(\s*\{')
@dataclass
class Template:
    name:str
    aircraft:str
    start:int
    end:int
    payload:str
    livery:str = ""
    default_livery_span:tuple[int,int] | None = None

def discover(source):
    masked=list(source)
    for m in LEX.finditer(source):
        if m[0].startswith('--'):
            masked[m.start():m.end()]=' '*len(m[0])
    clean=''.join(masked)
    # A shared unit can carry a stale name. The containing group's direct
    # name is the roster identity, even if a callsign or unit has its own name.
    groups = {m.end()-1 for m in re.finditer(r'\bTTI_AirGroup\s*\(\s*\{', clean)}
    parents = {}
    group_names = {}
    default_liveries = {}
    braces={}; stack=[]
    for m in LEX.finditer(clean):
        if m[0]=='{':
            if stack and stack[-1] in groups:
                parents[m.start()] = stack[-1]
            stack.append(m.start())
        elif m[0]=='}' and stack:
            braces[stack.pop()]=m.end()
        elif stack and stack[-1] in parents and m[0] in ('"default"', "'default'"):
            # Record only direct, literal fields in the shared unit table.
            if (re.search(r'\blivery_id\s*=\s*$',clean[max(0,m.start()-60):m.start()])
                    and re.match(r'\s*[,}]',clean[m.end():m.end()+60])):
                default_liveries[stack[-1]] = m.span()
        elif stack and stack[-1] in groups and m[0].startswith('"'):
            if re.search(r'\bname\s*=\s*$',clean[max(0,m.start()-60):m.start()]):
                group_names[stack[-1]] = m[0][1:-1]
    out={}
    for m in HEAD.finditer(clean):
        a=m.end()-1;b=braces.get(a)
        if not b:continue
        shared=clean[a:b]
        typ=re.search(r'\btype\s*=\s*"([^"]+)"',shared)
        name=re.search(r'\bname\s*=\s*"([^"]+)"',shared)
        payload=re.search(r'\bpayload\s*=\s*\{',shared)
        if not (typ and name and payload):continue
        start=a+payload.end()-1;end=braces.get(start)
        key = group_names.get(parents.get(a), name[1])
        if end and key not in out:
            skin = re.search(r'\blivery_id\s*=\s*((?:blue|red)_\w+_livery_id)\s*[,}]',shared[:payload.start()])
            out[key] = Template(key,typ[1],start,end,source[start:end],skin[1] if skin else '',
                                default_liveries.get(a) if parents.get(a) in group_names else None)
    return out

def values(payload):
    return {m[1]:float(m[2]) for m in NUM.finditer(payload)}
def stations(payload):
    return {int(m[1]):unquote(m[2]) for m in STATION.finditer(payload)}
class AIModel:
    def __init__(self,z,liveries=None):
        self.liveries = liveries
        self.sources={};self.templates={};self.changes={};self.catalog=load()
        for n in z.namelist():
            if re.search(r'/TTI_DatabaseSpawning_(Blue|Red)_Air_SP\.lua$',n):
                self.sources[n]=z.read(n).decode('utf-8')
                for name,t in discover(self.sources[n]).items():self.templates[n,name]=t
        # Older TTI missions declare the Blue Phantom skin but hardcode its
        # CAP flight. Only an explicit Apply Livery should connect the two.
        if liveries and liveries.path and 'blue_F_4E_livery_id' in liveries.entries:
            path = Path(liveries.path).with_name('TTI_DatabaseSpawning_Blue_Air_SP.lua').as_posix()
            t = self.templates.get((path,'blue_cap_f4'))
            if t and t.aircraft == 'F-4E-45MC' and not t.livery and t.default_livery_span:
                liveries.spawn_links['blue_F_4E_livery_id'] = (path,*t.default_livery_span)
    def current(self,key):return self.changes.get(key,self.templates[key].payload)
    def reset(self,key):self.changes.pop(key,None)
    def set_values(self,key,updates):
        p=self.current(key);ed=[]
        for m in NUM.finditer(p):
            if m[1] in updates:
                v=float(updates[m[1]])
                if not 0<=v<= (100 if m[1]=='gun' else 1000000):raise ValueError('Invalid quantity')
                if m[1]!='fuel' and not v.is_integer():raise ValueError('Integer required')
                if v!=float(m[2]):ed.append((m.start(2),m.end(2),format(v,'g')))
        self.set_payload(key,patches(p,ed))
    def set_payload(self,key,p):
        if p==self.templates[key].payload:self.reset(key)
        else:self.changes[key]=p
    def copy(self,src,dst):
        if self.templates[src].aircraft!=self.templates[dst].aircraft:raise ValueError('Different DCS aircraft types')
        self.set_payload(dst,self.current(src))
    def rendered(self):
        edits = defaultdict(list)
        for key,payload in self.changes.items():
            t = self.templates[key]
            edits[key[0]].append((t.start,t.end,payload))
        if self.liveries:
            for key,(path,start,end) in self.liveries.spawn_links.items():
                if key in self.liveries.changes:
                    edits[path].append((start,end,key))
        return {path:patches(self.sources[path],changes).encode('utf-8') for path,changes in edits.items()}
    def export(self,folder):
        for n,s in self.sources.items():
            p=Path(folder)/Path(n).name
            with p.open('xb') as f:f.write(self.rendered().get(n,s.encode('utf-8')))
    def station_ids(self,key):
        typ=self.templates[key].aircraft
        return sorted(set(map(int,self.catalog['aircraft'].get(typ,{}))) | {i for t in self.templates.values() if t.aircraft==typ for i in stations(t.payload)} | set(stations(self.current(key))))
    def options(self,key,station):
        typ=self.templates[key].aircraft
        return sorted(set(self.catalog['aircraft'].get(typ,{}).get(str(station),[])) | {v for t in self.templates.values() if t.aircraft==typ for i,v in stations(t.payload).items() if i==station})
    def store_label(self,value):return label(value,self.catalog)
    def set_manual_station(self,key,station,value):
        """Explicit user-provided game identifier; never added to the catalogue."""
        if not isinstance(value,str) or not value.strip():
            raise ValueError('Enter a non-empty simulator CLSID, or select Empty.')
        if any(ord(c)<32 or ord(c)==127 for c in value):
            raise ValueError('Simulator CLSID must be a single printable line.')
        self._set_station(key,station,value,manual=True)

    def set_station(self,key,station,value):
        self._set_station(key,station,value,manual=False)

    def _set_station(self,key,station,value,*,manual):
        p=self.current(key); old=stations(p)
        if station not in self.station_ids(key):raise ValueError('Unknown station')
        if not manual and value is not None and value not in self.options(key,station) and value!=old.get(station):raise ValueError('Unverified simulator store')
        if value==old.get(station):return
        for m in STATION.finditer(p):
            if int(m[1])==station:
                if value is None:p=p[:m.start()]+p[m.end():]
                else:p=p[:m.start(2)]+quote(value)+p[m.end(2):]
                self.set_payload(key,p);return
        m=re.search(r'\bpylons\s*=\s*\{',p)
        if not m:raise ValueError('No literal pylons table')
        entry='\n                [%d] = { CLSID = %s },'%(station,quote(value))
        self.set_payload(key,p[:m.end()]+entry+p[m.end():])
