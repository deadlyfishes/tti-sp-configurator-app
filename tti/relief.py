"""Cached, georeferenced Strong Relief basemaps. All geometry stays in DCS metres."""
import json
from functools import lru_cache

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QImage, QPainter

from tti.core import ROOT


DIRECTORY = ROOT/'assets'/'terrain'/'relief'
KEY = 'appearance/mapBackground'
DEFAULT = 'relief'


def preference(settings):
    value = settings.value(KEY, DEFAULT, type=str)
    return value if value in ('flat', 'relief') else DEFAULT


@lru_cache(maxsize=1)
def index():
    try:
        data = json.loads((DIRECTORY/'index.json').read_text(encoding='utf8'))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


@lru_cache(maxsize=1)
def layers(terrain):
    # Keep only the current theatre in memory. Smaller levels prevent shimmer
    # on wide views, without filtering any mission symbols or UI text.
    data = index().get(terrain)
    if not isinstance(data, dict) or not terrain.isalnum():
        return None
    if not all(type(data.get(k)) is int for k in ('north','west','meters','width','height')):
        return None
    image = QImage(str(DIRECTORY/(terrain+'.webp')))
    if (image.isNull() or data['meters'] <= 0 or
            (image.width(),image.height()) != (data['width'],data['height'])):
        return None
    levels = [image]
    while levels[-1].width() > 640:
        levels.append(levels[-1].scaledToWidth(levels[-1].width()//2,Qt.SmoothTransformation))
    return data,levels


def draw(painter, terrain, viewport, center, scale):
    """Draw the visible crop only. Return False to request the flat map."""
    name = 'MarianaIslands' if terrain == 'MarianaIslandsWWII' else terrain
    layer = layers(name)
    if not layer or scale <= 0:
        return False
    data,levels = layer
    x,y = center
    factor = scale*data['meters']
    extent = QRectF(viewport.width()/2+(data['west']-y)*scale,
                    viewport.height()/2+(x-data['north'])*scale,
                    data['width']*factor,data['height']*factor)
    visible = extent.intersected(QRectF(viewport))
    if visible.isEmpty():
        return False
    image = levels[0]
    for smaller in levels[1:]:
        if extent.width() > smaller.width()*1.3:
            break
        image = smaller
    sx,sy = image.width()/extent.width(),image.height()/extent.height()
    source = QRectF((visible.left()-extent.left())*sx,(visible.top()-extent.top())*sy,
                    visible.width()*sx,visible.height()*sy)
    painter.save()
    if not extent.contains(QRectF(viewport)):
        # Distinguish unsurveyed margins from water at very wide zoom levels.
        painter.fillRect(viewport,QColor('#202c36'))
        painter.fillRect(viewport,QBrush(QColor(115,140,154,34),Qt.BDiagPattern))
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    painter.drawImage(visible,image,source)
    painter.restore()
    return True
