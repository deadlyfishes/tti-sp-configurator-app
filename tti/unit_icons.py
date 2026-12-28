"""Local unit artwork overrides shared by the roster, player and Zeus views."""
from functools import lru_cache
from hashlib import sha256
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from tti.classification import AIRCRAFT_ICON_ROLES, CLASSES, icon_path
from tti.core import ROOT


# Older installers restore the bundled radar as if it were a custom icon.
_OLD_SAM = 'c58152cfe201a47cd67c18c28f96128f9bb03de34efeb07763a39ee7ed75436d'


def _legacy_radar(path):
    try:
        return path.stat().st_size == 30381 and sha256(path.read_bytes()).hexdigest() == _OLD_SAM
    except OSError:
        return False


@lru_cache(maxsize=64)
def unit_pixmap(cls, size=32):
    # A custom class icon (or .hide) applies to every aircraft in the class.
    role = AIRCRAFT_ICON_ROLES.get(cls, cls)
    if role not in CLASSES:
        cls = role = 'Other'
    base=ROOT/'assets'/'unit-icons'/role.lower()
    for suffix in ('.png','.svg','.webp','.jpg','.jpeg'):
        path=base.with_suffix(suffix)
        if path.is_file():
            if cls == 'SAM' and suffix == '.png' and _legacy_radar(path):
                continue
            pix=QPixmap(str(path))
            if not pix.isNull():
                break
    else:
        if base.with_suffix('.hide').is_file():
            return QPixmap()
        pix=QPixmap(str(icon_path(cls)))
        if pix.isNull() and cls != role:
            pix = QPixmap(str(icon_path(role)))
    return pix.scaled(size,size,Qt.KeepAspectRatio,Qt.SmoothTransformation)
