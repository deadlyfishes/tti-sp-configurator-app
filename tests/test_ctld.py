from dataclasses import replace
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication, QMessageBox
from app import Window
from tti.core import ROOT, Mission, fields
from tti.ctld import Buildables, SOURCE, SECTION, read
from tti.ctld_ui import UnitPicker
from tti.recap import snapshot

FIXTURE = next((ROOT/'tests/fixtures').glob('*.miz'))


class CtldTests(unittest.TestCase):
    def setUp(self):
        self.m=Mission(FIXTURE)
        self.menu=self.m.ctld

    def test_unchanged_and_limits(self):
        m=self.m
        rows=self.menu.rows
        self.assertEqual(len(rows),8)
        self.assertEqual(self.menu.render(m.scripts[SOURCE]),m.scripts[SOURCE])
        self.assertFalse(m.edit_count())
        self.assertTrue(all(k.startswith('blue_') and not k.startswith(('blue_ship_', 'blue_sub_'))
                            and m.database[k][1]=='ground' for k in self.menu.units))
        for kwargs in [dict(name=''),dict(name=rows[1].name),dict(kg=-1),dict(crates=0),
                       dict(stock=-1),dict(template='red_ar_bradley'),dict(template='blue_unknown')]:
            with self.assertRaises(ValueError):
                self.menu.validate([replace(rows[0], **kwargs)]+rows[1:])
        with self.assertRaises(ValueError):
            m.load_preset(dict(m.preset(),ctld_buildables=[{}]*9))
        self.assertFalse(m.edit_count())
        self.menu.rows=[]
        self.assertEqual(read(m.edited()[SOURCE])[0],[])

    def test_preset_and_exports(self):
        m=self.m
        self.menu.rows.pop()
        self.menu.rows[0]=replace(self.menu.rows[0],name='Crew "A" \\ Blue',crates=4,kg=420,stock=0,
                                  template='blue_ar_bradley')
        self.menu.rows[1]=replace(self.menu.rows[1],stock=12)
        self.assertTrue(self.menu.changed)
        self.assertTrue(m.edit_count())
        self.assertFalse(m.validate())
        preset=json.loads(json.dumps(m.preset()))
        self.menu.reset()
        m.load_preset(preset)
        self.assertEqual(self.menu.rows[0].kg,420)
        with TemporaryDirectory() as d:
            target=Path(d)/'test.miz'
            m.export(target)
            out=m.save_games(Path(d))
            script=(out/SOURCE).read_text(encoding='utf-8')
            self.assertEqual(read(script)[0],self.menu.rows)
            self.assertIn('CrateStock = nil',script)
            self.assertIn('CrateStock = 0',script)
            again=Mission(target)
            self.assertEqual(again.ctld.rows,self.menu.rows)
            self.assertFalse(again.edit_count())
            with ZipFile(target) as z:
                self.assertIsNone(z.testzip())

    def test_preserve_comments_and_unsupported_lua(self):
        source='-- BuildablesCtldList = {}\n'+self.m.scripts[SOURCE]
        self.menu.rows[0]=replace(self.menu.rows[0],kg=21)
        self.assertEqual(self.menu.render(source),source.replace('CrateKg = 0','CrateKg = 21',1))
        unsupported=source.replace('CrateKg = 0','CrateKg = someFunction()',1)
        bad=Buildables(unsupported,self.m.database)
        self.assertTrue(bad.issue)
        self.assertEqual(bad.render(unsupported),unsupported)

    def test_panel(self):
        app=QApplication.instance() or QApplication([])
        w=Window()
        self.addCleanup(w.close)
        w.import_path(FIXTURE)
        w.resize(1340,820)
        w.show()
        w.nav.setCurrentRow(8)
        keys=set()
        for section in ('Logistics settings','FARP, FOB & repair','CSAR settings'):
            w.section.setCurrentText(section)
            keys.update(f.key for r,(f,_,n) in enumerate(w.rows) if n==SOURCE and not w.table.isRowHidden(r))
        self.assertEqual(keys,{f.key for f in fields(w.model.scripts[SOURCE]) if not f.table})
        w.section.setCurrentText(SECTION)
        app.processEvents()
        panel=w.ctld_panel
        self.assertTrue(panel.isVisible())
        self.assertFalse(panel.add.isEnabled())
        self.assertEqual(panel.details.key,w.model.ctld.rows[0].template)
        panel.grid.setCurrentCell(3,0)
        self.assertEqual(panel.details.key,'blue_ar_mbt_abrams')
        self.assertFalse(panel.details.image.pixmap().isNull())
        self.assertTrue(panel.details.credit.text())
        field=panel.grid.cellWidget(1,1)
        field.setFocus()
        app.processEvents()
        self.assertEqual(panel.details.key,w.model.ctld.rows[1].template)
        self.assertIs(w.focusWidget(),field)
        panel.grid.cellWidget(1,3).setValue(4)
        self.assertEqual(w.model.ctld.rows[1].crates,4)
        panel.move(1,-1)
        self.assertEqual(w.model.ctld.rows[0].crates,4)
        panel.move(2,0)
        self.assertTrue(panel.add.isEnabled())
        def select(picker):
            picker.search.setText('blue_aa_sam_tac_avenger')
            self.assertEqual(picker.details.key,picker.selected())
            self.assertFalse(picker.details.image.pixmap().isNull())
            self.assertIn('Unit reference', picker.details.credit.text())
            self.assertTrue(picker.details.image.accessibleName().endswith(' photo'))
            picker.search.setText('no_such_template')
            self.assertIsNone(picker.details.key)
            self.assertFalse(picker.select.isEnabled())
            picker.search.setText('blue_ar_mbt_abrams')
            self.assertEqual(picker.details.key,'blue_ar_mbt_abrams')
            self.assertEqual(picker.selected(),'blue_ar_mbt_abrams')
            return True
        with patch.object(UnitPicker,'exec',select):
            panel.choose(None)
        self.assertFalse(panel.add.isEnabled())
        self.assertEqual(w.model.ctld.rows[-1].template,'blue_ar_mbt_abrams')
        self.assertTrue(any(e.section==SECTION and e.changed for e in snapshot(w.model,w.pack)[0]))
        with patch.object(QMessageBox,'question',return_value=QMessageBox.Yes):
            w.reset_section()
        self.assertFalse(w.model.edit_count())
