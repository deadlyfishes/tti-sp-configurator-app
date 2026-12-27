import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import json
import math
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from PySide6.QtCore import Qt, QPoint
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
from tti.core import Mission, ROOT
from tti.map_plan import MapPlan, HELO, MAIN
from tti.map_ui import MapEditor, AIR, TYPES, track_paths
from tti.player_options import options
from tti.player_ui import PlayerOptions, ReviewProfile
from tti.aircraft_profile import differences,profile
from PySide6.QtWidgets import QFileDialog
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

    def test_tracks_before_during_and_after_placement(self):
        panel=MapEditor()
        panel.bind(self.m)
        v=panel.view
        panel.layer.setCurrentText('Tankers')
        self.assertEqual(len(v.lines),3)
        self.assertEqual(set(v.points.values()),{xy for k,xy in zone_points(self.m).items() if k.startswith('MissionZone-')})
        self.assertTrue(v.points)
        self.assertEqual(v.origin,self.plan.position(MAIN))
        for layer in ('Tankers','AWACS','Enemy Bombers'):
            panel.layer.setCurrentText(layer)
            paths=v.lines+v.attacks
            self.assertEqual(set(v.markers),{k for path in paths for k in path})
            for i in range(panel.item.count()):
                panel.item.setCurrentIndex(i)
                key=v.focus
                self.assertEqual(v.show_home_line,key.startswith('CPS'))
                before=dict(v.markers)
                x,y=before[key]
                panel.place(x+150,y-100)
                self.assertEqual(v.lines+v.attacks,paths)
                self.assertEqual(self.plan.position(key),before[key])
                self.assertAlmostEqual(v.position(key)[0],x+150,places=2)
                self.assertTrue(all(v.position(k)==xy for k,xy in before.items() if k!=key))
                panel.commit()
                self.assertEqual(v.lines+v.attacks,paths)
                self.assertAlmostEqual(v.markers[key][0],x+150,places=2)
                panel.revert()
                self.assertEqual(v.markers,before)
        self.assertEqual(v.attacks,[['a2a_bombing_wpt_1','a2a_bombing_target_1']])
        self.assertEqual(len([path for path in v.lines if path[0].startswith('CPS_bomb')]),3)
        self.assertFalse(v.points)
        panel.layer.setCurrentText(TYPES)
        self.assertTrue(v.points)
        self.assertFalse(v.show_home_line)
        panel.layer.setCurrentText('Enemy CAP')
        self.assertTrue(v.show_home_line)
        panel.item.setCurrentText('a2a_wpt_1')
        self.assertFalse(v.show_home_line)
        panel.close()

    def test_carrier_variants_on_map_and_kneeboard(self):
        from tti.kneeboard import inputs, standard
        flags=inputs(self.m)[-1]
        for terrain,variant,expected in [
                ('Caucasus',{'carrierOpsTheatre':'false'},False),
                ('Caucasus',{'carrierOpsEnabled':'false'},False),
                ('Caucasus',{'carrier_ops_enabled':False},False),
                ('Caucasus',{'carrierOpsTheatre':'true'},True),
                ('GermanyCW',{'germanycw_map_type':'Hannover'},True),
                ('GermanyCW',{'germanycw_map_type':'Ramstein'},False),
                ('GermanyCW',{},False),
                ('Iraq',{'iraq_map_type':'iraq_baghdad'},False),
                ('Iraq',{'iraq_map_type':'iraq_kurdistan'},False),
                ('Nevada',{},False),('Afghanistan',{},False)]:
            with self.subTest(terrain=terrain,variant=variant), patch.object(self.plan,'terrain',terrain), \
                    patch.object(self.m.weather,'theatre',terrain), patch.dict(flags,variant,clear=True), \
                    patch.dict(self.plan.map_flags,variant,clear=True):
                self.assertEqual('CVN-7X' in self.plan.carrier_names(),expected)
                ships=dict(mission_card(self.m).sections).get('Carriers',[])
                self.assertEqual(any(row.name=='CVN-7X' for row in ships),expected)
                reference = dict(standard(self.m).sections)
                self.assertEqual('Carriers' in reference,expected)
                self.assertEqual('AIRBOSS recovery' in str(reference['Air support']),expected)
                self.assertIn('41Y',str(reference['Air support']))
                self.assertIn('Nellis AFB',str(reference['Airfields']))

    def test_mission_flow_notes(self):
        panel=MapEditor()
        self.addCleanup(panel.close)
        panel.bind(self.m)
        panel.layer.setCurrentText(AIR)
        self.assertFalse(panel.layout_note.isHidden())
        self.assertIn('original Blue',panel.layout_note.text())
        panel.layer.setCurrentText('Blue Bases')
        for key in (MAIN,HELO):
            panel.item.setCurrentText(key)
            self.assertFalse(panel.layout_note.isHidden())
            self.assertIn('which zones qualify',panel.layout_note.text())
        panel.layer.setCurrentText('Tankers')
        self.assertTrue(panel.layout_note.isHidden())

    def test_dynamic_atis_preview_move_and_undo(self):
        from tti.kneeboard import inputs
        model,p=self.m,self.plan
        fields=[i for i,side in p.owners.items() if side=='Blue']
        a,b=sorted(fields,key=lambda i:math.dist(p.position(MAIN),p.fields[i][1]))[:2]
        start,dest=p.fields[a][0],p.fields[b][0]
        xy=p.fields[b][1]
        table=('local tti_airfield_tower_data = {\n    ["'+p.terrain+'"] = {\n'
               '        ['+str(a)+'] = {name="First",plane=true,freqs={121,250}},\n'
               '        ['+str(b)+'] = {name="Second",plane=true,freqs={127,256}},\n    },\n}')
        data=(table,)+inputs(model)[1:]
        with patch.object(model,'_radio_inputs',data),patch.object(p,'dynamic_atis',True):
            self.assertEqual(p.station,start)
            self.assertIn('Dynamic ATIS: '+dest,p.atis_note(xy,preview_main=True))
            self.assertIn('Dynamic ATIS: '+start,p.atis_note(xy))
            p.move(MAIN,xy)
            self.assertEqual(p.station,dest)
            towers=dict(mission_card(model).sections)['Airfield']
            self.assertIn((dest,'127.000'),[(r.name,r.radio) for r in towers])
            p.undo()
            self.assertEqual(p.station,start)
            with patch.dict(p.owners,{b:'Neutral'}):
                self.assertEqual(p.station_at(xy),start)

    def test_track_order(self):
        self.assertEqual(track_paths(['awacs_01_wpt10','awacs_01_wpt2','awacs_01_init']),
                         [['awacs_01_init','awacs_01_wpt2','awacs_01_wpt10']])

    def test_relay_prefers_original_unit_over_copy(self):
        original=self.plan.relay_group.gid
        text=self.m.m.replace('"CVN7X Relay"', '"Radio Relay Main"').replace(
            '"CVN7X Relay-1"', '"Radio Relay Main-1"')
        self.assertIn('"Radio Relay Main-1"',text)
        with patch.object(self.m,'m',text):
            plan=MapPlan(self.m)
            self.assertEqual(plan.relay_group.gid,original)
            self.assertEqual(plan.relay_group.units[1].data['name'],'Radio Relay Main')

    def test_relay_auto_manual_conflict_and_undo(self):
        p=self.plan
        original=(p.position(MAIN),p.relay,p.position(HELO),p.position(p.pad))
        airport=next(i for i,side in p.owners.items() if side=='Blue' and
                     p.fields[i][0]=='Sochi-Adler')
        title,xy=p.fields[airport]
        with patch.object(p,'dynamic_atis',True),patch.object(p,'station_at',return_value=title):
            free=p.relay_stands(airport)
            self.assertGreater(len(free),1)
            panel=MapEditor()
            self.addCleanup(panel.close)
            panel.bind(self.m)
            panel.layer.setCurrentText('Blue Bases')
            panel.item.setCurrentText(MAIN)
            panel.airport.setCurrentIndex(panel.airport.findData(airport))
            self.assertEqual(panel.relay_preview,free[0])
            self.assertEqual(p.relay,original[1])
            panel.relay_stand.setCurrentIndex(2)
            self.assertEqual(panel.view.markers['ATIS relay'],tuple(free[1][2:4]))
            panel.commit()
            self.assertEqual(p.relay,tuple(free[1][2:4]))
            self.assertEqual((p.position(HELO),p.position(p.pad)),original[2:])
            self.assertNotIn(free[1],p.free_stands(self.slot.group_id,airport))
            with TemporaryDirectory() as tmp:
                file=Path(tmp)/'relay.miz'
                self.m.export(file)
                saved=MapPlan(Mission(file))
                g=saved.relay_group
                self.assertEqual(g.first.data['airdromeId'],str(airport))
                self.assertEqual(g.units[1].data['parking'],str(free[1][0]))
                self.assertEqual(g.units[1].data['parking_id'],free[1][1])
                self.assertEqual(g.units[1].data['unitId'],p.relay_group.units[1].data['unitId'])
                self.assertEqual(g.xy(),g.first.xy())
                self.assertEqual(g.xy(),g.units[1].xy())
                self.assertEqual(g.xy(),p.relay)
            p.undo()
            self.assertEqual((p.position(MAIN),p.relay),original[:2])
            self.assertEqual(p.count(),0)
            with patch.dict(p.claimed,{(str(airport),str(free[0][0])):{-1}}):
                with self.assertRaises(ValueError):
                    p.move(MAIN,xy,relay_stand=free[0])
                p.move(MAIN,xy)
                self.assertEqual(p.relay,tuple(free[1][2:4]))
                p.undo()
            with patch.object(p,'free_stands',return_value=[]):
                panel.select_airport()
                self.assertFalse(panel.apply.isEnabled())
                self.assertIn('No compatible',panel.status.text())
                with self.assertRaises(ValueError):
                    p.move(MAIN,xy)
                self.assertFalse(p.undo_stack)
            with patch.object(p,'dynamic_atis',False):
                p.move(MAIN,xy)
                self.assertEqual(p.relay,original[1])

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

    def test_spawn_and_airfield_clicks(self):
        panel=MapEditor()
        panel.resize(1120,620)
        panel.bind(self.m)
        panel.show()
        self.addCleanup(panel.close)
        v=panel.view
        x,y=self.plan.position('CPS-1')
        self.plan.move('CPS-1',(x+5000,y+5000))
        for name in ('Tankers',TYPES):
            panel.layer.setCurrentText(name)
            self.assertEqual(v.spawns['CPS-1'],(x+5000,y+5000))
            self.assertNotIn('CPS_bomb1',v.spawns)
            self.assertTrue(v.points)
            self.assertFalse(v.destinations)
            self.assertTrue(all(k not in v.markers for k in v.spawns))
        panel.layer.setCurrentText(AIR)
        panel.item.setCurrentIndex(panel.item.findData(self.slot.group_id))
        self.app.processEvents()
        self.assertEqual(set(v.destinations),set(self.plan.owners))
        self.assertIn('CPS_bomb1',v.spawns)
        original=panel.airport.currentData()
        for xy in v.spawns.values():
            QTest.mouseClick(v,Qt.LeftButton,pos=v.screen(xy).toPoint())
            self.assertEqual(panel.airport.currentData(),original)
            self.assertIn('Enemy Air Spawn',panel.status.text())
        QTest.mouseClick(v,Qt.LeftButton,pos=QPoint(5,5))
        self.assertEqual(panel.airport.currentData(),original)
        other=next(i for i,(_,xy) in v.destinations.items()
                   if i!=original and v.hit(v.screen(xy))==(None,i))
        v.zoom_factor=2
        v.view_center=v.destinations[other][1]
        QTest.mouseClick(v,Qt.LeftButton,pos=v.screen(v.view_center).toPoint())
        self.assertEqual(panel.airport.currentData(),other)
        self.assertEqual(v.selected_airport,other)
        self.assertEqual(v.zoom_factor,2)
        self.assertFalse(self.plan.aircraft)
        panel.layer.setCurrentText('AWACS')
        self.assertFalse(v.spawns or v.destinations)
        self.assertTrue(v.show_crosshair)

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

    def test_aircraft_profile_review(self):
        source=PlayerOptions(None,self.m,self.slot)
        target=PlayerOptions(None,self.m,self.slot)
        for i,o in enumerate(source.options):
            if o.key=='onboard_num':
                source.put(i,'036')
            if o.key=='chaff':
                source.put(i,'32')
        source.only_edits.setChecked(True)
        with TemporaryDirectory() as folder:
            file=Path(folder)/'profile.json'
            with patch.object(QFileDialog,'getSaveFileName',return_value=(str(file),'')):
                source.save_profile()
            doc=json.loads(file.read_text())
            self.assertEqual(len(doc['fields']),2)
            with self.assertRaisesRegex(ValueError,'Aircraft Options'):
                self.m.load_preset(doc)
            with patch.object(QFileDialog,'getOpenFileName',return_value=(str(file),'')):
                with patch.object(ReviewProfile,'exec',return_value=0):
                    target.load_profile()
                    self.assertEqual(target.validated(),[o.value() for o in target.options])
                with patch.object(ReviewProfile,'exec',return_value=1):
                    target.load_profile()
                    self.assertFalse(self.m.player_options)
                    target.apply()
            self.assertEqual([(o.key,v) for o,v in self.m.player_options[self.slot.group_id]],[('chaff','32')])
        source.close()

    def test_profile_compatibility(self):
        ops=options(self.m,self.slot)
        values=[o.value() for o in ops]
        aircraft=self.slot.aircraft
        doc=profile(aircraft,ops,values)
        self.assertEqual(len(set(o.path for o in ops)),len(ops))
        with TemporaryDirectory() as folder:
            file=Path(folder)/'profile.json'
            file.write_text(json.dumps(doc))
            with self.assertRaises(ValueError):
                differences(file,'other',ops,values)
            self.assertEqual(differences(file,aircraft,ops[::-1],values[::-1]),([],[]))
            next(f for f in doc['fields'] if f['path'][-1]=='chaff')['value']='-1'
            doc['fields'].append(dict(path=['missing'],kind='text',value='test'))
            file.write_text(json.dumps(doc))
            changes,skipped=differences(file,aircraft,ops,values)
            self.assertFalse(changes)
            self.assertEqual(len(skipped),2)
            doc['fields'].append(doc['fields'][0])
            file.write_text(json.dumps(doc))
            with self.assertRaisesRegex(ValueError,'Duplicate'):
                differences(file,aircraft,ops,values)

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
