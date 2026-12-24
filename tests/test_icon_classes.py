import unittest
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon
from tti.classification import CLASSES,classify,icon_path
from tti.core import ROOT
from tti.datapack import load

class IconClassesTest(unittest.TestCase):
    def test_subtypes(self):
        self.assertEqual(classify('Fighter','air',typ='P-51D'),'WWII')
        self.assertEqual(classify('Strike aircraft','air',typ='B-17G'),'Bomber')
        self.assertEqual(classify('Reconnaissance','air',override='Other',typ='Su24MR'),'Attacker')
        self.assertEqual(classify('Piston-engine combat aircraft','air',typ='b-17g'),'Bomber')
        self.assertEqual(classify('Fighter-bomber','air',typ='F-100D'),'Attacker')
        self.assertEqual(classify('Bomber','air',typ='Ju-88A4'),'WWII')
        self.assertEqual(classify('Main battle tank','ground',typ='M-1 Abrams'),'MBT')
        self.assertEqual(classify('Medium tank','ground','red_ar_mbt_t34',typ='T-34-85'),'Armored')
        self.assertEqual(classify('Fighter','air',override='CAP',typ='P-51D'),'CAP')

    def test_assets_and_pack(self):
        app=QApplication.instance() or QApplication([])
        self.assertEqual(len(CLASSES),14)
        for cls in CLASSES:
            self.assertFalse(QIcon(str(icon_path(cls))).pixmap(32,32).isNull(),cls)
        pack=load(ROOT/'data'/'TTI-data.json')['units']
        for typ,expected in [('B-17G','Bomber'),('Su-24MR','Attacker'),('B-52H','Bomber'),('Bf-109K-4','WWII'),
                             ('F-16C_50','CAP'),('M-1 Abrams','MBT'),('BMP-2','Armored')]:
            self.assertEqual(pack[typ]['classification'],expected)
