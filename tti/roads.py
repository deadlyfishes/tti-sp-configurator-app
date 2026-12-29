"""Read-only RN4 preview. Keep a single terrain's compact segment tiles in memory."""
from heapq import heappush, heappop
from math import floor, inf
import os
from pathlib import Path
from struct import Struct

from tti.dcs_road_reader import open_roads, closest_on_segment, UnsupportedRoadFile

VERSION = 1
TILE = 1000
SEARCH = 500
# Relative to the tile corner, so floats retain sub-millimetre precision at DCS scales.
SEGMENT = Struct('<ffffB')
ALIASES = {'GermanyCW':'GermanyColdWar', 'SinaiMap':'Sinai',
           'MarianaIslandsWWII':'MarianasWWII', 'Normandy1944s':'Normandy'}


def installations():
    """Check only local installation locations. Never search a user's files recursively."""
    if os.name != 'nt':
        return
    import winreg
    import ctypes
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for name in ('DCS World', 'DCS World OpenBeta'):
            try:
                with winreg.OpenKey(hive, 'Software\\Eagle Dynamics\\'+name) as registry:
                    yield Path(winreg.QueryValueEx(registry, 'Path')[0])
            except OSError:
                pass
    for letter in 'CDEFGHIJKLMNOPQRSTUVWXYZ':
        drive = letter+':\\'
        if ctypes.windll.kernel32.GetDriveTypeW(drive) != 3:  # DRIVE_FIXED
            continue
        base = Path(drive)
        for name in ('DCS World', 'DCS World OpenBeta'):
            yield base/'Program Files'/'Eagle Dynamics'/name
            yield base/name
        for steam in ('SteamLibrary','Steam','Program Files (x86)/Steam'):
            yield base/steam/'steamapps/common/DCSWorld'


def road_file(terrain, folder=''):
    name = ALIASES.get(terrain, terrain)
    if not name or not name.isalnum():
        return None
    for base in ([Path(folder)] if folder else installations()):
        if not base.is_absolute() or str(base).startswith(('\\\\','//')):
            continue
        if base.name.casefold() in ('bin','bin-mt'):
            base = base.parent
        directory = base/'Mods'/'terrains'/name/'roads'
        if directory.is_dir():
            files = [f for f in directory.iterdir() if f.suffix.lower()=='.rn4' and f.is_file()]
            if len(files) == 1:
                return files[0]
            for f in files:
                if f.stem.casefold() in (name.casefold(),terrain.casefold()):
                    return f
    return None


def cache_key(path):
    stat = path.stat()
    return str(path.resolve()), stat.st_size, stat.st_mtime_ns, VERSION


def crossed_cells(a, b):
    """Traverse a segment in grid order, including intervening and negative cells."""
    x,y = a
    i,j = floor(x/TILE),floor(y/TILE)
    u,v = floor(b[0]/TILE),floor(b[1]/TILE)
    dx,dy = b[0]-x,b[1]-y
    sx,sy = (1 if dx>0 else -1),(1 if dy>0 else -1)
    tx = ((i+(sx>0))*TILE-x)/dx if dx else inf
    ty = ((j+(sy>0))*TILE-y)/dy if dy else inf
    yield i,j
    while (i,j)!=(u,v):
        if j==v or (i!=u and tx<=ty):
            i += sx
            tx += TILE/abs(dx)
        else:
            j += sy
            ty += TILE/abs(dy)
        yield i,j


def box_distance(point, key, size):
    x,y = point
    a,b = key[0]*size,key[1]*size
    return max(a-x,x-a-size,0)**2 + max(b-y,y-b-size,0)**2


class RoadIndex:
    def __init__(self):
        self.tiles = {}
        self.levels = []
        self.segments = 0

    def add(self, a, b, major=True):
        x,y = a
        xx,yy = b
        i,j = floor(x/TILE),floor(y/TILE)
        if i==floor(xx/TILE) and j==floor(yy/TILE):
            cells = ((i,j),)
        else:
            cells = crossed_cells(a,b)
        for key in cells:
            data = self.tiles.get(key)
            if data is None:
                data = self.tiles[key] = bytearray()
            ox,oy = key[0]*TILE,key[1]*TILE
            data.extend(SEGMENT.pack(x-ox,y-oy,xx-ox,yy-oy,major))
        self.segments += 1

    def finish(self, check=None):
        if not self.tiles:
            raise UnsupportedRoadFile('No candidate roads')
        # Ascend four cells at a time so even a point out at sea gets an exact
        # nearest candidate without a linear scan of the terrain.
        self.levels = [self.tiles]
        while len(self.levels[-1]) > 16:
            parents = {}
            for n, (i,j) in enumerate(self.levels[-1]):
                if check and n%4096==0:
                    check()
                parents.setdefault((i//4,j//4),[]).append((i,j))
            self.levels.append(parents)
        return self

    def nearest(self, point):
        pending = []
        closest, best = None, inf

        def push(keys, level):
            size = TILE * 4**level
            for key in keys:
                distance = box_distance(point,key,size)
                if distance < best:
                    heappush(pending,(distance,level,key))

        push(self.levels[-1], len(self.levels)-1)
        while pending:
            bound, level, key = heappop(pending)
            if bound >= best:
                break
            if level:
                push(self.levels[level][key], level-1)
                continue
            ox,oy = key[0]*TILE,key[1]*TILE
            local = point[0]-ox, point[1]-oy
            for x,y,xx,yy,_ in SEGMENT.iter_unpack(self.tiles[key]):
                q, dist = closest_on_segment(local,(x,y),(xx,yy))
                if dist < best:
                    closest, best = (q[0]+ox,q[1]+oy), dist
        return closest,best


def build(path, key, cancelled, progress):
    index = RoadIndex()
    previous = -1

    def check(offset=None):
        nonlocal previous
        if cancelled():
            raise InterruptedError('Cancelled')
        if offset is not None:
            percent = min(99, int(offset*100/key[1]))
            if percent > previous:
                previous = percent
                progress(percent)

    check()
    with open_roads(path, check) as network:
        for road in network.roads():
            major = not road.kind.lower().startswith(('track','secondary','link'))
            vertices = network.points(road)
            a = next(vertices)
            for b in vertices:
                index.add(a,b,major)
                a = b
    check()
    if cache_key(path) != key:
        raise UnsupportedRoadFile('Road file changed while indexing')
    return index.finish(check)
