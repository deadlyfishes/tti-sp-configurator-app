"""Local unit artwork overrides shared by the roster, player and Zeus views."""
from functools import lru_cache
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from tti.classification import CLASSES, icon_path
from tti.core import ROOT


@lru_cache(maxsize=64)
def unit_pixmap(cls, size=32):
    if cls not in CLASSES:
        cls='Other'
    base=ROOT/'assets'/'unit-icons'/cls.lower()
    for suffix in ('.png','.svg','.webp','.jpg','.jpeg'):
        path=base.with_suffix(suffix)
        if path.is_file():
            pix=QPixmap(str(path))
            if not pix.isNull():
                break
    else:
        if base.with_suffix('.hide').is_file():
            return QPixmap()
        pix=QPixmap(str(icon_path(cls)))
    return pix.scaled(size,size,Qt.KeepAspectRatio,Qt.SmoothTransformation)
