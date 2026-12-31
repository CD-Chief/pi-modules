"""The queen's founding nest: shaft, chamber and plug, planned once."""
from . import config as C
from . import world as W
from .ants import walkable


class Nest:
    def __init__(self):
        self.x0 = self.x1 = 0
        self.side = 1
        self.back = 0
        self.base = 0
        self.ctop = 0
        self.shaft = []
        self.chamber = []
        self.plug = []
        self.floor = []
        self.todo = []
        self.plug_below = 0
        self.ground = []
        self.keep = (0, 0)
        self.shift = 0
        self.dug = 0
        self.opened = False
        self.rooms = []           # new chambers (rooms.py sites)
        self.work = []            # cells left to dig for the room being dug
        self.home = 0             # the queen's pile: 0 the founding chamber, i the room rooms[i - 1]
        self.home_to = None       # the pile she is walking to, or None
        self.exits = []           # extra entrances (mouths.record dicts)
        self.spurs = []           # dead-end side passages (rooms.plan_spur dicts and dead-end climbs)

    def in_keep(self, x):
        """True for a column of the founding keep, of any exit's keep (planned or open) or of
        the beetle's burrow."""
        if self.keep[0] <= x <= self.keep[1]:
            return True
        b = self.burrow()
        if b is not None and b["keep"][0] <= x <= b["keep"][1]:
            return True
        for e in self.exits:
            if e["keep"][0] <= x <= e["keep"][1]:
                return True
        return False

    def burrow(self):
        """The beetle's burrow record in spurs, or None."""
        for sp in self.spurs:
            if sp.get("beetle"):
                return sp
        return None

    def open_exits(self):
        return [e for e in self.exits if e.get("done")]

    def near_entrance(self, x):
        """(x0, x1) of the founding shaft or the open exit whose columns are nearest x."""
        best, bd = (self.x0, self.x1), self._gap(x, self.x0, self.x1)
        for e in self.open_exits():
            d = self._gap(x, e["x0"], e["x1"])
            if d < bd:
                best, bd = (e["x0"], e["x1"]), d
        return best

    @staticmethod
    def _gap(x, x0, x1):
        return x0 - x if x < x0 else (x - x1 if x > x1 else 0)


def _cut(i, j):
    k = C.CHAMBER_W - 1 - i
    return ((j == 0 and k <= 3) or (j == 1 and k <= 1) or (j == 2 and k == 0)
            or (j == C.CHAMBER_H - 1 and k == 0))


def _slant(depth):
    """Sideways cells of the shaft `depth` rows below its base: one step
    every SHAFT_SLANT rows, none above the base or when SHAFT_SLANT is 0."""
    if C.SHAFT_SLANT <= 0 or depth < 0:
        return 0
    return depth // C.SHAFT_SLANT


def _layout(world, sx, off, s):
    n = Nest()
    surf = world.surface
    n.x0 = sx - 2 + off
    n.x1 = n.x0 + C.SHAFT_W - 1
    n.side = s
    n.back = n.x0 if s > 0 else n.x1
    n.shift = off
    cols = range(n.x0, n.x1 + 1)
    n.base = max(surf[c] for c in cols)
    n.ctop = n.base + C.SHAFT_DEPTH
    top = min(surf[c] for c in cols)
    for row in range(top, n.ctop):
        d = _slant(row - n.base) * s
        for i in range(C.SHAFT_W):
            c = n.back + s * i + d
            if surf[c] <= row:
                n.shaft.append((c, row))
    cback = n.back + _slant(C.SHAFT_DEPTH - 1) * s
    for j in range(C.CHAMBER_H):
        for i in range(C.CHAMBER_W):
            if not _cut(i, j):
                n.chamber.append((cback + s * i, n.ctop + j))
    n.plug = [(x, y) for x, y in n.shaft
              if n.x0 <= x <= n.x1 and y < surf[x] + C.PLUG_ROWS]
    n.plug_below = max(y for _, y in n.plug) + 1
    n.floor = [(x, y) for x, y in n.chamber if y == n.ctop + C.CHAMBER_H - 1]
    n.todo = n.shaft + n.chamber
    n.ground = list(surf)
    n.keep = (n.x0 - C.KEEP_CLEAR, n.x1 + C.KEEP_CLEAR)
    return n


def _columns(n):
    cols = [c for c, _ in n.chamber] + [c for c, _ in n.shaft] + [n.x0, n.x1]
    return min(cols), max(cols)


def _has_stone(world, n):
    return any(world.material(x, y) == W.STONE for x, y in n.todo)


def plan_nest(world, site, rng):
    sx = site[0]
    s0 = rng.choice((1, -1))
    first = None
    lo, hi = C.NEST_MARGIN, C.GRID_W - 1 - C.NEST_MARGIN
    for off in C.NEST_SHIFTS:
        for s in (s0, -s0):
            if not (lo <= sx - 2 + off and sx - 2 + off + C.SHAFT_W - 1 <= hi):
                continue
            n = _layout(world, sx, off, s)
            cmin, cmax = _columns(n)
            if cmin < lo or cmax > hi:
                continue
            if first is None:
                first = n
            if not _has_stone(world, n):
                return n
    if first is None:
        first = _layout(world, sx, 0, s0)
    first.shaft = [c for c in first.shaft if world.material(*c) != W.STONE]
    first.chamber = [c for c in first.chamber if world.material(*c) != W.STONE]
    first.plug = [c for c in first.plug if c in set(first.shaft)]
    first.floor = [c for c in first.floor if c in set(first.chamber)]
    first.todo = first.shaft + first.chamber
    return first


def diggable(world, x, y):
    return world.material(x, y) in W.DIGGABLE


def next_cell(world, nest):
    todo = nest.todo
    while todo and not diggable(world, *todo[0]):
        del todo[0]
    for c in todo:
        x, y = c
        if not diggable(world, x, y):
            continue
        if (world.is_open(x - 1, y) or world.is_open(x + 1, y)
                or world.is_open(x, y - 1) or world.is_open(x, y + 1)):
            return c
    return None


def stand_cells(world, x, y, min_y=-1):
    out = []
    r = C.QUEEN_REACH
    for sy in range(max(0, y - r), min(C.GRID_H, y + r + 1)):
        if sy < min_y:
            continue
        for sx in range(max(0, x - r), min(C.GRID_W, x + r + 1)):
            if (sx, sy) == (x, y) or not walkable(world, sx, sy):
                continue
            out.append((sx, sy, max(abs(sx - x), abs(sy - y)) - 1))
    return out


def next_plug(world, nest, cells=None):
    """The deepest still-solid plug cell with an open side, or None. `cells` defaults to
    the founding plug."""
    best = None
    for x, y in (nest.plug if cells is None else cells):
        if not diggable(world, x, y):
            continue
        if not (world.is_open(x - 1, y) or world.is_open(x + 1, y)
                or world.is_open(x, y - 1) or world.is_open(x, y + 1)):
            continue
        if best is None or y > best[1]:
            best = (x, y)
    return best


def plug_open_column(world, nest):
    """True when some shaft column has none of its plug cells solid."""
    for x in range(nest.x0, nest.x1 + 1):
        cells = [c for c in nest.plug if c[0] == x]
        if cells and not any(world.is_solid(*c) for c in cells):
            return True
    return False


def fall(world, x, y):
    """The cell an item comes to rest in: down while the cell below is open."""
    while y + 1 < C.GRID_H and world.is_open(x, y + 1):
        y += 1
    return x, y
