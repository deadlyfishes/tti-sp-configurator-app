import os
import unittest
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import QApplication, Window
from PySide6.QtCore import Qt
from tti.classification import artwork_class
from tti.core import Mission
from tti.pool_tools import countries, matches, opposition, skin_matches, apply_rosters


class PoolChecks(unittest.TestCase):
    def test_artwork(self):
        self.assertEqual(artwork_class('Bomber','B-17G'),'WWII')
        self.assertEqual(artwork_class('Bomber','Tu-95MS'),'Bomber')

    def test_origin_and_availability(self):
        info = ('BMP-2','','','Soviet Union / Russia','Modern / Cold War','Armored')
        self.assertTrue(matches(info,{'Modern'},{'India'},'DCS Use','Armored'))
        self.assertFalse(matches(info,{'Modern'},{'India'},'Origin'))
        self.assertTrue(matches(info,{'Cold War','WWII'},{'Russia'},'Origin'))
        self.assertFalse(matches(info,{'WWII'},{'Russia'},'Origin'))
        self.assertFalse(matches(info,set(),set(),'Origin','MBT'))
        self.assertFalse(countries('BMP-2 / unknown'))

    def test_markings(self):
        skins = SimpleNamespace(blank={'locked'},catalogue=lambda k:{
            'demo':'USAF Demo','skin':'USAF Standard','fake':'Fictional USAF'},
            value=lambda k:'original')
        self.assertEqual(list(skin_matches(skins,['locked','ok'],'United States')),[('ok',['skin'])])
        self.assertFalse(list(skin_matches(skins,['ok'],'Russia')))

    def test_wizard_markings(self):
        from tti.pool_tools import skin_country, pool_skins
        self.assertEqual(skin_country('MiG-29A','IRIAF Sand','Sand'),'Iran')
        self.assertEqual(skin_country('Bf-109K-4','White 6','JG 4'),'Germany')
        for name in ['USAF Fictional','Germany (captured)','USAF Spangdahlem AB, Germany',
                     'Australia Royal Navy','Red 12','Agressors','RAF Wethersfield, UK']:
            self.assertIsNone(skin_country('F-5E',name,name))
        key = 'red_test_livery_id'
        options = {'IRIAF Sand':'Sand','USAF standard':'Standard'}
        skins = SimpleNamespace(path='skins.lua',entries={key},blank=set(),changes={},
            aircraft=lambda k:'F-5E',catalogue=lambda k:options,value=lambda k:'original')
        ref = SimpleNamespace(livery=key,aircraft='F-5E')
        ai = SimpleNamespace(templates={('red','red_cap'):ref,('red','red_other'):ref})
        model = SimpleNamespace(liveries=skins,ai=ai)
        def suggest(*nations):
            return pool_skins(model,{'red_cap'},set(nations))
        self.assertEqual(suggest('Iran')[key],('Iran','IRIAF Sand',['red_cap','red_other']))
        self.assertFalse(suggest('Iran','United States'))
        self.assertFalse(pool_skins(model,{'unrelated'},{'Iran'}))
        skins.changes[key]='edited'
        self.assertFalse(suggest('Iran'))
        skins.changes.clear()
        skins.blank.add(key)
        self.assertFalse(suggest('Iran'))
        skins.blank.clear()
        ai.templates['blue','blue_cap']=ref
        self.assertFalse(suggest('Iran'))

    def test_historical_suggestions(self):
        from tti.conflicts import MATCHUPS
        self.assertEqual(set(MATCHUPS),{'WW2','Korean War','Cold War','Modern'})
        self.assertEqual(len(MATCHUPS['WW2']),3)
        for title,left,right in MATCHUPS['WW2']:
            self.assertNotEqual(left.countries,right.countries)
            self.assertFalse((left.types | right.types) & {'Mi-28N','Hummer','UH-60A'})
        self.assertIn('Bf-109K-4',MATCHUPS['WW2'][0][1].types)
        self.assertIn('Type_98_Ke_Ni',MATCHUPS['WW2'][2][1].types)

    def test_bulk_and_export(self):
        app = QApplication.instance() or QApplication([])
        from PySide6.QtCore import QRect
        from unittest.mock import patch
        with patch.object(Window, 'screen') as screen:
            screen.return_value.availableGeometry.return_value = QRect(0,0,1920,1040)
            w = Window()
        try:
            needed = sum(w.nav.view.sizeHintForRow(i) for i in range(w.nav.view.count()))
            w.show()
            w.import_path(next((Path(__file__).parent/'fixtures').glob('*.miz')))
            app.processEvents()
            self.assertEqual(w.nav.view.viewport().height(),needed)
            model = w.model
            original = model.pending_state()
            for page,title in [(4,'Aircraft Spawn Pools'),(5,'Ground Unit Spawn Pools')]:
                w.nav.setCurrentRow(page)
                w.section.setCurrentText(title)
                app.processEvents()
                self.assertEqual(w.nav.view.verticalScrollBar().maximum(),0)
                row_height = w.nav.view.sizeHintForRow(0)
                w.resize(1350,810)
                app.processEvents()
                self.assertEqual(w.nav.view.sizeHintForRow(0),row_height)
                w.resize(1350,980)
                pf = w.pool_filters
                count = w.included.count()
                pf.eras = {'Modern'}
                pf.nations = {'Russia','Soviet Union'}
                w.refresh_roster()
                self.assertEqual(w.included.count(),count)
                self.assertEqual(model.pending_state(),original)
                source = w.roster_source
                tables = [w.pool.itemData(i) for i in range(w.pool.count())]
                changes = list(opposition(w,source,tables,pf.eras,pf.nations,'Origin'))
                self.assertGreater(len(changes),1)
                for table,before,after in changes:
                    self.assertNotIn('blue',table.lower())
                    self.assertLessEqual(after,before)
                pf.commit(changes)
                for table,before,after in changes:
                    self.assertEqual(model.roster(source,table),after or before)
                w.step_history()
                self.assertEqual(model.pending_state(),original)
            from tti.conflicts import MATCHUPS
            w.nav.setCurrentRow(4)
            w.section.setCurrentText('Aircraft Spawn Pools')
            w.era.setCurrentText('WW2')
            tables = [w.pool.itemData(i) for i in range(w.pool.count())]
            germany = MATCHUPS['WW2'][0][1]
            rows = list(opposition(w,w.roster_source,tables,set(),set(),'',True,germany))
            self.assertTrue(any(new for _,_,new in rows))
            self.assertTrue(all(model.database[k][2] in germany.types
                                for _,_,new in rows for k in new))
            w.nav.setCurrentRow(5)
            w.section.setCurrentText('Ground Unit Spawn Pools')
            w.era.setCurrentText('Modern')
            source = w.roster_source
            pf.reset()
            w.search.setText(w.available.item(0).data(Qt.UserRole))
            visible = {w.available.item(i).data(Qt.UserRole) for i in range(w.available.count())}
            self.assertTrue(visible)
            table = w.pool.currentData()
            before = model.roster(source,table)
            pf.add_visible()
            self.assertEqual(model.roster(source,table),before|visible)
            with TemporaryDirectory() as folder:
                out = Path(folder)/'test.miz'
                model.export(out)
                self.assertEqual(Mission(out).roster(source,table),before|visible)
            w.step_history()
            self.assertEqual(model.pending_state(),original)
            with self.assertRaises(ValueError):
                apply_rosters(model,source,[(table,before,before|visible),(table,before,{'invalid'})])
            self.assertEqual(model.pending_state(),original)
        finally:
            w.model = None
            w.close()
