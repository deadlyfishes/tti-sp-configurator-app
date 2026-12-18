"""Read declared templates rather than registration allowlists or executable Lua."""
import re
from collections import Counter
PREFIX=re.compile(r'^(red|blue)_')
token=re.compile(r'--\[(=*)\[.*?\]\1\]|--[^\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[{}]|\[\s*"name"\s*\]|\bname\b|\[\s*"type"\s*\]|\btype\b|\[\s*"units"\s*\]|\bunits\b|=' ,re.S)
# direct fields tracked by brace nesting. only group with direct units qualifies
def parse(s,side):
 t=[m.group() for m in token.finditer(s) if not m.group().startswith('--')]
 stack=[]; out={}
 for i,x in enumerate(t):
  if x=='{':stack.append({'name':None,'types':[],'units':False})
  elif x=='}' and stack:
   f=stack.pop()
   if f['units'] and f['name'] and f['name'].startswith(side+'_') and f['types']:
    out[f['name']]=list(dict.fromkeys(f['types']))
   if stack:stack[-1]['types'].extend(f['types'])
  elif stack and i+2<len(t) and t[i+1]=='=':
   k=x.strip('[] "')
   if k=='units':stack[-1]['units']=True
   if k in ('name','type') and t[i+2].startswith('"'):
    v=t[i+2][1:-1]
    if k=='name':stack[-1]['name']=v
    elif v not in ('Turning Point','TakeOff','Land','TakeOffParking','TakeOffParkingHot','Fly Over Point'):stack[-1]['types'].append(v)
 return out

def databases(z):
    result={}
    for side in ('red','blue'):
        for domain in ('air','ground'):
            matches=[n for n in z.namelist() if n.endswith(f'TTI_DatabaseSpawning_{side.title()}_{domain.title()}_SP.lua')]
            if not matches:continue
            s=z.read(matches[0]).decode('utf-8')
            clean=re.sub(r'--\[=*\[.*?\]=*\]','',s,flags=re.S)
            clean=re.sub(r'--[^\n]*','',clean)
            if domain=='ground':
                variables=dict(re.findall(r'(?m)^\s*(\w+)\s*=\s*"([^"]+)"',clean))
                for key,literal,var in re.findall(r'TTI_GroundUnit\(\s*"([^"]+)"\s*,\s*(?:"([^"]+)"|(\w+))',clean):
                    typ=literal or variables.get(var)
                    if typ and key.startswith(side+'_'):result[key]=(side,domain,typ)
            for key,types in parse(s,side).items():
                result[key]=(side,domain,types[0] if len(types)==1 else ' / '.join(types))
    return result

def pool_name(table):
    s=table.removeprefix('TemplateTable_')
    s=re.sub(r'_(MODERN|COLD_?WAR|KOREAN_?WAR|WW2)(?=_|$)','',s,flags=re.I)
    aliases={'EASY':'A2A Easy','NORMAL':'A2A Normal','HARD':'A2A Hard','ALL':'A2A Constant','HELO':'Enemy helicopters','GROUND':'A2G Hard – ground units','EASY_GROUND':'A2G Easy – ground units','HELO_GROUND':'Helicopter missions – ground units','AA':'Anti-aircraft artillery','BLUE_GROUNDCONVOY':'Friendly ground convoy','RED_GROUNDCONVOY':'Enemy ground convoy','RED_SEACONVOY':'Enemy sea convoy','SEA':'Anti-ship targets'}
    return aliases.get(s.upper(),s.replace('_',' ').title())

def pool_side(table, entries):
    if 'blue' in table.lower():return 'blue'
    sides=Counter(k.split('_',1)[0] for k in entries if PREFIX.match(k))
    return next(iter(sides)) if len(sides)==1 else 'red' if 'red' in table.lower() else None

def role(key):
    parts=key.split('_')
    return '_'.join(parts[:3] if len(parts)>3 and parts[1]=='aa' else parts[:2])
