import json
import os
import tempfile
import unittest
import zipfile
from collections import Counter
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import QApplication, Window, WindDialog, LiveryDialog
from tti.core import Mission, ROOT, fields, edit_script
from tti.operations import BOSS, SKINS, CARRIER, DEFAULTS, FILES, wind_values, rat_group, validate_wind
from tti.carrier_settings import AUDIENCES, NOTIFICATIONS, EXTRA_TARGETS
from tti.recap import snapshot
from tti.datapack import empty

FIXTURE=next((ROOT/'tests/fixtures').glob('*.miz'))
BLUE='blue_FA_18C_hornet_livery_id'
RED='red_FA_18C_hornet_livery_id'


class Operations(unittest.TestCase):
    def test_carrier_literals_and_wind_limits(self):
        for original in ('true', '"carrier_aircraft_only"', 'false'):
            source = f'{NOTIFICATIONS} = {original} -- movement only\r\nother = true\r\n'
            for raw in ('true', '"carrier_aircraft_only"', 'false'):
                self.assertEqual(edit_script(source, {0:raw}), source.replace(original,raw,1))
            for invalid in ('"true"', '"all"', '1', 'true; other = false'):
                with self.assertRaises(ValueError):
                    edit_script(source, {0:invalid})
            with self.assertRaises(ValueError):
                edit_script(source, {1:'"carrier_aircraft_only"'})
        for key in EXTRA_TARGETS:
            validate_wind({**DEFAULTS, key:'35'})  # Headwind can exceed the ship speed limit.
            for invalid in ('0', '-1', '"25"'):
                with self.assertRaises(ValueError):
                    validate_wind({**DEFAULTS, key:invalid})

    def test_per_deck_wind_and_notifications(self):
        app = QApplication.instance() or QApplication([])
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        # Build an inline settings fixture without distributing a test mission.
        base = Mission(FIXTURE)
        base.wind = dict(DEFAULTS)
        old_path = folder/'single.miz'
        base.export(old_path)
        old = Mission(old_path)
        target = next(f for f in fields(old.scripts[CARRIER]) if f.key=='carrier_wod_target_kts')
        old.changes[CARRIER] = {target.line:'27'}
        base.scripts[CARRIER] += (
            '\ncarrier_control_notifications_enable = true\n'
            'carrier_wod_lha_target_kts = 25\n'
            'carrier_wod_kuz_target_kts = 35\n'
            'carrier_wod_essex_target_kts = 30\n')
        path = folder/'decks.miz'
        base.export(path)
        w = Window()
        self.addCleanup(w.deleteLater)
        w.import_path(path)
        w.nav.setCurrentRow(7)
        m = w.model
        self.assertEqual(m.controller,'native')
        # An upgrade preset from a legacy mission must not shadow later table edits.
        m.load_preset(dict(base.preset(),wind=dict(DEFAULTS,carrier_wod_target_kts='26')))
        self.assertFalse(m.wind)
        self.assertEqual(wind_values(m.edited()[CARRIER])['carrier_wod_target_kts'],'26')
        m.load_preset(old.preset())
        self.assertEqual(wind_values(m.edited()[CARRIER])['carrier_wod_target_kts'],'27')
        row = next(i for i,(f,_,_) in enumerate(w.rows) if f.key==NOTIFICATIONS)
        combo = w.table.cellWidget(row,0)
        self.assertEqual([combo.itemData(i) for i in range(combo.count())],list(AUDIENCES))
        combo.setCurrentIndex(combo.findData('"carrier_aircraft_only"'))
        d = WindDialog(w)
        self.assertEqual(set(d.inputs),DEFAULTS.keys() | EXTRA_TARGETS.keys())
        self.assertEqual(d.inputs['carrier_wod_kuz_target_kts'].value(),35)
        d.inputs['carrier_wod_kuz_target_kts'].setValue(36.5)
        d.apply()
        self.assertFalse(m.wind)
        self.assertEqual(len(m.changed_settings()),3)
        original = m.edited()[CARRIER]
        preset = json.loads(json.dumps(m.preset()))
        WindDialog(w).restore()
        self.assertEqual(wind_values(m.edited()[CARRIER]),wind_values(m.scripts[CARRIER]))
        self.assertEqual(len(m.changed_settings()),1)
        m.load_preset(preset)
        self.assertEqual(m.edited()[CARRIER],original)
        with self.assertRaisesRegex(ValueError,'Preset differs'):
            old.load_preset(preset)
        out = folder/'export.miz'
        m.export(out)
        n = Mission(out)
        self.assertEqual(n.scripts[CARRIER],original)
        self.assertEqual(wind_values(original)['carrier_wod_kuz_target_kts'],'36.5')
        notice = next(f for f in fields(original) if f.key==NOTIFICATIONS)
        self.assertEqual(notice.value,'"carrier_aircraft_only"')
        n.changes[CARRIER] = {notice.line:'false'}
        self.assertIn(NOTIFICATIONS+' = false',n.edited()[CARRIER])
        with zipfile.ZipFile(path) as before, zipfile.ZipFile(out) as after:
            self.assertEqual(before.read(m.boss_path),after.read(m.boss_path))

    def test_combined_export(self):
        m=Mission(FIXTURE)
        self.assertEqual(m.controller,'legacy')
        self.assertEqual(Counter(s.location for s in m.starts.values()),{'Ramp':22,'Ground':40,'Carrier':8})
        self.assertEqual(m.deck_slots[27], 'CV Kuznetsov')  # Su-33 has no "Carrier" in its slot name.
        self.assertEqual(m.render(),m.m)
        m.start_changes={gid:'Hot' for gid in m.starts}
        m.wind=dict(DEFAULTS)
        self.assertGreater(len(m.liveries.options['fa_18c_hornet']),5)
        m.liveries.set(BLUE,'VFA "Trial" \\ 01')
        m.liveries.set(RED,'Red 05')
        preset=json.loads(json.dumps(m.preset()))
        m.load_preset(preset)
        self.assertEqual(m.preset(),preset)
        self.assertTrue(any(e.target[0]=='livery' for e in snapshot(m,empty())[0]))
        with tempfile.TemporaryDirectory() as temp:
            target=Path(temp)/'hot.miz'
            m.export(target)
            n=Mission(target)
            self.assertEqual(n.controller,'native')
            self.assertEqual(wind_values(n.scripts[CARRIER]),DEFAULTS)
            self.assertEqual(n.liveries.value(BLUE),'VFA "Trial" \\ 01')
            self.assertEqual(n.liveries.value(RED),'Red 05')
            self.assertEqual(set(m.starts),set(n.starts))
            for gid,start in n.starts.items():
                self.assertEqual(start.mode,'Hot')
                self.assertEqual(start.location,m.starts[gid].location)
            with zipfile.ZipFile(target) as new,zipfile.ZipFile(FIXTURE) as old:
                self.assertIsNone(new.testzip())
                self.assertEqual({p for p in old.namelist() if new.read(p)!=old.read(p)},
                                 {'mission',m.boss_path,m.liveries.path})
                self.assertEqual(new.read(m.boss_path),(FILES/BOSS).read_bytes())
                try: from lupa.lua51 import LuaRuntime
                except ImportError: self.skipTest('Optional Lua 5.1 compiler unavailable')
                for path in ['mission',m.boss_path,m.liveries.path]:
                    LuaRuntime().compile(new.read(path).decode('utf-8-sig'))
            n.start_changes={gid:'Cold' for gid in n.starts}
            m.start_changes.clear()
            self.assertEqual(n.render(),m.render())
            self.assertEqual(wind_values((m.save_games(temp)/CARRIER).read_text()),DEFAULTS)

    def test_blue_phantom_livery_and_loadout(self):
        from tti.ai_loadouts import values
        m = Mission(FIXTURE)
        skin = 'blue_F_4E_livery_id'
        blue = 'l10n/DEFAULT/TTI_DatabaseSpawning_Blue_Air_SP.lua'
        flight = (blue,'blue_cap_f4')
        self.assertEqual(m.liveries.aircraft(skin),'F-4E-45MC')
        self.assertFalse(m.ai.templates[flight].livery)
        self.assertFalse(m.ai.rendered())
        m.liveries.set(skin,'haf-01507_ag')
        m.load_preset(m.preset())
        expected = m.ai.sources[blue].replace('livery_id = "default"','livery_id = '+skin,1)
        self.assertEqual(m.ai.rendered(),{blue:expected.encode()})
        # Edits on both sides of the livery must use the original offsets.
        m.ai.set_values((blue,'blue_cap_f18'),{'gun':8})
        m.ai.set_values(flight,{'gun':5})
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)/'phantom.miz'
            m.export(target)
            n = Mission(target)
            self.assertEqual(n.ai.templates[flight].livery,skin)
            self.assertEqual(n.liveries.value(skin),'haf-01507_ag')
            self.assertEqual(values(n.ai.current(flight))['gun'],5)
            self.assertEqual(values(n.ai.current((blue,'blue_cap_f18')))['gun'],8)
            self.assertFalse(n.liveries.spawn_links)
            n.liveries.set(skin,'Another Phantom')
            self.assertFalse(n.ai.rendered())
            with zipfile.ZipFile(target) as new,zipfile.ZipFile(FIXTURE) as old:
                self.assertEqual({p for p in old.namelist() if new.read(p)!=old.read(p)},
                                 {blue,m.liveries.path})

    def test_phantom_repair_is_limited_to_the_known_default(self):
        from io import BytesIO
        from tti.ai_loadouts import AIModel
        from tti.operations import Liveries
        skin = 'blue_F_4E_livery_id'
        blue = 'l10n/DEFAULT/TTI_DatabaseSpawning_Blue_Air_SP.lua'
        src = """TTI_AirGroup({name="blue_cap_f4",units=TTI_AirUnits({
            -- livery_id = "default",
            name="blue_cap_f4",type="F-4E-45MC",livery_id = 'default',payload={gun=100}})})"""
        for path,script,embedded in [
            (blue,src.replace("'default'",'"custom paint"'),True),
            (blue,src.replace("'default'",'special_skin'),True),
            (blue,src.replace('blue_cap_f4','blue_cap_other'),True),
            (blue,src.replace('F-4E-45MC','F-4E'),True),
            (blue.replace('_Blue_','_Red_'),src,True),
            (blue,src,False),
        ]:
            with self.subTest(path=path,script=script), zipfile.ZipFile(BytesIO(),'w') as z:
                z.writestr(path,script)
                if embedded:
                    z.writestr('l10n/DEFAULT/'+SKINS,skin+' = "previous skin"')
                skins = Liveries(z)
                ai = AIModel(z,skins)
                skins.set(skin,'My skin')
                self.assertFalse(skins.spawn_links)
                self.assertFalse(ai.rendered())

    def test_invalid_and_disabled(self):
        m=Mission(FIXTURE)
        bad=m.preset()
        bad['starts']={'999999':'Cold'}
        with self.assertRaises(ValueError):m.load_preset(bad)
        self.assertFalse(m.start_changes)
        m.wind=dict(DEFAULTS,carrier_wod_min_ship_kts='35')
        self.assertTrue(m.validate())
        m.wind={}
        with self.assertRaises(ValueError):m.liveries.set(BLUE,'bad\nname')
        gid=m.slots[0].group_id
        m.disabled.add(gid)
        base=m.render()
        m.start_changes[gid]='Hot'
        self.assertEqual(m.render(),base)

    def test_ui_and_pools(self):
        app=QApplication.instance() or QApplication([])
        w=Window()
        w.import_path(FIXTURE)
        w.nav.setCurrentRow(6)
        w.section.setCurrentText('Traffic Spawn Pools')
        seen=set()
        for side in ('Blue','Red'):
            w.rat_side.setCurrentText(side)
            for era in ['Modern','Cold War','Korean War','WW2']+(['Carrier'] if side=='Blue' else []):
                w.rat_era.setCurrentText(era)
                self.assertEqual(w.pool.count(),2 if era=='Carrier' else 3)
                for i in range(w.pool.count()):
                    table=w.pool.itemData(i)
                    self.assertEqual(rat_group(table),(side,era))
                    seen.add(table)
        self.assertEqual(seen,{f.table for f in fields(w.model.scripts['RAT Settings.lua']) if f.kind=='pool'})
        self.assertFalse(w.model.changes)
        w.nav.setCurrentRow(2)
        w.sort_column(1)
        w.search.setText('F-14A')
        w.bulk_temperature('Hot')
        self.assertEqual(len(w.model.start_changes),2)
        w.bulk_temperature('Original')
        self.assertFalse(w.model.start_changes)
        w.nav.setCurrentRow(7)
        d=WindDialog(w)
        self.assertEqual(set(d.inputs),set(DEFAULTS))
        self.assertFalse(any(f.key==NOTIFICATIONS for f,_,_ in w.rows))
        d.inputs['carrier_wod_enable'].setChecked(True)
        d.apply()
        self.assertEqual(w.model.wind,DEFAULTS)
        w.nav.setCurrentRow(9)
        d=LiveryDialog(w)
        d.search.setText('blue_F_4E_livery_id')
        self.assertEqual(d.key,'blue_F_4E_livery_id')
        self.assertIn('Apply Livery',d.variable.text())
        # Reapply a skin that was already saved by an older Configurator.
        d.apply()
        self.assertIn(d.key,w.model.liveries.changes)
        self.assertEqual(w.model.liveries.render(),w.model.liveries.source.encode('utf-8-sig' if w.model.liveries.bom else 'utf-8'))
        self.assertIn(b'livery_id = blue_F_4E_livery_id',next(iter(w.model.ai.rendered().values())))
        d.restore()
        self.assertFalse(w.model.ai.rendered())
        d.search.setText('hornet')
        self.assertEqual(d.key,BLUE)
        d.choice.setEditText('New livery')
        d.apply()
        self.assertEqual(w.model.liveries.changes,{BLUE:'New livery'})
        d.side.setCurrentText('Red')
        self.assertEqual(d.key,RED)
        d.close()
        w.model = None
        w.close()

    def test_supplied_livery_script(self):
        from tti.operations import Liveries
        skins=Liveries()
        self.assertEqual(len(skins.entries),194)
        self.assertEqual(skins.render(),(FILES/SKINS).read_bytes())
        self.assertEqual(len(skins.blank),4)
        with self.assertRaises(ValueError):skins.set('blue_ju88_livery_id','other')
        skins.set('red_f104g_livery_id','TTI red')
        self.assertIn(b'red_f104g_livery_id = "TTI red"',skins.render())
        self.assertIn(b'blue_f104g_livery_id = "usaf 479th fighter squadron"',skins.render())

    def test_unsupported_start(self):
        from tti.operations import start_of
        from types import SimpleNamespace
        body='{ ["route"]={["points"]={[1]={["type"]="Turning Point",["action"]="Turning Point"},[2]={["action"]="From Parking Area",["type"]="TakeOffParking"}}}}'
        self.assertIsNone(start_of(body,SimpleNamespace(start=0,end=len(body),safe=True)))
