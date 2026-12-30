import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import Qt, QPoint
from PySide6.QtTest import QTest
from app import QApplication, Mission, ROOT, Window
from tti.modules_ui import Modules
from tti.player_names import PLAYER_NAMES


class PlayerTypesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.w = Window()
        cls.w.import_path(next((ROOT / 'tests/fixtures').glob('*.miz')))
        cls.w.resize(1280, 760)
        cls.w.show()

    @classmethod
    def tearDownClass(cls):
        cls.w.model = None
        cls.w.close()

    def setUp(self):
        w = self.w
        w.model.disabled.clear()
        w.model.start_changes.clear()
        w.modified.setChecked(False)
        w.sorts.clear()
        w.nav.setCurrentRow(2)
        w.player_types.clear()
        w.search.clear()
        w.refresh_page()
        self.app.processEvents()

    def visible(self):
        return [(slot, cols[-1]) for i, (slot, cols, _) in enumerate(self.w.rows)
                if not self.w.table.isRowHidden(i)]

    def test_search_returns_to_aircraft_actions_after_inline_search(self):
        w = self.w
        for page in (3, 13):
            w.nav.setCurrentRow(page)
            self.app.processEvents()
            self.assertEqual(w.settings_toolbar.layout().indexOf(w.search), 0)
            w.nav.setCurrentRow(2)
            self.app.processEvents()
            self.assertTrue(w.search.isVisible())
            self.assertEqual(w.search_row.indexOf(w.search), 0)
            self.assertLess(w.search.geometry().right(), w.my_modules.geometry().left())
            self.assertLess(w.my_modules.geometry().right(), w.mod_button.geometry().left())
            self.assertLess(w.search.geometry().bottom(), w.settings_toolbar.geometry().top())

    def test_player_names_and_type_search(self):
        w = self.w
        before = w.model.preset()
        for i, (slot, cols, _) in enumerate(w.rows):
            self.assertEqual(cols[0], PLAYER_NAMES[slot.aircraft])
            self.assertIn(slot.aircraft, w.table.item(i, 1).toolTip())
        for query in ('F-14BU', 'F-14B(U) Tomcat'):
            w.search.setText(query)
            self.assertEqual({s.aircraft for s, _ in self.visible()}, {'F-14BU'})
        w.table.selectRow(next(i for i in range(len(w.rows)) if not w.table.isRowHidden(i)))
        self.assertEqual(w.detail_name.text(), 'F-14B(U) Tomcat')
        modules = Modules(w, w.model)
        modules.search.setText('Fulcrum')
        i = modules.types.index('MiG-29 Fulcrum')
        self.assertFalse(modules.table.isRowHidden(i))
        self.assertEqual(modules.table.item(i, 0).text(), 'MiG-29A Fulcrum')
        modules.table.item(i, 0).setCheckState(Qt.Checked)
        self.assertIn('MiG-29 Fulcrum', modules.selected())
        modules.reject()
        self.assertEqual(w.model.preset(), before)

    def test_multi_select_and_search(self):
        w = self.w
        before = w.model.preset()
        boxes = w.player_types.boxes
        self.assertTrue(all(boxes[t].isVisible() for t in ('Attacker', 'Fighter', 'Transport', 'Helicopter', 'WWII')))
        w.table.selectRow(next(i for i, (_, cols, _) in enumerate(w.rows) if cols[-1] == 'Fighter'))
        boxes['Attacker'].click()
        self.assertEqual(w.table.currentRow(), -1)
        self.assertFalse(w.air_photo.isEnabled())
        boxes['Transport'].click()
        self.assertEqual({t for _, t in self.visible()}, {'Attacker', 'Transport'})
        w.search.setText('A-10')
        self.assertTrue(self.visible())
        self.assertTrue(all(s.aircraft.startswith('A-10') for s, _ in self.visible()))
        w.search.clear()
        w.player_types.all.click()
        self.assertEqual(len(self.visible()), len(w.model.slots))
        boxes['WWII'].click()
        self.assertTrue(self.visible())
        self.assertEqual({t for _, t in self.visible()}, {'WWII'})
        boxes['WWII'].click()
        self.assertEqual(len(self.visible()), len(w.model.slots))
        self.assertEqual(w.model.preset(), before)

    def test_header_sort_and_return_to_settings(self):
        w = self.w
        original = [slot.group_id for slot, _ in self.visible()]
        self.assertEqual(w.rows[0][1][-1], 'Fighter')
        order = ['Fighter','Attacker','Transport','Helicopter','WWII','Bomber','Other']
        keys = [(order.index(cols[-1]), cols[0].casefold()) for _, cols, _ in w.rows]
        self.assertEqual(keys, sorted(keys))
        header = w.table.horizontalHeader()
        self.assertEqual(header.logicalIndex(2), 5)
        self.assertEqual(w.table.horizontalHeaderItem(5).text(), 'Type')
        w.table.selectRow(5)
        for desc in (False, True, None):
            QTest.mouseClick(header.viewport(), Qt.LeftButton, Qt.NoModifier,
                             QPoint(header.sectionViewportPosition(5)+15, 10))
            self.app.processEvents()
            if desc is not None:
                labels = [label for _, label in self.visible()]
                self.assertEqual(labels, sorted(labels, reverse=desc))
            self.assertEqual(w.rows[w.table.currentRow()][0].group_id, original[5])
        self.assertEqual([s.group_id for s, _ in self.visible()], original)
        self.assertEqual(w.table.horizontalScrollBar().maximum(), 0)
        w.nav.setCurrentRow(3)
        self.assertFalse(w.player_types.isVisible())
        self.assertEqual([header.logicalIndex(i) for i in range(header.count())], [0,1,2,3])

    def test_visible_only_and_export(self):
        w = self.w
        w.player_types.boxes['Helicopter'].click()
        w.sort_column(5)
        helos = {s.group_id for s, _ in self.visible()}
        self.assertTrue(helos)
        w.bulk_temperature('Hot')
        self.assertTrue(w.model.start_changes)
        self.assertTrue(set(w.model.start_changes) <= helos)
        w.player_types.all.click()
        w.player_types.boxes['Transport'].click()
        targets = {s.group_id for s, _ in self.visible() if s.safe}
        self.assertTrue(targets)
        w.availability_buttons[1].click()
        self.assertEqual(w.model.disabled, targets)
        w.player_types.all.click()
        w.modified.setChecked(True)
        self.assertEqual({s.group_id for s, _ in self.visible()}, targets | set(w.model.start_changes))
        with TemporaryDirectory() as d:
            path = Path(d)/'players.miz'
            w.model.export(path)
            result = Mission(path)
            self.assertEqual([s.group_id for s in result.slots],
                             [s.group_id for s in w.model.slots if s.group_id not in targets])
            for gid in w.model.start_changes:
                self.assertEqual(result.starts[gid].mode, 'Hot')
                self.assertEqual(result.starts[gid].location, w.model.starts[gid].location)
