"""Translate optional Quickstart answers into reviewable, ordinary editor edits."""
from copy import copy, deepcopy
from collections import defaultdict
from tti.core import fields, quote
from tti.identity import ERAS, current_era
from tti.player_eras import PLAYER_ERAS
from tti.presentation import human
from tti.edit_session import readable
from tti.bands import BAND_NAMES
from tti.ai_loadouts import stations

AIR = ('a2a_autospawn_enable', 'a2a_intercept_autospawn_enable', 'a2a_helo_autospawn_enable')
GROUND = ('a2g_easy_autostart', 'a2g_hard_autostart', 'a2g_sead_autostart',
          'a2g_helo_autostart', 'a2g_helo_inf_autostart')
TRAFFIC = ('random_blue_large_civ_air_traffic', 'random_red_air_large_civ_traffic',
           'random_blue_large_mil_air_traffic', 'random_red_air_large_mil_traffic',
           'random_blue_fighter_air_traffic', 'random_red_air_fighter_traffic')
RANGES = ('5-20','20-30','40-60','60-100','100-200')


def deck_slots(model, era):
    from tti.map_plan import MapPlan
    try:
        plan = model.map_plan or MapPlan(model)
        ships = plan.carrier_names()
    except (ValueError, KeyError, IndexError):
        return set()
    ids = {u.data['unitId'] for ship in ships
           if (ship == 'Essex CV') == (era == 'ww2') and era != 'korean_war'
           for u in plan.carriers[ship].units.values() if 'unitId' in u.data}
    return {gid for gid, start in model.starts.items() if start.location == 'Carrier'
            and gid in plan.groups and plan.groups[gid].link in ids and gid not in plan.aircraft}


def short_range(model):
    # Accept only known short-range fits. Unknown or custom weapons are never assumed safe.
    import re
    allowed = re.compile(r'Fuel tank|Tank |[Tt]ip [Tt]ank|Gunpod|Cannon|Empty |AIM-9[BMP]|R-3S|K-13A', re.I)
    return {name for src,name in model.ai.templates if name.startswith('red_cap_')
            and all(allowed.search(model.ai.store_label(v))
                    for v in stations(model.ai.current((src,name))).values())}


