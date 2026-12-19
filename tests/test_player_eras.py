import os
import unittest
from collections import Counter
from types import SimpleNamespace
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from app import QApplication, Window, ROOT
from tti.catalog import player_era
from tti.player_eras import PLAYER_ERAS, ERA_NOTE


class PlayerEras(unittest.TestCase):
    def test_assignments(self):
        self.assertEqual(Counter(PLAYER_ERAS.values()), {
            'Modern': 39, 'World War II': 14, 'Korean War': 3,
            'Cold War': 6, 'Cold War / Modern': 2})
        for era, types in {
            'Cold War / Modern': ['F-5E-3','F-14A-135-GR'],
            'Korean War': ['F-86F Sabre','MiG-15bis','MiG-19P'],
            'Cold War': ['F-4E-45MC','F-100D','F-104G','MiG-21Bis','Mirage-F1CE','Mirage-F1EE'],
            'Modern': ['F-14B','F-14BU','MiG-29 Fulcrum','MiG-29A','UH-1H']
        }.items():
            for typ in types:
                self.assertEqual(player_era(None, SimpleNamespace(aircraft=typ), {}), era)

    def test_aircraft_page(self):
        app = QApplication.instance() or QApplication([])
        w = Window()
        w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
        before = w.model.preset()
        w.nav.setCurrentRow(2)
        self.assertIn(ERA_NOTE,w.table.horizontalHeaderItem(2).toolTip())
        self.assertEqual(PLAYER_ERAS.keys()-{s.aircraft for s in w.model.slots},{'F-104G'})
        w.sort_column(2)
        for i,(slot,cols,_) in enumerate(w.rows):
            self.assertEqual(w.table.item(i,2).text(),PLAYER_ERAS[slot.aircraft])
        w.search.setText('Cold War / Modern')
        self.assertEqual(sum(not w.table.isRowHidden(i) for i in range(len(w.rows))),3)
        self.assertEqual(w.model.preset(),before)
        w.close()
