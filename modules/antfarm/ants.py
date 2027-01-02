"""Ant entity: stop-start walking over dug cells and open cells that touch solid."""
import math

from . import config as C

# Directions: E, SE, S, SW, W, NW, N, NE (screen y down).
DX = (1, 1, 0, -1, -1, -1, 0, 1)
DY = (0, 1, 1, 1, 0, -1, -1, -1)


def _open(world, x, y):
    return 0 <= x < C.GRID_W and 0 <= y < C.GRID_H and world.open[y * C.GRID_W + x] == 1


POSE_FLIPS = [0]    # steps whose normal changed and changed back next step (all colonies)


def _solid(world, x, y):
    return 0 <= x < C.GRID_W and 0 <= y < C.GRID_H and world.open[y * C.GRID_W + x] == 0


def walkable(world, x, y):
    """Dug, or open with solid on any side (cached in world.walk)."""
    return 0 <= x < C.GRID_W and 0 <= y < C.GRID_H and world.walk[y * C.GRID_W + x] == 1


# The directions of each set of them (bit d for direction d).
MOVES = tuple(tuple(d for d in range(8) if m >> d & 1) for m in range(256))


def moves(world, x, y):
    """Directions whose target is walkable; a diagonal needs one open side cell. (x, y) is
    in the grid. Kept per cell in world.move_mask until a cell within 2 changes."""
    i = y * C.GRID_W + x
    m = world.move_mask[i]
    if m < 0:
        m = world.move_mask[i] = find_moves(world, x, y)
    return MOVES[m]


def find_moves(world, x, y):
    """The set of moves at (x, y), worked out from the cells."""
    m = 0
    for d in range(8):
        nx, ny = x + DX[d], y + DY[d]
        if not walkable(world, nx, ny):
            continue
        if DX[d] and DY[d] and not (_open(world, nx, y) or _open(world, x, ny)):
            continue
        m |= 1 << d
    return m


def _low_step(world, x, y, sx):
    """The solid at (sx, y) is the top of a step no taller than STEP_MAX: open above
    it, and a floor at most STEP_MAX rows below (x, y) with open cells between."""
    if _solid(world, sx, y - 1):
        return False
    for k in range(2, C.STEP_MAX + 1):
        if _solid(world, x, y + k):
            return True
    return False


def surface_normal(world, x, y):
    if 0 <= x < C.GRID_W and -1 <= y < C.GRID_H - 1 and not world.open[(y + 1) * C.GRID_W + x]:
        return (0, -1)
    if _solid(world, x - 1, y):
        return (0, -1) if _low_step(world, x, y, x - 1) else (1, 0)
    if _solid(world, x + 1, y):
        return (0, -1) if _low_step(world, x, y, x + 1) else (-1, 0)
    if _solid(world, x, y - 1):
        return (0, 1)
    return (0, 0)


def _weight(world, x, y, d, base):
    """Turn weight, times SURFACE_PREF when the target touches solid."""
    if C.SURFACE_PREF == 1.0:
        return base
    nx, ny = x + DX[d], y + DY[d]
    if (_solid(world, nx, ny + 1) or _solid(world, nx - 1, ny)
            or _solid(world, nx + 1, ny) or _solid(world, nx, ny - 1)):
        return base * C.SURFACE_PREF
    return base


def turn(a, b):
    d = abs(a - b) % 8
    return min(d, 8 - d)


TURNS = tuple(tuple(turn(a, b) for b in range(8)) for a in range(8))


def quantise(dx, dy):
    if dx == 0 and dy == 0:
        return None
    return int(round(math.atan2(dy, dx) / (math.pi / 4))) % 8


_FACES = {}     # drawn direction after the last few steps: at most 8 ** DIR_HISTORY and shorter


def facing(hist):
    """The direction of the steps in hist together, None when they cancel out."""
    key = tuple(hist)
    if key not in _FACES:
        _FACES[key] = quantise(sum(DX[i] for i in key), sum(DY[i] for i in key))
    return _FACES[key]


