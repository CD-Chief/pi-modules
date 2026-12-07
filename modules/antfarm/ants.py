"""Ant entity: stop-start walking over open cells that touch ground or a wall."""
import math

from . import config as C

# Directions: E, SE, S, SW, W, NW, N, NE (screen y down).
DX = (1, 1, 0, -1, -1, -1, 0, 1)
DY = (0, 1, 1, 1, 0, -1, -1, -1)


def _open(world, x, y):
    return 0 <= x < C.GRID_W and 0 <= y < C.GRID_H and world.open[y * C.GRID_W + x] == 1


def _solid(world, x, y):
    return 0 <= x < C.GRID_W and 0 <= y < C.GRID_H and world.open[y * C.GRID_W + x] == 0


def walkable(world, x, y):
    """Open, with solid below, left or right. Ceilings alone do not count."""
    return (_open(world, x, y)
            and (_solid(world, x, y + 1) or _solid(world, x - 1, y) or _solid(world, x + 1, y)))


def surface_normal(world, x, y):
    if _solid(world, x, y + 1):
        return (0, -1)
    if _solid(world, x - 1, y):
        return (1, 0)
    if _solid(world, x + 1, y):
        return (-1, 0)
    return (0, 0)


def turn(a, b):
    d = abs(a - b) % 8
    return min(d, 8 - d)


def quantise(dx, dy):
    if dx == 0 and dy == 0:
        return None
    return int(round(math.atan2(dy, dx) / (math.pi / 4))) % 8


class Ant:
    __slots__ = ("kind", "x", "y", "heading", "dir", "frame", "normal", "speed",
                 "acc", "pause", "bout", "hist")

    def __init__(self, kind, x, y, heading, base_speed, rng, world=None):
        self.kind = kind
        self.x = x
        self.y = y
        self.heading = heading
        self.dir = heading
        self.frame = 0
        self.speed = base_speed * rng.uniform(1 - C.SPEED_JITTER, 1 + C.SPEED_JITTER)
        self.acc = 0.0
        self.pause = rng.uniform(0, C.PAUSE_S[1])
        self.bout = 0.0
        self.hist = []
        self.normal = surface_normal(world, x, y) if world is not None else (0, -1)

    @property
    def walking(self):
        return self.pause <= 0

    def update(self, dt, world, rng):
        """True when x, y, dir or frame changed."""
        if self.pause > 0:
            self.pause -= dt
            if self.pause <= 0:
                self.pause = 0
                self.bout = rng.expovariate(1 / C.WALK_BOUT_S)
            return False
        self.bout -= dt
        if self.bout <= 0:
            self.pause = rng.uniform(*C.PAUSE_S)
            changed = self.frame != 0
            self.frame = 0
            self.acc = 0.0
            return changed
        self.acc += self.speed * dt
        changed = False
        while self.acc >= 1.0 and self.pause <= 0:
            self.acc -= 1.0
            if self._step(world, rng):
                changed = True
        return changed

    def _step(self, world, rng):
        x, y, h = self.x, self.y, self.heading
        cands = []
        total = 0.0
        for d in range(8):
            nx, ny = x + DX[d], y + DY[d]
            if not walkable(world, nx, ny):
                continue
            if DX[d] and DY[d] and not (_open(world, x + DX[d], y) or _open(world, x, y + DY[d])):
                continue
            total += C.TURN_WEIGHTS[turn(h, d)]
            cands.append((total, d))
        if not cands:
            self.heading = (h + 4) % 8
            self.pause = C.DEAD_END_PAUSE_S
            changed = self.frame != 0
            self.frame = 0
            self.acc = 0.0
            return changed
        r = rng.random() * total
        d = cands[-1][1]
        for run, cd in cands:
            if r < run:
                d = cd
                break
        self.x, self.y = x + DX[d], y + DY[d]
        self.heading = d
        self.frame ^= 1
        self.hist.append(d)
        if len(self.hist) > C.DIR_HISTORY:
            del self.hist[0]
        q = quantise(sum(DX[i] for i in self.hist), sum(DY[i] for i in self.hist))
        if q is not None:
            self.dir = q
        self.normal = surface_normal(world, self.x, self.y)
        return True
