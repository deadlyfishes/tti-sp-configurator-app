import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import math
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from PySide6.QtWidgets import QApplication, QMessageBox
from tti.core import Mission, ROOT
from tti.map_plan import MapPlan, HELO, MAIN
from tti.map_ui import MapEditor, AIR
from tti.player_options import options
from tti.player_ui import PlayerOptions
from tti.modules_ui import Modules, matches, scan
from tti.mission_save import MissionSave, suggest
from tti.navigation import zone_points
from tti.band_references import ship_positions
from tti.kneeboard import mission_card


class MapAndAircraftTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        cls.m=Mission(next((ROOT/'tests/fixtures').glob('*.miz')))
        cls.m.map_plan=MapPlan(cls.m)
        cls.slot=next(s for s in cls.m.slots if 'F-16' in s.name)

    def setUp(self):
        self.plan=self.m.map_plan
        self.plan.reset()
        self.m.disabled.clear()
        self.m.start_changes.clear()
        self.m.player_options.clear()

    def test_pair_and_restore(self):
        p=self.plan
        relay=p.relay
        old=p.position(HELO)
        pad=p.position(p.pad)
        p.move(HELO,(old[0]+80,old[1]-50))
        self.assertAlmostEqual(p.position(p.pad)[0],pad[0]+80)
        self.assertAlmostEqual(p.position(p.pad)[1],pad[1]-50)
        self.assertEqual(zone_points(self.m)[HELO],p.position(HELO))
        self.assertEqual(p.relay,relay)
        p.move(p.pad,pad)
        p.undo()
        p.undo()
        self.assertEqual(self.m.render(),self.m.m)

    def test_destinations_and_cancel(self):
        p=self.plan
        airport=next(iter(p.owners))
        with patch.dict(p.owners,{airport:'Neutral'}):
            with self.assertRaises(ValueError):
                p.move(MAIN,p.fields[airport][1])
            self.assertTrue(p.free_stands(self.slot.group_id,airport))
        with patch.dict(p.owners,{},clear=True):
            self.assertFalse(p.free_stands(self.slot.group_id,airport))
        panel=MapEditor()
        panel.bind(self.m)
        panel.layer.setCurrentText(AIR)
        panel.item.setCurrentIndex(panel.item.findData(self.slot.group_id))
        with patch.object(QMessageBox,'question',return_value=QMessageBox.Cancel) as ask:
            panel.commit()
            self.assertIn('enemy aircraft spawn zones',ask.call_args.args[2])
        self.assertFalse(p.aircraft)
        panel.close()

    def test_combined_map_export(self):
        m,p=self.m,self.plan
        for key in ('CPS-1','CPS_bomb1','a2a_bombing_target_1','awacs_01_init','tanker_basket_01_wpt'):
            x,y=p.position(key)
            p.move(key,(x+102,y-55))
        carrier=p.carrier_names()[0]
        x,y=p.route(carrier,1)
        p.move((carrier,1),(x+51,y+32))
        self.assertEqual(ship_positions(m)[carrier],(x+51,y+32))
        p.set_type('tanker_135mprs_type','KC130')
        self.assertIn('KC130',str(mission_card(m)))
        gid=self.slot.group_id
        code=next(i for i in p.owners if p.free_stands(gid,i))
        stand=p.free_stands(gid,code)[0]
        p.park(gid,code,stand)
        m.start_changes[gid]='Hot'
        ops=options(m,self.slot)
        m.player_options[gid]=[(o,'025') for o in ops if o.key=='onboard_num']
        with TemporaryDirectory() as folder:
            path=Path(folder)/'new.miz'
            m.export(path)
            saved=Mission(path)
            after=MapPlan(saved)
            self.assertEqual(after.types['tanker_135mprs_type'],'KC130')
            self.assertEqual(after.groups[gid].units[1].xy(),tuple(stand[2:4]))
            self.assertEqual(after.groups[gid].units[1].data['onboard_num'],'025')
            self.assertEqual(saved.starts[gid].mode,'Hot')
            self.assertEqual(saved.starts[gid].location,'Ramp')
            for key,xy in p.positions.items():
                self.assertLess(math.dist(xy,after.position(key)),.001)
            self.assertEqual(after.carriers[carrier].units[1].xy(),(x+51,y+32))
            self.assertEqual(after.route(carrier,2),p.route(carrier,2))
            self.assertEqual(after.relay,p.relay)

    def test_player_fields(self):
        d=PlayerOptions(None,self.m,self.slot)
        self.assertIn('Pylons',{o.section for o in d.options})
        self.assertIn('Radio 1',{o.section for o in d.options})
        for i,o in enumerate(d.options):
            if o.key=='onboard_num':
                d.put(i,'018')
        d.apply()
        self.assertEqual(len(self.m.player_options[self.slot.group_id]),1)
        self.m.disabled.add(self.slot.group_id)
        self.assertNotIn('["onboard_num"] = "018"',self.m.render()[self.slot.start:self.slot.start+120])
        d.close()

    def test_module_detection(self):
        with TemporaryDirectory() as tmp:
            cfg=Path(tmp)/'autoupdate.cfg'
            cfg.write_text('{"modules":["HEATBLUR_F-14","NS430_MI-8MTV2","FA-18C"]}')
            ids=scan(cfg)
            self.assertTrue(matches(ids,'F-14B'))
            self.assertFalse(matches(ids,'Mi-8MT'))
            self.assertTrue(matches(ids,'FA-18C_hornet'))
            dialog=Modules(None,self.m)
            dialog.read(tmp)
            dialog.reject()
            self.assertFalse(self.m.disabled)

    def test_export_names(self):
        with TemporaryDirectory() as tmp:
            src=Path(tmp)/'Test.miz'
            src.touch()
            a=suggest(src,tmp,'Matt','Export number')
            self.assertEqual(a.name,'Test_[Matt-001].miz')
            a.touch()
            self.assertEqual(suggest(a,tmp,'Matt','Export number').name,'Test_[Matt-002].miz')
            self.assertEqual(suggest(src,tmp,'Dawn','Random ID',True,token='aa12').name,'Test_savedgames_[Dawn-aa12].miz')
            dlg=MissionSave(None,src)
            dlg.show()
            self.app.processEvents()
            dlg.mode.setCurrentText('Export number')
            dlg.tag.setText('Matt')
            self.assertEqual(Path(dlg.selectedFiles()[0]).name,'Test_[Matt-002].miz')
            dlg.reject()
