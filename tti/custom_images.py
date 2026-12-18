"""Local photo imports, downsized and embedded in portable JSON data packs."""
import base64
import hashlib
import pathlib
import tempfile
PREFIX='data:image/jpeg;base64,'
MAX_BYTES=2_000_000

def embedded_bytes(value):
    if not value.startswith(PREFIX):return None
    if len(value)>len(PREFIX)+((MAX_BYTES+2)//3)*4:raise ValueError('Embedded photo exceeds 2 MB')
    data=base64.b64decode(value[len(PREFIX):],validate=True)
    if len(data)>MAX_BYTES or not data.startswith(b'\xff\xd8\xff') or not data.endswith(b'\xff\xd9'):
        raise ValueError('Invalid embedded JPEG photo')
    return data

def cached_photo(value):
    data=embedded_bytes(value)
    if data is None:return None
    # Process-private cache; names are content hashes, never user-supplied paths.
    path=pathlib.Path(_CACHE.name)/(hashlib.sha256(data).hexdigest()+'.jpg')
    if not path.exists():path.write_bytes(data)
    return path

_CACHE=tempfile.TemporaryDirectory(prefix='tti-photos-')

def choose_photo(parent):
    from PySide6.QtWidgets import QFileDialog
    from PySide6.QtGui import QImageReader
    from PySide6.QtCore import Qt,QSize,QBuffer,QIODevice
    path,_=QFileDialog.getOpenFileName(parent,'Choose a local photo','','Images (*.jpg *.jpeg *.png *.webp *.bmp)')
    if not path:return None
    reader=QImageReader(path); reader.setAutoTransform(True)
    size=reader.size()
    if not size.isValid() or size.width()*size.height()>80_000_000:raise ValueError('Invalid or oversized image')
    if size.width()>1200 or size.height()>1200:reader.setScaledSize(size.scaled(QSize(1200,1200),Qt.KeepAspectRatio))
    image=reader.read()
    if image.isNull():raise ValueError('Unable to read image: '+reader.errorString())
    buffer=QBuffer();buffer.open(QIODevice.WriteOnly)
    if not image.save(buffer,'JPEG',85):raise ValueError('Unable to encode image')
    result=PREFIX+base64.b64encode(bytes(buffer.data())).decode('ascii')
    embedded_bytes(result)
    return result
