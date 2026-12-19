import json
import os
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtNetwork import QNetworkReply
from app import QApplication, Window, STYLE
from tti.core import Mission, ROOT, patches
from tti.weather import Weather, PRESET, CLOUDS, decode, start_fields
from tti.operations import DEFAULTS, CATALOG

MISSION = next((ROOT/'tests/fixtures').glob('*.miz'))
REPORT = 'METAR KLSV 191755Z 22012G19KT 10SM FEW035 BKN070 18/06 A2992 RMK AO2'
BLUE = 'blue_FA_18C_hornet_livery_id'
RED = 'red_FA_18C_hornet_livery_id'


class WeatherTests(unittest.TestCase):
    def test_report(self):
        fields,note = decode(REPORT,570)
        self.assertEqual(fields['wind.atGround.dir'],40)
        self.assertEqual(fields['clouds.base'],1637)
        self.assertEqual(fields['qnh'],759.97)
        self.assertEqual(fields[PRESET],'Preset15')
        self.assertNotIn('start_time',fields)
        self.assertIn('gusts',note)
        fields,_ = decode('SPECI EGLL 120855Z VRB03KT 4000 -RA OVC008 M02/M04 Q1013 TEMPO 9999')
        self.assertNotIn('wind.atGround.dir',fields)
        self.assertEqual(fields['season.temperature'],-2)
        self.assertEqual(fields['visibility.distance'],4000)
        self.assertEqual(fields[PRESET],'NEWRAINPRESET4')
        self.assertEqual(decode('KLAX 120855Z 1 1/2SM')[0]['visibility.distance'],2414)
        self.assertIsNone(decode('EGLL 120855Z CAVOK')[0][PRESET])
        for report in ['bad','KLAX 120855Z NIL',REPORT.split(' RMK')[0]+'\n'+REPORT]:
            with self.assertRaises(ValueError):
                decode(report)

    def test_gallery_and_scope(self):
        source = '''mission = {
        ["start_time"] = 100,
        ["unit"] = {["start_time"] = 0,},
        ["weather"] = {["clouds"] = {["density"] = 5,}, ["halo"] = {["preset"] = "off",},},
        }'''
        for row in CLOUDS:
            w=Weather(source)
            w.update({PRESET:row['lua_id'],'start_time':5000})
            rendered=patches(source,list(w.edits()))
            other=Weather(rendered)
            self.assertEqual(other.original[PRESET],row['lua_id'])
            self.assertIn('["start_time"] = 0,',rendered)
            self.assertIn('["preset"] = "off"',rendered)
            other.update({PRESET:None})
            self.assertNotIn('["preset"] = "Preset',patches(rendered,list(other.edits())))
        with self.assertRaises(ValueError):
            w.update({PRESET:'bad'})
        with self.assertRaises(ValueError):
            w.update({'start_time':86400})

    def test_miz_roundtrip(self):
        m=Mission(MISSION)
        self.assertEqual(m.render(),m.m)
        self.assertIn('Gudauta',start_fields(m))
        m.weather.update(decode(REPORT,570)[0])
        m.weather.update({'start_time':45678})
        m.wind=dict(DEFAULTS)
        m.liveries.set(BLUE,'fictional russia air force')
        m.liveries.set(RED,'My custom skin')
        self.assertIn('fictional russia air force',m.liveries.catalogue(BLUE))
        self.assertEqual(m.liveries.catalogue(BLUE),m.liveries.catalogue(RED))
        self.assertGreater(len(CATALOG),100)
        preset=json.loads(json.dumps(m.preset()))
        m.weather.changes.clear()
        m.load_preset(preset)
        self.assertEqual(m.preset(),preset)
        with self.assertRaises(ValueError):
            m.load_preset(dict(preset,weather={'start_time':-1}))
        self.assertEqual(m.preset(),preset)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'weather.miz'
            m.export(path)
            n=Mission(path)
            self.assertEqual(n.weather.original,m.weather.original | m.weather.changes)
            self.assertEqual(n.liveries.value(BLUE),'fictional russia air force')
            self.assertEqual(n.liveries.value(RED),'My custom skin')
            with ZipFile(path) as z, ZipFile(MISSION) as old:
                self.assertIsNone(z.testzip())
                self.assertEqual({p for p in z.namelist() if z.read(p)!=old.read(p)},
                                 {'mission',m.liveries.path,m.boss_path})
            n.weather.update({k:m.weather.original[k] for k in m.weather.changes})
            m.weather.changes.clear()
            self.assertEqual(n.render(),m.render())
            try:
                from lupa.lua51 import LuaRuntime
            except ImportError:
                self.skipTest('Optional Lua compiler unavailable')
            LuaRuntime().compile(n.m)

    def test_workspace(self):
        app=QApplication.instance() or QApplication([])
        w=Window()
        w.setStyleSheet(STYLE)
        w.import_path(MISSION)
        w.show()
        w.nav.setCurrentRow(11)
        app.processEvents()
        p=w.weather_panel
        self.assertTrue(p.isVisible())
        self.assertEqual(p.gallery.count(),35)
        self.assertTrue(all(not p.gallery.item(i).icon().isNull() for i in range(1,35)))
        self.assertFalse(w.model.weather.changes)
        p.tabs.setCurrentIndex(1)
        class Reply:
            def deleteLater(self): pass
            def error(self): return QNetworkReply.NoError
            def readAll(self):
                return json.dumps([dict(icaoId='KLSV',elev=570,rawOb=REPORT)]).encode()
        p.reply=Reply()
        p.receive(p.reply,'KLSV')
        self.assertFalse(w.model.weather.changes)
        self.assertTrue(p.apply_btn.isEnabled())
        p.apply_btn.click()
        self.assertNotIn('start_time',w.model.weather.changes)
        self.assertEqual(w.model.weather.changes['clouds.base'],1637)
        p.restore()
        self.assertFalse(w.model.weather.changes)
        w.nav.setCurrentRow(10)
        panel=w.livery_panel
        panel.search.setText('hornet')
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QLabel
        panel.choice.setEditText('TTI_Blue')
        guide_text = []
        def inspect_guide():
            guide = app.activeModalWidget()
            if guide:
                guide_text.extend(label.text() for label in guide.findChildren(QLabel))
                guide.reject()
        QTimer.singleShot(0, inspect_guide)
        panel.custom_help.click()
        for term in ('description.lua', 'TTI_Blue', 'livery_id'):
            self.assertIn(term, ' '.join(guide_text))
        self.assertEqual(panel.choice.currentText(), 'TTI_Blue')
        self.assertFalse(w.model.liveries.changes)
        index=panel.choice.findData('fictional russia air force')
        self.assertGreaterEqual(index,0)
        panel.choice.setCurrentIndex(index)
        panel.apply_button.click()
        self.assertEqual(w.model.liveries.value(BLUE),'fictional russia air force')
        panel.reset.click()
        self.assertFalse(w.model.liveries.changes)
        w.close()
