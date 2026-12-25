import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import Window,QApplication,ROOT
from tti.core import Mission
from tti.identity import current_era
from tti.quickstart import Proposal, AIR, GROUND, TRAFFIC, deck_slots, short_range
from tti.edit_session import EditSession

FIXTURE = next((ROOT/'tests/fixtures').glob('*.miz'))


def value(model,key):
    session=EditSession(model)
    return session.value(session.keys[key])


class QuickstartTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model=Mission(FIXTURE)
        cls.initial=cls.model.pending_state()

    def setUp(self):
        self.model.restore_state(self.initial)
        self.session=EditSession(self.model)

    def plan(self,**answers):
        return Proposal(self.session,answers,lambda slot:'CAP')

    def test_optional_and_stale(self):
        self.assertFalse(self.plan().rows)
        self.assertFalse(self.plan(pc='high').rows)
        plan=self.plan(pc='potato')
        self.assertEqual(self.model.pending_state(),self.initial)
        self.model.use_saved=not self.model.use_saved
        with self.assertRaises(ValueError):
            plan.apply()

    def test_eras_and_carrier(self):
        before=self.plan(era='modern').draft
        roster={s.aircraft for s in before.slots if s.group_id not in before.disabled}
        self.assertIn('F-4E-45MC',roster)
        self.assertIn('FA-18C_hornet',roster)
        self.assertNotIn('F-86F Sabre',roster)
        deck=self.plan(base='carrier',era='modern')
        self.assertFalse(deck.errors)
        self.assertEqual({s.group_id for s in self.model.slots if s.group_id not in deck.draft.disabled},
                         deck_slots(self.model,'modern'))
        for plan in (self.plan(era='korean_war',base='carrier'), self.plan(kind='Helicopter')):
            self.assertTrue(plan.errors)
            with self.assertRaises(ValueError):
                plan.apply()
        self.assertEqual(self.model.pending_state(),self.initial)

    def test_manual_and_events(self):
        plan=self.plan(role='multi',air_start='manual',ground_start='manual',ground='all',
                       ships='yes',convoys='yes',sea='yes',air='ace',support='little',drops='yes')
        self.assertFalse(plan.errors)
        plan.apply()
        edited=EditSession(self.model)
        for k in (*AIR,*GROUND,'antiship_autostart','convoy_missions_autostart',
                  'ship_convoy_missions_autostart','spawn_a2a_ace_on_kill_count','backup_cap_autospawn_enable'):
            self.assertEqual(edited.value(edited.keys[k]),'false',k)
        for k in ('enable_blue_cap_backup','allow_troop_transport_ag_inf','allow_missionSpawningMenu'):
            self.assertEqual(edited.value(edited.keys[k]),'true',k)

    def test_difficulty_and_performance(self):
        p=self.plan(pc='potato',role='rescue',air='easy',ground='soft')
        self.assertFalse(p.errors)
        for category in ('EASY','NORMAL','HARD','ALL'):
            roster=p.draft.roster('Air Mission Spawns - Modern.lua','TemplateTable_'+category+'_MODERN')
            self.assertTrue(roster)
            self.assertTrue(roster<=short_range(self.model))
        ground=p.draft.roster('Ground Mission Spawns - Modern.lua','TemplateTable_EASY_GROUND_MODERN')
        self.assertTrue(ground)
        self.assertFalse(any('_mbt_' in k for k in ground))
        self.assertEqual(value(p.draft,'enable_csar'),'true')
        for key in TRAFFIC:
            self.assertEqual(value(p.draft,key),'false')
        ace=self.plan(air='ace',air_start='auto').draft
        self.assertEqual(value(ace,'red_ai_aircraft_skill'),'"Excellent"')
        self.assertEqual(value(ace,'a2aAceKillCountThreshold'),'1')
        self.assertEqual(value(self.plan(air='quiet',bombers='yes').draft,'enable_airbase_bombers'),'false')

    def test_export_and_reopen(self):
        plan=self.plan(era='cold_war',distance='40-60',air='easy',ground='soft',ground_start='auto')
        plan.apply()
        self.assertFalse(self.model.validate())
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'Quickstart.miz'
            self.model.export(path)
            m=Mission(path)
            self.assertEqual(current_era(m),'cold_war')
            self.assertEqual(value(m,'MR_MissionDist_Min'),'40')
            self.assertEqual(value(m,'AGH_MissionDist_Max'),'60')
            self.assertEqual(value(m,'a2g_hard_autostart'),'false')
            self.assertTrue(m.slots)
            self.assertEqual(len(m.slots),len(self.model.slots)-len(self.model.disabled))

    def test_workspace_review_apply_undo(self):
        app=QApplication.instance() or QApplication([])
        w=Window()
        try:
            w.resize(1280,720)
            w.show()
            w.import_path(FIXTURE)
            self.assertEqual(w.nav.currentRow(),0)
            w.nav.setCurrentRow(16)
            q=w.quickstart
            before=w.model.pending_state()
            self.assertFalse(q.form.isEnabled())
            self.assertEqual(q.status.text(),'Wizard off')
            self.assertTrue(q.manual.isChecked())
            q.opt_in.click()
            self.assertTrue(q.form.isEnabled())
            self.assertEqual(q.status.text(),'Wizard on')
            q.inputs['distance'].setCurrentIndex(3)
            q.manual.click()
            self.assertFalse(q.form.isEnabled())
            self.assertEqual(q.status.text(),'Wizard off')
            self.assertEqual(q.inputs['distance'].currentIndex(),0)
            self.assertEqual(before,w.model.pending_state())
            q.opt_in.click()
            q.inputs['distance'].setCurrentIndex(1)
            for i in range(5):
                q.show_step(i)
                app.processEvents()
                self.assertLessEqual(w.height(),720)
            self.assertEqual(before,w.model.pending_state())
            self.assertTrue(q.next.isEnabled())
            q.next.click()
            self.assertEqual(w.nav.currentRow(),0)
            self.assertTrue(w.has_pending_edits())
            self.assertFalse(q.form.isEnabled())
            self.assertEqual(q.status.text(),'Wizard off')
            applied=w.model.pending_state()
            w.nav.setCurrentRow(16)
            q.manual.click()
            self.assertEqual(applied,w.model.pending_state())
            self.assertEqual(len(w.session.undo),1)
            w.step_history()
            self.assertEqual(w.model.pending_state(),before)
            w.step_history(True)
            self.assertEqual(value(w.model,'MR_MissionDist_Min'),'5')
        finally:
            w.model=None
            w.close()
