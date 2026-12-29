"""Typed player-slot adjustments. Never execute or rebuild the mission table."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import math
import re
from tti.aircraft_choices import numeric_menu
from tti.core import TOKEN, STR, quote, unquote
from tti.zones import tables
from tti.operations import CATALOG
from tti.store_catalog import label

LITERAL = re.compile(r'\]\s*=\s*('+STR+r'|true|false|[-+]?[\d.]+(?:[Ee][-+]?\d+)?)(?=\s*[,;}])')
GROUP = {'frequency','modulation','communication','radioSet','lateActivation','hidden',
         'hiddenOnPlanner','hiddenOnMFD','taskSelected','uncontrolled','start_time','visible'}
UNIT = {'livery_id','onboard_num','ropeLength','hardpoint_racks','parking_landing','CanopyOpen'}
NAMES = {'onboard_num':'Tail number','livery_id':'Livery','ropeLength':'Sling rope length',
         'frequency':'Group frequency (MHz)','modulation':'Group modulation','fuel':'Fuel (kg)',
         'flare':'Flares','chaff':'Chaff','gun':'Gun ammunition (%)','ammo_type':'Ammunition type',
         'start_time':'Start time (seconds)','radioSet':'Use group radio','communication':'Communication',
         'hiddenOnMFD':'Hidden on MFD','lateActivation':'Late activation','hiddenOnPlanner':'Hidden on planner'}


def scalars(text,a,b):
    depth=0
    cursor=a
    for token in TOKEN.finditer(text,a,b):
        if token[0]=='{':
            depth+=1
        elif token[0]=='}':
            depth-=1
        elif depth==1 and token[0].startswith('"') and token.start()>=cursor:
            hit=LITERAL.match(text,token.end())
            if hit:
                yield unquote(token[0]),hit
                cursor=hit.end()
    # Numeric keys occur in radio, callsign and module-specific arrays.
    depth=0
    cursor=a
    for token in TOKEN.finditer(text,a,b):
        if depth==1:
            for k in re.finditer(r'\[(\d+)\s*(?=\])',text[cursor:token.start()]):
                hit=LITERAL.match(text,cursor+k.end())
                if hit:
                    yield k[1],hit
        if token[0]=='{':
            depth+=1
        elif token[0]=='}':
            depth-=1
        cursor=token.end()


@dataclass
class Option:
    section:str
    name:str
    start:int
    end:int
    raw:str
    key:str
    choices:dict|None=None
    station:int=0
    span:tuple|None=None
    path:tuple=()

    def choice_code(self,value):
        # MIZs and older profiles can spell the same number as 1, 1.0 or 1e0.
        if (self.choices and value not in self.choices and not self.raw.startswith('"')
                and self.raw not in ('true','false') and re.fullmatch(r'[-+]?[\d.]+(?:[Ee][-+]?\d+)?',value)):
            try:
                number=Decimal(value)
                return next((k for k in self.choices if Decimal(k)==number),value)
            except InvalidOperation:
                pass
        return value

    def value(self):
        return unquote(self.raw) if self.raw.startswith('"') else self.choice_code(self.raw)

    def display(self,value):
        return (self.choices or {}).get(value,value)

    def encode(self,value):
        if value==self.value():
            return self.raw
        if any(ord(c)<32 or ord(c)==127 for c in value):
            raise ValueError('Use a single line of text.')
        if self.choices and value not in self.choices and self.key!='livery_id':
            raise ValueError('Choose an available option.')
        if self.raw.startswith('"') or self.station:
            if self.key in ('STN_L16','SADL_TN') and (len(value)!=len(self.value()) or not re.fullmatch('[0-7]+',value)):
                raise ValueError('Use the original number of octal digits (0–7).')
            return quote(value)
        if self.raw in ('true','false'):
            if value not in ('true','false'):
                raise ValueError('Choose On or Off.')
            return value
        if not re.fullmatch(r'-?\d+(?:\.\d+)?',value) or not math.isfinite(float(value)):
            raise ValueError('Enter a finite number.')
        v=float(value)
        # Explicit lists can mix whole and fractional IDs, e.g. MB-339A gun bursts.
        if self.section=='Module options' and not self.choices and self.raw.lstrip('-').isdigit() and not value.lstrip('-').isdigit():
            raise ValueError('Use a whole-number module code.')
        if self.key in ('fuel','gun','ammo_type','chaff','flare','start_time','ropeLength') and v<0:
            raise ValueError('Use a non-negative value.')
        if self.key=='gun' and v>100:
            raise ValueError('Gun ammunition must be between 0 and 100%.')
        if self.key in ('chaff','flare','ammo_type') and not value.isdigit():
            raise ValueError('Enter a whole number.')
        if self.key=='frequency' or 'channels /' in self.name:
            if not 0<v<=2000:
                raise ValueError('Enter a valid frequency in MHz.')
        if self.key.startswith('LaserCode') and not 1<=v<=8:
            raise ValueError('Laser code digits must be 1–8.')
        return value


def options(model,slot):
    if not slot.safe or slot.count!=1:
        raise ValueError('Only single-aircraft player groups can be edited here.')
    text=model.m[slot.start:slot.end]
    records={path[1:]:(a,b) for path,a,b in tables(text)}
    result=[]
    for path,(a,b) in records.items():
        suffix=path[2:]
        if not path:
            section='Flight'
        elif path[:2]!=('units','1'):
            continue
        elif not suffix:
            section='Aircraft'
        elif suffix==('payload',):
            section='Payload'
        elif suffix[0]=='AddPropAircraft':
            section='Module options'
        elif suffix[0]=='Radio':
            section='Radio '+(suffix[1] if len(suffix)>1 else 'presets')
        elif suffix[0]=='datalinks' and 'settings' in suffix:
            section='Datalink'
        elif suffix==('callsign',):
            section='Callsign'
        else:
            continue
        for key,hit in scalars(text,a,b):
            if (not path and key not in GROUP) or (path and not suffix and key not in UNIT):
                continue
            if section=='Payload' and key not in ('fuel','gun','chaff','flare','ammo_type'):
                continue
            raw=hit[1]
            title=NAMES.get(key,re.sub(r'(?<=[a-z])(?=[A-Z])',' ',key).replace('_',' '))
            if section=='Callsign':
                title={'1':'Callsign ID','2':'Flight number','3':'Aircraft number','name':'Display name'}.get(key,key)
            elif len(suffix)>1:
                title=' / '.join([*suffix[2 if suffix[0]=='Radio' else 1:],title])
            choices=None
            if raw in ('true','false'):
                choices={'true':'On','false':'Off'}
            elif (key=='modulation' or 'modulations' in suffix) and raw in ('0','1'):
                choices={'0':'AM','1':'FM'}
            elif key=='livery_id':
                choices=dict(CATALOG.get(slot.aircraft,{}))
                choices[unquote(raw)]=choices.get(unquote(raw),unquote(raw))
            elif not raw.startswith('"') and (menu:=numeric_menu(slot.aircraft,suffix,key)):
                title,codes=menu
                choices={str(code):name for code,name in codes.items()}
            left,right=hit.span(1)
            option=Option(section,title,slot.start+left,slot.start+right,raw,key,choices,path=path+(key,))
            if choices and option.value() not in choices:
                choices[raw]=f'Imported value ({raw})'
            result.append(option)
    base=('units','1','payload','pylons')
    if base in records:
        catalogue=model.ai.catalog
        supported=catalogue['aircraft'].get(slot.aircraft,{})
        present={p[-1] for p in records if p[:-1]==base and p[-1].isdigit()}
        for number in sorted(present|set(supported),key=int):
            data=records.get(base+(number,))
            span=None
            raw='""'
            left=right=slot.start+records[base][0]+1
            if data:
                a,b=data
                body=text[a:b]
                match=re.fullmatch(r'\{\s*\["CLSID"\]\s*=\s*('+STR+r')\s*,?\s*}',body)
                prefix=re.search(r'\['+number+r'\]\s*=\s*$',text[:a])
                if not match or not prefix:
                    continue  # Do not discard store-specific fuze or mission data.
                end=re.match(r'\s*[,;]?',text[b:]).end()
                span=(slot.start+prefix.start(),slot.start+b+end)
                raw=match[1]
                left,right=(slot.start+a+k for k in match.span(1))
            choices={'':'Empty'}
            for clsid in supported.get(number,[]):
                choices[clsid]=label(clsid,catalogue)
            if unquote(raw):
                choices[unquote(raw)]=label(unquote(raw),catalogue)
            result.append(Option('Pylons','Station '+number,left,right,raw,'CLSID',choices,int(number),span,base+(number,'CLSID')))
    return sorted(result,key=lambda o:(o.section, re.sub(r'\d+',lambda m:m[0].zfill(6),o.name)))


def edits(model):
    for gid,changes in model.player_options.items():
        if gid in model.disabled:
            continue
        for option,value in changes:
            raw=option.encode(value)
            if option.station and not value and option.span:
                yield *option.span,''
            elif option.station and option.start==option.end:
                yield option.start,option.end,'['+str(option.station)+'] = {["CLSID"] = '+raw+'}, '
            else:
                yield option.start,option.end,raw
