import json
import os
import tempfile
import unittest
import zipfile
from collections import Counter
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import QApplication, Window, WindDialog, LiveryDialog
from tti.core import Mission, ROOT, fields
from tti.operations import BOSS, SKINS, CARRIER, DEFAULTS, FILES, wind_values, rat_group
from tti.recap import snapshot
from tti.datapack import empty

FIXTURE=next((ROOT/'tests/fixtures').glob('*.miz'))
BLUE='blue_FA_18C_hornet_livery_id'
RED='red_FA_18C_hornet_livery_id'


class Operations(unittest.TestCase):
    def test_combined_export(self):
        m=Mission(FIXTURE)
        self.assertEqual(m.controller,'legacy')
        self.assertEqual(Counter(s.location for s in m.starts.values()),{'Ramp':23,'Ground':40,'Carrier':7})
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
        w.section.setCurrentText('Traffic spawn pools')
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
        d.inputs['carrier_wod_enable'].setChecked(True)
        d.apply()
        self.assertEqual(w.model.wind,DEFAULTS)
        w.nav.setCurrentRow(9)
        d=LiveryDialog(w)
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
