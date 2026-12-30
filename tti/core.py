"""Non-executing Lua source editor for the supplied TTI mission format."""
import re, json, zipfile, pathlib, tempfile, os
from dataclasses import dataclass, replace
from collections import Counter, namedtuple

EditState = namedtuple('EditState', (
    'settings additions buildables use_saved options weather wind liveries disabled starts '
    'player_options loadouts kneeboard startup_guides zones bullseye positions us_carrier mods'
))

from tti import native_jtac, tic
from tti.carrier_settings import AUDIENCES, NOTIFICATIONS
from tti.compatibility import KEYS, SETTINGS, inspect as compatibility_info
from tti.rosters import databases,pool_side,role

ROOT = pathlib.Path(__file__).resolve().parent.parent
REF = ROOT / 'reference'
STR = r'"(?:[^"\\]|\\[\s\S])*"'
TOKEN = re.compile(r'--\[\[.*?\]\]|--[^\n]*|'+STR+r'|\[\[.*?\]\]|[{}]',re.S)
ASSIGN = re.compile(r'^(\s*)([A-Za-z_]\w*)(\s*=\s*)(true|false|' + STR + r'|[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)(?=\s*(?:--.*)?$)')
POOL = re.compile(r'^(\s*)(--\s*)?("(?:[^"\\]|\\.)*")(\s*,?\s*(?:--.*)?)$')
TABLE = re.compile(r'^\s*(\w+)\s*=\s*\{')
def unquote(s):
    return re.sub(r'\\([\s\S])',lambda m: {'n':'\n','r':'\r','t':'\t','\n':'\n','"':'"','\\':'\\'}.get(m[1],m[0]),s[1:-1])
def quote(s):
    return '"'+s.replace('\\','\\\\').replace('"','\\"').replace('\n','\\\n').replace('\r','\\r').replace('\t','\\t')+'"'
def canonical(p): return re.sub(r'\(\d+\)(?=\.lua$)','',p.name)
def anchor(s): return re.search(r'^\s*([A-Za-z_]\w*)\s*=',s,re.M)[1]
def patches(s, edits):
    for a,b,v in sorted(edits,reverse=True): s=s[:a]+v+s[b:]
    return s
@dataclass
class Field:
    line:int; key:str; value:str; context:str; kind:str; table:str=''
# Keep legacy settings in the mission source, outside the editable field list.
SEQUENCE_KEYS = frozenset({'enableMissionsSequence'} | {
    role + 'MaxMissionA2gSequence' for role in ('mr', 'ag', 'agh', 'inf', 'as', 'sead')
})

def fields(s):
    table=''; comments=[]; block=False
    for i,line in enumerate(s.splitlines()):
        if re.match(r'^\s*--\[\[',line): block=True
        if block:
            if ']]' in line: block=False
            continue
        if TABLE.match(line): table=TABLE.match(line)[1]; comments=[]; continue
        if re.match(r'^\s*}',line): table=''; comments=[]; continue
        if table:
            p=POOL.match(line)
            if p and table==tic.REFERENCES:
                yield Field(i,table+'.'+unquote(p[3]),'false' if p[2] else 'true','','bool',table)
                continue
            if p: yield Field(i,unquote(p[3]),'false' if p[2] else 'true',' '.join(comments[-3:]),'pool',table); continue
        else:
            a=ASSIGN.match(line)
            if a and a[2] not in KEYS and a[2] not in SEQUENCE_KEYS:
                if a[2] == NOTIFICATIONS:
                    kind = 'carrier_notice'
                else:
                    kind = 'bool' if a[4] in ('true','false') else 'string' if a[4].startswith('"') else 'number'
                yield Field(i,a[2],a[4],' '.join(comments[-3:]),kind)
                continue
        if line.strip().startswith('--'): comments.append(line.strip().lstrip('-').strip())
        elif not line.strip(): comments=[]
