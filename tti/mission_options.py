"""DCS mission enforcement. Never execute Lua or modify the pilot's options file."""
import json
import re
from tti.core import TOKEN, STR

NAMES = dict(permitCrash='Crash auto-recovery',externalViews='External views',
    optionsView='F10 view options',labels='Labels',spottingDot='Spotting dots',
    easyFlight='Simplified flight model',immortal='Immortal',fuel='Unlimited fuel',
    weapons='Unlimited weapons',easyCommunication='Easy communication',radio='Radio assists',
    unrestrictedSATNAV='Unrestricted SATNAV',padlock='Padlock',wakeTurbulence='Wake turbulence',
    geffect='G-effects',accidental_failures='Random system failures',gWarmUp='G warm-up in the air',
    miniHUD='Mini HUD',cockpitVisualRM='Cockpit visual recon mode',userMarks='F10 map user marks',
    civTraffic='Civilian traffic',birds='Birds',cockpitStatusBarAllowed='Cockpit status bar',
    RBDAI='Battle damage assessment',deck_crew='Supercarrier deck crew')
CHOICES = dict(
    optionsView={'optview_onlymap':'Map only','optview_myaircraft':'My aircraft',
                 'optview_allies':'Fog of war','optview_onlyallies':'Allies only','optview_all':'All'},
    labels={0:'No labels',1:'Full',2:'Abbreviated',3:'Dot only',4:'Neutral dot'},
    spottingDot={3:'Auto',0:'DCS value 0',1:'DCS value 1',2:'DCS value 2'},
    geffect={'realistic':'Simulation','reduced':'Reduced','none':'Off'},
    civTraffic={'':'Off','low':'Low','medium':'Medium','high':'High'})
CARRIER = ('Supercarrier',)
SCALAR = re.compile(r'\]\s*=\s*('+STR+r'|true|false|\d+)(?=\s*[,;}])\s*[,;]?')


def describe(key,value):
    if value is None:
        return 'Pilot settings'
    if key=='birds':
        return f'{value}%'
    return CHOICES.get(key,{True:'On',False:'Off'}).get(value,str(value))


def valid(key,value):
    if key in CHOICES:
        return type(value) is type(next(iter(CHOICES[key]))) and value in CHOICES[key]
    if key=='birds':
        return type(value) is int and 0<=value<=100
    return type(value) is bool


def entries(source, defaults=False):
    stack=[]
    for tok in TOKEN.finditer(source):
        if tok[0]=='{':
            key=re.search(r'\["(\w+)"\]\s*=\s*$',source[max(0,tok.start()-90):tok.start()])
            stack.append(key[1] if key else '')
            if not defaults and stack in ([''],['','forcedOptions'],['','forcedOptions','Supercarrier']):
                yield tuple(stack[1:]),None,None,tok.end()
        elif tok[0]=='}':
            if stack:
                stack.pop()
        elif tok[0].startswith('"') and tok[0][1:-1] in NAMES:
            key=tok[0][1:-1]
            if defaults:
                if key=='deck_crew':
                    if stack[-1]!='Supercarrier':
                        continue
                elif len(stack)!=2 or stack[-1] not in ('difficulty','graphics'):
                    continue
            elif stack!=['','forcedOptions']+(['Supercarrier'] if key=='deck_crew' else []):
                continue
            match=SCALAR.match(source,tok.end())
            if match and source[tok.start()-1]=='[':
                yield (),key,json.loads(match[1]),(tok.start()-1,match.end(),*match.span(1))
            else:
                yield (),key,None,None


class MissionOptions:
    def __init__(self,source,options=''):
        self.original={}
        self.changes={}
        self.blocked=set()
        self.spans={}
        self.defaults={k:next(iter(CHOICES[k])) if k in CHOICES else 0 if k=='birds' else False for k in NAMES}
        for _,key,value,_ in entries(options,True):
            if valid(key,value):
                self.defaults[key]=value
        self.positions={}
        self.has_table=False
        for path,key,value,span in entries(source):
            if key is None:
                if path==('forcedOptions',):
                    self.has_table=True
                self.positions[path[1:]]=span
            elif key in self.original or not valid(key,value):
                self.blocked.add(key)
            else:
                self.original[key]=value
                self.spans[key]=span
        if not self.positions:
            self.blocked.update(NAMES)

    def validate(self,changes):
        for key,value in changes.items():
            if key not in NAMES or key in self.blocked or (value is not None and not valid(key,value)):
                raise ValueError('Unsupported mission option '+str(key))

    def edits(self):
        self.validate(self.changes)
        inserts={():[],CARRIER:[]}
        for key,value in self.changes.items():
            if key in self.spans:
                a,b,start,end=self.spans[key]
                yield (a,b,'') if value is None else (start,end,json.dumps(value))
            elif value is not None:
                path=CARRIER if key=='deck_crew' else ()
                inserts[path].append(f'["{key}"] = {json.dumps(value)},')
        if inserts[CARRIER]:
            text=' '.join(inserts[CARRIER])
            if CARRIER in self.positions:
                pos=self.positions[CARRIER]
                yield pos,pos,text
            else:
                inserts[()].append('["Supercarrier"] = {'+text+'},')
        if inserts[()]:
            pos=self.positions[()]
            text='\n\t\t'+'\n\t\t'.join(inserts[()])+'\n\t'
            yield pos,pos,text if self.has_table else '\n\t["forcedOptions"] = {'+text+'},\n'
