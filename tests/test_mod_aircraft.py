import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from app import QApplication, ROOT, Window
from tti.core import Mission
from tti.edit_session import EditSession
from tti.guide_content import chapters
from tti.map_plan import MapPlan
from tti.mod_aircraft import FILENAME, RESOURCE, SCRIPT, Mod, database_script
from tti.mod_package import inspect_package, install
from tti.mod_aircraft_ui import AddModAircraft
from tti.player_options import options
from tti.recap import snapshot

FIXTURE = next((ROOT/'tests/fixtures').glob('*.miz'))
AIR = 'Air Mission Spawns - Modern.lua'
RED = 'TemplateTable_NORMAL_MODERN'
BLUE = 'TemplateTable_Blue_Backup_Airfield_1_MODERN'
SKY_RED = 'red_cap_mod_a_4e_c'
SKY_BLUE = 'blue_cap_mod_a_4e_c'
SKYHAWK = Mod('A-4E-C', 'Attacker', 'Cold War', 2467,
              stores=((2, '{GAR-8}'), (3, '{DFT-150gal}'), (4, '{GAR-8}')))


class AircraftMods(unittest.TestCase):
    def test_registration_is_lazy_and_coalition_specific(self):
        try:
            from lupa.lua51 import LuaRuntime
        except ImportError:
            self.skipTest('Optional lupa dependency unavailable')
        m = Mission(FIXTURE)
        m.add_mod(SKYHAWK)
        runtime = LuaRuntime()
        runtime.execute('''
            groups = {}
            country = {id={CJTF_BLUE=80, CJTF_RED=81}}
            coalition = {side={BLUE=2, RED=1}, addGroup=function(id, cat, group)
                assert(group.lateActivation and group.units[1].type == "A-4E-C")
                assert(group.units[1].payload.pylons[2].CLSID == "{GAR-8}")
            end}
            Group = {Category={AIRPLANE=0, HELICOPTER=1}}
            GROUP = {NewTemplate=function(self, group, side, cat, id)
                assert(cat == 0 and id == 82 - side)
                table.insert(groups, group.name)
            end}
            mission_era = "ww2"
            TemplateTable_NORMAL_MODERN = {"red_cap_mod_a_4e_c", "red_cap_mod_a_4e_c"}
            TemplateTable_Blue_Backup_Airfield_1_MODERN = {"blue_cap_mod_a_4e_c"}
        ''')
        generated = database_script(m)
        runtime.execute(generated)
        self.assertEqual(len(runtime.globals().groups), 0)
        runtime.globals().mission_era = 'modern'
        runtime.execute(generated)
        self.assertCountEqual(runtime.globals().groups.values(), [SKY_BLUE, SKY_RED])

    def test_zip_reads_only_literal_payloads(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/'sample.zip'
            with ZipFile(path, 'w') as z:
                z.writestr('Mods/aircraft/Test/entry.lua', 'error("do not execute")')
                z.writestr('Mods/aircraft/Test/UnitPayloads/Test.lua', '''
                    local unitPayloads = {
                        ["unitType"] = "Test Jet",
                        ["payloads"] = { [1] = {
                            ["name"] = "Tanks",
                            ["pylons"] = { [1] = { ["CLSID"] = "{TEST}", ["num"] = 2 } }
                        } }
                    }
                    error("do not execute")
                ''')
            self.assertEqual(inspect_package(path).presets, {'Test Jet': {'Tanks': ((2, '{TEST}'),)}})
            self.assertEqual(list(Path(folder).iterdir()), [path])
        for bad in ('', 'bad"name', 'bad\nname', 'bad;os.execute()'):
            with self.assertRaises(ValueError):
                Mod(bad, 'Fighter', 'Cold War', 2000)

    def test_safe_optional_install_from_zip_and_folder(self):
        with TemporaryDirectory() as folder:
            base = Path(folder)
            source = base/'download.zip'
            profile = base/'DCS'
            (profile/'Config').mkdir(parents=True)
            with ZipFile(source, 'w') as z:
                z.writestr('Mods/aircraft/Example/entry.lua', '''
                    local id = "ExamplePlugin"
                    declare_plugin(id, {})
                    make_flyable("Example Jet", nil)
                    make_flyable("Example Jet B", nil)
                    error("do not execute")
                ''')
                z.writestr('Mods/aircraft/Example/Example Jet.lua',
                           'M_fuel_max = 2000, chaff = { default = 15 }, flare = {default = 20},')
                z.writestr('Mods/aircraft/Example/bin/test.dll', b'data')
                z.writestr('Scripts/other.lua', 'error("outside")')
            package = inspect_package(source)
            self.assertEqual(package.module, 'ExamplePlugin')
            self.assertEqual(set(package.presets), {'Example Jet', 'Example Jet B'})
            self.assertEqual(package.defaults['Example Jet'], dict(fuel=2000, chaff=15, flare=20))
            self.assertFalse((profile/'Mods').exists())
            def cancel(done, total):
                raise InterruptedError
            with self.assertRaises(InterruptedError):
                install(package, profile, cancel)
            self.assertEqual(list(profile.iterdir()), [profile/'Config'])
            target = install(package, profile)
            self.assertEqual(target, profile.resolve()/'Mods'/'aircraft'/'Example')
            self.assertEqual((target/'bin'/'test.dll').read_bytes(), b'data')
            self.assertFalse((profile/'Scripts').exists())
            self.assertTrue(source.is_file())
            with self.assertRaises(FileExistsError):
                install(package, profile)
            second = base/'DCS.openbeta'
            (second/'Missions').mkdir(parents=True)
            installed = install(inspect_package(target), second)
            self.assertEqual(inspect_package(installed).presets, package.presets)
            self.assertTrue(target.exists())
            with ZipFile(source, 'a') as z:
                z.writestr('Mods/aircraft/Example/../../outside.lua', '')
            with self.assertRaises(ValueError):
                inspect_package(source)

    def test_era_in_title_replaces_previous_tag(self):
        from tti.core import quote
        from tti.identity import era_field
        m = Mission(FIXTURE)
        with TemporaryDirectory() as folder:
            eras = [('modern', 'MODERN'), ('ww2', 'WW2'), ('korean_war', 'KOREAN WAR'),
                    ('cold_war', 'COLD WAR'), ('modern', 'MODERN')]
            for index, (era, label) in enumerate(eras):
                name, field = era_field(m)
                m.changes.setdefault(name, {})[field.line] = quote(era)
                out = Path(folder)/f'{index}-{era}.miz'
                m.export(out, tag_briefing=True)
                with ZipFile(out) as z:
                    title, = [line for line in z.read('l10n/DEFAULT/dictionary').decode().splitlines()
                              if '["DictKey_sortie_' in line]
                    self.assertIn(f' - [{label}]"', title)
                    self.assertEqual(title.count(' - ['), 1)
                m = Mission(out)

    def test_slots_rosters_and_second_export(self):
        m = Mission(FIXTURE)
        original = FIXTURE.read_bytes()
        old_count = len(m.slots)
        before = m.roster(AIR, RED), m.roster(AIR, BLUE)
        m.add_mod(SKYHAWK)
        self.assertEqual((m.roster(AIR, RED), m.roster(AIR, BLUE)), before)
        self.assertNotIn(SKY_RED, m.roster_candidates(AIR, BLUE))
        self.assertNotIn(SKY_BLUE, m.roster_candidates(AIR, RED))
        m.set_roster_unit(AIR, RED, SKY_RED, True)
        m.set_roster_unit(AIR, BLUE, SKY_BLUE, True)
        self.assertEqual(len(m.slots), old_count + 1)
        m.disabled.add(next(s.group_id for s in m.slots if s.safe and s.aircraft == 'A-10C'))
        with TemporaryDirectory() as folder:
            out = Path(folder)/'personal.miz'
            m.export(out)
            self.assertEqual(FIXTURE.read_bytes(), original)
            with ZipFile(FIXTURE) as src, ZipFile(out) as z:
                self.assertEqual(set(z.namelist()) - set(src.namelist()), {SCRIPT})
                self.assertEqual(z.read(RESOURCE).count(FILENAME.encode()), 1)
                for name in src.namelist():
                    if 'TTI_DatabaseSpawning_' in name:
                        self.assertEqual(z.read(name), src.read(name))
            n = Mission(out)
            self.assertEqual(n.validate(), [])
            self.assertEqual(len(n.slots), old_count)
            slot = next(s for s in n.slots if s.aircraft == SKYHAWK.aircraft)
            self.assertFalse(slot.pending)
            self.assertTrue(options(n, slot))
            group = MapPlan(n).groups[slot.group_id]
            self.assertEqual(group.units[1].data['type'], 'A-4E-C')
            self.assertEqual(group.units[1].data['skill'], 'Client')
            self.assertEqual(group.first.data['type'], 'Turning Point')
            self.assertIn(SKY_RED, n.roster(AIR, RED))
            self.assertIn(SKY_BLUE, n.roster(AIR, BLUE))
            with self.assertRaises(ValueError):
                n.add_mod(SKYHAWK)
            n.add_mod(Mod('Test Helo', 'Helicopter', 'Modern', 600, blue=False))
            again = Path(folder)/'more.miz'
            n.export(again)
            both = Mission(again)
            self.assertEqual(len(both.imported_mods), 2)
            self.assertEqual(len(both.slots), old_count + 1)
            self.assertIn(SKY_BLUE, both.database)
            self.assertNotIn('blue_helo_mod_test_helo', both.database)
            self.assertIn('red_helo_mod_test_helo', both.database)
            with ZipFile(again) as z:
                self.assertEqual(z.namelist().count(SCRIPT), 1)
                self.assertEqual(z.read(RESOURCE).count(FILENAME.encode()), 1)

    def test_preset_undo_and_no_stale_references(self):
        m = Mission(FIXTURE)
        session = EditSession(m)
        initial = m.pending_state()
        m.add_mod(SKYHAWK)
        m.disabled.add(m.slots[-1].group_id)
        m.set_roster_unit(AIR, RED, SKY_RED, True)
        session.capture({})
        saved = json.loads(json.dumps(m.preset()))
        self.assertTrue(session.step())
        self.assertEqual(m.pending_state(), initial)
        self.assertNotIn(SKY_RED, m.database)
        self.assertFalse(any(s.pending for s in m.slots))
        self.assertTrue(session.step(True))
        other = Mission(FIXTURE)
        other.load_preset(saved)
        self.assertEqual(other.pending_state(), m.pending_state())
        self.assertNotIn('["type"] = "A-4E-C"', other.render())
        with self.assertRaises(ValueError):
            other.load_preset(dict(saved, mod_aircraft=[], disabled_mods=[]))
        self.assertEqual(other.pending_state(), m.pending_state())
        with self.assertRaises(ValueError):
            other.load_preset(dict(saved, mod_aircraft=[{'aircraft': 'bad'}]))
        self.assertEqual(other.pending_state(), m.pending_state())

    def test_ai_only_and_player_only(self):
        m = Mission(FIXTURE)
        count = len(m.slots)
        m.add_mod(Mod('Other', 'Fighter', 'Modern', 3500, player=False, red=False))
        self.assertEqual(len(m.slots), count)
        self.assertIn('blue_cap_mod_other', m.roster_candidates(AIR, BLUE))
        self.assertNotIn('red_cap_mod_other', m.database)
        m.add_mod(Mod('Test', 'Transport', 'Modern', 4500, blue=False, red=False))
        self.assertEqual(len(m.slots), count+1)
        self.assertNotIn('blue_transport_mod_test', m.database)
        m.disabled = {s.group_id for s in m.slots if not s.pending and s.safe}
        self.assertFalse(m.validate())
        self.assertIn('["type"] = "Test"', m.render())


class ModControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_era_filter_and_pool_ui(self):
        w = Window()
        try:
            w.import_path(FIXTURE)
            w.nav.setCurrentRow(2)
            self.assertFalse(w.match_era.isChecked())
            self.assertFalse(w.model.disabled)
            self.assertTrue(any(a.text() == w.mod_button.text() and a.isEnabled()
                                for a in w.menu_bar.file.actions()))
            self.assertTrue(any(topic.title == 'Add Mod Aircraft' for _,topic in chapters(w.model)))
            dialog = AddModAircraft(w, w.model)
            self.assertEqual(dialog.aircraft.text(), '')
            self.assertFalse(dialog.install.isEnabled())
            dialog.aircraft.setText('A-4E-C')
            dialog.fuel.setValue(2467)
            dialog.era.setCurrentText('Cold War')
            dialog.kind.setCurrentText('Attacker')
            dialog.submit()
            self.assertEqual(w.model.mods, (Mod('A-4E-C', 'Attacker', 'Cold War', 2467),))
            entries, _, _ = snapshot(w.model, w.pack)
            self.assertTrue(any(e.changed and e.section == 'Mod aircraft' for e in entries))
            w.refresh_page()
            before = w.model.pending_state()
            def visible():
                return {slot.aircraft for i, (slot, _, _) in enumerate(w.rows) if not w.table.isRowHidden(i)}
            all_types = visible()
            w.match_era.setChecked(True)
            self.assertNotIn('A-4E-C', visible())
            self.assertIn('F-5E-3', visible())
            self.assertEqual(w.model.pending_state(), before)
            w.current_era_combo.setCurrentIndex(w.current_era_combo.findData('cold_war'))
            self.assertIn('A-4E-C', visible())
            self.assertIn('F-5E-3', visible())
            self.assertNotIn('F-16C_50', visible())
            w.current_era_combo.setCurrentIndex(w.current_era_combo.findData('ww2'))
            self.assertIn('P-51D', visible())
            self.assertNotIn('A-4E-C', visible())
            w.match_era.setChecked(False)
            self.assertEqual(visible(), all_types)
            self.assertFalse(w.model.disabled)
            w.current_era_combo.setCurrentIndex(w.current_era_combo.findData('modern'))
            w.nav.setCurrentRow(4)
            w.section.setCurrentText('Aircraft Spawn Pools')
            w.search.setText('A-4E-C')
            for name in (RED, BLUE):
                w.pool.setCurrentIndex(w.pool.findData(name))
                self.assertEqual(w.available.count(), 1)
                self.assertIn('A-4E-C', w.available.item(0).text())
        finally:
            w.model = None
            w.close()
