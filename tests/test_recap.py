import unittest
from tti.core import Mission,ROOT,fields
from tti.datapack import load
from tti.recap import snapshot,report
class RecapTests(unittest.TestCase):
    def test_live_and_changes(self):
        m=Mission(next((ROOT/'tests/fixtures').glob('*.miz')))
        p=load(ROOT/'data'/'TTI-data.json')
        entries,bands,warnings=snapshot(m,p)
        settings = [e.target[2] for e in entries if e.target[0] == 'setting']
        self.assertEqual(len(settings), 346)
        self.assertNotIn('enableMissionsSequence', settings)
        self.assertFalse(any(key.endswith('MaxMissionA2gSequence') for key in settings))
        self.assertIn('enableAcceptNextMissionMenu', settings)
        self.assertEqual(len(bands),5)
        self.assertFalse(any(e.changed for e in entries))
        self.assertIn('No modifications',report(m,p,True))
        n='Mission Settings.lua'
        f=next(f for f in fields(m.scripts[n]) if f.key=='MR_MissionDist_Min')
        m.changes.setdefault(n,{})[f.line]='25'
        r=next(e for e in entries if e.target[0]=='pool' and int(e.current.split()[0])>1)
        _,source,table=r.target
        key=next(iter(m.roster(source,table)))
        m.set_roster_unit(source,table,key,False)
        m.disabled.add(m.slots[0].group_id)
        before=m.edited()
        entries,bands,warnings=snapshot(m,p)
        self.assertEqual(before,m.edited())
        self.assertEqual(sum(e.changed for e in entries),3)
        self.assertEqual(next(b[1] for b in bands if b[0]=='A2G Easy'),25)
        self.assertIn('Removed: '+key,report(m,p,True))
        self.assertIn('25 NM',report(m,p,True))
        self.assertEqual(p['units']['MB-339A']['classification'],'Attacker')
    def test_gui_recap(self):
        from app import Window,QApplication
        app=QApplication.instance() or QApplication([])
        w=Window();w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
        w.nav.setCurrentRow(0);w.overview_tabs.setCurrentIndex(1)
        self.assertGreater(w.recap_trees[0].topLevelItemCount(),5)
        w.copy_recap();self.assertIn('Caucasus',app.clipboard().text())
        w.overview_tabs.setCurrentIndex(2);self.assertIn('No changes',w.recap_trees[1].topLevelItem(0).text(0))
        w.close()
