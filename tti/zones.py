"""Ground mission zone operations on DCS editor tables. No Lua execution."""
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import math
import re

from tti.core import TOKEN, STR, patches, unquote

PREFIX = 'MissionZone-'
NUMBER = re.compile(r'MissionZone-([1-9][0-9]*)')
CONVOY = 'Convoy Spawn Points'
CONVOY_NUMBER = re.compile(r'convoyPoint-([0-9]+)')


def supports_convoys(script):
    """Require the dynamic start reader, not a version number or a zone alone."""
    source = re.sub(rb'--\[\[.*?\]\]|--[^\n]*', b'', script, flags=re.S)
    return bool(re.search(rb'\bfunction\s+convoyAnchors\s*\(', source)
                and b'^convoyPoint%-(%d+)$' in source)


def convoy_number(name):
    match = CONVOY_NUMBER.fullmatch(name)
    if match:
        try:
            value = int(match[1])
            if value > 0:
                return value
        except ValueError:
            pass
    return None


def convoy_zone(name, uid, pos):
    x, y = pos
    return Zone.read(f'''{{
                ["radius"] = 5,
                ["zoneId"] = {uid},
                ["color"] = {{ [1] = 1, [2] = 1, [3] = 0, [4] = 0.3 }},
                ["properties"] = {{}},
                ["hidden"] = false,
                ["y"] = {y},
                ["x"] = {x},
                ["name"] = "{name}",
                ["type"] = 0,
            }}''')


def zone_table(records):
    return '{\n'+''.join(f'\t\t\t[{i}] = {z.raw}, -- end of [{i}]\n'
                          for i,z in enumerate(records,1))+'\t\t}'

KEY = re.compile(r'\[(?:"(\w+)"|(\d+))\]\s*=\s*$')
VALUE = re.compile(r'\]\s*=\s*(' + STR + r'|[-+]?[\d.]+(?:[Ee][-+]?\d+)?)(?=\s*[,;}])')


def tables(source, *, max_depth=None):
    stack=[]
    for token in TOKEN.finditer(source):
        if token[0]=='{':
            if max_depth and len(stack) >= max_depth:
                raise ValueError('Too many nested tables in the mission.')
            m=KEY.search(source[max(0,token.start()-128):token.start()])
            key=(m[1] or m[2]) if m else ''
            stack.append((key,token.start()))
        elif token[0]=='}':
            if not stack:
                raise ValueError('Unexpected closing brace in the mission.')
            path=tuple(k for k,_ in stack)
            _,start=stack.pop()
            yield path,start,token.end()
    if max_depth and stack:
        raise ValueError('Incomplete mission table.')


def zone_span(source):
    for path,a,b in tables(source):
        if path==('','triggers','zones'):
            return a,b
    raise ValueError('No DCS trigger zone table found in this mission.')


@dataclass
class Zone:
    raw: str
    name: str
    uid: int
    number: int | None
    fields: dict
    points: list

    @classmethod
    def read(cls,raw):
        fields={}
        points=[]
        stack=[]
        for token in TOKEN.finditer(raw):
            if token[0]=='{':
                m=KEY.search(raw[max(0,token.start()-100):token.start()])
                stack.append((m[1] or m[2]) if m else '')
                if len(stack)==3 and stack[1] in ('verticies','vertices'):
                    points.append({})
            elif token[0]=='}':
                stack.pop()
            elif token[0].startswith('"'):
                key=token[0][1:-1]
                v=VALUE.match(raw,token.end())
                if not v:
                    continue
                if len(stack)==1:
                    fields[key]=v
                elif len(stack)==3 and stack[1] in ('verticies','vertices') and key in ('x','y'):
                    points[-1][key]=v
        if not {'name','zoneId'}<=fields.keys():
            raise ValueError('A trigger zone is missing a name or ID. Review it in the DCS editor.')
        name=unquote(fields['name'][1])
        match=NUMBER.fullmatch(name)
        number=int(match[1]) if match and len(match[1])<=9 else None
        return cls(raw,name,int(fields['zoneId'][1]),number,fields,points)

    def xy(self,point=None):
        data=self.fields if point is None else point
        return tuple(float(data[k][1]) for k in ('x','y'))

    def extent(self):
        x,y=self.xy()
        if self.points:
            return max(math.dist((x,y),self.xy(p)) for p in self.points)
        return float(self.fields['radius'][1])

    def clone(self,number,uid,dx,dy):
        edits=[]
        def put(field,value):
            edits.append((*field.span(1),str(value)))
        put(self.fields['name'],f'"{PREFIX}{number}"')
        put(self.fields['zoneId'],uid)
        for point in [self.fields,*self.points]:
            for k,offset in [('x',dx),('y',dy)]:
                if offset:
                    put(point[k],format(float(point[k][1])+offset,'.15g'))
        return Zone.read(patches(self.raw,edits))