class Proposal:
    """Preview on private copies of only the three structures this wizard can modify."""
    def __init__(self, session, answers, classify):
        m = session.model
        self.original = m
        self.before = m.pending_state()
        self.draft = copy(m)
        self.draft.changes = deepcopy(m.changes)
        self.draft.disabled = set(m.disabled)
        self.draft.additions = deepcopy(m.additions)
        self.rows, self.notes, self.errors = [], [], []
        self.session = session
        self.era = answers.get('era') or current_era(m)
        if not any(answers.values()):
            return
        self.configure(answers, classify)
        if m.use_saved:
            self.notes.append('External Lua is active. Export matching Lua settings too, or switch to embedded settings before exporting.')
        if not self.errors and self.rows:
            old = set(m.validate())
            self.errors.extend(x for x in self.draft.validate() if x not in old)

    def apply(self):
        m = self.original
        if self.errors or not self.rows:
            raise ValueError('Resolve the review or choose a change first.')
        if self.before != m.pending_state(freeze=False):
            raise ValueError('The mission changed. Review the updated plan first.')
        m.changes, m.disabled, m.additions = self.draft.changes, self.draft.disabled, self.draft.additions

    def set(self, area, key, value):
        ref = self.session.keys.get(key)
        if not ref:
            self.notes.append('Unavailable in this mission: ' + human(key))
            return
        source, _ = ref
        f = self.session.index[ref]
        raw = str(value).lower() if isinstance(value, bool) else quote(value) if isinstance(value,str) else str(value)
        old = self.session.value(ref)
        if raw == old:
            return
        edits = self.draft.changes.setdefault(source,{})
        if raw == f.value:
            edits.pop(f.line,None)
        else:
            edits[f.line] = raw
        self.rows.append((area, human(key), readable(old), readable(raw)))

    def slots(self, a, classify):
        era, kind, deck = a.get('era'), a.get('kind'), a.get('base') == 'carrier'
        if not (era or kind or deck):
            return
        m = self.original
        ships = deck_slots(m,self.era) if deck else set()
        if deck and not ships:
            self.errors.append('No enabled carrier with linked deck slots for this era. Check Carrier Settings or clear Carrier only.')
            return
        eras = {'modern':('Modern','Cold War'), 'cold_war':('Cold War',),
                'korean_war':('Korean War',), 'ww2':('World War II',)}
        matches = []
        for slot in m.slots:
            gid = slot.group_id
            if gid in m.disabled:
                continue
            if not slot.safe:
                self.notes.append('Protected slot left unchanged: '+slot.name)
                continue
            tags = PLAYER_ERAS.get(slot.aircraft,'').split(' / ')
            role = classify(slot)
            fits = (not era or any(t in eras[era] for t in tags))
            fits &= (not kind or (kind=='fixed' and role!='Helicopter') or role==kind)
            fits &= not deck or gid in ships
            if fits:
                matches.append(slot.name)
            else:
                self.draft.disabled.add(gid)
                self.rows.append(('Player Aircraft',slot.name,'Available','Disabled'))
        if not matches:
            self.errors.append('No available editable slot matches. Broaden the aircraft, era or carrier choice, or enable a slot in Player Aircraft.')
        else:
            self.notes.append(f'{len(matches)} matching slots. Already disabled slots stay off. Check module ownership in Player Aircraft.')
        if era:
            self.set('Era','mission_era',era)

    def pool(self, domain, prefixes, label, select):
        source = f'{domain} Mission Spawns - {ERAS[self.era]}.lua'
        m = self.original
        tables = defaultdict(list)
        for f in fields(m.scripts.get(source,'')):
            if f.kind == 'pool':
                tables[f.table].append(f)
        enabled = {t: {f.key for f in fs if m.changes.get(source,{}).get(f.line,f.value)=='true'}
                   | m.additions.get(source,{}).get(t,set()) for t,fs in tables.items()}
        if not tables:
            self.notes.append(label+' pools are unavailable for this mission.')
            return
        for prefix in prefixes:
            t = 'TemplateTable_'+prefix+'_'+self.era.replace('_','').upper()
            if not enabled.get(t):
                continue
            desired = select(enabled,t) & ({f.key for f in tables[t]} | enabled[t])
            if not desired:
                self.notes.append(f'{label} • {prefix}: no compatible templates. Left unchanged.')
                continue
            old = enabled[t]
            if desired == old:
                continue
            edits = self.draft.changes.setdefault(source,{})
            for f in tables[t]:
                if (f.key in old) == (f.key in desired):
                    continue
                value = 'true' if f.key in desired else 'false'
                if value == f.value:
                    edits.pop(f.line,None)
                else:
                    edits[f.line] = value
            self.draft.additions.get(source,{}).get(t,set()).intersection_update(desired)
            self.rows.append((label,prefix.replace('_',' ').title()+' pool',f'{len(old)} templates',
                              f'{len(desired)} ({len(desired-old)} added, {len(old-desired)} removed)'))

    def configure(self,a,classify):
        self.slots(a,classify)
        put = self.set
        role,air,ground = (a.get(k) for k in ('role','air','ground'))
        auto_air,auto_ground = a.get('air_start'),a.get('ground_start')
        if role:
            auto_air = auto_air or ('auto' if role in ('cap','multi') else 'manual')
            auto_ground = auto_ground or ('manual' if role=='cap' else 'auto')
            if role=='rescue':
                for k in ('enable_ctld','enable_csar','enableTransportCargoMissions'):
                    put('Rescue and Logistics',k,True)
        if air in ('easy','hard','ace','mixed'):
            put('Air Opposition','red_ai_aircraft_skill',dict(easy='Average',mixed='Good',hard='High',ace='Excellent')[air])
            for k in ('Easy','Norm','Hard'):
                put('Air Opposition','a2a'+k+'MaxGroupSize',dict(easy=1,mixed=2,hard=3,ace=4)[air])
            if air!='mixed':
                valid = short_range(self.original) if air=='easy' else set()
                def choose(pools,t):
                    target = 'EASY' if air=='easy' else 'HARD'
                    roster = pools.get('TemplateTable_'+target+'_'+t.split('_')[-1],set())
                    return roster & valid if air=='easy' else roster
                self.pool('Air',('EASY','NORMAL','HARD','ALL'),'Enemy CAP',choose)
        if air=='easy':
            self.notes.append('Short-range CAP only where matching templates exist. Escorts, scripted encounters and other flights can still carry long-range weapons.')
        if air=='ace':
            self.notes.append('Ace Hunt uses Excellent skill and hard CAP. Named aces require the kill trigger and do not replace every spawn.')
        if air=='quiet':
            auto_air='manual'
            self.notes.append('Routine enemy air starts are off. Manual requests and mission scripts may still launch aircraft.')
        if auto_air:
            for k in AIR:
                put('Air Starts',k,auto_air=='auto' and k!=AIR[2])
        if air or auto_air=='manual':
            aces = air in ('ace','mixed','hard') and auto_air!='manual'
            put('Air Opposition','spawn_a2a_ace_on_kill_count',aces)
            if aces:
                put('Air Opposition','a2aAceKillCountThreshold',1 if air=='ace' else 6)
            elif air=='ace':
                self.notes.append('Manual air starts disable the automatic ace trigger.')
        if auto_air=='manual' or auto_ground=='manual':
            put('F10','allow_missionSpawningMenu',True)
        if auto_ground or ground:
            modes={'easy':(0,), 'soft':(0,), 'hard':(1,), 'both':(0,1), 'all':tuple(range(5))}
            picks=modes.get(ground,(4,) if role=='rescue' else (0,1))
            for i,k in enumerate(GROUND):
                put('Ground Starts',k,auto_ground!='manual' and i in picks)
            if auto_ground=='manual' and ground:
                self.notes.append('Manual ground starts take priority. Choose the preferred task from F10 during flight.')
        if ground=='soft':
            for k in ('aa','sam_easy','sam_hard'):
                put('Ground Opposition','a2g_easy_'+k,0)
            put('Ground Opposition','MR_ObjectiveType','vehicle')
            self.pool('Ground',('EASY_GROUND',),'Light Targets',lambda pools,t:
                      {k for k in pools[t] if k.startswith('red_ua_') or k in ('red_ar_m113','red_ar_btr82a','red_ar_mtlb','red_ar_fuchs','red_ar_btrrd')})
        for choice,key in [('ships','antiship_autostart'),('convoys','convoy_missions_autostart'),('sea','ship_convoy_missions_autostart')]:
            if a.get(choice) or auto_ground=='manual':
                put('Other Missions',key,auto_ground!='manual' and a.get(choice)=='yes')
        for choice,key in [('tic','troops_in_contact_enable'),('drops','allow_troop_transport_ag_inf')]:
            if a.get(choice):
                put('Events',key,a[choice]=='yes')
        if a.get('drops')=='yes':
            put('Events','enable_ai_transport_ops',True)
        if a.get('bombers') or air=='quiet':
            put('Events','enable_airbase_bombers',a.get('bombers')=='yes' and air!='quiet')
        if auto_ground=='manual' and any(a.get(k)=='yes' for k in ('ships','convoys','sea')):
            self.notes.append('Manual ground starts override automatic ship and convoy requests.')
        if a.get('distance'):
            lo,hi=map(int,a['distance'].split('-'))
            for prefix,name in BAND_NAMES:
                for suffix,v in [('Min',lo),('Max',hi)]:
                    put(name,prefix+'_MissionDist_'+suffix,v)
                put(name,'randomAnyZone_'+prefix,False)
            self.notes.append('Check Ground Mission Zones for targets in range. Small maps and short bands may have no eligible zones.')
        support=a.get('support')
        if support:
            put('Friendly Support','enable_blue_cap_backup',support!='none')
            put('Friendly Support','backup_cap_autospawn_enable',support=='full')
            put('Friendly Support','blue_ground_battalion_enable',support=='full')
            if support=='full':
                for suffix in ('easy','hard','helo','inf'):
                    put('Friendly Support','blue_ground_battalion_'+suffix,True)
        pc=a.get('pc')
        if pc in ('mid','low','potato'):
            level=('mid','low','potato').index(pc)
            for k in TRAFFIC[:2+2*level]:
                put('Performance',k,False)
            if level>=1:
                for k in ('enable_sc_cvn_deck_template_on_start','enable_blue_fighters_player_landing'):
                    put('Performance',k,False)
            if level==2:
                put('Performance','enable_blue_fighters',False)
                put('Performance','splash_damage_script_enable',False)
            self.notes.append('Reducing traffic and background activity can make the living world feel much quieter. Performance gains vary.')
