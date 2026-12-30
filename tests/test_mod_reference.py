import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDropEvent
from PySide6.QtWidgets import QApplication

from tti.core import Mission, ROOT
from tti.map_plan import MapPlan
from tti.mod_aircraft import SCRIPT, lua, read_mods
from tti.mod_aircraft_ui import AddModAircraft
from tti.mod_reference import read_reference


FIXTURE = next((ROOT/'tests/fixtures').glob('*.miz'))


def sample(folder, typ='Test Jet'):
    def unit(skill, label, fuel, station, aircraft=typ):
        return dict(type=aircraft, name=label, skill=skill, livery_id=label+' paint', unitId=87654321,
                    AddPropAircraft=dict(ShowPilot=False, Switch=2, Mode='Test "mode"', STN_L16='74007'),
                    payload=dict(fuel=fuel, flare=0, chaff=28, gun=65, ammo_type=1,
                                 pylons={station: dict(CLSID='{'+label+'}')}))

    def group(*units, task='CAP'):
        return dict(group={1: dict(groupId=98765432, task=task, route=dict(name='Private route'),
                                   units=dict(enumerate(units, 1)))})

    blue = dict(country={1: dict(plane=group(unit('High', 'Friendly', 2400, 4),
                                            unit('Client', 'Pilot', '1800.5', 6), task='CAS'),
                                  static=group(unit('High', 'Static', 20, 2, 'Not a slot')),
                                  helicopter=group(unit('Player', 'Rotor', 300, 1, 'Test Helo')))})
    red = dict(country={1: dict(plane=group(unit('Excellent', 'Opponent', 2700, 7),
                                             unit('Random', 'Cargo', 7200, 3, 'Test Cargo'), task='Transport'))})
    data = dict(coalition=dict(blue=blue, red=red), requiredModules={typ: typ, 'Other': 'Unrelated'},
                triggers=dict(command='Unrelated trigger'))
    p = Path(folder)/'Example.MIZ'
    with ZipFile(p, 'w') as archive:
        archive.writestr('mission', 'mission = ' + lua(data) + '\nerror("never run")')
        archive.writestr('l10n/DEFAULT/unrelated.lua', 'error("never copy")')
    return p


