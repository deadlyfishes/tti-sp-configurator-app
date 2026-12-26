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

    def test_bulk_and_export(self):
        app = QApplication.instance() or QApplication([])
        w = Window()
        try:
            w.resize(1350,980)
            w.show()
            w.import_path(next((Path(__file__).parent/'fixtures').glob('*.miz')))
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
