"""Optional Mission Map overlay. No terrain bytes enter the Mission or its history."""
from math import floor
from threading import Event

from PySide6.QtCore import QObject, QPointF, QRectF, QRunnable, QThreadPool, Qt, Signal, Slot
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QImage

from tti import roads


class Signals(QObject):
    progress = Signal(object, int)
    completed = Signal(object, object, object, str)
    painted = Signal(object, object, QImage)


class LoadRoads(QRunnable):
    def __init__(self, terrain, folder, cached_key):
        super().__init__()
        self.signals = Signals()
        self.cancel = Event()
        self.terrain, self.folder, self.cached_key = terrain, folder, cached_key

    def run(self):
        try:
            path = roads.road_file(self.terrain, self.folder)
            if not path:
                raise FileNotFoundError('No matching RN4 file in the DCS terrain folder.')
            key = roads.cache_key(path)
            index = None if key == self.cached_key else roads.build(
                path, key, self.cancel.is_set, lambda percent: self.signals.progress.emit(self.cancel, percent))
            if not self.cancel.is_set():
                self.signals.completed.emit(self.cancel, key, index, '')
        except Exception as exc:
            # An unsupported or missing local file cannot disable the editor.
            if not self.cancel.is_set():
                self.signals.completed.emit(self.cancel, None, None, str(exc))


class DrawRoads(QRunnable):
    """Rasterize into a private QImage. QWidget painting stays on the GUI thread."""
    def __init__(self, index, frame):
        super().__init__()
        self.signals = Signals()
        self.cancel = Event()
        self.index, self.frame = index, frame

    def run(self):
        try:
            image = render(self.index, *self.frame, self.cancel.is_set)
        except Exception:
            image = QImage()
        if not self.cancel.is_set():
            self.signals.painted.emit(self.cancel, self.frame, image)


class RoadLayer(QObject):
    changed = Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self.terrain = ''
        self.enabled = False
        self.loading = None
        self.drawing = None
        self.key = self.index = None
        self.error = ''
        self.percent = 0
        self.image = self.frame = None

    def stop(self, clear=False):
        if self.loading:
            self.loading.set()
            self.loading = None
        if self.drawing:
            self.drawing.set()
            self.drawing = None
        self.enabled = False
        self.image = self.frame = None
        if clear:
            self.index = self.key = None
        self.error = ''

    def start(self, terrain, folder):
        self.stop(clear=terrain != self.terrain)
        self.terrain, self.enabled, self.percent = terrain, True, 0
        worker = LoadRoads(terrain, folder, self.key)
        self.loading = worker.cancel
        self.destroyed.connect(worker.cancel.set)
        worker.signals.progress.connect(self.progress, Qt.QueuedConnection)
        worker.signals.completed.connect(self.completed, Qt.QueuedConnection)
        QThreadPool.globalInstance().start(worker)

    @Slot(object, int)
    def progress(self, token, percent):
        if self.loading is token:
            self.percent = percent
            self.changed.emit()

    @Slot(object, object, object, str)
    def completed(self, token, key, index, error):
        if self.loading is not token:
            return
        self.loading = None
        self.error = error
        if self.key != key or index is not None:
            self.key, self.index = key, index
        self.changed.emit()

    def ready(self):
        return self.enabled and self.loading is None and self.index is not None and not self.error

    def paint(self, painter, size, center, scale):
        if not self.ready() or scale <= 0:
            return
        # Reuse the on-screen road layer during point drags. Only panning, zoom
        # or a resize changes this image. Never open an RN4 from paintEvent.
        frame = (size, center, scale)
        if self.frame != frame and self.drawing is None:
            job = DrawRoads(self.index,frame)
            self.drawing = job.cancel
            job.signals.painted.connect(self.painted,Qt.QueuedConnection)
            QThreadPool.globalInstance().start(job)
        if self.image is None:
            return
        # While panning, keep the last visible crop aligned to world coordinates.
        # Coalesce intermediate requests: queue the latest view on completion.
        previous, (x,y), old_scale = self.frame
        factor = scale / old_scale
        w, h = previous.width()*factor, previous.height()*factor
        left = (size.width()-w)/2 + (y-center[1])*scale
        top = (size.height()-h)/2 + (center[0]-x)*scale
        painter.drawImage(QRectF(left,top,w,h), self.image)

    @Slot(object, object, QImage)
    def painted(self, token, frame, image):
        if token is not self.drawing:
            return
        self.drawing = None
        if image.isNull():
            self.error = 'Could not render the road preview.'
            self.changed.emit()
            return
        self.frame, self.image = frame,image
        self.parent().update()


