"""Player-visible C8m settings, using a small extension of the public test mission."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import Qt
from app import QApplication, QMessageBox, Window
from tti import native_jtac as jtac, tic
from tti.core import Mission, ROOT, fields
from tti.compatibility import SETTINGS
from tti.datapack import load
from tti.qol import location, advanced
from tti.recap import snapshot
from tti.setting_finder import SettingFinder

OLD = next((ROOT/'tests/fixtures').glob('*.miz'))
EXTRA = '''
enable_native_jtac = true
native_jtac_frequency = 38.000 -- MHz
native_jtac_modulation = "FM"
troops_in_contact_enable = false
troops_in_contact_urban_preference = 75 -- try buildings
'''


def example(path):
    mission = Mission(OLD)
    # Exercise the inline trigger writer with a real edit. A no-op export
    # deliberately copies the old mission bytes verbatim.
    mission.scripts[SETTINGS] += EXTRA.replace('38.000','30.000')
    frequency = next(f for f in fields(mission.scripts[SETTINGS]) if f.key==jtac.FREQUENCY)
    mission.changes[SETTINGS] = {frequency.line:'38.000'}
    mission.export(path)
    return path


class NativeJTAC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        folder = TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.path = example(Path(folder.name)/'radio.miz')

    def test_assigned_controller_with_no_radio_override(self):
        status = jtac.status({jtac.ENABLE:'true', 'mission_era':'"modern"'})
        self.assertIn('callsign and frequency in F10',status)
        self.assertNotIn('AXEMAN',status)
        self.assertNotIn('One assignment at a time',status)

    def test_channel_boundaries(self):
        for mode, valid, invalid in [
            ('"FM"', ('30.000','38.000','41.025','76.000'), ('29.975','38.001','76.025')),
            ('"AM"', ('1.000','133.125','399.999'), ('0.999','400.000','133.1255')),
            ('"USB"', (), ('38.000',)),
        ]:
            for value in valid + invalid:
                with self.subTest(mode=mode, value=value):
                    issue = jtac.channel_error({jtac.MODULATION:mode, jtac.FREQUENCY:value})
                    self.assertEqual(bool(issue),value in invalid)
        for value in ['0','75','100','75.5']:
            self.assertFalse(list(tic.errors({tic.URBAN:value})))
        for value in ['-1','101']:
            self.assertTrue(list(tic.errors({tic.URBAN:value})))

    def test_preset_and_export(self):
        m = Mission(self.path)
        source = m.scripts[SETTINGS]
        lines = {f.key:f.line for f in fields(source)}
        self.assertEqual(m.edited()[SETTINGS],source)
        self.assertFalse(m.changed_settings())
        m.changes[SETTINGS] = {lines[jtac.FREQUENCY]:'133.125', lines[jtac.MODULATION]:'"AM"',
                               lines[tic.URBAN]:'100', lines[jtac.ENABLE]:'false'}
        preset = json.loads(json.dumps(m.preset()))
        copy = Mission(self.path)
        copy.load_preset(preset)
        self.assertEqual(copy.changed_settings(),m.changed_settings())
        expected = (source.replace('38.000 -- MHz','133.125 -- MHz')
                    .replace('native_jtac_modulation = "FM"','native_jtac_modulation = "AM"')
                    .replace('75 -- try buildings','100 -- try buildings')
                    .replace('enable_native_jtac = true','enable_native_jtac = false'))
        with TemporaryDirectory() as folder:
            out = Path(folder)/'copy.miz'
            copy.export(out)
            reopened = Mission(out)
            self.assertEqual(reopened.scripts[SETTINGS],expected)
            self.assertEqual(reopened.compatibility,m.compatibility)
            saved = copy.save_games(folder)
            self.assertEqual((saved/SETTINGS).read_bytes().decode(),expected)

        # Reject the whole preset and preserve the last good settings.
        for key, value in [(jtac.MODULATION,'"FM"'), (jtac.MODULATION,'"USB"'),
                           (jtac.FREQUENCY,'400.000'), (tic.URBAN,'101')]:
            change = m.preset()
            next(item for item in change['settings'][SETTINGS] if item['key']==key)['value']=value
            with self.assertRaises(ValueError):
                copy.load_preset(change)
            self.assertEqual(copy.preset(),preset)
        with self.assertRaisesRegex(ValueError,'Preset differs'):
            Mission(OLD).load_preset(preset)

    def test_controls_and_era(self):
        w = Window()
        self.addCleanup(w.deleteLater)
        w.import_path(self.path)
        w.nav.setCurrentRow(5)
        w.section.setCurrentText('Mission Settings')

        def row(key):
            matches = [i for i,(f,_,_) in enumerate(w.rows) if f.key==key]
            self.assertEqual(len(matches),1,key)
            return matches[0]

        def widget(key):
            return w.table.cellWidget(row(key),0)

        def check(key, checked):
            w.table.item(row(key),0).setCheckState(Qt.Checked if checked else Qt.Unchecked)

        for key in jtac.KEYS:
            self.assertEqual(location(SETTINGS,key),(5,'Mission Settings'))
            self.assertFalse(advanced(key))
            self.assertEqual(w.rows[row(key)][1][1],jtac.GROUP)
        self.assertIn('AXEMAN 1-1 · 38.000 MHz FM · One assignment at a time',w.subtitle.text())
        self.assertEqual(widget(jtac.FREQUENCY).decimals(),3)
        self.assertEqual(widget(jtac.FREQUENCY).singleStep(),0.025)
        self.assertFalse(w.has_pending_edits())
        entries,_,_ = snapshot(w.model,w.pack)
        rows = {e.target[2]:e for e in entries if e.target[0]=='setting'}
        self.assertEqual(rows[tic.URBAN].current,'75%')
        self.assertIn('38.000 MHz FM',rows[jtac.ENABLE].note)
        self.assertEqual(rows[jtac.MODULATION].current,'FM')
        self.assertEqual(rows[jtac.FREQUENCY].current,'38.000 MHz')
        check('enable_jtac_drones',False)
        self.assertTrue(widget(jtac.FREQUENCY).isEnabled())
        widget(jtac.MODULATION).setCurrentText('AM')
        self.assertEqual(widget(jtac.FREQUENCY).singleStep(),0.001)
        widget(jtac.FREQUENCY).setValue(133.125)
        widget(jtac.MODULATION).setCurrentText('FM')
        self.assertEqual(widget(jtac.FREQUENCY).value(),133.125)
        self.assertIn('0.025',w.subtitle.text())
        issues = {}
        self.assertTrue(w.model.validate(by_page=issues))
        self.assertIn(5,issues)
        with TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError,'JTAC'):
                w.model.export(Path(folder)/'invalid.miz')
            with self.assertRaisesRegex(ValueError,'JTAC'):
                w.model.save_games(folder)
        widget(jtac.MODULATION).setCurrentText('AM')
        check(jtac.ENABLE,False)
        for key in jtac.RADIO:
            self.assertFalse(widget(key).isEnabled())
        check(jtac.ENABLE,True)
        for era in ('ww2','korean_war','cold_war','modern'):
            w.current_era_combo.setCurrentIndex(w.current_era_combo.findData(era))
            active = era in ('modern','cold_war')
            self.assertEqual(widget(jtac.FREQUENCY).isEnabled(),active)
            self.assertEqual(widget(jtac.MODULATION).isEnabled(),active)
            self.assertIn('133.125 MHz AM',w.subtitle.text())
            if not active:
                self.assertIn('Modern and Cold War only',w.subtitle.text())
        self.assertFalse(w.model.validate())
        w.modified.setChecked(True)
        self.assertTrue(w.table.isRowHidden(row(jtac.ENABLE)))
        self.assertFalse(w.table.isRowHidden(row(jtac.FREQUENCY)))
        w.modified.setChecked(False)
        with patch.object(QMessageBox,'question',return_value=QMessageBox.Yes):
            w.reset_section()
        self.assertEqual(widget(jtac.FREQUENCY).value(),38.0)
        self.assertEqual(widget(jtac.MODULATION).currentText(),'FM')
        finder = SettingFinder(w)
        finder.query.setText('Urban search chance')
        self.assertEqual(finder.results.count(),1)
        self.assertEqual(finder.ref(),(SETTINGS,tic.URBAN))
        finder.reject()
        w.jump_target(('setting',SETTINGS,tic.URBAN))
        self.assertEqual(w.section.currentText(),tic.SECTION)
        self.assertEqual(w.rows[row(tic.URBAN)][1][1],'Spawn location')
        self.assertTrue(widget(tic.URBAN).isEnabled())
        self.assertEqual(widget(tic.URBAN).suffix(),'%')
        self.assertEqual((widget(tic.URBAN).minimum(),widget(tic.URBAN).maximum()),(0,100))
        widget(tic.URBAN).setValue(0)
        self.assertIn('urban_preference = 0 --',w.model.edited()[SETTINGS])
        w.reset_selected()
        self.assertEqual(widget(tic.URBAN).value(),75)

    def test_partial_and_legacy(self):
        pack = load(ROOT/'data'/'TTI-data.json')
        for extra in ['', '\nenable_native_jtac = true\n', '\nnative_jtac_frequency = 30.000\n',
                      '\ntroops_in_contact_urban_preference = 0\n']:
            m = Mission(OLD)
            m.scripts[SETTINGS] += extra
            entries,_,_ = snapshot(m,pack)
            keys = [e.target[2] for e in entries if e.target[0]=='setting'
                    and e.target[2] in (*jtac.KEYS,tic.URBAN)]
            self.assertEqual(keys,[f.key for f in fields(extra)])
            self.assertEqual(m.edited(),m.scripts)

    def test_shifted_preset_matches_only_unique_keys(self):
        m = Mission(self.path)
        source = m.scripts[SETTINGS]
        fields_by_key = {f.key:f for f in fields(source)}
        freq = fields_by_key[jtac.FREQUENCY]
        m.changes[SETTINGS] = {freq.line:'30',fields_by_key[tic.URBAN].line:'0'}
        preset = m.preset()
        other = Mission(self.path)
        other.scripts[SETTINGS] = '-- extra comment\n'+source
        other.load_preset(preset)
        self.assertIn('native_jtac_frequency = 30.000 -- MHz',other.edited()[SETTINGS])
        self.assertIn('urban_preference = 0 --',other.edited()[SETTINGS])
        other.scripts[SETTINGS] += '\nnative_jtac_frequency = 38.000\n'
        with self.assertRaisesRegex(ValueError,'Preset differs'):
            other.load_preset(preset)