def edit_script(s, changes):
    lines=s.splitlines(keepends=True)
    for f in fields(s):
        if f.line not in changes: continue
        v=changes[f.line]
        if v==f.value: continue
        if not isinstance(v,str):
            raise ValueError(f'Invalid Lua value for {f.key}.')
        line=lines[f.line]; eol=line[len(line.rstrip('\r\n')):]; line=line.rstrip('\r\n')
        if f.kind=='pool' or f.table==tic.REFERENCES:
            if v not in ('true','false'): raise ValueError(f.key)
            p=POOL.match(line); line=p[1]+('' if v=='true' else '--')+p[3]+p[4]
        else:
            if f.kind=='carrier_notice' and (not isinstance(v,str) or v not in AUDIENCES):
                raise ValueError('Invalid carrier movement notification setting.')
            if f.kind=='bool' and v not in ('true','false'): raise ValueError(f.key)
            if f.kind=='number' and not re.fullmatch(r'[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?',v): raise ValueError(f.key)
            if f.kind=='string' and not re.fullmatch(STR,v): raise ValueError(f.key)
            a=ASSIGN.match(line); line=line[:a.start(4)]+v+line[a.end(4):]
        lines[f.line]=line+eol
    return ''.join(lines)
def script_tokens(m, anchors):
    found={}
    for match in TOKEN.finditer(m):
        raw=match[0]
        if not raw.startswith('"') or not any(a in raw for a in anchors): continue
        outer=unquote(raw); inner=outer; wrapped=False
        if outer.startswith('a_do_script('):
            inner_match=re.fullmatch(r'a_do_script\(('+STR+r')\);?',outer,re.S)
            if not inner_match: continue
            inner=unquote(inner_match[1]); wrapped=True
        for a in anchors:
            if re.search(r'^\s*'+re.escape(a)+r'\s*=',inner,re.M):
                found.setdefault(a,[]).append((match.start(),match.end(),inner,wrapped,outer.endswith(';')))
    return found
@dataclass
class Slot:
    group_id:int; name:str; aircraft:str; count:int; start:int; end:int; parent:int; index:int; safe:bool; reason:str
    pending:bool=False
def groups(m):
    # Scan balanced Lua tables without interpreting any executable script.
    stack=[]; slots=[]
    for tok in TOKEN.finditer(m):
        if tok[0]=='{': stack.append(tok.start())
        elif tok[0]=='}':
            start=stack.pop(); end=tok.end()
            pre=m[max(0,start-70):start]
            idx=re.search(r'\[(\d+)\]\s*=\s*$',pre)
            if not idx: continue
            # Only group tables have a direct groupId; use indentation of closing brace.
            indent=m[m.rfind('\n',0,tok.start())+1:tok.start()]
            if indent.strip(): continue
            body=m[start:end]; direct=re.compile(r'^'+re.escape(indent)+r'\t\["(\w+)"\]\s*=\s*([^\n]+)',re.M)
            d=dict(direct.findall(body))
            if 'groupId' not in d or 'units' not in d: continue
            skills=re.findall(r'\["skill"\]\s*=\s*"([^"]+)"',body)
            count=sum(s in ('Client','Player') for s in skills)
            if not count: continue
            gid=int(d['groupId'].rstrip(',')); name=unquote(d['name'].rstrip(','))
            types=re.findall(r'\["skill"\]\s*=\s*"(?:Client|Player)"[\s\S]*?\["type"\]\s*=\s*("(?:[^"\\]|\\.)*")',body)
            aircraft=', '.join(dict.fromkeys(map(unquote,types))) or 'Aircraft'
            a=start-len(idx[0]); b=end
            tail=re.match(r',?[^\S\n]*(?:--[^\n]*)?\n?',m[b:]); b+=len(tail[0])
            # Availability is controlled by the mission author. Only mixed AI/client
            # groups are structurally unsafe to remove as a whole.
            safe=count==len(skills)
            slots.append(Slot(gid,name,aircraft,count,a,b,stack[-1],int(idx[1]),safe,'Mixed AI/client group' if not safe else ''))
    return slots