class Ant:
    __slots__ = ("kind", "x", "y", "heading", "dir", "frame", "normal", "speed",
                 "acc", "pause", "bout", "hist", "hface", "vface", "age", "small",
                 "task", "timer", "target", "carrying", "role", "role_t",
                 "hunger", "life_d", "held", "room", "liberty", "trail_t", "trail_wait", "prev_n",
                 "reach", "side", "crop", "share_t", "share_food", "asks", "far", "prey_left", "keen",
                 "climb", "perch", "climb_to", "climb_t", "emerge", "stand", "whom",
                 "thirst", "sip", "over", "load", "pot")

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
        self.hface = 1 if DX[heading] >= 0 else -1   # last horizontal and vertical facing
        self.vface = -1                                # (drawing only, not saved)
        self.normal = surface_normal(world, x, y) if world is not None else (0, -1)
        self.prev_n = self.normal
        self.age = 0.0          # sim seconds since coming out (0 for test workers)
        self.small = False      # a nanitic
        self.task = ""
        self.timer = 0.0
        self.target = None
        self.stand = None       # its own cell round the brood while feeding or tending
        self.over = None        # cells [x, y] still to walk across an entrance (crossing.py)
        self.carrying = None    # None, an int spoil shade, "prey", "crop" or refuse
        self.load = None        # the piece of seed or prey it carries (store.py)
        self.pot = None         # honeydew in a honeypot's belly; None: not a honeypot (honeypot.py)
        self.role = "test"      # test, idle, nurse, dig, forage, clean
        self.role_t = 0.0       # sim s until the next re-pick
        self.hunger = 0.0       # 0 fed to 1 starved (born workers)
        self.life_d = 0.0       # lifespan in colony days (0 for test workers)
        self.held = None        # a carried pupa (brood dict)
        self.room = 0           # the chamber it rests in (0 founding, i rooms[i - 1])
        self.whom = 0           # the queen it works for: 0 the founding one, else an extra queen's room
        self.liberty = 0.0      # 0 to PHER_LIBERTY_MAX: how readily it ignores a trail
        self.trail_t = 0.0      # sim s since it took its load
        self.trail_wait = 0.0   # sim s before it may choose to follow again
        self.reach = 0.0        # farthest cells from the entrance this foraging trip (phase 9 fix 1)
        self.far = 0.0          # scout: cells out before it takes food; 0 means not a scout (phase 9 fix 2)
        self.side = 0           # +1 or -1: the side of the entrance it forages (0 unset)
        self.crop = 0.0         # food units of honeydew in its crop (phase 9)
        self.emerge = 0.0       # sim s left standing still after hatching
        self.share_t = 0.0      # sim s left standing still in a share or an ask
        self.share_food = False  # the share passes food (False: an empty ask)
        self.thirst = 0.0       # 0 to 1: wants water (phase 17 block 1)
        self.sip = 0.0          # sim s left standing still to drink
        self.asks = 0           # nestmates it may still ask on this trip to eat
        self.keen = False       # a keen digger: takes up digging far more readily (phase 10 block 5)
        self.climb = 0.0        # frame px up its stem (0 on the ground, phase 11 block 2)
        self.perch = -1         # stem index while climbing; the column rolled while searching
        self.climb_to = 0.0     # height it goes to; 0 coming down
        self.climb_t = 0.0      # sim s left waiting at the top or milking (the trip timer stays in timer)
        self.prey_left = 0.0    # food left in a carried prey bit while it is fed to larvae (phase 9 block 3)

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

    def seek(self, dt, world, rng, dist, speed):
        """Walk down a distance field. True when x, y, dir or frame changed."""
        if self.pause > 0:
            self.pause -= dt
            if self.pause <= 0:
                self.pause = 0
                self.bout = rng.expovariate(1 / C.TASK_BOUT_S)
            return False
        self.bout -= dt
        if self.bout <= 0:
            self.pause = rng.uniform(*C.TASK_PAUSE_S)
            changed = self.frame != 0
            self.frame = 0
            self.acc = 0.0
            return changed
        self.acc += speed * dt
        changed = False
        w = C.GRID_W
        while self.acc >= 1.0 and self.pause <= 0:
            self.acc -= 1.0
            at = self.y * w + self.x
            here = dist[at]
            allm = moves(world, self.x, self.y)
            lower = [d for d in allm if 0 <= dist[at + DY[d] * w + DX[d]] < here] \
                if here > 0 else ()
            if here >= 0 and not lower:     # nav.arrived
                self.acc = 0.0
                if self.frame != 0:
                    self.frame = 0
                    changed = True
                break
            use = lower or allm
            if not use:
                if self._dead_end():
                    changed = True
                continue
            cands, total = self._weigh(world, use)
            self._take(world, self._pick(cands, total, rng))
            changed = True
        return changed

    def walk_to(self, dt, world, rng, tx, ty, speed):
        """Greedy walk to (tx, ty) with seek's stop-start bouts: each step lowers the
        Chebyshev distance, weighted by turn. None when there or no step gets closer;
        else True when x, y, dir or frame changed."""
        if self.pause > 0:
            self.pause -= dt
            if self.pause <= 0:
                self.pause = 0
                self.bout = rng.expovariate(1 / C.TASK_BOUT_S)
            return False
        self.bout -= dt
        if self.bout <= 0:
            self.pause = rng.uniform(*C.TASK_PAUSE_S)
            changed = self.frame != 0
            self.frame = 0
            self.acc = 0.0
            return changed
        self.acc += speed * dt
        changed = False
        while self.acc >= 1.0 and self.pause <= 0:
            self.acc -= 1.0
            here = max(abs(tx - self.x), abs(ty - self.y))
            if here == 0:
                return None
            rx, ry = tx - self.x, ty - self.y
            use = [d for d in moves(world, self.x, self.y)
                   if abs(rx - DX[d]) < here and abs(ry - DY[d]) < here]
            if not use:
                return None
            cands, total = self._weigh(world, use)
            self._take(world, self._pick(cands, total, rng))
            changed = True
        return changed

    def follow(self, dt, world, rng, grid):
        """Walk up a trail grid with seek's stop-start bouts: one cell a step, no reversal,
        weighted by turn and strength squared. None when no cell ahead or under it holds
        PHER_SENSE (lost); else True when x, y, dir or frame changed."""
        if self.pause > 0:
            self.pause -= dt
            if self.pause <= 0:
                self.pause = 0
                self.bout = rng.expovariate(1 / C.TASK_BOUT_S)
            return False
        self.bout -= dt
        if self.bout <= 0:
            self.pause = rng.uniform(*C.TASK_PAUSE_S)
            changed = self.frame != 0
            self.frame = 0
            self.acc = 0.0
            return changed
        self.acc += self.speed * dt
        changed = False
        while self.acc >= 1.0 and self.pause <= 0:
            self.acc -= 1.0
            total = 0.0
            cands = []
            row = TURNS[self.heading]
            for d in moves(world, self.x, self.y):
                t = row[d]
                if t > 2:
                    continue
                v = float(grid[self.y + DY[d], self.x + DX[d]])
                if v < C.PHER_SENSE:
                    continue
                total += C.TURN_WEIGHTS[t] * v * v
                cands.append((total, d))
            if not cands:
                if grid[self.y, self.x] < C.PHER_SENSE:
                    return None
                # At the strong end, or a bend: turn round in place and try again later.
                if self._dead_end():
                    changed = True
                continue
            self._take(world, self._pick(cands, total, rng))
            changed = True
        return changed

    def _step(self, world, rng):
        cands, total = self._weigh(world, moves(world, self.x, self.y))
        if not cands:
            return self._dead_end()
        return self._take(world, self._pick(cands, total, rng))

    def _weigh(self, world, dirs):
        """([(running total, direction)], total) of the turn weights of dirs, for _pick."""
        row, weights, plain = TURNS[self.heading], C.TURN_WEIGHTS, C.SURFACE_PREF == 1.0
        cands = []
        total = 0.0
        for d in dirs:
            k = weights[row[d]]
            total += k if plain else _weight(world, self.x, self.y, d, k)
            cands.append((total, d))
        return cands, total

    @staticmethod
    def _pick(cands, total, rng):
        r = rng.random() * total
        d = cands[-1][1]
        for run, cd in cands:
            if r < run:
                d = cd
                break
        return d

    def _dead_end(self):
        self.heading = (self.heading + 4) % 8
        self.pause = C.DEAD_END_PAUSE_S
        changed = self.frame != 0
        self.frame = 0
        self.acc = 0.0
        return changed

    def _take(self, world, d):
        """Step in direction d: position, heading, frame, history, drawn direction, normal."""
        self.x, self.y = self.x + DX[d], self.y + DY[d]
        self.heading = d
        self.frame ^= 1
        self.hist.append(d)
        if len(self.hist) > C.DIR_HISTORY:
            del self.hist[0]
        q = facing(self.hist)
        if q is not None:
            self.dir = q
        n = surface_normal(world, self.x, self.y)
        if n != self.normal and n == self.prev_n:
            POSE_FLIPS[0] += 1
        self.prev_n, self.normal = self.normal, n
        return True
