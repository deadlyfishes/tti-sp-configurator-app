import unittest
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

from tti.ai_loadouts import discover, values
from tti.lua_audit import duplicate_groups, revision_conflict, runtime_checks, missing_templates


class LuaAuditTests(unittest.TestCase):
    def test_only_direct_repeated_indices_in_same_table(self):
        source = """
local SpawnTempsFirst = {
 [8] = TTI_AirGroup({ [8] = TTI_AirGroup({}) }),
 -- [8] = TTI_AirGroup({}),
 [9] = TTI_AirGroup({name = "[8] = TTI_AirGroup({})"}),
 [8] = TTI_AirGroup({})
}
local SpawnTempsSecond = { [8] = TTI_AirGroup({}) }
"""
        self.assertEqual(list(duplicate_groups(source)), [('SpawnTempsFirst', 8)])

    def test_group_identity_with_shared_unit_name(self):
        source = """
TTI_AirGroup({name="blue_cap_a", units=TTI_AirUnits({
    name="shared", type="Mirage-F1BD", payload={fuel=100}})})
TTI_AirGroup({units=TTI_AirUnits({callsign={name="Enfield"},
    name="shared", type="Mirage-F1BD", payload={fuel=200}}), name="blue_cap_b"})
"""
        groups = discover(source)
        self.assertEqual(list(groups), ['blue_cap_a', 'blue_cap_b'])
        self.assertEqual(values(groups['blue_cap_b'].payload)['fuel'], 200)
        for group in groups.values():
            self.assertEqual(source[group.start:group.end], group.payload)

    def test_revision_is_advisory(self):
        meta = SimpleNamespace(status='TEST', revision=3)
        self.assertIn('TEST v3', revision_conflict(Path('Map_TEST_v5.miz'), meta))
        self.assertFalse(revision_conflict(Path('Map_TEST_v3.miz'), meta))
        self.assertFalse(revision_conflict(Path('custom.miz'), meta))
        self.assertEqual(meta.revision, 3)

    def test_runtime_overrides_are_distinct_from_defaults(self):
        with ZipFile(BytesIO(), 'w') as z:
            z.writestr('EWRS_TTI_SP.lua', '-- comment\newr_scriptEnabled = true')
            z.writestr('Trigger List SP.lua', 'tti_enableMissionZonePersistence = true')
            self.assertEqual(len(runtime_checks(z, {})), 2)
        with ZipFile(BytesIO(), 'w') as z:
            z.writestr('EWRS_TTI_SP.lua', 'if ewr_scriptEnabled == nil then\newr_scriptEnabled = true\nend')
            z.writestr('Trigger List SP.lua', '-- tti_enableMissionZonePersistence = true')
            self.assertFalse(runtime_checks(z, {}))

    def test_disabled_legacy_groups_are_not_missing_active_templates(self):
        source = 'Pool = {\n-- "red_helo_ah64a",\n "red_cap_la7",\n "red_helo_ah64d",\n}'
        self.assertEqual(missing_templates({'air': source}, {'red_helo_ah64d'}), {'red_cap_la7': 1})

    def test_airbase_choices_use_lua_ids(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from app import QApplication, Window
        from tti.core import ROOT
        app = QApplication.instance() or QApplication([])
        w = Window()
        w.import_path(next((ROOT/'tests/fixtures').glob('*.miz')))
        w.nav.setCurrentRow(5)
        w.advanced.setChecked(False)
        w.section.setCurrentText('Home Airfield Defenses')
        w.defense_table.click()
        self.assertEqual(len(w.rows),10)
        self.assertFalse(any(w.table.isRowHidden(i) for i in range(10)))
        app.processEvents()
        row = next(i for i, (f, *_) in enumerate(w.rows)
                   if f.key == 'mainAirbaseAntiAirType_Modern_2')
        combo = w.table.cellWidget(row, 0)
        self.assertIsNotNone(combo)
        self.assertEqual(combo.currentData(), 'blue_aa_aaa_vulcanm163')
        self.assertIn(combo.currentData(),combo.toolTip())
        choice = 'blue_aa_sam_hawk'
        combo.setCurrentIndex(combo.findData(choice))
        self.assertIn(choice, combo.toolTip())
        self.assertIn('mainAirbaseAntiAirType_Modern_2 = "' + choice + '"',
                      w.model.edited()['Mission Settings.lua'])
        w.model.changes.clear()
        w.close()
