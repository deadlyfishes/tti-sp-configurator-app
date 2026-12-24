import unittest, pathlib, tempfile, zipfile, os, hashlib
from tti.core import Mission, fields, edit_script, quote, unquote, REF
FIXTURE=os.environ.get('TTI_TEST_MIZ') or next(iter((pathlib.Path(__file__).parent/'fixtures').glob('*.miz')),None)
class UnitTests(unittest.TestCase):
    def test_sequence_settings_are_preserved_but_not_editable(self):
        source = 'enableMissionsSequence = true\nagMaxMissionA2gSequence = 4\nenableAcceptNextMissionMenu = false'
        self.assertEqual([f.key for f in fields(source)], ['enableAcceptNextMissionMenu'])
        self.assertEqual(edit_script(source, {0:'false', 1:'9', 2:'true'}), source.replace('false','true'))

    def test_quotes(self):
        s='some "quotes" \\ path\nnext\tline'
        self.assertEqual(unquote(quote(s)),s)
    def test_pool(self):
        s='-- example\n --"ignore"\nPool = {\n--"a", -- note\n"b",\n}\nsetting = true -- comment\n'
        fs=list(fields(s)); self.assertEqual([f.key for f in fs],['a','b','setting'])
        self.assertEqual(edit_script(s,{3:'true',4:'false',6:'false'}),s.replace('--"a"','"a"').replace('"b",','--"b",').replace('true --','false --'))
    def test_all_reference_files(self):
        self.assertEqual(len(list(REF.glob('*.lua'))),13)
        for p in REF.glob('*.lua'):
            s=p.read_text(); self.assertEqual(edit_script(s,{}),s); self.assertTrue(list(fields(s)),p.name)
@unittest.skipUnless(FIXTURE,'Set TTI_TEST_MIZ to supplied mission for integration tests')
class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.m=Mission(FIXTURE)
    def setUp(self): self.m.changes={}; self.m.disabled=set(); self.m.additions={}
    def test_old_sequence_preset(self):
        m = Mission(FIXTURE)
        p = m.preset()
        name = 'Mission Settings.lua'
        field = next(f for f in fields(m.scripts[name]) if f.key == 'enableAcceptNextMissionMenu')
        value = 'false' if field.value == 'true' else 'true'
        p['settings'][name] = [
            dict(key='enableMissionsSequence', table='', line=29, value='true'),
            dict(key=field.key, table='', line=field.line, value=value)]
        m.load_preset(p)
        self.assertEqual(m.changes[name], {field.line: value})

    def test_import(self):
        self.assertEqual(len(self.m.scripts),13)
        self.assertEqual(sum(s.count for s in self.m.slots),70)
        self.assertEqual(self.m.entries,481)
        self.assertEqual(self.m.render(),self.m.m)
    def test_round_trip(self):
        m=self.m; name='Mission Settings.lua'; f=next(f for f in fields(m.scripts[name]) if f.key=='tti_enableMissionZonePersistence')
        m.changes[name]={f.line:'false' if f.value=='true' else 'true'}
        n='Air Mission Spawns - Modern.lua'; p=next(f for f in fields(m.scripts[n]) if f.kind=='pool' and f.value=='false')
        m.changes[n]={p.line:'true'}
        slot=next(s for s in m.slots if s.safe); m.disabled={slot.group_id}
        original=hashlib.sha256(pathlib.Path(FIXTURE).read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as d:
            target=pathlib.Path(d)/'custom.miz'; m.export(target)
            new=Mission(target)
            self.assertEqual(new.scripts,m.edited())
            self.assertEqual(len(new.slots),69)
            self.assertNotIn(slot.group_id,[s.group_id for s in new.slots])
            with zipfile.ZipFile(FIXTURE) as a,zipfile.ZipFile(target) as b:
                self.assertEqual(a.namelist(),b.namelist())
                for key in a.namelist():
                    if key!='mission':self.assertEqual(a.read(key),b.read(key),key)
            self.assertEqual(original,hashlib.sha256(pathlib.Path(FIXTURE).read_bytes()).hexdigest())
            self.assertRaises(ValueError,m.export,target)
            folder=m.save_games(d); self.assertEqual(len(list(folder.glob('*.lua'))),13)
            for name,s in m.edited().items():self.assertEqual((folder/name).read_text(),s)
            saved=pathlib.Path(d)/'saved.miz'; m.export(saved,saved=True)
            self.assertTrue(all('mission_settings_load_from = "savedgamesfolder"' in t[2] for t in Mission(saved).tokens['mission_settings_load_from']))
    def test_select_none_and_each_formerly_locked_slot(self):
        m=self.m
        self.assertTrue(all(s.safe for s in m.slots))
        m.disabled={s.group_id for s in m.slots}
        self.assertTrue(any('At least one player aircraft' in e for e in m.validate()))
        with self.assertRaises(ValueError): m.render()
        for name in ('[CAP] C-101CC','[CAP] MiG-29G','[WW2] F4U-1D - Ground'):
            slot=next(s for s in m.slots if s.name==name)
            m.disabled={s.group_id for s in m.slots if s.group_id!=slot.group_id}
            with tempfile.TemporaryDirectory() as d:
                target=pathlib.Path(d)/'one.miz'; m.export(target)
                self.assertEqual([s.group_id for s in Mission(target).slots],[slot.group_id])
    def test_rosters(self):
        m=self.m; n='Air Mission Spawns - Modern.lua'; t='TemplateTable_EASY_MODERN'
        old=m.roster(n,t); known={f.key for f in fields(m.scripts[n]) if f.table==t}
        add=next(iter(m.roster_candidates(n,t)-known))
        remove=next(iter(old)); m.set_roster_unit(n,t,add,True); m.set_roster_unit(n,t,remove,False)
        self.assertEqual(m.roster(n,t),old-{remove}|{add})
        blue='TemplateTable_Blue_Backup_Airfield_1_MODERN'
        self.assertTrue(all(k.startswith('blue_') for k in m.roster_candidates(n,blue)))
        with self.assertRaises(ValueError):m.set_roster_unit(n,blue,add,True)
        preset=m.preset(); m.additions={}; m.changes={}; m.load_preset(preset)
        self.assertIn(add,m.roster(n,t))
        with tempfile.TemporaryDirectory() as d:
            f=pathlib.Path(d)/'roster.miz';m.export(f);self.assertEqual(Mission(f).roster(n,t),m.roster(n,t))
    def test_lua_compile(self):
        try: from lupa.lua51 import LuaRuntime
        except ImportError: self.skipTest('Optional lupa dependency unavailable')
        m=self.m; l=LuaRuntime(); compile=l.eval('function(s) local f,e=loadstring(s); return f~=nil,e end')
        slot=next(s for s in m.slots if s.safe); m.disabled={slot.group_id}
        self.assertTrue(compile(m.render())[0])
        for n,s in m.edited().items(): self.assertTrue(compile(s)[0],n)
        # Compile each runtime trigger wrapper as well.
        for hits in m.tokens.values():
            for _,_,s,wrapped,_ in hits:
                if wrapped: self.assertTrue(compile('a_do_script('+quote(s)+')')[0])
    def test_validation_and_preset(self):
        m=self.m; n='Mission Settings.lua'; f=next(f for f in fields(m.scripts[n]) if f.key=='MR_MissionDist_Min')
        m.changes[n]={f.line:'9999'}; self.assertTrue(m.validate())
        m.changes[n]={f.line:'20'}; p=m.preset(); m.changes={}; m.load_preset(p); self.assertEqual(m.preset(),p)
if __name__=='__main__':unittest.main()