def render_overview(index, image, center, scale, cancelled):
    """Use precomputed main roads at wide zooms, never the full segment grid."""
    w,h = image.width(),image.height()
    cx,cy = center
    side = roads.OVERVIEW_TILE
    top,bottom = floor((cx+h/(2*scale))/side),floor((cx-h/(2*scale))/side)
    left,right = floor((cy-w/(2*scale))/side),floor((cy+w/(2*scale))/side)
    # Bound even an extreme zoom out by the number of populated overview tiles.
    def visible(paths):
        return [path for (i,j),path in paths.items() if bottom<=i<=top and left<=j<=right]

    network, highways = visible(index.overview), visible(index.highways)
    p = QPainter(image)
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(w/2-cy*scale, h/2+cx*scale)
    p.scale(scale,scale)
    for paths,color,width in ((network,'#f4d296',1), (highways,'#ffda8b',1.35)):
        pen = QPen(QColor(color),width)
        pen.setCosmetic(True)
        p.setPen(pen)
        for path in paths:
            if cancelled and cancelled():
                p.end()
                return QImage()
            p.drawPath(path)
        # Dim dense networks as a single layer, so overlapping roads in cities
        # cannot wash out the terrain. Keep sparse coast roads easy to follow.
        if paths is network and scale < .006:
            density = sum(path.elementCount() for path in network) / max(1,w*h)
            opacity = max(.20, min(1., .55/(density+.30)))
            if opacity < 1:
                p.save()
                p.resetTransform()
                p.setCompositionMode(QPainter.CompositionMode_DestinationIn)
                p.fillRect(image.rect(),QColor(0,0,0,round(255*opacity)))
                p.restore()
    p.end()
    return image


def render(index, size, center, scale, cancelled=None):
    """Only visit tiles intersecting the view. Minor roads appear at close zoom."""
    image = QImage(size, QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    if scale < .035:
        return render_overview(index, image, center, scale, cancelled)
    w,h = size.width(), size.height()
    cx,cy = center
    detail = scale >= .09
    tile = roads.TILE
    paths = QPainterPath(), QPainterPath()
    for i in range(floor((cx-h/(2*scale))/tile),floor((cx+h/(2*scale))/tile)+1):
        if cancelled and cancelled():
            return QImage()
        for j in range(floor((cy-w/(2*scale))/tile),floor((cy+w/(2*scale))/tile)+1):
            data = index.tiles.get((i,j))
            if not data:
                continue
            x0 = w/2 + (j*tile-cy)*scale
            y0 = h/2 - (i*tile-cx)*scale
            for x,y,xx,yy,major in roads.SEGMENT.iter_unpack(data):
                if not detail and not major:
                    continue
                ax,ay = x0+y*scale, y0-x*scale
                bx,by = x0+yy*scale, y0-xx*scale
                if ((ax<0 and bx<0) or (ay<0 and by<0) or
                        (ax>w and bx>w) or (ay>h and by>h)):
                    continue
                path = paths[major]
                if path.isEmpty() or path.currentPosition() != QPointF(ax,ay):
                    path.moveTo(ax,ay)
                path.lineTo(bx,by)
    p = QPainter(image)
    p.setRenderHint(QPainter.Antialiasing)
    for path, color, width in ((paths[0],'#bbc5ba',1.2), (paths[1],'#f4deb0',2.1 if detail else 1.25)):
        if not path.isEmpty():
            for ink, weight in (('#14222b',width+1.7),(color,width)):
                pen = QPen(QColor(ink),weight)
                pen.setJoinStyle(Qt.RoundJoin)
                p.setPen(pen)
                p.drawPath(path)
    p.end()
    return image


def draw_search(p, point, radius, candidate):
    p.save()
    p.setBrush(QColor(255,183,64,22))
    p.setPen(QPen(QColor('#ffcb75'),1.6,Qt.DashLine))
    p.drawEllipse(point,radius,radius)
    if radius >= 52:
        label = QRectF(point.x()-40, point.y()-radius-10, 80, 20)
        p.fillRect(label,QColor('#102334'))
        p.setPen(QColor('#ffcb75'))
        p.drawText(label,Qt.AlignCenter,'500 m')
    if candidate and (point-candidate).manhattanLength() > 16:
        p.setPen(QPen(QColor('#76ffe1'),1.8,Qt.DotLine))
        p.drawLine(point,candidate)
        p.setBrush(QColor('#76ffe1'))
        p.setPen(QPen(QColor('#102334'),2))
        p.drawEllipse(candidate,5,5)
    p.restore()