class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_literal_data_and_matching_types(self):
        with TemporaryDirectory() as folder:
            src = sample(folder)
            ref = read_reference(src)
        self.assertEqual(ref.roles, {'Test Jet': 'Attacker', 'Test Helo': 'Helicopter', 'Test Cargo': 'Transport'})
        self.assertEqual(ref.modules, {'Test Jet': 'Test Jet'})
        pilot, friend, opponent = ref.examples['Test Jet']
        self.assertTrue(pilot.player)
        self.assertEqual(pilot.loadout.fuel, 1800.5)
        self.assertEqual(pilot.loadout.stores, ((6, '{Pilot}'),))
        self.assertEqual(pilot.loadout.flare, 0)
        self.assertEqual(dict(pilot.loadout.properties), dict(ShowPilot=False, Switch=2, Mode='Test "mode"'))
        self.assertEqual(opponent.side, 'red')
        with self.assertRaises(ValueError):
            ref.mod('Test Jet', 'Fighter', 'Modern', ref.examples['Test Helo'][0], friend, opponent)

    def test_drop_defaults_selectors_and_manual_mode(self):
        with TemporaryDirectory() as folder:
            src = sample(folder)
            d = AddModAircraft(None, None)
            mime = QMimeData()
            mime.setUrls([QUrl.fromLocalFile(str(src))])
            e = QDropEvent(QPointF(10, 10), Qt.CopyAction, mime, Qt.LeftButton, Qt.NoModifier)
            d.dropEvent(e)
            self.assertTrue(e.isAccepted())
            self.assertFalse(d.install.isEnabled())
            d.source.setCurrentText('Test Jet')
            self.assertEqual([menu.currentIndex() for menu in d.pickers.values()], [0, 1, 2])
            self.assertTrue(all(box.isChecked() for box in d.pickers))
            self.assertIn('Opponent paint', d.pickers[d.red].toolTip())
            d.source.setCurrentText('Test Helo')
            self.assertTrue(d.player.isChecked())
            self.assertFalse(d.red.isChecked())
            self.assertFalse(d.blue.isChecked())
            self.assertEqual(d.kind.currentText(), 'Helicopter')
            d.source.setCurrentText('Test Cargo')
            self.assertFalse(d.player.isChecked())
            self.assertTrue(d.red.isChecked() and d.blue.isChecked())
            d.source.setCurrentText('Enter manually')
            self.assertFalse(d.aircraft.isReadOnly())
            self.assertTrue(d.kind.isEnabled())
            self.assertEqual(d.fuel.value(), 0)
            d.reject()

    def test_reference_preset_export_and_reopen(self):
        model = Mission(FIXTURE)
        with TemporaryDirectory() as folder:
            source = sample(folder)
            original = source.read_bytes()
            dialog = AddModAircraft(None, model)
            dialog.read_package(source)
            dialog.source.setCurrentText('Test Jet')
            dialog.submit()
            self.assertEqual(source.read_bytes(), original)
            self.assertEqual(len(model.mods), 1, dialog.error.text())
            mod, = model.mods
            self.assertEqual(mod.blue_loadout.fuel, 2400)
            self.assertEqual(mod.red_loadout.fuel, 2700)
            stored = json.loads(json.dumps(model.preset()))
        other = Mission(FIXTURE)
        other.load_preset(stored)
        self.assertEqual(other.mods, model.mods)
        with TemporaryDirectory() as folder:
            target = Path(folder)/'TTI.miz'
            other.export(target)
            reopened = Mission(target)
            self.assertEqual(reopened.imported_mods, model.mods)
            self.assertEqual(reopened.validate(), [])
            with ZipFile(target) as archive:
                self.assertNotIn('l10n/DEFAULT/unrelated.lua', archive.namelist())
                script = archive.read(SCRIPT).decode().split('\n', 1)[1]
            slot, = [s for s in reopened.slots if s.aircraft == 'Test Jet']
            group = MapPlan(reopened).groups[slot.group_id]
            self.assertEqual(group.units[1].data['livery_id'], 'Pilot paint')
            self.assertNotEqual(slot.group_id, 98765432)
            body = reopened.m[slot.start:slot.end]
            for value in ('Private route', '87654321', '74007', 'Unrelated trigger', 'never run'):
                self.assertNotIn(value, body + script)
            self.assertIn('["fuel"] = 1800.5', body)
            self.assertIn('["ShowPilot"] = false', body)
            self.assertIn('["CLSID"] = "{Pilot}"', body)
            self.assertIn('["ammo_type"] = 1', body)
            self.assertNotIn('"{Pilot}"', script)
            self.assertIn('["CLSID"] = "{Friendly}"', script)
            self.assertIn('["CLSID"] = "{Opponent}"', script)
            again = read_reference(target)
            self.assertEqual(again.examples['Test Jet'][0].loadout.properties, mod.properties)

    def test_bad_data_and_legacy_preset(self):
        with TemporaryDirectory() as folder:
            file = Path(folder)/'bad.miz'
            for text in ('mission = {}', 'mission = }', 'mission = ' + '{' * 100):
                with ZipFile(file, 'w') as z:
                    z.writestr('mission', text)
                with self.assertRaises(ValueError):
                    read_reference(file)
            file.write_bytes(b'bad zip')
            with self.assertRaises(ValueError):
                read_reference(file)
        old = dict(aircraft='Example', kind='Attacker', era='Modern', fuel=1800, stores=[[3, '{A}']])
        self.assertEqual(read_mods([old])[0].stores, ((3, '{A}'),))
        for invalid in (dict(fuel=300, stores=[[3, 'bad\nstore']]),
                        dict(fuel=300, stores=[], properties=[['bad', {}]]),
                        dict(fuel=300, stores=[], properties=[['STN_L16', '74007']])):
            with self.assertRaises(ValueError):
                read_mods([dict(old, red_loadout=invalid)])
