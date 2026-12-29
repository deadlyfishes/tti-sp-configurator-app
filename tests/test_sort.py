import os
import tempfile
import unittest
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import QApplication, Window, Qt, ROOT, Mission, STYLE
from PySide6.QtTest import QTest
from PySide6.QtCore import QPoint

class SortTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.w = Window()
        cls.w.setStyleSheet(STYLE)
        cls.w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
        cls.w.show()

    @classmethod
    def tearDownClass(cls):
        cls.w.model = None
        cls.w.close()

    def click(self, column):
        self.app.processEvents()
        h = self.w.table.horizontalHeader()
        QTest.mouseClick(h.viewport(), Qt.LeftButton, Qt.NoModifier,
                         QPoint(h.sectionViewportPosition(column)+15, 10))

    def test_players(self):
        w = self.w
        w.nav.setCurrentRow(2)
        original = [s.group_id for s in w.model.slots]
        displayed = [s.group_id for s, _, _ in w.rows]
        self.assertEqual(w.rows[0][1][-1], 'Fighter')
        w.table.selectRow(4)
        for column in (1,2,3,4):
            for desc in (False,True):
                self.click(column)
                texts = [w.table.item(i,column).text().casefold() for i in range(len(w.rows))]
                self.assertEqual(texts,sorted(texts, reverse=desc))
                self.assertEqual(w.rows[w.table.currentRow()][0].group_id,displayed[4])
            self.click(column)
            self.assertEqual([row[0].group_id for row in w.rows], displayed)
            self.assertEqual([s.group_id for s in w.model.slots], original)
        self.click(1)
        w.search.setText('F-16')
        row = next(i for i in range(len(w.rows)) if not w.table.isRowHidden(i))
        slot = w.rows[row][0]
        self.assertEqual(slot.aircraft,'F-16C_50')
        w.table.item(row,0).setCheckState(Qt.Unchecked)
        self.assertEqual(w.model.disabled,{slot.group_id})
        w.search.clear()
        self.click(0)
        self.assertEqual(w.rows[-1][0],slot)
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder)/'sorted.miz'
            w.model.export(target)
            self.assertEqual([s.group_id for s in Mission(target).slots],
                             [gid for gid in original if gid != slot.group_id])
        w.bulk_slots(True)

    def test_settings_and_lists(self):
        w = self.w
        w.nav.setCurrentRow(3)
        self.click(1)
        names = [c[0].casefold() for _,c,_ in w.rows]
        self.assertEqual(names,sorted(names))
        w.nav.setCurrentRow(9)
        p = w.ai_panel
        key = p.key
        p.order.setCurrentIndex(1)
        self.assertEqual(p.key,key)
        names = [p.list.item(i).text().split('\n')[0].casefold() for i in range(p.list.count())]
        self.assertEqual(names,sorted(names))
        w.nav.setCurrentRow(4)
        w.section.setCurrentText('Aircraft Spawn Pools')
        w.roster_order.setCurrentIndex(1)
        for box in (w.available,w.included):
            self.assertGreater(box.count(),0)
            names=[box.item(i).text() for i in range(box.count())]
            self.assertEqual(names, sorted(names, key=str.casefold))
            w.roster_order.setCurrentIndex(2)
            self.assertEqual([box.item(i).text() for i in range(box.count())],names[::-1])
            w.roster_order.setCurrentIndex(1)