class ZoneList:
    def __init__(self,body):
        self.all=[]
        self.by_number={}
        self.convoys={}
        self.convoy_ids=set()
        self.convoy_issues=[]
        self.issues=[]
        self.missing=[]
        self.body=body
        indices=[]
        cursor=1
        for path,a,b in tables(body):
            if len(path)!=2:
                continue
            if not path[1].isdigit():
                raise ValueError('Unsupported trigger zone index. Open the mission in DCS first.')
            # Refuse to rebuild an array if doing so would discard unsupported fields.
            prefix=re.sub(r'--[^\n]*','',body[cursor:a])
            if not re.fullmatch(r'\s*[,;]?\s*\[\d+\]\s*=\s*',prefix):
                raise ValueError('Unexpected fields in the trigger zone list. Review it in DCS.')
            cursor=b
            indices.append(int(path[1]))
            z=Zone.read(body[a:b])
            self.all.append(z)
            if z.name.casefold().startswith('convoypoint'):
                number = convoy_number(z.name)
                if number is None:
                    self.convoy_issues.append('Check name '+z.name)
                elif number in self.convoy_ids:
                    self.convoy_issues.append('Duplicate convoy start number '+str(number))
                    self.convoys.pop(number, None)
                else:
                    try:
                        if not all(math.isfinite(v) and abs(v)<=5000000 for v in z.xy()):
                            raise ValueError
                        self.convoys[number] = z
                    except (KeyError, ValueError):
                        self.convoy_issues.append('Check coordinates of '+z.name)
                if number is not None:
                    self.convoy_ids.add(number)
            if z.number is not None:
                if z.number in self.by_number:
                    self.issues.append('Duplicate '+z.name)
                self.by_number[z.number]=z
            elif z.name.lower().startswith('missionzone'):
                self.issues.append('Check name '+z.name)
        if not re.fullmatch(r'\s*[,;]?\s*',re.sub(r'--[^\n]*','',body[cursor:-1])):
            raise ValueError('Unsupported trigger zone list. Review it in DCS.')
        if indices!=list(range(1,len(indices)+1)):
            self.issues.append('Trigger table indices need review in DCS.')
        if len({z.uid for z in self.all})!=len(self.all):
            self.issues.append('Duplicate trigger zone IDs')
        if not self.by_number:
            self.issues.append('Create MissionZone-1 in the DCS Mission Editor first.')
        top=max(self.by_number,default=0)
        if top-len(self.by_number)>1000:
            self.issues.append('Over 1,000 gaps. Check the highest zone number for a typo.')
        else:
            self.missing=[i for i in range(1,top+1) if i not in self.by_number]
        for z in self.by_number.values():
            try:
                kind=int(z.fields['type'][1])
                if kind not in (0,2) or (kind==2 and len(z.points)<3):
                    raise ValueError
                if not all(map(math.isfinite,(*z.xy(),z.extent()))) or z.extent()<=0:
                    raise ValueError
            except (ValueError,KeyError):
                self.issues.append('Check geometry of '+z.name)

    def plan(self,count=None):
        if self.issues:
            raise ValueError('Review zone issues in the DCS editor first.')
        numbers=sorted(self.by_number)
        if count is not None:
            if type(count) is not int or not 1<=count<len(numbers) or numbers[0]!=1:
                raise ValueError('Keep MissionZone-1 and delete at most the remaining zone count.')
            return [(i,None) for i in numbers[-count:]]
        return [(i,min(numbers,key=lambda n:(abs(n-i),n))) for i in self.missing]

    def changed(self,count=None):
        plan=self.plan(count)
        if not plan:
            raise ValueError('There are no gaps to repair.')
        if count is not None:
            drop={i for i,_ in plan}
            result=[z for z in self.all if z.number not in drop]
        else:
            result=self.all.copy()
            uid=max(z.uid for z in result)
            occupied=[(*z.xy(),z.extent()) for z in self.by_number.values()]
            for number,neighbor in plan:
                source=self.by_number[neighbor]
                x,y=source.xy()
                radius=source.extent()
                # Search nearby rings, translating every vertex with the center.
                for step in range(1,10001):
                    ring=math.ceil((math.sqrt(1+step)-1)/2)
                    angle=(step-1-4*ring*(ring-1))*math.pi/(4*ring)
                    distance=ring*(2*radius+100)
                    dx,dy=distance*math.cos(angle),distance*math.sin(angle)
                    if all(math.hypot(x+dx-a,y+dy-b)>=radius+r for a,b,r in occupied):
                        break
                else:
                    raise ValueError('No space nearby. Move zones in DCS before trying again.')
                uid+=1
                result.append(source.clone(number,uid,dx,dy))
                occupied.append((x+dx,y+dy,radius))
        body=zone_table(result)
        checked=ZoneList(body)
        if checked.issues or (count is None and checked.missing):
            raise ValueError('Zone verification failed. No changes made.')
        return body


def current(model):
    plan = getattr(model,'map_plan',None)
    a,b = plan.zone_span if plan else zone_span(model.m)
    body = model.zone_edit[2] if model.zone_edit else model.m[a:b]
    return ZoneList(plan.zone_body(body) if plan else body)


def no_convoy_starts(model):
    """Check the edited ground mission controls even if Mission Map was never opened."""
    if not getattr(model, 'dynamic_convoys', False):
        return False
    from tti.core import fields
    source = 'Mission Settings.lua'
    values = model.changes.get(source, {})
    # C8h also offers manual spawns when automatic and random starts are off.
    enabled = model.convoys_enabled
    if enabled is None:
        enabled = any(values.get(f.line, f.value) == 'true' for f in fields(model.scripts[source])
                      if f.key in ('convoy_missions_autostart', 'a2g_convoy_smm_enable'))
    if not enabled:
        return False
    if model.map_plan:
        return not model.map_plan.convoy_keys()
    try:
        return not current(model).convoys
    except (ValueError, KeyError):
        return True


def apply(model,before,count=None,folder=None):
    """Stage only after a complete pre-change MIZ has been saved and CRC checked."""
    a,b=zone_span(model.m)
    if before.body!=current(model).body:
        raise ValueError('Zones changed. Verify them again before continuing.')
    body=ZoneList(model.zone_edit[2] if model.zone_edit else model.m[a:b]).changed(count)
    directory=Path(folder) if folder else model.path.parent/'TTI Zone Backups'
    directory.mkdir(parents=True,exist_ok=True)
    backup=directory/(model.path.stem+datetime.now().strftime('_before_zones_%Y%m%d_%H%M%S_%f.miz'))
    model.export(backup)
    model.zone_edit=(a,b,body)
    model.zone_backup=backup
    return backup
