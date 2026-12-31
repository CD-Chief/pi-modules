"""Distance fields by breadth-first search over walkable cells."""
import ctypes
import time
from array import array

from . import config as C
from . import native
from .ants import DX, DY, moves


_native = native.load()       # the search in C, or None
_queue = array("i")           # its work space, kept between searches


def bfs(world, sources, max_dist=C.NAV_MAX_DIST):
    """Distances to the sources, -1 where unreached.

    sources: (x, y, start) tuples. A source joins the search at level `start`.
    """
    if _native is not None:
        return c_bfs(_native, world, sources, max_dist)
    return py_bfs(world, sources, max_dist)


def _usable(world, sources, max_dist):
    """The sources on walkable cells, by level."""
    w, h, walk = C.GRID_W, C.GRID_H, world.walk
    return sorted((s for s in sources
                   if 0 <= s[0] < w and 0 <= s[1] < h and s[2] <= max_dist
                   and walk[s[1] * w + s[0]]), key=lambda s: s[2])


def c_bfs(fn, world, sources, max_dist):
    """bfs with the C function fn (bfs.c)."""
    w, h = C.GRID_W, C.GRID_H
    pending = _usable(world, sources, max_dist)
    n = len(pending)
    ints = ctypes.c_int32 * n
    dist = array("h", [-1]) * (w * h)
    if len(_queue) < w * h:
        _queue.extend([0] * (w * h - len(_queue)))

    def at(buf):
        return ctypes.byref(ctypes.c_char.from_buffer(buf))
    fn(at(world.walk), at(world.open), w, h, ints(*(s[1] * w + s[0] for s in pending)),
       ints(*(s[2] for s in pending)), n, max_dist, at(dist), at(_queue))
    return dist


def py_bfs(world, sources, max_dist=C.NAV_MAX_DIST):
    """bfs in plain Python, for machines without gcc."""
    w, h = C.GRID_W, C.GRID_H
    walk, op = world.walk, world.open
    dist = array("h", [-1]) * (w * h)
    pending = _usable(world, sources, max_dist)
    pi = 0
    front = []
    d = 0
    while True:
        while pi < len(pending) and pending[pi][2] <= d:
            x, y, _ = pending[pi]
            pi += 1
            i = y * w + x
            if dist[i] < 0:
                dist[i] = d
                front.append(i)
        if d >= max_dist or (not front and pi >= len(pending)):
            break
        nxt = []
        d1 = d + 1
        for i in front:
            y, x = divmod(i, w)
            for k in range(8):
                nx, ny = x + DX[k], y + DY[k]
                if nx < 0 or ny < 0 or nx >= w or ny >= h:
                    continue
                j = ny * w + nx
                if dist[j] >= 0 or not walk[j]:
                    continue
                if DX[k] and DY[k] and not (op[y * w + nx] or op[ny * w + x]):
                    continue
                dist[j] = d1
                nxt.append(j)
        front = nxt
        d = d1
    return dist


def arrived(world, dist, x, y):
    """On a source: reached, and no move leads to a lower distance."""
    w = C.GRID_W
    i = y * w + x
    here = dist[i]
    if here <= 0:
        return here == 0        # nothing is lower than a source
    for d in moves(world, x, y):
        if 0 <= dist[i + DY[d] * w + DX[d]] < here:
            return False
    return True


class Field:
    __slots__ = ("dist", "version", "built_at")

    def __init__(self, dist, version, built_at):
        self.dist = dist
        self.version = version
        self.built_at = built_at


class Nav:
    def __init__(self, world):
        self.world = world
        self.t = 0.0
        self.builds = 0
        self.ms = 0.0
        self.cache = {}

    def tick(self, dt):
        self.t += dt

    def field(self, key, sources_fn):
        f = self.cache.get(key)
        if f is not None and (f.version == self.world.version
                              or self.t - f.built_at < C.NAV_REBUILD_S):
            return f
        t0 = time.perf_counter()
        f = Field(bfs(self.world, sources_fn()), self.world.version, self.t)
        self.ms += (time.perf_counter() - t0) * 1000.0
        self.builds += 1
        self.cache.pop(key, None)
        self.cache[key] = f
        while len(self.cache) > C.NAV_CACHE:
            del self.cache[next(iter(self.cache))]
        return f
