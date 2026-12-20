import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from tti.core import ROOT,Mission
from tti.zones import ZoneList,apply,current,zone_span

MIZ=next((ROOT/'tests/fixtures').glob('*.miz'))


def zones(*numbers):
    entries=[]
    for i,n in enumerate(numbers,1):
        name=f'MissionZone-{n}' if isinstance(n,int) else n
        entries.append(f'[{i}]={{["type"]=0,["x"]={10000*i},["y"]=100,["radius"]=150,'
                       f'["zoneId"]={100+i},["name"]="{name}"}}')
    return ZoneList('{'+','.join(entries)+'}')


class ZoneTests(unittest.TestCase):
    def test_names_not_file_order(self):
        z=zones(4,1,2,'Airfield')
        self.assertEqual(z.plan(),[(3,2)])
        fixed=ZoneList(z.changed())
        self.assertFalse(fixed.missing)
        self.assertEqual(fixed.by_number[3].uid,105)
        self.assertAlmostEqual(fixed.by_number[3].xy()[0],30400)
        self.assertEqual(fixed.all[3].raw,z.all[3].raw)
        self.assertEqual(zones(4,3).plan(),[(1,3),(2,3)])

    def test_malformed(self):
        for z in (zones(1,1),zones(0,1),zones(1,'MissionZone-02'),zones('Airfield')):
            self.assertTrue(z.issues)
            with self.assertRaises(ValueError):
                z.changed()

    def test_limits(self):
        z=zones(4,1,3,2,'Other')
        for count in (-1,0,4,5,False,1.5):
            with self.assertRaises(ValueError):
                z.changed(count)
        self.assertEqual(sorted(ZoneList(z.changed(2)).by_number),[1,2])
        keep=ZoneList(z.changed(3))
        self.assertEqual([e.name for e in keep.all],['MissionZone-1','Other'])

    def test_vertex_translation(self):
        z=ZoneList('{[1]={["name"]="MissionZone-2",["zoneId"]=58,["type"]=2,["x"]=50,["y"]=50,'
                   '["verticies"]={[1]={["x"]=0,["y"]=0},[2]={["x"]=100,["y"]=0},'
                   '[3]={["x"]=100,["y"]=100},[4]={["x"]=0,["y"]=100}}}}')
        clone=ZoneList(z.changed()).by_number[1]
        original=z.by_number[2]
        self.assertNotEqual(original.xy(),clone.xy())
        for a,b in zip(original.points,clone.points):
            for i in (0,1):
                self.assertAlmostEqual(clone.xy(b)[i]-original.xy(a)[i],clone.xy()[i]-original.xy()[i])

    def test_backup_and_export(self):
        m=Mission(MIZ)
        old=current(m)
        self.assertGreater(len(old.by_number),1)
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(m,'export',side_effect=OSError('Disk full')):
                with self.assertRaises(OSError):
                    apply(m,old,1,tmp)
            self.assertIsNone(m.zone_edit)
            backup=apply(m,old,len(old.by_number)-1,tmp)
            dest=Path(tmp)/'new.miz'
            m.export(dest)
            with ZipFile(backup) as prev,ZipFile(dest) as new:
                self.assertEqual(prev.read('mission').decode(),m.m)
                self.assertEqual([f for f in prev.namelist() if prev.read(f)!=new.read(f)],['mission'])
                source=new.read('mission').decode()
                a,b=zone_span(source)
                updated=ZoneList(source[a:b])
                self.assertEqual(list(updated.by_number),[1])
                self.assertEqual([e.raw for e in updated.all],[e.raw for e in old.all if e.number in (None,1)])
            with self.assertRaises(ValueError):
                apply(m,old,1,tmp)
