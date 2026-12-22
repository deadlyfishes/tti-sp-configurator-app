import os
import unittest
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtWidgets import QApplication
from tti.photos import UNIT_PHOTOS, unit_picture
from tti.datapack import empty


class UnitPhotos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_bundled_images(self):
        self.assertGreaterEqual(len(UNIT_PHOTOS), 261)
        for typ in UNIT_PHOTOS:
            with self.subTest(typ=typ):
                pixmap, credit = unit_picture(empty(), typ, 'ground', 'Other')
                self.assertFalse(pixmap.isNull())
                self.assertIn('Unit reference', credit)

    def test_missing_image_uses_type_icon(self):
        image, credit = unit_picture(empty(), 'unlisted-unit', 'ground', 'SAM')
        self.assertFalse(image.isNull())
        self.assertFalse(credit)

    def test_explicit_selection_wins(self):
        pack = empty()
        pack['units']['flak30'] = {'photo': 'BMD-1'}
        with patch('zipfile.ZipFile.read', side_effect=AssertionError):
            image, credit = unit_picture(pack, 'flak30', 'ground', 'AAA')
        self.assertFalse(image.isNull())
        self.assertIn('Family reference', credit)
