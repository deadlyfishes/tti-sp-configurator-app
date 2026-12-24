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


class PlayerPhotoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_offline_player_photos(self):
        from tti.core import ROOT, Mission
        from tti.photos import PLAYER_PHOTOS, player_picture
        from tti.datapack import load
        pack = load(ROOT/'data'/'TTI-data.json')
        mission = Mission(next((ROOT/'tests/fixtures').glob('*.miz')))
        self.assertEqual(len({row[0] for row in PLAYER_PHOTOS.values()}),52)
        self.assertEqual(len(PLAYER_PHOTOS.keys() & {s.aircraft for s in mission.slots}),58)
        for typ, (_, source, _) in PLAYER_PHOTOS.items():
            image, credit = player_picture(pack, typ)
            self.assertFalse(image.isNull(),typ)
            self.assertIn(source,credit,typ)
        self.assertNotIn('UH-1H',PLAYER_PHOTOS)
        self.assertNotIn('DCS User Files',player_picture(pack,'UH-1H')[1])
        pack['units']['Mi-8MT']['photo']='UH-1 Huey'
        self.assertEqual(player_picture(pack,'Mi-8MT')[1],caption(picture(pack,'Mi-8MT','air')[1]))
