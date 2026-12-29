"""Experimental read-only reader for local DCS landscape4 RN4 v5 road geometry.

Adapted from the supplied TTI Convoy Map handoff. No terrain data is included. This inferred
layout can change. Treat missing, unrecognized and damaged files as unavailable.
"""
from collections import Counter
from contextlib import contextmanager
from math import isfinite
from mmap import mmap, ACCESS_READ
from pathlib import Path
from struct import Struct
from typing import NamedTuple

_U32 = Struct("<I")
_LINK = Struct("<4I")
_LINE = Struct("<IBBIII")
_VERTEX = Struct("<ddd")
_KIND = b"landscape4::lRoadNetwork"


class UnsupportedRoadFile(ValueError):
    pass


class Road(NamedTuple):
    kind: str
    offset: int
    count: int
    properties: tuple


def is_candidate(kind):
    # A conservative visual filter. A class flag alone can include rail or
    # paint. Review the class catalogue on new maps before relying on it.
    name = kind.lower()
    return not (name in {"rw", "motorway_line", "stand_border", "stopline"} or
                name.startswith(("vpp_", "taxiway")) or
                any(tag in name for tag in ("rail", "tram", "sidewalk", "monorail")))


@contextmanager
def open_roads(path, check=None):
    with Path(path).open("rb") as fh:
        with mmap(fh.fileno(), 0, access=ACCESS_READ) as data:
            yield Network(data, check)


class Network:
    """Use only inside open_roads(). Record offsets refer to that file version."""
    def _need(self, pos, size):
        if pos < 0 or size < 0 or pos + size > len(self.data):
            raise UnsupportedRoadFile("Truncated road data")

    def _u32(self, pos):
        self._need(pos, 4)
        return _U32.unpack_from(self.data, pos)[0]

    def _text(self, pos):
        n = self._u32(pos)
        if n > 65536:
            raise UnsupportedRoadFile("Unsupported road string length")
        pos += 4
        self._need(pos, n)
        return self.data[pos:pos+n].decode("utf8", errors="replace"), pos+n

    def __init__(self, data, check=None):
        self.data = data
        self.check = check
        if (self._u32(0) != 2 or self._u32(32) != len(_KIND) or
                data[36:60] != _KIND or self._u32(60) != 5):
            raise UnsupportedRoadFile("Expected landscape4 road network v5")
        types = self._u32(64)
        if not 1 <= types <= 256:
            raise UnsupportedRoadFile("Unexpected class count")
        self.classes = []
        p = 68
        for _ in range(types):
            name, p = self._text(p)
            self.classes.append(name)
        links = self._u32(p)
        p += 4
        self._need(p, links * _LINK.size)
        for index in range(links):
            if self.check and index % 2048 == 0:
                self.check(p)
            self._need(p, _LINK.size)
            v, _, _, n = _LINK.unpack_from(data, p)
            if v != 1:
                raise UnsupportedRoadFile("Unsupported junction record")
            p += _LINK.size + n * 8
        self.count = self._u32(p)
        self.start = p + 4
        self._need(self.start, self.count * _LINE.size)

    def roads(self):
        """Stream eligible records, skipping railway and airfield markings."""
        p = self.start
        for index in range(self.count):
            if self.check and index % 1024 == 0:
                self.check(p)
            self._need(p, _LINE.size)
            ver, flag, code, _, _, pairs = _LINE.unpack_from(self.data, p)
            if ver != 6 or code >= len(self.classes) or pairs > 1024:
                raise UnsupportedRoadFile("Unsupported polyline record")
            kind = self.classes[code]
            p += _LINE.size
            properties = []
            for _ in range(pairs):
                key, p = self._text(p)
                value, p = self._text(p)
                properties.append((key, value))
            n = self._u32(p)
            first = p + 4
            # v6 has a double-precision XYZ array followed by per-point /
            # per-segment attributes. Verify the following count before skipping.
            if n < 2 or self._u32(first + n*_VERTEX.size) != n:
                raise UnsupportedRoadFile("Unknown road vertex layout")
            p = first + 145*n - 192
            self._need(p, 0)
            if flag == 2 and is_candidate(kind):
                yield Road(kind, first, n, tuple(properties))

    def points(self, road):
        """Yield (mission x, mission y) = (world x, world z) in metres."""
        self._need(road.offset, road.count * _VERTEX.size)
        for i in range(road.count):
            if self.check and i and i % 4096 == 0:
                self.check(road.offset + i*_VERTEX.size)
            x, _, z = _VERTEX.unpack_from(self.data, road.offset + i*_VERTEX.size)
            if not (isfinite(x) and isfinite(z) and abs(x)<=5000000 and abs(z)<=5000000):
                raise UnsupportedRoadFile("Non-finite coordinate")
            yield x, z


def closest_on_segment(point, a, b):
    """Return projected point and squared distance. Use on nearby segments."""
    x, y = point
    dx, dy = b[0]-a[0], b[1]-a[1]
    d = dx*dx + dy*dy
    u = max(0.0, min(1.0, ((x-a[0])*dx + (y-a[1])*dy)/d)) if d else 0.0
    q = a[0]+dx*u, a[1]+dy*u
    return q, (x-q[0])**2 + (y-q[1])**2


if __name__ == "__main__":
    from argparse import ArgumentParser
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="Single .rn4 or DCS Mods/terrains folder")
    arg = parser.parse_args()
    files = sorted(arg.path.glob("*/roads/*.rn4")) if arg.path.is_dir() else [arg.path]
    if not files:
        parser.error("No installed RN4 files found")
    failed = False
    for path in files:
        try:
            with open_roads(path) as network:
                counts = Counter(r.kind for r in network.roads())
                print(path.stem, "records", network.count, "display candidates", sum(counts.values()))
        except (OSError, ValueError, OverflowError) as exc:
            print(path.name, "unavailable", exc)
            failed = True
    raise SystemExit(int(failed))
