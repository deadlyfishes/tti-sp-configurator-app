"""Exercise the Mission Map workflow without shipping a user's terrain or test MIZ."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication, QMessageBox
from tti.core import ROOT, Mission, fields
from tti.map_plan import MapPlan
from tti.map_ui import MapEditor
from tti.mission_save import MissionSave
from tti.zones import (CONVOY, Zone, ZoneList, apply, convoy_zone, current, no_convoy_starts,
                       supports_convoys, zone_span, zone_table)

SOURCE = next((ROOT/'tests/fixtures').glob('*.miz'))
GROUND = 'l10n/DEFAULT/Ground Missions.lua'
DYNAMIC = b'local function convoyAnchors()\n return z.name:match("^convoyPoint%-(%d+)$")\nend'


class ConvoyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.path = Path(folder.name)/'dynamic.miz'
        with ZipFile(SOURCE) as src, ZipFile(cls.path,'w') as dst:
            for info in src.infolist():
                dst.writestr(info,DYNAMIC if info.filename==GROUND else src.read(info))

    def test_scope_and_sorting(self):
        self.assertTrue(supports_convoys(DYNAMIC))
        for text in (b'-- '+DYNAMIC, DYNAMIC.replace(b'convoyPoint',b'ConvoyPoint'),b'convoyAnchors()'):
            self.assertFalse(supports_convoys(text))
        old = MapPlan(Mission(SOURCE))
        self.assertNotIn(CONVOY,old.layers)
        with self.assertRaises(ValueError):
            old.add_convoy((1,2))
        names = ['convoyPoint-10','convoyPoint-2','convoyPoint-03','convoyPoint-3',
                 'ConvoyPoint-4','convoyPoint-0','convoyPoint-1x','convoyPoint--1','shipConvoy-1']
        z = ZoneList(zone_table([convoy_zone(name,i,(3,4)) for i,name in enumerate(names,1)]))
        self.assertEqual(sorted(z.convoys),[2,10])
        self.assertEqual(z.convoy_ids,{2,3,10})
        self.assertEqual(len(z.convoy_issues),5)
        self.assertIn('Duplicate',z.convoy_issues[0])

    def test_roads_start_checked_and_respect_an_explicit_opt_out(self):
        editor = MapEditor()
        self.addCleanup(editor.close)
        mission = Mission(self.path)
        with patch.object(editor.view.roads, 'start') as start:
            editor.bind(mission)
            self.assertTrue(editor.roads.isChecked())
            start.assert_not_called()
            editor.show()
            start.assert_called_once()
            self.assertTrue(editor.road_limit.isVisible())
            self.assertFalse(editor.road_limit.isChecked())
            editor.roads.click()
            editor.hide()
            editor.show()
            editor.bind(mission)
            editor.layer.setCurrentText(CONVOY)
            self.assertFalse(editor.roads.isChecked())
            start.assert_called_once()

    def test_first_point_undo_reset_and_zero_start_prompt(self):
        m = Mission(self.path)
        e = MapEditor()
        self.addCleanup(e.deleteLater)
        e.bind(m)
        tabs = [e.layer.tabText(i) for i in range(e.layer.count())]
        e.layer.setCurrentIndex(tabs.index('Convoys'))
        self.assertTrue(e.layer.choice.isHidden())
        p = m.map_plan
        self.assertEqual(e.layer.currentText(),CONVOY)
        self.assertFalse(p.convoy_keys())
        e.add_point.click()
        e.place(1234,5678)
        e.apply.click()
        self.assertEqual(p.convoy_keys(),['convoyPoint-1'])
        self.assertIn('1 start ', e.status.text())
        self.assertIn('1 map edit staged', e.status.text())
        self.assertEqual(p.position('convoyPoint-1'),(1234,5678))
        self.assertFalse(e.view.lines or e.view.attacks)
        e.axes[0].setValue(4321)
        e.apply.click()
        self.assertEqual(current(m).convoys[1].xy(),(4321,5678))
        e.delete_point.click()
        self.assertFalse(p.convoy_keys())
        source = 'Mission Settings.lua'
        flags = [f.line for f in fields(m.scripts[source]) if f.key in
                 ('convoy_missions_autostart','a2g_convoy_smm_enable')]
        self.assertTrue(flags)
        m.changes[source] = {i:'true' for i in flags}
        self.assertTrue(no_convoy_starts(m))
        with patch.object(QMessageBox,'warning',return_value=QMessageBox.Cancel) as warning:
            self.assertEqual(MissionSave(None,m.path,model=m).choose(),'')
            warning.assert_called_once()
        m.changes[source] = {i:'false' for i in flags}
        self.assertFalse(no_convoy_starts(m))
        m.convoys_enabled = True
        self.assertTrue(no_convoy_starts(m))
        m.convoys_enabled = False
        self.assertFalse(no_convoy_starts(m))
        e.undo.click()
        self.assertEqual(p.position('convoyPoint-1'),(4321,5678))
        p.move('CPS-1',(100,200))
        e.reset_points.click()
        self.assertEqual(p.count(),1)
        self.assertEqual(p.position('CPS-1'),(100,200))
        e.undo.click()
        self.assertEqual(len(p.convoy_keys()),1)

    def test_combined_gap_repair_visibility_and_round_trip(self):
        m = Mission(self.path)
        a,b = zone_span(m.m)
        records = [z for z in current(m).all if z.number!=2]
        uid = max(z.uid for z in records)
        visible = convoy_zone('convoyPoint-10',uid+1,(10.,5.))
        hidden = Zone.read(convoy_zone('convoyPoint-2',uid+2,(30.,3.)).raw
                           .replace('false','true').replace('= 5,','= 19,')
                           .replace('["properties"] = {}','["properties"] = { [1] = "keep" }'))
        m.m = m.m[:a]+zone_table(records+[visible,hidden])+m.m[b:]
        p = m.map_plan = MapPlan(m)
        self.assertEqual(p.convoy_keys(),['convoyPoint-2','convoyPoint-10'])
        p.move(hidden.name,(31.,4.))
        p.move(visible.name,(11.,6.))
        p.move('CPS-1',(90,55))
        self.assertEqual(p.add_convoy((5.,7.)),'convoyPoint-1')
        before = m.pending_state()
        p.delete_convoy(hidden.name)
        self.assertNotIn(2,current(m).convoys)
        m.restore_state(before)
        self.assertIn(2,current(m).convoys)
        with tempfile.TemporaryDirectory() as d:
            backup = apply(m,current(m),folder=d)
            self.assertEqual(sorted(current(Mission(backup)).convoys),[1,2,10])
            self.assertEqual(len(current(m).by_number),100)
            target = Path(d)/'combined.miz'
            m.export(target)
            n = Mission(target)
            z = current(n)
            self.assertFalse(z.issues or z.missing)
            self.assertEqual(len({zone.uid for zone in z.all}),len(z.all))
            self.assertEqual(z.convoys[2].uid,hidden.uid)
            self.assertIn('["hidden"] = true',z.convoys[2].raw)
            self.assertIn('"keep"',z.convoys[2].raw)
            self.assertEqual(z.convoys[2].extent(),19)
            self.assertEqual(z.convoys[2].xy(),(31,4))
            self.assertEqual(z.convoys[10].xy(),(11,6))
            self.assertEqual(z.convoys[10].uid,visible.uid)
            for i in (1,10):
                self.assertIn('["hidden"] = false',z.convoys[i].raw)
                self.assertEqual(z.convoys[i].extent(),5)
                self.assertEqual(z.convoys[i].fields['type'][1],'0')
            self.assertEqual(MapPlan(n).position('CPS-1'),(90,55))
            by_id = {zone.uid:zone.raw for zone in z.all}
            for zone in records:
                if zone.name!='CPS-1':
                    self.assertEqual(by_id[zone.uid],zone.raw)
            with ZipFile(target) as new:
                self.assertEqual(new.read(GROUND),DYNAMIC)
            p.delete_convoy(hidden.name)
            m.export(Path(d)/'deleted.miz')
            self.assertEqual(sorted(current(Mission(Path(d)/'deleted.miz')).convoys),[1,10])
