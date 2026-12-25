import os, unittest
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')

try:
    from app import QApplication, Window
    from PySide6.QtWidgets import QInputDialog
    from tti.core import ROOT
    from tti.ai_loadouts import stations
except ModuleNotFoundError as exc:
    if exc.name!='PySide6':raise
    QApplication=None

@unittest.skipIf(QApplication is None,'PySide6 unavailable')
class ManualGuiTest(unittest.TestCase):
    def test_dialog_cancel_and_confirm(self):
        app=QApplication.instance() or QApplication([])
        w=Window()
        try:
            w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
            p=w.ai_panel
            w.nav.setCurrentRow(9)
            p.refresh()
            for side in ('Blue','Red'):
                p.side.setCurrentText(side)
                for row in range(p.list.count()):
                    self.assertFalse(p.list.item(row).data(256)[1].lower().startswith(('a2a_spawn_init','a2a_init')))
                    p.list.setCurrentRow(row)
                    if p.table.rowCount():break
                self.assertGreater(p.table.rowCount(),0)
                k=p.key;i=int(p.table.item(0,0).text())
                original=p.model.current(k)
                c=p.table.cellWidget(0,1)
                self.assertEqual(c.itemText(0),'Empty')
                self.assertEqual(c.itemText(1),'Manual CLSID Entry…')
                with patch.object(QInputDialog,'getText',return_value=('unused',False)):
                    p.change_station(c,k,i,1)
                self.assertEqual(p.model.current(k),original)
                c=p.table.cellWidget(0,1)
                with patch.object(QInputDialog,'getText',return_value=('TEST_CustomStore',True)):
                    p.change_station(c,k,i,1)
                self.assertEqual(stations(p.model.current(k))[i],'TEST_CustomStore')
                self.assertIn('Unverified',p.table.cellWidget(0,1).currentText())
        finally:
            w.model = None
            w.close()
