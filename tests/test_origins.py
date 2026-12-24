import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtWidgets import QStyleOptionViewItem
from app import QApplication, ROOT, Window, install_theme
from tti import unit_icons
from tti.catalog import origin
from tti.classification import icon_path, origin_text
from tti.datapack import empty, load


class OriginTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        install_theme(cls.app)

    def test_default_art_without_local_overrides(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(unit_icons, 'ROOT', Path(folder)):
            unit_icons.unit_pixmap.cache_clear()
            self.addCleanup(unit_icons.unit_pixmap.cache_clear)
            for name in ('CAP', 'Attacker', 'WWII'):
                self.assertEqual(icon_path(name), ROOT / 'assets/classes' / (name.lower()+'.png'))
                for size in (26, 32):
                    self.assertEqual(unit_icons.unit_pixmap(name, size).size().toTuple(), (size, size))

    def test_kiowa_catalogue_and_legacy_pack(self):
        for typ in ('OH58D', 'OH-58D'):
            self.assertEqual(origin(typ), 'United States')
            for name in ('TTI-data.json', 'TTI-data.example.json'):
                units = json.loads((ROOT / 'data' / name).read_text(encoding='utf-8'))['units']
                self.assertEqual(units[typ]['origin'], 'United States')
        with tempfile.TemporaryDirectory() as folder:
            pack = empty()
            file = Path(folder) / 'pack.json'
            for value, expected in [('Not catalogued', 'United States'), ('Custom', 'Custom')]:
                pack['units']['OH58D'] = {'origin': value}
                file.write_text(json.dumps(pack))
                self.assertEqual(load(file)['units']['OH58D']['origin'], expected)
                self.assertEqual(json.loads(file.read_text()), pack)

    def test_country_lines_and_flag_height(self):
        self.assertEqual(origin_text('China / Pakistan'), 'China\nPakistan')
        w = Window()
        self.addCleanup(w.close)
        w.import_path(next((ROOT / 'tests/fixtures').glob('*.miz')))
        w.resize(1280, 720)
        w.show()
        w.nav.setCurrentRow(2)
        self.app.processEvents()
        countries = 'United Kingdom / Germany / Italy'
        w.pack['units'].setdefault('AV8BNA', {})['origin'] = countries
        w.refresh_page()
        self.app.processEvents()
        row = next(i for i, r in enumerate(w.rows) if r[0].aircraft == 'AV8BNA')
        index = w.table.model().index(row, 4)
        self.assertEqual(index.data(), 'United Kingdom\nGermany\nItaly')
        opt = QStyleOptionViewItem()
        opt.initFrom(w.table)
        w.table.itemDelegateForIndex(index).initStyleOption(opt, index)
        self.assertEqual(opt.decorationSize.height(), 3*w.table.fontMetrics().lineSpacing())
        self.assertGreaterEqual(w.table.rowHeight(row), opt.decorationSize.height())
        w.search.setText('Germany / Italy')
        self.assertFalse(w.table.isRowHidden(row))
        self.assertEqual(w.pack['units']['AV8BNA']['origin'], countries)
