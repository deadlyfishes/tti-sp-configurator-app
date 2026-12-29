import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtGui import QPixmap,QColor
from PySide6.QtWidgets import QApplication
from tti.classification import artwork_class, icon_path
from tti.unit_icons import unit_pixmap


class LocalIcons(unittest.TestCase):
    def setUp(self):
        self.app=QApplication.instance() or QApplication([])
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root=Path(temp.name)
        self.folder=root/'assets'/'unit-icons'
        self.folder.mkdir(parents=True)
        override=patch('tti.unit_icons.ROOT',root)
        override.start()
        self.addCleanup(override.stop)
        unit_pixmap.cache_clear()
        self.addCleanup(unit_pixmap.cache_clear)

    def test_hidden_and_replaced(self):
        (self.folder/'bomber.hide').touch()
        self.assertTrue(unit_pixmap('Bomber').isNull())
        self.assertTrue(unit_pixmap(artwork_class('Bomber','B-17G')).isNull())
        pix=QPixmap(100,50)
        pix.fill(QColor('white'))
        self.assertTrue(pix.save(str(self.folder/'bomber.png')))
        unit_pixmap.cache_clear()
        self.assertEqual(unit_pixmap('Bomber').size().toTuple(),(32,16))
        self.assertEqual(unit_pixmap('Bomber',26).size().toTuple(),(26,13))
        self.assertEqual(unit_pixmap(artwork_class('Bomber','B-1B'),26).size().toTuple(),(26,13))

    def test_aircraft_silhouettes(self):
        families = {
            'Bomber': ['B-1B', 'B-17G', 'B-52H'],
            'Transport': ['C-130', 'C-17A', 'IL-76MD', 'An-26B'],
            'Helicopter': ['AH-64D_BLK_II', 'UH-60A', 'CH-47Fbl1', 'Mi-24P', 'UH-1H'],
        }
        for size in (22, 26, 32, 108):
            seen = []
            for role, types in families.items():
                for typ in types:
                    with self.subTest(typ=typ, size=size):
                        pix = unit_pixmap(artwork_class(role, typ), size)
                        self.assertEqual(pix.size().toTuple(), (size,size))
                        self.assertTrue(pix.hasAlphaChannel())
                        self.assertNotIn(pix.toImage(), seen)
                        seen.append(pix.toImage())
        for role, typ in [('Bomber','Tu-95MS'), ('Transport','C-130J-30'),
                          ('Transport','An-30M'), ('CAP','B-1B')]:
            self.assertEqual(artwork_class(role,typ), role)
        self.assertEqual(artwork_class('Transport','Il_76MD'), artwork_class('Transport','IL-76MD'))
        self.assertEqual(artwork_class('Bomber','b17g'), artwork_class('Bomber','B-17G'))

    def test_helicopter_families_and_class_override(self):
        for typ, asset in [('SH-60B','uh60'), ('UH_60L','uh60'), ('CH-47D','ch47'),
                           ('Mi-24V','mi24'), ('UH-1H','uh1'), ('Mi-8MT','Helicopter'),
                           ('AH-64D_BLK_II','Helicopter'), ('Ka-50','Helicopter')]:
            self.assertEqual(artwork_class('Helicopter',typ),asset)
        self.assertEqual(artwork_class('Transport','UH-60A'),'Transport')
        (self.folder/'helicopter.hide').touch()
        for typ in ('UH-60A', 'CH-47D', 'Mi-24P', 'UH-1H', 'AH-64D_BLK_II'):
            self.assertTrue(unit_pixmap(artwork_class('Helicopter',typ)).isNull())

    def test_missing_aircraft_art_uses_category(self):
        missing = self.folder/'missing.svg'
        with patch('tti.unit_icons.icon_path', side_effect=lambda key: missing if key == 'b17g' else icon_path(key)):
            fallback = unit_pixmap(artwork_class('Bomber','B-17G'))
        self.assertEqual(fallback.toImage(), unit_pixmap('Bomber').toImage())

    def test_unreadable_and_missing(self):
        (self.folder/'cap.png').write_bytes(b'broken')
        self.assertFalse(unit_pixmap('CAP').isNull())
        self.assertFalse(unit_pixmap('Ship').isNull())

    def test_ground_icons_at_roster_and_detail_sizes(self):
        for kind in ('Unarmed', 'Armored', 'MBT', 'AAA', 'SAM', 'Infantry'):
            for size in (32, 108):
                with self.subTest(kind=kind, size=size):
                    pix = unit_pixmap(kind, size)
                    self.assertEqual(pix.size().toTuple(), (size, size))
                    self.assertTrue(pix.hasAlphaChannel())

    def test_restored_radar_is_skipped_but_custom_sam_wins(self):
        default = unit_pixmap('SAM').toImage()
        custom = QPixmap(80, 40)
        custom.fill(QColor('white'))
        self.assertTrue(custom.save(str(self.folder/'sam.png')))
        unit_pixmap.cache_clear()
        self.assertEqual(unit_pixmap('SAM').height(), 16)
        unit_pixmap.cache_clear()
        with patch('tti.unit_icons._legacy_radar', return_value=True):
            self.assertEqual(unit_pixmap('SAM').toImage(), default)
