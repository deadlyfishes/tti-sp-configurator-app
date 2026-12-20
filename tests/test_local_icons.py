import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtGui import QPixmap,QColor
from PySide6.QtWidgets import QApplication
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
        pix=QPixmap(100,50)
        pix.fill(QColor('white'))
        self.assertTrue(pix.save(str(self.folder/'bomber.png')))
        unit_pixmap.cache_clear()
        self.assertEqual(unit_pixmap('Bomber').size().toTuple(),(32,16))
        self.assertEqual(unit_pixmap('Bomber',26).size().toTuple(),(26,13))

    def test_unreadable_and_missing(self):
        (self.folder/'cap.png').write_bytes(b'broken')
        self.assertFalse(unit_pixmap('CAP').isNull())
        self.assertFalse(unit_pixmap('Ship').isNull())
