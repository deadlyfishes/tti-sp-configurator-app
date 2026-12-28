import os, pathlib, unittest
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from app import QApplication, Window
except ImportError: QApplication=None
@unittest.skipUnless(QApplication,'Requires PySide6')
class GuiSmoke(unittest.TestCase):
    def test_all_pages(self):
        app=QApplication.instance() or QApplication([])
        w=Window()
        fixture=next(iter((pathlib.Path(__file__).parent/'fixtures').glob('*.miz')),None)
        if not fixture:self.skipTest('Missing test fixture')
        w.import_path(fixture); w.show()
        for i in range(w.nav.count()):
            w.nav.setCurrentRow(i); app.processEvents()
        w.nav.setCurrentRow(8); w.section.setCurrentText('CSAR Hostile Spawn Pools')
        self.assertEqual(w.roster_source,'CTLD and CSAR Settings.lua')
        self.assertTrue(w.pool.currentData().endswith('MODERN'))
        w.era.setCurrentText('Cold War');self.assertTrue(w.pool.currentData().endswith('COLDWAR'))
        w.era.setCurrentText('Modern')
        w.nav.setCurrentRow(2); w.search.setText('F-16'); app.processEvents()
        row=next(i for i,(s,_,_) in enumerate(w.rows) if s.aircraft=='F-16C_50'); w.table.selectRow(row); app.processEvents()
        self.assertFalse(w.detail_image.pixmap().isNull()); self.assertIn('Family reference photo',w.detail_credit.text())
        w.bulk_slots(False)
        self.assertEqual(w.model.disabled, {w.rows[row][0].group_id})
        w.search.clear()
        with patch('app.QMessageBox.question', return_value=0) as ask:
            w.bulk_slots(False)
            ask.assert_called_once()
        self.assertTrue(all(s.group_id in w.model.disabled for s in w.model.slots)); self.assertIn("No player aircraft",w.slot_count.text()); w.bulk_slots(True); self.assertFalse(w.model.disabled)
        self.assertTrue(any(not w.table.isRowHidden(i) for i in range(w.table.rowCount())))
        w.nav.setCurrentRow(3)
        row=next(i for i,(f,_,n) in enumerate(w.rows) if f.key=='mission_era')
        combo=w.table.cellWidget(row,0); combo.setCurrentIndex(combo.findData('cold_war'))
        self.assertIn('mission_era = "cold_war"',w.model.edited()['Mission Era.lua'])
        self.assertEqual(w.current_era_combo.currentData(),'cold_war'); self.assertEqual(w.era.currentText(),'Cold War')
        self.assertIn('Caucasus',w.mission_meta.text()); self.assertIn('v2.8.2a',w.mission_meta.text()); self.assertFalse(w.mission_image.pixmap().isNull())
        before=w.model.edited(); slots=set(w.model.disabled)
        w.current_era_combo.setCurrentIndex(w.current_era_combo.findData('korean_war'))
        self.assertEqual(w.era.currentText(),'Korean War'); self.assertEqual(w.model.disabled,slots)
        self.assertEqual({k:v for k,v in w.model.edited().items() if k!='Mission Era.lua'},{k:v for k,v in before.items() if k!='Mission Era.lua'})
        w.current_era_combo.setCurrentIndex(w.current_era_combo.findData('cold_war'))
        w.nav.setCurrentRow(13)
        self.assertIs(w.stack.currentWidget(), w.band_editor)
        w.band_table.click()
        row=next(i for i,(f,_,n) in enumerate(w.rows) if f.key=='MR_MissionDist_Min')
        from PySide6.QtWidgets import QSpinBox
        w.table.cellWidget(row,0).findChild(QSpinBox).setValue(25)
        self.assertIn('MR_MissionDist_Min = 25',w.model.edited()['Mission Settings.lua'])
        w.nav.setCurrentRow(5); w.section.setCurrentText('Ground Unit Spawn Pools'); w.era.setCurrentText('Modern'); w.search.setText('BMD-1'); w.included.setCurrentRow(0); app.processEvents(); self.assertIn('Family reference photo',w.unit_credit.text()); self.assertFalse(w.unit_image.pixmap().isNull()); w.search.clear(); w.nav.setCurrentRow(4); w.section.setCurrentText('Aircraft Spawn Pools'); w.era.setCurrentText('Cold War')
        self.assertEqual(w.roster_source,'Air Mission Spawns - Cold War.lua')
        self.assertGreater(w.available.count(),0)
        self.assertEqual(w.included.iconSize().height(),32)
        w.class_filter.setCurrentText('CAP')
        self.assertTrue(all('(CAP)' in w.available.item(i).text() for i in range(w.available.count())))
        w.class_filter.setCurrentText('All Classifications')
        key=w.available.item(0).data(256);w.available.item(0).setSelected(True);w.change_roster(True)
        self.assertIn(key,w.model.roster(w.roster_source,w.pool.currentData()))
        # v0.9 section controls, dependency and modified filtering
        w.nav.setCurrentRow(13)
        w.search.clear()
        r=next(i for i,(f,_,_) in enumerate(w.rows) if f.key=='MR_MissionDist_Min')
        w.modified.setChecked(True); self.assertFalse(w.table.isRowHidden(r))
        w.table.selectRow(r); w.reset_selected(); self.assertTrue(w.table.isRowHidden(r))
        w.modified.setChecked(False); w.toggle_section(); self.assertTrue(w.stack.isHidden()); w.toggle_section(); self.assertFalse(w.stack.isHidden())
        w.nav.setCurrentRow(5); w.section.setCurrentText('Convoy Settings & Rosters')
        for i in range(w.pool.count()):
            if 'RED_GROUNDCONVOY' in w.pool.itemData(i):w.pool.setCurrentIndex(i);break
        from PySide6.QtWidgets import QSpinBox
        spin=w.convoy_controls.findChild(QSpinBox); self.assertIsNotNone(spin); spin.setValue(8)
        self.assertIn('redGroundConvoyMaxUnits = 8',w.model.edited()['Mission Settings.lua'])
        # Actual import through the dialog path, then serialize and load the result.
        from tti.datapack import picture,save,load
        from tti.core import ROOT
        import tempfile
        w.nav.setCurrentRow(2); w.table.selectRow(row if row < w.table.rowCount() else 0)
        typ=w.rows[w.table.currentRow()][0].aircraft
        source=next((ROOT/'assets/photos').glob('*.jpg'))
        with patch('PySide6.QtWidgets.QFileDialog.getOpenFileName',return_value=(str(source),'')):
            w.change_photo(True)
            w.nav.setCurrentRow(0); w.change_mission_image()
            self.assertIn('User-supplied',w.image_credit())
            w.nav.setCurrentRow(2); w.table.selectRow(next(i for i,(s,_,_) in enumerate(w.rows) if s.aircraft==typ))
        self.assertTrue(picture(w.pack,typ,'air')[1]['custom'])
        self.assertIn('User-supplied',w.detail_credit.text())
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/'pack.json';save(p,w.pack)
            self.assertTrue(picture(load(p),typ,'air')[0].is_file()); self.assertIn(w.mission_key(),load(p)['mission_images'])
        w.model = None
        w.close()
