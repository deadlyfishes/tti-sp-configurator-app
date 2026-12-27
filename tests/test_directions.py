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
from tti.core import Mission, ROOT
from tti.bands import BAND_NAMES
from tti.directions import (CPS, NM, SECTORS, STRENGTH, apply_cap, cap_layout,
                            cap_unavailable, direction_key, parse, sector)
from tti.direction_ui import BandDirections, CapDirections
from tti.map_plan import MAIN, MapPlan
from tti.map_ui import MapEditor

FIXTURE = next((ROOT/'tests/fixtures').glob('*.miz'))
SOURCE = 'Mission Settings.lua'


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
                def select(dialog):
                    for k in ('N','NE','E'):
                        dialog.compass.buttons[k].click()
                    return True
                with patch.object(BandDirections,'exec',select):
                    row.compass.click()
                self.assertEqual(row.directions,('N','NE','E'))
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