class Mission:
    @property
    def us_carrier(self):
        # Era and ship activation may be edited directly, by Quickstart or by a preset.
        return self._us_carrier and self._us_carrier.effective(self)

    @us_carrier.setter
    def us_carrier(self, carrier):
        self._us_carrier = carrier

    def __init__(self,path):
        self.kneeboard=None  # Non-UI exports preserve all original pages by default.
        self.kneeboard_style = None  # Local print preference, outside mission history and presets.
        self.map_plan=None
        self.player_options={}
        self.bullseye=None
        self.zone_edit=None
        self.zone_backup=None
        self.path=pathlib.Path(path); self.reference={canonical(p):p.read_text(encoding='utf-8-sig') for p in REF.glob('*.lua')}
        with zipfile.ZipFile(path) as z:
            if len(set(z.namelist()))!=len(z.namelist()): raise ValueError('Duplicate archive entries')
            from tti.startup import existing_guides
            self.original_guides = self.startup_guides = existing_guides(z.namelist())
            self.m=z.read('mission').decode('utf-8'); self.entries=len(z.namelist()); self.database=databases(z)
            from tti.mod_aircraft import imported
            self.mods = ()
            self.mod_keys = set()
            self.first_mod_id = None
            self.imported_mods = imported(z)
            self.mod_types = {}
            for mod in self.imported_mods:
                if mod.aircraft in self.mod_types or mod.templates().keys() & self.database.keys():
                    raise ValueError('Conflicting mod aircraft in this mission.')
                self.mod_types[mod.aircraft] = mod
                self.database.update(mod.templates())
            from tti.ai_loadouts import AIModel
            from tti.operations import Liveries, controller, start_of
            self.liveries=Liveries(z)
            self.ai=AIModel(z,self.liveries)
            for source in self.ai.sources.values():
                for key,typ in re.findall(r'livery_id\s*=\s*((?:blue|red)_\w+_livery_id)[^\n{}]*?\btype\s*=\s*"([^"]+)"',source):
                    self.liveries.types[key]=typ
            self.boss_path,self.controller=controller(z)
            from tti.weather import Weather
            self.weather = Weather(self.m)
            from tti.mission_options import MissionOptions
            self.options = MissionOptions(self.m,z.read('options').decode('utf8',errors='replace') if 'options' in z.namelist() else '')
            self.wind={}
            self.start_changes={}
            from tti.settings_source import SettingsSource
            self.anchors={anchor(s):name for name,s in self.reference.items()}
            self.tokens=script_tokens(self.m,[*self.anchors,'mission_settings_load_from'])
            self.source = SettingsSource(z,self.m,self.anchors,self.tokens)
            self.use_saved = self.source.original
            self.scripts = self.source.scripts
            ground_script = 'l10n/DEFAULT/Ground Missions.lua'
            from tti.zones import supports_convoys
            ground = (z.read(ground_script) if ground_script in z.namelist()
                      and z.getinfo(ground_script).file_size < 4*1024**2 else b'')
            self.free_angles = b'-- TTI clockwise bearings.' in ground
            self.dynamic_convoys = supports_convoys(ground)
            # Both script revisions use the same mission version.
            rat = 'l10n/DEFAULT/RAT.lua'
            self.cold_war_cvn = (rat in z.namelist() and z.getinfo(rat).file_size < 4*1024**2
                                 and b'local function startCvnTraffic(' in z.read(rat))
            enabled = re.search(rb'(?m)^[ \t]*enable_convoy_missions\s*=\s*(true|false)\b', ground)
            self.convoys_enabled = enabled[1] == b'true' if enabled else None
            from tti.ctld import Buildables, SOURCE
            self.ctld = Buildables(self.scripts.get(SOURCE,''),self.database)
            self.compatibility=compatibility_info(self.scripts.get(SETTINGS,''))
            from tti.lua_audit import runtime_checks, revision_conflict
            self.revision_warning = revision_conflict(self.path, self.compatibility)
            self.runtime_findings = runtime_checks(z, self.ai.sources)
            if self.compatibility.blocked:
                raise ValueError(self.compatibility.state+' • '+self.compatibility.detail+
                                 '\nChoose Help → Check for Updates → Configurator.')
        self.slots=groups(self.m)
        self.starts={s.group_id:v for s in self.slots if (v:=start_of(self.m,s))}
        self.changes={}; self.disabled=set(); self.additions={}
        self._original_fields = {}
        from tti.carrier_slots import index_decks
        index_decks(self)
    def add_mod(self, mod):
        from tti.mod_aircraft import resource_plan, stage
        resource_plan(self)
        stage(self, (*self.mods, mod))

    def airbase_defenses(self):
        return sorted(k for k, (side, domain, _) in self.database.items()
                      if side == 'blue' and domain == 'ground' and k.startswith('blue_aa_'))

    def roster_candidates(self,name,table):
        fs=[f for f in fields(self.scripts[name]) if f.table==table and f.kind=='pool']
        keys={f.key for f in fs}; side=pool_side(table,keys)
        domain='air' if 'Air Mission' in name or name.startswith('RAT') else 'ground'
        roles={role(k) for k in keys}
        # Only appropriate template families observed in the target pool; no cross-coalition templates.
        return {k for k,(s,d,_) in self.database.items() if s==side and d==domain and role(k) in roles}
    def roster(self,name,table):
        return {f.key for f in fields(self.edited()[name]) if f.table==table and f.kind=='pool' and f.value=='true'}
    def set_roster_unit(self,name,table,key,enabled):
        fs=[f for f in fields(self.scripts[name]) if f.kind=='pool' and f.table==table and f.key==key]
        additions=self.additions.setdefault(name,{}).setdefault(table,set())
        if enabled and key not in self.roster_candidates(name,table):raise ValueError('Template is not eligible for this coalition / pool.')
        if fs:
            for f in fs:self.changes.setdefault(name,{})[f.line]='true' if enabled else 'false'
        elif enabled:additions.add(key)
        else:additions.discard(key)
    def edited(self):
        result={}
        if not self.additions.keys()<=self.scripts.keys():raise ValueError('Unknown roster source')
        for name,s in self.scripts.items():
            edited=edit_script(s,self.changes.get(name,{}))
            for table,keys in self.additions.get(name,{}).items():
                if not keys:continue
                if not keys<=self.roster_candidates(name,table):raise ValueError('Invalid database template for '+table)
                match=re.search(r'^\s*'+re.escape(table)+r'\s*=\s*\{[^\n]*\n',edited,re.M)
                if not match:raise ValueError('Missing pool '+table)
                # Insert at start so existing final entry need not have a trailing comma.
                eol='\r\n' if '\r\n' in edited else '\n'
                edited=edited[:match.end()]+''.join(quote(k)+','+eol for k in sorted(keys))+edited[match.end():]
            from tti.operations import CARRIER,add_wind
            if name==CARRIER and self.wind:
                edited=add_wind(edited,self.wind)
            from tti.ctld import SOURCE
            if name == SOURCE:
                edited = self.ctld.render(edited)
            result[name]=edited
        return result
    def carrier_edits(self):
        ship = self.us_carrier
        if ship and ship.edited:
            hull = ship.edit(self.m)
            if ship.changed:
                yield hull
                if not self.map_plan:
                    from tti.map_plan import linked_start_edits
                    yield from linked_start_edits(self)

    def validate(self, *, by_page=None):
        from tti.qol import location
        errors=[]; vals={}; sources={}
        def report(page, message):
            errors.append(message)
            if by_page is not None:
                by_page.setdefault(page, []).append(message)
        def pool_page(name):
            return 4 if name.startswith('Air Mission') else 5 if name.startswith('Ground Mission') else 6 if name.startswith('RAT') else 8
        try: edited=self.edited()
        except ValueError as exc:
            report(0, str(exc))
            return errors
        for name,s in edited.items():
            pools=Counter(); active=Counter()
            for f in fields(s):
                if f.kind=='pool': pools[f.table]+=1; active[f.table]+=f.value=='true'
                else: vals[f.key]=f.value; sources[f.key]=name
            # Only newly emptied pools are blocked; preserve preexisting empty pools.
            old=Counter(f.table for f in fields(self.scripts[name]) if f.kind=='pool' and f.value=='true')
            for p in pools:
                if old[p] and not active[p]: report(pool_page(name), f'{name}: {p} would become empty')
        # Preserve pre-existing missing entries on legacy imports, but do not
        # let a preset reactivate disabled templates absent from this archive.
        for name, changes in self.changes.items():
            for f in fields(self.scripts[name]):
                if f.line not in changes or changes[f.line] == f.value:
                    continue
                if f.kind == 'pool' and changes[f.line] == 'true' and f.key not in self.database:
                    report(pool_page(name), f'{f.key} is unavailable in this mission ({f.table}).')
                if f.key.startswith('mainAirbaseAntiAirType_') and unquote(changes[f.line]) not in self.airbase_defenses():
                    report(5, f'{f.key} requires a Blue air defense template from this mission.')
        for message in tic.errors(vals): report(5, message)
        if issue := native_jtac.channel_error(vals):
            report(5, issue)
        from tti.directions import direction_errors
        for message in direction_errors(vals,self.free_angles): report(13, message)
        for k,v in vals.items():
            if k.endswith('Min') and k[:-3]+'Max' in vals:
                try:
                    if float(v)>float(vals[k[:-3]+'Max']): report(location(sources[k],k)[0], f'{k} exceeds maximum')
                except ValueError: pass
        choices={'mission_era':{'modern','cold_war','korean_war','ww2'}}
        for k in vals:
            if k.endswith('_ObjectiveType'): choices[k]={'vehicle','structure','random'}
            if k.endswith('_ObjectiveSize'): choices[k]={'small','medium','large','random'}
        for k,allowed in choices.items():
            if k in vals and unquote(vals[k]) not in allowed: report(location(sources[k],k)[0], f'{k}: select one of '+', '.join(sorted(allowed)))
        if self.slots and not any(s.group_id not in self.disabled for s in self.slots): report(2, 'At least one player aircraft slot must be enabled before exporting a flyable mission.')
        from tti.carrier_slots import blocked_slots
        blocked = blocked_slots(self)
        for s in self.slots:
            if s.group_id in self.disabled and not s.safe: report(2, f'Cannot remove {s.name}: {s.reason}')
            if s.group_id in blocked and s.group_id not in self.disabled:
                report(2, f'{s.name} cannot spawn on {blocked[s.group_id]}. Enable the ship in Carrier Settings or disable this slot.')
        from tti.operations import CARRIER,wind_values,validate_wind,start_edits,WIND
        from tti.navigation import edits as blue_edits
        from tti.player_options import edits as player_edits
        checks = [
            (10, lambda: blue_edits(self)),
            (2, lambda: list(player_edits(self))),
            (7, lambda: list(self.carrier_edits())),
            (10, lambda: self.map_plan and (self.map_plan.count() or (self.us_carrier and self.us_carrier.changed))
                         and list(self.map_plan.edits())),
            (14, lambda: self.options.validate(self.options.changes)),
            (11, lambda: self.weather.validate(self.weather.changes)),
            (2, lambda: list(start_edits(self))),
            (9, lambda: self.liveries.changes and self.liveries.render()),
        ]
        for page, check in checks:
            try: check()
            except ValueError as exc: report(page, str(exc))
        try:
            wind=wind_values(edited[CARRIER])
            if WIND.keys() <= wind.keys():
                validate_wind(wind)
            if wind.get('carrier_wod_enable')=='true' and self.controller!='native' and not (self.controller=='legacy' and self.wind) and (self.wind or wind != wind_values(self.scripts[CARRIER])):
                report(7, 'No recognized wind controller. Update AIRBOSS in the source mission first.')
        except ValueError as exc:
            report(7, str(exc))
        return errors
    def render(self,saved=None):
        from tti.settings_source import switch
        if saved is None:
            saved = self.use_saved
        if saved and self.source.issue:
            raise ValueError(self.source.issue)
        errors=self.validate()
        if errors: raise ValueError('\n'.join(errors))
        from tti.operations import start_edits
        edits=list(start_edits(self))+list(self.weather.edits())+list(self.options.edits()); edited=self.edited()
        for a,name in self.anchors.items():
            new=edited[name]
            for start,end,old,wrapped,semi in self.tokens.get(a,[]):
                if old!=new: edits.append((start,end,quote('a_do_script('+quote(new)+')'+(';' if semi else '')) if wrapped else quote(new)))
        for start,end,old,wrapped,semi in self.tokens.get('mission_settings_load_from',[]):
            new=switch(old,saved)
            if old!=new: edits.append((start,end,quote('a_do_script('+quote(new)+')'+(';' if semi else '')) if wrapped else quote(new)))
        # Remove complete client groups and compact all subsequent numeric keys in their parent group array.
        removed=[s for s in self.slots if not s.pending and s.group_id in self.disabled]
        for s in removed: edits.append((s.start,s.end,''))
        for parent in set(s.parent for s in removed):
            depth=0
            for t in TOKEN.finditer(self.m,parent):
                if t[0]=='{':
                    if depth==1:
                        p=re.search(r'\[(\d+)\]\s*=\s*$',self.m[max(parent,t.start()-70):t.start()])
                        if p:
                            idx=int(p[1]); shift=sum(s.parent==parent and s.index<idx for s in removed)
                            if shift and not any(s.parent==parent and s.index==idx for s in removed):
                                pos=t.start()-len(p[0])+1; edits.append((pos,pos+len(p[1]),str(idx-shift)))
                    depth+=1
                elif t[0]=='}':
                    depth-=1
                    if depth==0: break
        from tti.navigation import edits as blue_edits
        edits.extend(blue_edits(self))
        from tti.player_options import edits as player_edits
        edits.extend(player_edits(self))
        edits.extend(self.carrier_edits())
        if self.map_plan:
            edits.extend(self.map_plan.edits())
        if self.map_plan and self.map_plan.has_zone_edits():
            a,b = self.map_plan.zone_span
            body = self.zone_edit[2] if self.zone_edit else self.m[a:b]
            edits.append((a,b,self.map_plan.zone_body(body)))
        elif self.zone_edit:
            edits.append(self.zone_edit)
        from tti.mod_aircraft import inject
        return inject(self, patches(self.m,edits))
    def export(self,target,saved=None,*,tag_briefing=False):
        if saved is None: saved=self.use_saved
        target=pathlib.Path(target)
        if target.resolve()==self.path.resolve() or target.exists(): raise ValueError('Choose a new output filename; originals are never overwritten.')
        data=self.render(saved).encode(); ai_data=self.ai.rendered()
        if self.map_plan and self.map_plan.tankers:
            from tti.map_plan import tanker_source
            key = self.map_plan.source
            script = ai_data[key].decode('utf8') if key in ai_data else self.ai.sources[key]
            ai_data[key] = tanker_source(script,self.map_plan.tankers).encode('utf8')
        ai_data.update(self.source.replacements(self.edited(),saved))
        if self.mods:
            from tti.mod_aircraft import RESOURCE, SCRIPT, database_script, resource_plan
            ai_data[RESOURCE] = resource_plan(self)[0].encode('utf-8')
            ai_data[SCRIPT] = database_script(self)
        from tti.operations import FILES,BOSS
        if self.liveries.changes:
            if not self.liveries.path:
                raise ValueError('Mission has no embedded livery file. Export the standalone Lua instead.')
            ai_data[self.liveries.path]=self.liveries.render()
        if self.controller=='legacy' and self.wind:
            ai_data[self.boss_path]=(FILES/BOSS).read_bytes()
        # A card-only export must never normalize scripts or mission table contents.
        if not self.edit_count(include_kneeboard=False) and saved == self.source.original:
            data = self.m.encode()
            ai_data.clear()
        from tti.kneeboard import MODES, PAGE, NAV_PAGE, owns
        pages = {}
        if self.kneeboard is not None and self.kneeboard != MODES[2]:
            from tti.kneeboard_ui import jpeg, startup_jpeg
            from tti.startup import GUIDES, START_PAGES
            pages[PAGE] = jpeg(self,self.kneeboard,saved)
            if self.kneeboard == MODES[0]:
                pages[NAV_PAGE] = jpeg(self,self.kneeboard,saved,navigation=True)
            for key in self.startup_guides:
                guide = GUIDES[key]
                for index in range(len(guide.pages)):
                    pages[guide.filename(index)] = startup_jpeg(guide,self.kneeboard_style,index)
            replaced = {NAV_PAGE.casefold(), *(path.casefold() for path in START_PAGES)}
        fd,tmp=tempfile.mkstemp(dir=target.parent,suffix='.miz'); os.close(fd)
        try:
            with zipfile.ZipFile(self.path) as src,zipfile.ZipFile(tmp,'w') as dest:
                dest.comment=src.comment
                # Player-facing copies include the era. Internal zone backups preserve the title.
                if tag_briefing:
                    from tti.identity import current_era, tag_sortie
                    data = tag_sortie(data, src, ai_data, current_era(self))
                for info in src.infolist():
                    if pages and (owns(info.filename) or info.filename.replace('\\','/').casefold() in replaced):
                        continue
                    dest.writestr(info,data if info.filename=='mission' else ai_data.get(info.filename,src.read(info)))
                if self.mods and not self.imported_mods:
                    dest.writestr(SCRIPT, ai_data[SCRIPT], compress_type=zipfile.ZIP_DEFLATED)
                for name, image in pages.items():
                    dest.writestr(name,image)
            with zipfile.ZipFile(tmp) as check:
                if check.testzip(): raise ValueError('ZIP integrity failure')
            os.replace(tmp,target)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)
    def save_games(self,parent):
        if self.validate(): raise ValueError('\n'.join(self.validate()))
        if self.source.issue: raise ValueError(self.source.issue)
        parent = pathlib.Path(parent)
        if parent.name.casefold()==self.source.folder.casefold():
            raise ValueError('Select the parent DCS profile folder to avoid nesting '+self.source.folder)
        out=parent/self.source.folder
        if out.exists(): raise FileExistsError(f'{out} already exists. Back it up or choose an empty staging folder.')
        out.mkdir(exist_ok=False)
        for name,s in self.edited().items(): (out/name).write_text(s,encoding='utf-8',newline='\n')
        return out
    def changed_settings(self):
        """Look up only edited lines. The source scripts stay fixed for this mission."""
        from tti.qol import different
        changed = {}
        for name, edits in self.changes.items():
            if not edits:
                continue
            if name not in self._original_fields:
                self._original_fields[name] = {f.line: f for f in fields(self.scripts[name])}
            original = self._original_fields[name]
            for line, value in edits.items():
                if line in original and different(self, name, original[line]):
                    changed[name, line] = value
        return changed

    def pending_state(self, *, freeze=True):
        """Freeze a checkpoint for export, or borrow live values for immediate comparison."""
        from copy import deepcopy
        plan = self.map_plan
        positions = plan.state() if plan and plan.count() else None
        additions = {(n, t): keys for n, tables in self.additions.items()
                     for t, keys in tables.items() if keys}
        state = EditState(self.changed_settings(), additions, self.ctld.rows, self.use_saved,
                 self.options.changes, self.weather.changes, self.wind, self.liveries.changes,
                 self.disabled, self.start_changes, self.player_options, self.ai.changes,
                 self.kneeboard, self.startup_guides, self.zone_edit, self.bullseye, positions, self.us_carrier, self.mods)
        return deepcopy(state) if freeze else state

    def restore_state(self, state):
        """Restore session data only. Exports and zone backups stay on disk."""
        from copy import deepcopy
        state = deepcopy(state)
        if state.mods != self.mods:
            from tti.mod_aircraft import stage
            stage(self, state.mods)
        self.changes = {}
        for (name, line), value in state.settings.items():
            self.changes.setdefault(name, {})[line] = value
        self.additions = {}
        for (name, table), keys in state.additions.items():
            self.additions.setdefault(name, {})[table] = keys
        self.ctld.rows = state.buildables
        self.use_saved = state.use_saved
        self.options.changes = state.options
        self.weather.changes = state.weather
        self.wind = state.wind
        self.us_carrier = state.us_carrier
        self.liveries.changes = state.liveries
        self.disabled = state.disabled
        self.start_changes = state.starts
        self.player_options = state.player_options
        self.ai.changes = state.loadouts
        self.kneeboard = state.kneeboard
        self.startup_guides = state.startup_guides
        self.zone_edit = state.zones
        self.bullseye = state.bullseye
        if self.map_plan:
            plan = self.map_plan
            plan.restore(state.positions)

    def edit_counts(self, *, include_kneeboard=True):
        """Count differences from the imported mission, grouped for the export preview."""
        from tti.kneeboard import MODES
        added = sum(len(keys) for tables in self.additions.values() for keys in tables.values())
        slot_edits = sum(len(items) for gid,items in self.player_options.items() if gid not in self.disabled)
        return {
            'Mission Settings': len(self.changed_settings()) + added + int(self.ctld.changed),
            'Settings source': int(self.use_saved != self.source.original),
            'Player slots and options': slot_edits + len(self.disabled) + len(self.start_changes),
            'Mod aircraft': len(self.mods),
            'Map and zones': (self.map_plan.count() if self.map_plan else 0) + int(bool(self.zone_edit)) + int(self.bullseye is not None),
            'DCS options': len(self.options.changes),
            'Weather and time': len(self.weather.changes),
            'Wind over Deck': int(bool(self.wind)),
            'US carrier': int(bool(self.us_carrier and self.us_carrier.edited)),
            'AI loadouts': len(self.ai.changes),
            'AI Liveries': len(self.liveries.changes),
            'Kneeboard': int(include_kneeboard and (self.kneeboard not in (None, MODES[0])
                              or self.startup_guides != self.original_guides)),
        }

    def edit_count(self, *, include_kneeboard=True):
        return sum(self.edit_counts(include_kneeboard=include_kneeboard).values())

    def preset(self):
        result = {'version':1,'ctld_buildables':self.ctld.preset(),'use_saved':self.use_saved,'options':dict(self.options.changes),'weather':dict(self.weather.changes),'starts':{str(k):v for k,v in self.start_changes.items()},'liveries':dict(self.liveries.changes),'wind':dict(self.wind),'settings':{n:[{'key':f.key,'table':f.table,'line':f.line,'value':v} for f in fields(self.scripts[n]) if (v:=c.get(f.line)) is not None] for n,c in self.changes.items()},'disabled':sorted(self.disabled),'additions':{n:{t:sorted(v) for t,v in tables.items() if v} for n,tables in self.additions.items() if any(tables.values())}}
        ship = self.us_carrier
        if ship and ship.follow:
            result['us_carrier'] = {'follow_mission_era': True, 'modern': ship.manual}
        if self.mods:
            from dataclasses import asdict
            # Generated IDs depend on the destination map. Store disabled mods by type.
            pending = {s.group_id: s.aircraft for s in self.slots if s.pending}
            result['mod_aircraft'] = [asdict(mod) for mod in self.mods]
            result['disabled_mods'] = sorted(pending[gid] for gid in self.disabled & pending.keys())
            result['disabled'] = sorted(self.disabled - pending.keys())
        return result
    def load_preset(self,p):
        from tti.operations import CARRIER, apply_native_wind, validate_wind
        if isinstance(p,dict) and p.get("format")=="tti-aircraft":
            raise ValueError("Select a matching slot under Player Aircraft, then use Aircraft Options > Load Aircraft Profile.")
        changes={}
        for n, items in p['settings'].items():
            if n not in self.scripts: raise ValueError(n)
            fs={(f.line,f.key,f.table):f for f in fields(self.scripts[n])}
            for i in items:
                if n == SETTINGS and not i['table'] and i['key'] in SEQUENCE_KEYS:
                    continue
                k=(i['line'],i['key'],i['table'])
                # New mission and carrier controls can shift later settings.
                # Match only unique settings or TIC references in the same script.
                scalar = n in (CARRIER, SETTINGS) and not i['table']
                reference = n == SETTINGS and i['table'] == tic.REFERENCES
                if k not in fs and (scalar or reference):
                    matches = [ref for ref in fs if ref[1:] == k[1:]]
                    if len(matches) == 1:
                        k = matches[0]
                if k not in fs: raise ValueError('Preset differs from mission: '+i['key'])
                value = i['value']
                if n == SETTINGS and i['key'] == native_jtac.FREQUENCY:
                    value = native_jtac.preset_frequency(value)
                changes.setdefault(n,{})[fs[k].line]=value
        disabled=set(p['disabled'])
        if not disabled <= {s.group_id for s in self.slots if not s.pending}: raise ValueError('Unknown slot IDs')
        starts={int(k):v for k,v in p.get('starts',{}).items()}
        skins=dict(p.get('liveries',{}))
        wind=dict(p.get('wind',{}))
        if wind:
            validate_wind(wind)
            if self.controller == 'native' and apply_native_wind(self.scripts[CARRIER], changes, wind):
                wind = {}
        use_saved = p.get('use_saved',self.source.original)
        if type(use_saved) is not bool: raise ValueError('Invalid settings source')
        if use_saved and self.source.issue: raise ValueError(self.source.issue)
        weather=dict(p.get('weather',{}))
        options=dict(p.get('options',{}))
        self.options.validate(options)
        self.weather.validate(weather)
        previous_ctld = self.ctld.rows
        new_ctld = self.ctld.from_preset(p.get('ctld_buildables'))
        from tti.mod_aircraft import read_mods, resource_plan, stage
        old_mods = self.mods
        mods = tuple(m for m in read_mods(p.get('mod_aircraft', [])) if m not in self.imported_mods)
        if mods:
            resource_plan(self)
        old_ops=self.start_changes,self.liveries.changes,self.wind
        self.start_changes,self.liveries.changes,self.wind=starts,skins,wind
        old=self.changes,self.disabled,self.additions; self.changes,self.disabled,self.additions=changes,disabled,{n:{t:set(v) for t,v in ts.items()} for n,ts in p.get("additions",{}).items()}
        self.ctld.rows = new_ctld
        old_carrier = self._us_carrier
        try:
            from tti.carrier_slots import blocked_slots
            from tti.carrier_types import carrier_era
            if old_carrier:
                data = p.get('us_carrier') if carrier_era(self) else None
                self.us_carrier = old_carrier.from_preset(data)
            if mods != old_mods:
                stage(self, mods)
            available = {s.aircraft: s.group_id for s in self.slots if s.aircraft in self.mod_types}
            hidden = set(p.get('disabled_mods', []))
            if not hidden <= available.keys():
                raise ValueError('Unknown mod aircraft in disabled slots.')
            self.disabled.update(available[typ] for typ in hidden)
            self.disabled.update(blocked_slots(self))
            if self.validate(): raise ValueError('\n'.join(self.validate()))
        except Exception:
            self.us_carrier = old_carrier
            if self.mods != old_mods:
                stage(self, old_mods)
            self.ctld.rows = previous_ctld
            self.start_changes,self.liveries.changes,self.wind=old_ops
            self.changes,self.disabled,self.additions=old; raise
        self.options.changes=options
        self.weather.changes=weather
        self.use_saved=use_saved
