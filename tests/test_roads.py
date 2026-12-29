"""Tiny synthetic v5 records, without any DCS terrain data."""
import os
from pathlib import Path
from struct import pack, pack_into
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QSize
from tti import roads
from tti.map_ui import Canvas, MapEditor
from tti.road_ui import render
from tti.zone_map import scale_bar_nm, NM
from tti.dcs_road_reader import UnsupportedRoadFile, is_candidate


def network(kind=b'road', points=((25.,-1500.),(25.,2000.))):
    data = bytearray(68)
    pack_into('<I',data,0,2)
    pack_into('<I24sII',data,32,24,b'landscape4::lRoadNetwork',5,1)
    data += pack('<I',len(kind))+kind+pack('<II',0,1)
    data += pack('<IBBIIII',6,2,0,0,0,0,len(points))
    vertices = bytearray(145*len(points)-192)
    for i,(x,y) in enumerate(points):
        pack_into('<ddd',vertices,i*24,x,321.,y)
    pack_into('<I',vertices,len(points)*24,len(points))
    return data+vertices


class RoadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.path = self.root/'Mods/terrains/Normandy/roads/Normandy1944s.rn4'
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(network())

    def load(self):
        return roads.build(self.path,roads.cache_key(self.path),lambda:False,lambda p:None)

    def test_discovery_and_invalidation(self):
        self.assertEqual(roads.road_file('Normandy',self.root/'bin'),self.path)
        self.assertIsNone(roads.road_file('Syria',self.root))
        self.assertIsNone(roads.road_file('../Normandy',self.root))
        for mission,folder in [('GermanyCW','GermanyColdWar'),('MarianaIslandsWWII','MarianasWWII'),
                               ('SinaiMap','Sinai')]:
            path=self.root/'Mods'/'terrains'/folder/'roads'/(mission+'.rn4')
            path.parent.mkdir(parents=True)
            path.touch()
            self.assertEqual(roads.road_file(mission,self.root),path)
        k=roads.cache_key(self.path)
        with patch.object(roads,'VERSION',roads.VERSION+1):
            self.assertNotEqual(k,roads.cache_key(self.path))
        self.path.write_bytes(b'bad')
        self.assertNotEqual(k,roads.cache_key(self.path))

    def test_projection_cells_and_threshold(self):
        index = self.load()
        self.assertEqual(set(index.tiles),{(0,j) for j in range(-2,3)})
        self.assertEqual(index.nearest((525,10)),((25,10),500**2))
        self.assertGreater(index.nearest((526,10))[1],500**2)
        self.assertEqual(index.nearest((25,7500)),((25,2000),5500**2))
        index=roads.RoadIndex()
        index.add((-25000,-25000),(25000,25000))
        index.add((5,-15),(5,-15))
        index.finish()
        self.assertEqual(index.nearest((5,-14)),((5,-15),1))
        self.assertEqual(index.nearest((500,1000)),((750,750),125000))
        self.assertEqual(index.nearest((-50000,-50000))[0],(-25000,-25000))

    def test_overview_and_zoom_filter(self):
        editor = MapEditor()
        self.addCleanup(editor.deleteLater)
        canvas = editor.view
        index = self.load()
        self.assertFalse(editor.road_limit.isChecked())
        for label in (100,25,10,5,2,1,.1):
            scale = 76/(NM*label)
            self.assertEqual(scale_bar_nm(scale),label)
            self.assertTrue(canvas.roads_visible(scale))
            image = render(index, QSize(96,96), (25,0), scale)
            self.assertTrue(any(image.pixelColor(48,y).alpha() for y in (47,48)),label)
        editor.road_limit.setChecked(True)
        for label in (25,10,5,2,.1):
            self.assertEqual(canvas.roads_visible(76/(NM*label)),label<=5)
        editor.road_limit.setChecked(False)
        self.assertTrue(canvas.roads_visible(76/(NM*25)))

    def test_wide_view_keeps_crossing_highways_and_exact_snap(self):
        self.path.write_bytes(network(b'motorway', ((100.,-45000.),(100.,45000.))))
        index = self.load()
        self.assertEqual(len(index.highways),6)
        image = render(index, QSize(96,96), (100,0), .002)
        self.assertTrue(image.pixelColor(48,48).alpha())
        self.assertEqual(index.nearest((105,0)),((100,0),25))

    def test_malformed_or_unsupported(self):
        for kind in ('rail_branch','rw','tramway','motorway_line','sidewalk','taxiway','vpp_center'):
            self.assertFalse(is_candidate(kind))
        for bad in (b'', b'unsupported', network()[:-12],network(kind=b'rail'),
                    network(points=((float('nan'),0.),(1.,1.)))):
            self.path.write_bytes(bad)
            with self.assertRaises((UnsupportedRoadFile,ValueError)):
                self.load()
        with self.assertRaises(InterruptedError):
            roads.build(self.path,roads.cache_key(self.path),lambda:True,lambda p:None)

    def test_worker_failure_cancel_and_reuse(self):
        canvas=Canvas()
        layer=canvas.roads
        self.addCleanup(canvas.deleteLater)
        def wait():
            limit=time.monotonic()+5
            while layer.loading and time.monotonic()<limit:
                self.app.processEvents()
                time.sleep(.005)
            self.assertIsNone(layer.loading)
        layer.start('Normandy',self.root)
        layer.stop()
        layer.start('Syria',self.root)
        wait()
        self.assertTrue(layer.error)
        layer.start('Normandy',self.root)
        wait()
        self.assertTrue(layer.ready())
        index=layer.index
        layer.stop()
        layer.start('Normandy',self.root)
        wait()
        self.assertIs(layer.index,index)
        self.path.write_bytes(b'damaged')
        layer.start('Normandy',self.root)
        wait()
        self.assertFalse(layer.ready())
        self.assertTrue(layer.error)
