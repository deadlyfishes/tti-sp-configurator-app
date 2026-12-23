import os
import unittest
import tempfile
from pathlib import Path
from zipfile import ZipFile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import QApplication,Window,STYLE
from PySide6.QtWidgets import QSlider
from tti.mission_options import MissionOptions
from tti.core import Mission,ROOT,patches
from tti.recap import snapshot
from tti.mission_ui import BandDialog

SAMPLE=next((ROOT/'tests/fixtures').glob('*.miz'))


class TestOptions(unittest.TestCase):
    def test_nested_and_unforce(self):
        source='mission = {["fake"]={["forcedOptions"]={["fuel"]=true}},["forcedOptions"]={["fuel"]=false,["Supercarrier"]={["other"]=3,["deck_crew"]=true},["future"]=42}}'
        m=MissionOptions(source)
        self.assertEqual(m.original,dict(fuel=False,deck_crew=True))
        m.changes=dict(fuel=None,deck_crew=False,labels=0,birds=100)
        result=patches(source,m.edits())
        self.assertEqual(MissionOptions(result).original,dict(deck_crew=False,labels=0,birds=100))
        for fragment in ('["other"]=3','["future"]=42','["fuel"]=true'):
            self.assertIn(fragment,result)

    def test_missing_table(self):
        source='mission = {["start_time"]=5}'
        m=MissionOptions(source)
        m.changes=dict(externalViews=False,deck_crew=True)
        self.assertEqual(MissionOptions(patches(source,m.edits())).original,m.changes)
        for change in [dict(labels=True),dict(birds=101),dict(fuel=1),dict(unknown=False)]:
            with self.assertRaises(ValueError):
                m.validate(change)

    def test_roundtrip(self):
        m=Mission(SAMPLE)
        before=m.render()
        preset=m.preset()
        m.options.changes=dict(m.options.defaults)
        m.options.changes.update(fuel=False,birds=32,deck_crew=True,optionsView='optview_onlymap')
        changes=m.preset()
        m.load_preset(preset)
        self.assertEqual(m.render(),before)
        m.load_preset(changes)
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)/'options.miz'
            m.export(out)
            with ZipFile(SAMPLE) as z, ZipFile(out) as y:
                self.assertEqual([f for f in z.namelist() if z.read(f)!=y.read(f)],['mission'])
            self.assertEqual(Mission(out).options.original,m.options.changes)

    def test_ui(self):
        a=QApplication.instance() or QApplication([])
        a.setStyleSheet(STYLE)
        w=Window()
        w.deck.mode = 'Rotate'
        w.deck.sync()
        w.show()
        w.import_path(SAMPLE)
        w.nav.setCurrentRow(11)
        tabs=w.weather_panel.tabs
        self.assertEqual([tabs.tabText(i) for i in range(tabs.count())],
                         ['Cloud presets','Live weather / METAR','Wind limits'])
        nav=w.nav.view
        nav.setCurrentRow(nav.currentRow()+1)
        self.assertEqual(w.title.text(),'Standard Mission Options')
        self.assertIs(w.stack.currentWidget(),w.options_panel)
        check,_,spin=w.options_panel.rows['birds']
        check.setChecked(True)
        spin.setValue(28)
        self.assertEqual(w.model.options.changes['birds'],28)
        nav.setCurrentRow(nav.currentRow()+1)
        self.assertEqual(w.title.text(),'Zeus Commands Workshop')
        self.assertIs(w.stack.currentWidget(),w.zeus_panel)
        from PySide6.QtWidgets import QTreeWidgetItem
        from PySide6.QtCore import Qt
        item=QTreeWidgetItem()
        item.setData(0,Qt.UserRole,('options','birds'))
        w.recap_jump(item,0)
        self.assertIs(w.stack.currentWidget(),w.options_panel)
        self.assertEqual(w.options_panel.search.text(),'birds')
        self.assertEqual(spin.value(),28)
        w.options_panel.restore()
        self.assertFalse(w.model.options.changes)
        w.nav.setCurrentRow(13)
        a.processEvents()
        self.assertTrue(w.band_button.isVisible())
        self.assertFalse(w.table.findChildren(QSlider))
        d=BandDialog(w,snapshot(w.model,w.pack)[1])
        d.grab()
        d.close()
        self.assertLess(w.deck.caption.geometry().bottom(), w.deck.buttons[0].y())
        self.assertTrue(w.deck.support.isVisible())
        w.close()
