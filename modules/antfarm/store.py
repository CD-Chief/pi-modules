"""The food store: pieces of seed and prey lying in the food rooms (no pygame here).

A piece is {"kind", "look", "left", "room", "x"}: look seeds its shape, left is the food in
it, room the pile index (0 the founding chamber) and x the px column it was dropped at. Its
row is worked out: the pieces of a room are dropped in list order, like sand.
"""
import functools
import math
import random
import zlib

from . import config as C
from . import rooms as RM

LOOKS = 65536
# Whole size in px of a bit of each prey, before it is torn unevenly.
BITS = {"caterpillar": (7, 6), "worm": (7, 4), "grub": (6, 5), "insect": (5, 5)}
KINDS = ("seed",) + tuple(BITS)
PROBE = (4, 3)
SEED = (".hSS", "sSSs")


@functools.lru_cache(maxsize=1024)
def shape(kind, look):
    """Px rows of a whole piece, a letter a pixel: t skin, b body, o dark last row, f the pale
    cut, m a light spot, k a leg, "." empty. A seed has the letters of its own sprite."""
    if kind == "seed":
        return SEED
    r = random.Random(look)
    w0, h0 = BITS[kind]
    w = max(2, round(w0 * r.uniform(0.5, 1.2)))
    h = max(2, round(h0 * r.uniform(0.55, 1.05)))
    both = r.random() < 1 / 7
    slant = r.choice((-1, 0, 0, 1)) if w > 4 else 0
    tops = [min(h - 2, {1: x, 0: 0, -1: w - 1 - x}[slant] // 3) for x in range(w)]
    first = [r.choice((0, 0, 1)) if w > 3 else 0 for _ in range(h)]
    last = [w - 1 - (r.choice((0, 0, 1, 1)) if w > 3 else 0) for _ in range(h)]
    first[-1] = 0                      # the last row is whole: the piece lies on it
    last[-1] = w - 1
    rows = []
    for y in range(h):
        row = []
        for x in range(w):
            if y < tops[x] or not first[y] <= x <= last[y]:
                row.append(".")
            elif x == last[y] or (both and x == first[y]):
                row.append("f")
            elif y == tops[x]:
                row.append("t")
            else:
                row.append("o" if y == h - 1 else "b")
        rows.append(row)
    if kind == "caterpillar" and w > 4 and h > 3:
        rows[h // 2][w // 2] = "m"
    if kind == "insect" and w > 2:
        for x in range(0, w - 1, 2):
            rows[-1][x] = "k"
    return tuple("".join(row) for row in rows)


def found(seed, item):
    """The piece taken off a food item. Its look comes from where and when it was taken, so no
    random stream is drawn from, and a loaded save goes on the same way. Honeydew goes into the
    crop and is no piece: None."""
    if item["kind"] not in KINDS:
        return None
    key = (seed, item["kind"], item["x"], item["y"], item["left"], item["t"])
    return {"kind": item["kind"], "look": zlib.crc32(repr(key).encode()) % LOOKS,
            "left": C.FOOD_LOAD}


def carried(a):
    """The piece an ant carries as a seed or prey, a plain one when it has none (old saves)."""
    if a.load is None and a.carrying in ("seed", "prey"):
        a.load = {"kind": "seed" if a.carrying == "seed" else "insect", "look": 0,
                  "left": a.prey_left if a.prey_left > 0 else C.FOOD_LOAD}
    return a.load


def columns(piece):
    """How many px columns of the piece are left."""
    w = len(shape(piece["kind"], piece["look"])[0])
    return max(1, min(w, math.ceil(w * piece["left"] / C.FOOD_LOAD - 1e-9)))


def rows(kind, look, cols):
    """The shape eaten down to cols columns from its cut end; half of the looks face left."""
    out = [row[:cols] for row in shape(kind, look)]
    return tuple(row[::-1] for row in out) if look & 1 else tuple(out)


def size(piece):
    """(w, h) in px of what is left of a piece."""
    return columns(piece), len(shape(piece["kind"], piece["look"]))


class Pile:
    """A room's floor and what lies on it, in screen px (2 a cell)."""

    def __init__(self, cells):
        by = {}
        for x, y in cells:
            by.setdefault(x, set()).add(y)
        self.floor, self.roof, self.limit = {}, {}, {}
        ends = (min(by), max(by)) if by else ()
        for x, ys in by.items():
            low = top = max(ys)
            while top - 1 in ys:
                top -= 1
            share = C.STORE_HEIGHT_WALL if x in ends or x - 1 not in by or x + 1 not in by \
                else C.STORE_HEIGHT
            for c in (2 * x, 2 * x + 1):
                self.floor[c] = 2 * low + 2
                self.roof[c] = 2 * top
                self.limit[c] = 2 * low + 2 - share * 2 * (low - top + 1)
        self.surf = dict(self.floor)
        self.lo, self.hi = (min(self.floor), max(self.floor)) if by else (0, -1)

    def _rest(self, x, w):
        """The px row under which a w wide piece at x lies, or None where it leaves the room."""
        surf = self.surf
        best = None
        for c in range(x, x + w):
            s = surf.get(c)
            if s is None:
                return None
            if best is None or s < best:
                best = s
        return best

    def drop(self, x, w, h, limit=True):
        """(left, top) where a piece dropped at column x comes to rest, or None: it slides
        downhill, sinks 1 px into pieces, never into the floor. limit keeps the pile low."""
        x = max(self.lo, min(self.hi - w + 1, x))
        here = self._rest(x, w)
        if here is None:
            return None
        for _ in range(C.STORE_SLIDE):
            left, right = self._rest(x - 1, w), self._rest(x + 1, w)
            left = -1 if left is None else left
            right = -1 if right is None else right
            if max(left, right) < here + 2:
                break
            x += -1 if left >= right else 1
            here = max(left, right)
        cols = range(x, x + w)
        if all(self.floor[c] > here for c in cols):
            here += 1
        top = here - h
        high = self.limit if limit else self.roof
        return (x, top) if all(top >= high[c] for c in cols) else None

    def put(self, left, top, w):
        for c in range(left, left + w):
            self.surf[c] = min(self.surf[c], top)


def room_cells(col, i):
    """Open cells of room i where food may lie: a room's chamber, or the founding chamber's
    end near the shaft (the brood lies at the other end)."""
    nest, world = col.nest, col.world
    if i:
        r = nest.rooms[i - 1]
        if "seed" in r:
            return RM.chamber_cells(world, r)
        return [c for c in r["cells"][r.get("tunnel", 0):] if world.is_open(*c)]
    near = min(nest.floor, key=lambda c: c[0] * nest.side)[0]
    return [c for c in nest.chamber
            if (c[0] - near) * nest.side < C.STORE_CELLS and world.is_open(*c)]


def _pile(col, i):
    """(pile, layout) of room i, worked out again only when its pieces or its cells changed.
    layout is [(piece, left, top)] in the order put down."""
    old = col.piles.get(i)
    ver = col.world.version
    if old is not None and old["ver"] == ver and old["n"] == col.pieces_n:
        return old["pile"], old["layout"]
    cells = old["cells"] if old is not None and old["ver"] == ver else room_cells(col, i)
    mine = [(p, columns(p), p["x"]) for p in col.pieces if p["room"] == i]
    sig = [(id(p), w, x) for p, w, x in mine]
    if old is not None and old["cells"] == cells and old["sig"] == sig:
        old["ver"], old["n"] = ver, col.pieces_n
        return old["pile"], old["layout"]
    pile, layout = Pile(cells), []
    for p, w, x in mine:
        h = size(p)[1]
        at = pile.drop(x, w, h) or pile.drop(x, w, h, limit=False)
        if at is not None:                # a room dug in again may hide one; it still counts
            pile.put(*at, w)
            layout.append((p, *at))
    col.piles[i] = {"ver": ver, "n": col.pieces_n, "cells": cells, "sig": sig, "pile": pile,
                    "layout": layout}
    return pile, layout


def settle(col, i):
    """[(piece, left, top)] in screen px for the pieces of room i, in the order put down."""
    return _pile(col, i)[1]


def drops(col, i):
    """[(left, top)] of the honeydew drops (3 by 2 px) in room i: under the ceiling, from the
    walls inward, one for every HONEY_MAX / HONEY_DROPS."""
    n = min(2 * C.HONEY_DROPS, math.ceil(C.HONEY_DROPS * col.loose / C.HONEY_MAX - 1e-9))
    pile, out = _pile(col, i)[0], []
    for row in range(2):
        lefts = range(pile.lo + 1 + 2 * row, pile.hi - 2, 4)
        for x in sorted(lefts, key=lambda x: (min(x - pile.lo, pile.hi - x), x)):
            cols = [c for c in range(x, x + 3) if c in pile.roof]
            top = max(pile.roof[c] for c in cols) + 3 * row
            if len(out) < n and len(cols) == 3 and top + 2 < min(pile.surf[c] for c in cols):
                out.append((x, top))
    return out


def drawn(col):
    """(layouts, drops): the pieces lying in every room, and the honeydew that hangs as drops
    in the first food room. The same object comes back while nothing drawn changed."""
    first = rooms(col)[0]
    hit = getattr(col, "_drawn", None)
    quick = (col.pieces_n, col.world.version, col.loose, first)
    if hit is not None and hit[3] == quick:
        return hit[2]
    use = sorted({p["room"] for p in col.pieces} | {first})
    now = [settle(col, i) for i in use] + [_pile(col, first)[0]]
    n = math.ceil(C.HONEY_DROPS * col.loose / C.HONEY_MAX - 1e-9)
    if hit is None or hit[1] != n or len(hit[0]) != len(now) \
            or any(a is not b for a, b in zip(hit[0], now)):
        hit = (now, n, (now[:-1], drops(col, first)), quick)
    col._drawn = (hit[0], n, hit[2], quick)
    return hit[2]


def fits(col, piece, rooms):
    """(room, x) of a place for the piece in the first room that has one, or None. Of a few
    columns drawn from its own look round the middle of the room it takes the lowest and most
    central, so a heap grows there; when none of them has a place, the nearest that has."""
    w, h = size(piece)
    for i in rooms:
        pile = _pile(col, i)[0]
        wide = pile.hi - pile.lo + 1
        if wide < w:
            continue
        r = random.Random(piece["look"])
        mid, best = (pile.lo + pile.hi + 1 - w) / 2, None
        for _ in range(C.STORE_TRIES):
            x = round(r.gauss(mid, min(C.HEAP_WIDE, wide / 5)))
            at = pile.drop(max(pile.lo, min(pile.hi - w + 1, x)), w, h)
            if at is not None:
                score = at[1] + h - abs(at[0] - mid) * C.HEAP_SLOPE
                if best is None or score > best[0]:
                    best = (score, at[0])
        if best is not None:
            return i, best[1]
        for x in sorted(range(pile.lo, pile.hi - w + 2), key=lambda x: (abs(x - mid), x)):
            at = pile.drop(x, w, h)
            if at is not None:
                return i, at[0]
    return None


def _space(col, i):
    """A middling piece (PROBE) still fits in room i; kept until the room's pile changes."""
    pile, layout = _pile(col, i)
    hit = col.piles[i]
    if hit.get("space", (None,))[0] is not layout:
        w, h = PROBE
        hit["space"] = (layout, any(pile.drop(x, w, h) is not None
                                    for x in range(pile.lo, pile.hi - w + 2)))
    return hit["space"][1]


def open_room(col):
    """The first food room with a place left, None when all are full."""
    return next((i for i in rooms(col) if _space(col, i)), None)


class Larder:
    """What a colony has in store: pieces in the order put down, and honeydew, hanging as
    drops (loose) or held in the bellies of the honeypot ants (honeypot.py)."""

    def larder(self):
        self.pieces = []
        self.loose = 0.0
        self.pots = []            # the honeypot ants, in the order they started
        self.pieces_n = 0         # bumped on every change of the pieces (not saved)
        self.piles = {}           # the settled rooms (see _pile, not saved)
        self._food = None
        self.full_s = 0.0         # sim s since a piece last found a place
        self.pot_fills = self.pot_drinks = 0
        self._places = None       # honeypot.places, kept (the rest below is not saved either)
        self.pot_acc = 0.0        # sim s since the last honeypot check
        self.pot_want = None      # honeypots wanted at that check
        self.pot_r = {}           # {honeypot: belly radius drawn}
        self.pot_bad = set()      # places an ant did not reach in time
        self.pot_wait = 0.0       # sim s before a failed search for their room is tried again

    @property
    def honey(self):
        """All honeydew in store: drops and bellies."""
        return self.loose + sum(a.pot for a in self.pots)

    @property
    def food(self):
        """All food in store, kept until something changes it."""
        if self._food is None:
            self._food = self.honey + sum(p["left"] for p in self.pieces)
        return self._food

    @food.setter
    def food(self, amount):
        """Empty the store and fill it with honeydew, past its limit if need be (tests, tools)."""
        self.pieces, self.loose = [], float(amount)
        for a in self.pots:
            a.pot = 0.0
        self.pieces_n += 1
        self._food = None


def rooms(col):
    """The rooms food is put down in: the food rooms, before the first the founding chamber."""
    return col.pantries() or [0]


def cap(col):
    """The food the colony has place for."""
    nest = col.nest
    if nest is None or not nest.floor:
        return C.HONEY_MAX
    n = 0
    for i in rooms(col):
        _pile(col, i)
        n += len(col.piles[i]["cells"]) // C.PIECE_CELLS
    return C.HONEY_MAX + n * C.FOOD_LOAD


def need(col):
    """The food the colony wants in store for a winter."""
    born = sum(1 for a in col.workers if a.role != "test")
    return born * C.FOOD_ANT * C.NEED_SPARE


def step(col, dt):
    """Count how long the food rooms have been full."""
    col.full_s = col.full_s + dt if open_room(col) is None else 0.0


def add(col, load, first=None):
    """Put a carried piece down in the store, in room first when it fits there. Returns the food in it, 0.0 when no place fits."""
    order = rooms(col)
    if first in order:
        order.sort(key=lambda i: i != first)
    at = fits(col, load, order)
    if at is None:
        return 0.0
    col.pieces.append({"kind": load["kind"], "look": load["look"], "left": load["left"],
                       "room": at[0], "x": at[1]})
    col.pieces_n += 1
    col._food = None
    return load["left"]


def add_honey(col, amount):
    """Honeydew into the store up to HONEY_MAX. Returns what went in."""
    got = max(0.0, min(amount, C.HONEY_MAX - col.honey))
    col.loose += got
    col._food = None
    return got


def _top(col, prey):
    """The piece eaten next: the last one put down, nothing lies on it. prey: the last bit of
    prey with nothing on it, or None."""
    if not prey:
        left_over = [p for p in col.pieces if p["room"] == 0] if col.pantries() else None
        return (left_over or col.pieces)[-1]
    for i in sorted({p["room"] for p in col.pieces}):
        over = set()
        for p, left, _ in reversed(settle(col, i)):
            cols = range(left, left + columns(p))
            if p["kind"] != "seed" and over.isdisjoint(cols):
                return p
            over.update(cols)
    return None


def eat(col, want, first="honey", pot=None):
    """Take up to want food out of the store: honeydew first, or for larvae first="prey".
    Then whatever is there. Honeydew comes from the drops, then the fullest belly; pot names
    a honeypot whose belly goes before both. Returns what was taken."""
    need = want
    if pot is not None:
        need -= _drain(pot, need)
    if first == "prey":
        while need > 1e-9 and col.pieces:
            p = _top(col, True)
            if p is None:
                break
            need -= _bite(col, p, need)
    if need > 0 and col.loose > 0:
        got = min(col.loose, need)
        col.loose -= got
        need -= got
    while need > 1e-9 and col.pots:
        got = _drain(max(col.pots, key=lambda a: a.pot), need)
        if got <= 0:
            break
        need -= got
    while need > 1e-9 and col.pieces:
        need -= _bite(col, _top(col, False), need)
    col._food = None
    return want - max(0.0, need)


def _drain(a, want):
    """Up to want honeydew out of a honeypot's belly."""
    got = max(0.0, min(a.pot, want))
    a.pot -= got
    if a.pot < 1e-12:
        a.pot = 0.0
    return got


def _bite(col, p, want):
    got = min(p["left"], want)
    p["left"] -= got
    if p["left"] < 1e-9:
        del col.pieces[next(k for k, q in enumerate(col.pieces) if q is p)]
    col.pieces_n += 1
    return got


def feed_near(a, col):
    """A piece without a place is fed to the hungriest nestmates close by, and a. Returns what
    they ate."""
    left = a.load["left"]
    dx, dy = C.FED_NEAR
    near = [b for b in col.workers
            if b.role != "test" and abs(b.x - a.x) <= dx and abs(b.y - a.y) <= dy]
    given = 0.0
    for b in sorted(near, key=lambda b: -b.hunger):
        got = min(left - given, C.MEAL_FOOD * b.hunger)
        if got <= 0:
            break
        b.hunger = max(0.0, b.hunger - got / C.MEAL_FOOD)
        given += got
    return given


def from_number(col, food):
    """The store of a save from before pieces: honeydew up to its limit, the rest seeds and
    insects by turns while they fit, and what is left honeydew again."""
    col.food = min(food, C.HONEY_MAX)
    rest = food - col.honey
    k = 0
    while rest >= C.FOOD_LOAD:
        p = {"kind": ("seed", "insect")[k % 2], "look": zlib.crc32(b"%d" % k) % LOOKS,
             "left": C.FOOD_LOAD}
        if not add(col, p):
            break
        rest -= C.FOOD_LOAD
        k += 1
    col.loose += rest
    col._food = None
