"""Mission direction controls and batch CPS placement."""
import math
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import Window, QApplication
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from tti.direction_map import offset
from tti.core import Mission, ROOT
from tti.bands import BAND_NAMES
from tti.directions import (CPS, NM, SECTORS, STRENGTH, apply_cap, cap_layout,
                            cap_unavailable, direction_key, parse, sector, preferred, spans, direction_errors)
from tti.direction_ui import BandDirections, CapDirections
from tti.map_plan import MAIN, MapPlan
from tti.map_ui import MapEditor

FIXTURE = next((ROOT/'tests/fixtures').glob('*.miz'))
SOURCE = 'Mission Settings.lua'


def drag(view, start, end, modifiers=Qt.NoModifier):
    QTest.mousePress(view, Qt.LeftButton, modifiers, start.toPoint())
    QTest.mouseMove(view, end.toPoint())
    QTest.mouseRelease(view, Qt.LeftButton, modifiers, end.toPoint())


def handle(view, which):
    return next(pt for mode, _, _, pt in view.handles() if mode == which)


class DirectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.original = Mission(FIXTURE)
        cls.original.map_plan = MapPlan(cls.original)

    def test_compass(self):
        self.assertEqual(parse(' e, ne,N,N '),('N','NE','E'))
        for value in ('ANY','',','.join(SECTORS)):
            self.assertFalse(parse(value))
        with self.assertRaises(ValueError):
            parse('N,NO')
        for angle in range(-360,361):
            point = math.cos(math.radians(angle)),math.sin(math.radians(angle))
            self.assertEqual(sector((0,0),point),SECTORS[math.floor((angle+22.5)/45)%8])
        self.assertIsNone(sector((0,0),(0,0)))

    def test_free_bearings(self):
        self.assertEqual(spans(parse('NW,N,NE')), ((292.5,135),))
        self.assertEqual(spans(parse('350:17.5,10:20')), ((350,30),))
        for bad in ('0:360','1:1','-1:45','5:','1e2:10'):
            with self.assertRaises(ValueError):
                parse(bad)
        for angle,expected in [(345.25,True),(344.99,False),(15.5,False),(0,True)]:
            a=math.radians(angle)
            self.assertEqual(preferred((0,0),(math.cos(a),math.sin(a)),('345.25:15.5',)),expected)
        self.assertTrue(list(direction_errors({'MR_MissionDirections':'"350:17.5"'},False)))

    def test_cap_batch(self):
        p=self.original.map_plan
        p.reset()
        p.move('CPS-1',(p.zones['CPS-1'][0]+1234,p.zones['CPS-1'][1]))
        previous=p.positions.copy()
        self.assertEqual(cap_layout(p,()),{k:p.position(k) for k in CPS})
        for requested in [('NE',),('NW','N','NE'),('W','E')]:
            proposed=cap_layout(p,requested)
            for k,point in proposed.items():
                self.assertIn(sector(p.position(MAIN),point),requested)
                self.assertAlmostEqual(math.dist(p.position(MAIN),point),
                                       math.dist(p.position(MAIN),p.position(k)))
        with self.assertRaises(ValueError):
            apply_cap(p,{'CPS_HELO':(1,2)})
        self.assertEqual(p.positions,previous)
        proposed=cap_layout(p,('N','NE','E'),(35,65))
        apply_cap(p,proposed)
        self.assertEqual(set(p.positions),set(CPS))
        with TemporaryDirectory() as tmp:
            target=Path(tmp)/'cap.miz'
            self.original.export(target)
            with ZipFile(target) as z,ZipFile(FIXTURE) as old:
                self.assertEqual({n for n in z.namelist() if z.read(n)!=old.read(n)},{'mission'})
            reopened=MapPlan(Mission(target))
            for k in p.zones:
                self.assertLess(math.dist(reopened.zones[k],proposed.get(k,p.zones[k])),.001)
        p.undo()
        self.assertEqual(p.positions,previous)
        p.reset()

    def test_cap_preview(self):
        p=self.original.map_plan
        p.reset()
        e=MapEditor()
        e.bind(self.original)
        e.layer.setCurrentText('Enemy CAP')
        d=CapDirections(e)
        self.assertFalse(d.apply.isEnabled())
        d.compass.buttons['N'].click()
        d.ranges.setChecked(True)
        d.low.setValue(60)
        d.high.setValue(20)
        self.assertFalse(d.apply.isEnabled())
        d.low.setValue(1)
        d.high.setValue(1)
        self.assertFalse(d.apply.isEnabled())
        d.low.setValue(30)
        d.high.setValue(50)
        self.assertTrue(d.apply.isEnabled(),d.detail.text())
        d.reject()
        self.assertEqual(p.count(),0)
        with patch('tti.identity.current_era',return_value='ww2'):
            self.assertIn('CPS_HELO',cap_unavailable(p))
            with self.assertRaises(ValueError):
                cap_layout(p,('E',))
        e.deleteLater()

    def test_remove_one_cap_direction(self):
        plan=self.original.map_plan
        plan.reset()
        e=MapEditor()
        self.addCleanup(e.deleteLater)
        e.bind(self.original)
        e.layer.setCurrentText('Enemy CAP')
        d=CapDirections(e)
        d.show()
        self.app.processEvents()
        self.assertFalse(d.remove.isEnabled())
        d.compass.select(('N','NW','340:42.25','80:130'))
        d.ranges.setChecked(True)
        d.set_range(30,60)
        view=d.map
        center,scale=view.geometry_nm()
        def right_click(angle,distance):
            pt=(center+offset(angle/45,distance*scale)).toPoint()
            QTest.mouseClick(view,Qt.RightButton,Qt.NoModifier,pt)
        before=view.preferred
        right_click(180,45)
        right_click(0,20)
        right_click(0,64)
        self.assertEqual(view.preferred,before)
        right_click(0,45)
        self.assertEqual(view.preferred,('80:130',))
        self.assertEqual(view.limits,(30,60))
        self.assertEqual(view.proposal,cap_layout(plan,('80:130',),(30,60)))
        self.assertTrue(d.apply.isEnabled(),d.detail.text())
        self.assertEqual(plan.count(),0)
        right_click(100,45)
        self.assertTrue(d.compass.any.isChecked())
        self.assertFalse(d.remove.isEnabled())
        self.assertFalse(d.apply.isEnabled())
        self.assertEqual(view.proposal,view.original)
        d.reject()
        self.assertEqual(plan.count(),0)

    def test_remove_direction_menu(self):
        w=Window()
        try:
            w.import_path(FIXTURE)
            w.nav.setCurrentRow(13)
            w.refresh_page()
            w.model.free_angles=True
            editor=w.band_editor
            row=editor.rows['MR']
            initial=row.values()
            d=BandDirections(editor,row,75)
            d.show()
            d.set_range(23,60)
            d.compass.select(('352:52','69:105'))
            self.app.processEvents()
            points=d.map.points.copy()
            d.remove.click()
            menu=d.remove_menu
            self.assertEqual(len(menu.actions()),2)
            east=next(a for a in menu.actions() if a.text()=='69° → 105°')
            menu.setActiveAction(east)
            self.assertEqual(d.map.removal_preview,(69,36))
            QTest.keyClick(menu,Qt.Key_Escape)
            self.assertIsNone(d.map.removal_preview)
            self.assertEqual(d.map.preferred,('352:52','69:105'))
            d.remove.click()
            menu.setActiveAction(menu.actions()[0])
            QTest.keyClick(menu,Qt.Key_Return)
            self.assertIsNone(d.map.removal_preview)
            self.assertEqual(d.map.preferred,('352:52',))
            self.assertEqual([box.value() for box in d.edges],[352,52])
            d.remove.click()
            self.assertTrue(d.compass.any.isChecked())
            self.assertEqual(d.map.limits,(23,60))
            self.assertEqual(d.map.points,points)
            d.reject()
            self.assertEqual(row.directions,())
            self.assertEqual(row.values(),initial)
        finally:
            w.model=None
            w.close()

    def test_drag_cap_across_north_then_resize(self):
        p=self.original.map_plan
        p.reset()
        e=MapEditor()
        e.bind(self.original)
        e.layer.setCurrentText('Enemy CAP')
        d=CapDirections(e)
        d.show()
        self.app.processEvents()
        view=d.map
        center,scale=view.geometry_nm()
        r=view.limits[1]*scale
        drag(view,center+offset(7,r*.6),center+offset(1,r*.6))
        def bounds():
            ((start,width),)=spans(view.preferred)
            return start,width
        a,width=bounds()
        self.assertAlmostEqual(a,315,delta=1)
        self.assertAlmostEqual(width,90,delta=1)
        drag(view,center+offset(0,r*.6),center+offset(2.21,r*.6))
        start,new_width=bounds()
        self.assertAlmostEqual(start,54.45,delta=1)
        self.assertAlmostEqual(new_width,width,places=3)
        drag(view,handle(view,'left'),center+offset(1.5,r))
        moved,changed=bounds()
        self.assertAlmostEqual(moved,67.5,delta=1)
        self.assertAlmostEqual(moved+changed,start+new_width,places=3)
        drag(view,handle(view,'right'),center+offset(4.5,r))
        self.assertAlmostEqual(bounds()[0],moved,places=3)
        self.assertAlmostEqual(sum(bounds()),202.5,delta=1)
        self.assertEqual(view.geometry_nm(),(center,scale))
        for k,xy in view.proposal.items():
            self.assertAlmostEqual(math.dist(view.origin,xy),math.dist(view.origin,view.original[k]))
        d.ranges.setChecked(True)
        d.low.setValue(30)
        d.high.setValue(70)
        scale=view.geometry_nm()[1]
        drag(view,handle(view,'far'),center+offset(3,55*scale))
        self.assertAlmostEqual(d.high.value(),55,delta=1)
        drag(view,handle(view,'near'),center+offset(3,22*scale))
        self.assertAlmostEqual(d.low.value(),22,delta=1)
        self.assertEqual(view.geometry_nm()[1],scale)
        before=view.preferred
        drag(view,center+offset(3,40*scale),center+offset(4,40*scale),Qt.ShiftModifier)
        self.assertEqual(view.preferred,before)
        self.assertNotEqual(view.geometry_nm()[0],center)
        d.reject()
        self.assertEqual(p.count(),0)
        e.deleteLater()

    def test_bands_legacy_and_new(self):
        w=Window()
        try:
            w.import_path(FIXTURE)
            w.nav.setCurrentRow(13)
            w.refresh_page()
            editor=w.band_editor
            row=editor.rows['MR']
            self.assertTrue(row.compass.isHidden())
            with TemporaryDirectory() as tmp:
                source=Path(tmp)/'with-directions.miz'
                extra='\n'.join(direction_key(k)+' = "ANY"' for k,_ in BAND_NAMES)
                fixture=Mission(FIXTURE)
                fixture.scripts[SOURCE]+='\n'+extra+'\n'+STRENGTH+' = 75\n'
                with ZipFile(FIXTURE) as old,ZipFile(source,'w') as z:
                    mission=fixture.render().encode()
                    for n in old.namelist():
                        z.writestr(n,mission if n=='mission' else old.read(n))
                w.import_path(source)
                w.nav.setCurrentRow(13)
                w.refresh_page()
                self.assertIs(w.stack.currentWidget(),editor)
                self.assertFalse(row.compass.isHidden())
                self.assertEqual(row.compass.text(),'Any Direction')
                self.assertFalse(w.model.edit_count(include_kneeboard=False))
                initial=row.values()
                def resize(dialog):
                    dialog.show()
                    self.app.processEvents()
                    view=dialog.map
                    center,scale=view.geometry_nm()
                    r=(initial[0]+initial[1])/2
                    drag(view,center+offset(0,r*scale),center+offset(1,r*scale))
                    self.assertEqual(view.preferred,('N','NE'))
                    drag(view,handle(view,'far'),center+offset(.5,(initial[1]-5)*scale))
                    self.assertAlmostEqual(view.limits[1],initial[1]-5,delta=1)
                    self.assertEqual(row.values(),initial)
                    return False
                with patch.object(BandDirections,'exec',resize):
                    editor.choose_directions(row)
                self.assertEqual(row.values(),initial)
                self.assertEqual(row.directions,())
                self.assertFalse(w.model.free_angles)
                w.model.free_angles=True
                def set_exact(dialog):
                    dialog.compass.select(('N',))
                    dialog.edges[0].setValue(348.5)
                    dialog.edges[1].setValue(43.25)
                    return True
                with patch.object(BandDirections,'exec',set_exact):
                    editor.choose_directions(row)
                self.assertEqual(row.directions,('348.5:43.25',))
                self.assertIn('MR_MissionDirections = "348.5:43.25"',w.model.edited()[SOURCE])
                def remove_last(dialog):
                    dialog.remove.click()
                    return True
                with patch.object(BandDirections,'exec',remove_last):
                    editor.choose_directions(row)
                self.assertFalse(row.directions)
                self.assertEqual(row.compass.text(),'Any Direction')
                self.assertFalse(w.model.edit_count(include_kneeboard=False))
                w.model.free_angles=False
                def select(dialog):
                    dialog.set_range(initial[0],initial[1]+7)
                    for k in ('N','NE','E','W'):
                        dialog.compass.buttons[k].click()
                    view=dialog.map
                    center,scale=view.geometry_nm()
                    west=center+offset(6,scale*sum(view.limits)/2)
                    QTest.mouseClick(view,Qt.RightButton,Qt.NoModifier,west.toPoint())
                    self.assertEqual(view.preferred,('N','NE','E'))
                    return True
                with patch.object(BandDirections,'exec',select):
                    row.compass.click()
                self.assertEqual(row.directions,('N','NE','E'))
                self.assertEqual(row.high.value(),initial[1]+7)
                self.assertEqual(editor.map.preferred,row.directions)
                self.assertFalse(editor.rows['AG'].directions)
                editor.preference.setValue(85)
                row.any_zone.setChecked(True)
                self.assertFalse(row.compass.isEnabled())
                row.any_zone.setChecked(False)
                target=Path(tmp)/'exported.miz'
                w.model.export(target)
                saved=Mission(target)
                self.assertIn('MR_MissionDirections = "N,NE,E"',saved.scripts[SOURCE])
                self.assertIn(STRENGTH+' = 85',saved.scripts[SOURCE])
                loaded=Mission(source)
                loaded.load_preset(w.model.preset())
                self.assertEqual(loaded.edited()[SOURCE],saved.scripts[SOURCE])
                row.reset.click()
                self.assertFalse(row.directions)
                editor.restore_refs.click()
                self.assertEqual(editor.preference.value(),75)
                self.assertFalse(w.model.edit_count(include_kneeboard=False))
        finally:
            w.model=None
            w.close()
