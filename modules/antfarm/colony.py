"""The colony: the founding queen and, for checks, walking workers."""
import math

from . import config as C
from . import world as W
from .ants import Ant, surface_normal


def good_site(world, x, y):
    if not (20 <= x < C.GRID_W - 20):
        return False
    if y != world.surface[x] - 1:
        return False
    if world.material(x, y + 1) != W.GRASS or world.material(x, y + 2) != W.TOPSOIL:
        return False
    s = world.surface[x]
    return all(abs(world.surface[c] - s) <= 1 for c in range(x - 3, x + 4))


class Queen(Ant):
    __slots__ = ("phase", "fx", "fy", "sx", "sy", "lx", "ly", "side", "winged",
                 "wing_frame", "timer", "extra", "delay", "t", "site", "shed_at")

    @classmethod
    def arrive(cls, world, rng):
        side = rng.choice((1, -1))
        sx = -14 if side > 0 else C.GRID_W + 13
        sy = rng.uniform(*C.QUEEN_FLY_Y)
        lx = rng.randint(C.QUEEN_LAND_MARGIN, C.GRID_W - 1 - C.QUEEN_LAND_MARGIN)
        ly = world.surface[lx] - 1
        q = cls("queen", sx, round(sy), 0 if side > 0 else 4, C.QUEEN_SPEED, rng)
        q.phase = "flying"
        q.fx = float(sx)
        q.fy = sy
        q.sx, q.sy = sx, sy
        q.lx, q.ly = lx, ly
        q.side = side
        q.winged = True
        q.wing_frame = 0
        q.timer = 0.0
        q.extra = 0.0
        q.delay = rng.uniform(*C.QUEEN_ENTER_DELAY_S)
        q.t = 0.0
        q.site = None
        q.shed_at = None
        q.normal = (0, -1)
        q.pause = 0.0
        return q

    def _snap(self):
        return (self.x, self.y, self.dir, self.frame, self.wing_frame, self.winged)

    def update(self, dt, world, rng):
        before = self._snap()
        getattr(self, "_" + self.phase)(dt, world, rng)
        return self._snap() != before

    def _flying(self, dt, world, rng):
        if self.delay > 0:
            self.delay -= dt
            return
        self.fx += self.side * C.QUEEN_FLY_SPEED * dt
        self.t += dt
        span = abs(self.lx - self.sx)
        prog = min(1.0, abs(self.fx - self.sx) / span)
        y = self.sy + (self.ly - self.sy) * prog
        surf = world.surface
        if abs(self.fx - self.lx) > C.QUEEN_FINAL_CELLS:
            c = round(self.fx)
            cols = [surf[i] for i in range(c - 6, c + 7) if 0 <= i < C.GRID_W]
            lo = min(cols) if cols else C.GRID_H
            bob = round(math.sin(2 * math.pi * self.t / C.QUEEN_BOB_PERIOD_S))
            y = min(y, lo - C.QUEEN_CLEARANCE) + bob
        else:
            col = round(self.fx)
            if 0 <= col < C.GRID_W:
                y = min(y, surf[col] - 1)
        self.x, self.y = round(self.fx), round(y)
        self.wing_frame = int(self.t / C.WING_FLAP_S) % 2
        if (self.fx - self.lx) * self.side >= 0:
            self.x, self.y = self.lx, self.ly
            self.phase = "landed"
            self.timer = rng.uniform(*C.QUEEN_LANDED_S)
            self.wing_frame = 0

    def _landed(self, dt, world, rng):
        self.timer -= dt
        if self.timer <= 0:
            self.phase = "shedding"
            self.timer = rng.uniform(*C.QUEEN_SHED_S)
            self.t = 1.5

    def _shedding(self, dt, world, rng):
        self.t -= dt
        if self.t <= 0:
            self.side = -self.side
            self.dir = 0 if self.side > 0 else 4
            self.t = rng.uniform(*C.QUEEN_GROOM_TURN_S)
        self.timer -= dt
        if self.timer <= 0:
            self.shed_at = (self.x, self.y)
            self.winged = False
            self.phase = "searching"
            self.timer = rng.uniform(*C.QUEEN_SEARCH_S)
            self.extra = C.QUEEN_SEARCH_EXTRA_S
            self.heading = self.dir
            self.pause = 1.0
            self.frame = 0
            self.normal = surface_normal(world, self.x, self.y)

    def _searching(self, dt, world, rng):
        Ant.update(self, dt, world, rng)
        self.timer -= dt
        if self.timer <= 0:
            if good_site(world, self.x, self.y) or self.extra <= 0:
                self.phase = "chosen"
                self.site = (self.x, self.y)
                self.pause = 0
                self.frame = 0
            else:
                self.extra -= dt

    def _chosen(self, dt, world, rng):
        pass


class Colony:
    def __init__(self, world, rng, test_workers=0):
        self.world = world
        self.rng = rng
        self.queen = Queen.arrive(world, rng)
        self.workers = []
        for _ in range(min(test_workers, C.MAX_TEST_WORKERS)):
            x = rng.randrange(10, C.GRID_W - 10)
            self.workers.append(Ant("worker", x, world.surface[x] - 1, rng.choice((0, 4)),
                                    C.WORKER_SPEED, rng, world))
        self.items = []
        self.version = 0

    def update(self, dt):
        w, rng = self.world, self.rng
        changed = self.queen.update(dt, w, rng)
        for a in self.workers:
            if a.update(dt, w, rng):
                changed = True
        q = self.queen
        if q.shed_at is not None:
            self.items.append({"kind": "wings", "x": q.shed_at[0], "y": q.shed_at[1]})
            q.shed_at = None
            changed = True
        if changed:
            self.version += 1

    def stats(self):
        q = self.queen
        walking = sum(1 for a in self.workers if a.walking)
        if (q.phase == "flying" and q.delay <= 0) or (q.phase == "searching" and q.walking):
            walking += 1
        return {"ants": 1 + len(self.workers), "walking": walking,
                "queen": q.phase, "items": len(self.items)}
