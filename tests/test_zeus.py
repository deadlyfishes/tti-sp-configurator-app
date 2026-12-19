import os
import unittest
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from app import QApplication, Window, STYLE
from tti.core import ROOT, fields
from tti.zeus import actions, catalogue, matches


class ZeusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyleSheet(STYLE)
        cls.w = Window()
        cls.w.show()
        cls.w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
        cls.w.nav.setCurrentRow(12)
        cls.app.processEvents()
        cls.p = cls.w.zeus_panel

    @classmethod
    def tearDownClass(cls):
        cls.w.hide()
        cls.w.deleteLater()

    def setUp(self):
        p = self.p
        p.tabs.setCurrentIndex(0)
        p.search.clear()
        p.side.setCurrentIndex(0)
        p.pool.setChecked(False)
        p.history.clear()

    def test_click_and_keyboard(self):
        p = self.p
        before = p.model.preset()
        p.search.setText('viper')
        self.assertEqual(len(p.visible),4)
        p.side.setCurrentText('Red')
        self.app.processEvents()
        row = next(i for i,e in enumerate(p.visible) if e.role=='CAS')
        QTest.mouseClick(p.table.viewport(),Qt.LeftButton,
                         pos=p.table.visualItemRect(p.table.item(row,0)).center())
        self.assertEqual(self.app.clipboard().text(),'-create red_cas_f16')
        p.side.setCurrentIndex(0)
        p.pool.setChecked(True)
        p.search.setText('F-16 cap')
        QTest.keyClick(p.search,Qt.Key_Return)
        self.assertEqual(self.app.clipboard().text(),'-create blue_cap_f16')
        p.copy()
        p.tabs.setCurrentIndex(6)
        self.assertEqual([e.text for e in p.visible],['-create blue_cap_f16','-create red_cas_f16'])
        self.assertEqual(before,p.model.preset())
        self.assertEqual(p.model.render(),p.model.m)

    def test_templates(self):
        p = self.p
        self.assertEqual({e.category for e in p.units},{'Aircraft','Helicopters','Ground','Ships'})
        self.assertEqual(len({e.text for e in p.units}),len(p.units))
        self.assertFalse(any('_bomber_route_' in e.text or 'a2a_init' in e.text for e in p.units))
        self.assertTrue(any(matches(e,'su-27 red cap') for e in p.units))
        self.assertTrue(any(e.blocked for e in p.units))
        self.assertFalse(list(catalogue(p.model,{},('',set(),set(),set(),False))))

    def test_actions(self):
        p = self.p
        p.tabs.setCurrentIndex(5)
        self.assertEqual(len(p.commands),46)
        self.assertIn('-smoke red',{e.text for e in p.commands})
        self.assertNotIn('-debug',{e.text for e in p.commands})
        self.assertFalse(list(actions(p.model,'','1685')))
        p.search.setText('change jtac')
        p.code.setText('1644')
        p.copy()
        self.assertEqual(self.app.clipboard().text(),'-change_jtac_code 1644')
        p.code.setText('1a')
        self.assertFalse(p.copy_button.isEnabled())
        p.copy()
        self.assertEqual(self.app.clipboard().text(),'-change_jtac_code 1644')
        p.code.setText('1685')

    def test_edited_settings(self):
        p = self.p
        m = p.model
        name,line = next((n,f.line) for n,s in m.scripts.items() for f in fields(s)
                         if f.key=='allowMissionStartFromMapMarkerCommands')
        previous = m.changes
        try:
            m.changes = {name:{line:'false'}}
            p.bind(m,self.w.pack)
            starts = [e for e in p.commands if e.category=='Missions']
            self.assertEqual(len(starts),16)
            self.assertTrue(all(e.blocked for e in starts))
        finally:
            m.changes = previous
            p.bind(m,self.w.pack)
