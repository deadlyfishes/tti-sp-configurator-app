import unittest
from PySide6.QtGui import QImage
from tti.datapack import empty, picture
from tti.photos import caption

class SuppliedAircraftTest(unittest.TestCase):
    def test_reference_images(self):
        for typ, name, text in [('La-7','la-7.webp','Lavochkin La-7'),
                                ('F-104G','xf-104.webp','XF-104')]:
            path, entry = picture(empty(), typ, 'air')
            self.assertEqual(path.name, name)
            self.assertFalse(QImage(str(path)).isNull())
            self.assertIn(text, caption(entry))
            self.assertIsNone(picture(empty(), typ, 'ground')[1])
