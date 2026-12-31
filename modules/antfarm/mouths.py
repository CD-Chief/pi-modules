"""Entrance mouths at the old ground: exit records and the spoil around them (no pygame).

nest.ground is the old ground; world.surface rises with spoil.
"""
from . import config as C
from . import food as FD
from . import world as W
from .ants import surface_normal, walkable
from .nest import diggable


def record(nest, cells):
    """{"cells", "plug", "x0", "x1", "keep"} of an exit from its cells: cells above the old
    ground dropped, the plug the PLUG_ROWS rows under it. None when no plug cell is left."""
    ground = nest.ground
    cells = [(x, y) for x, y in cells if y >= ground[x]]
    plug = [(x, y) for x, y in cells if y < ground[x] + C.PLUG_ROWS]
    if not plug:
        return None
    x0, x1 = min(x for x, _ in plug), max(x for x, _ in plug)
    return {"cells": cells, "plug": plug, "x0": x0, "x1": x1,
            "keep": (x0 - C.EXIT_KEEP, x1 + C.EXIT_KEEP)}


def open_mouth(world, nest, cells, rng):
    """An exit record with a crumbled funnel from an open climb (bottom row first), or
    None. The throat, MOUTH_DEPTH rows under the lowest ground beside the climb's top,
    holds the plug; above it one side widens steeply, the other shallowly. "cells" is the
    climb, then the funnel from the bottom up, so the climb breaks through first."""
    ground = nest.ground
    cells = [(x, y) for x, y in cells if y >= ground[x]]
    rows = {}
    for x, y in cells:
        rows.setdefault(y, []).append(x)
    near = C.MOUTH_DEPTH[1] + C.PLUG_ROWS
    xs = [x for x, y in cells if y < ground[x] + near]
    if not xs:
        return None
    yt = max(ground[max(0, min(xs) - 2):min(C.GRID_W, max(xs) + 3)]) \
        + rng.randint(*C.MOUTH_DEPTH)
    if yt not in rows:
        return None
    wmax = C.MOUTH_W_MAX
    flat = rng.choice((-1, 1))              # the shallow side
    p = {flat: rng.uniform(*C.MOUTH_SHALLOW), -flat: C.MOUTH_STEEP}
    lo, hi = min(rows[yt]), max(rows[yt])
    top = min(ground[max(0, lo - wmax):min(C.GRID_W, hi + wmax + 1)])
    have, extra = set(cells), []
    for y in range(yt - 1, top - 1, -1):
        grow = {s: int(p[s]) + (rng.random() < p[s] % 1) for s in (-1, 1)}
        if y == yt - 1:
            grow[flat] = max(1, grow[flat])
        if hi - lo + 1 + grow[-1] + grow[1] <= wmax:
            lo, hi = lo - grow[-1], hi + grow[1]
        if y in rows:                       # never wider than wmax, the climb row kept
            a, b = min(rows[y]), max(rows[y])
            lo, hi = min(lo, a), max(hi, b)
            lo = max(lo, b - wmax + 1)
            hi = min(hi, lo + wmax - 1)
        todo = [(x, y) for x in range(max(C.ROOM_EDGE, lo), min(C.GRID_W - C.ROOM_EDGE, hi + 1))
                if (x, y) not in have and y >= ground[x] and diggable(world, x, y)]
        while todo:                         # only cells joined to the mouth
            joined = [(x, cy) for x, cy in todo
                      if any(c in have for c in ((x - 1, cy), (x + 1, cy), (x, cy + 1)))]
            if not joined:
                break
            have.update(joined)
            extra += joined
            todo = [c for c in todo if c not in have]
    plug = [(x, y) for x, y in cells if yt <= y < yt + C.PLUG_ROWS]
    cells = cells + extra
    cols = [x for x, _ in plug] + [x for x, y in cells if y < ground[x] + C.PLUG_ROWS]
    x0, x1 = min(cols), max(cols)
    lips = {flat: C.MOUTH_LIP_LOW, -flat: rng.randint(*C.MOUTH_LIP_HIGH)}
    return {"cells": cells, "plug": plug, "x0": x0, "x1": x1,
            "keep": (x0 - C.EXIT_KEEP, x1 + C.EXIT_KEEP), "lip": (lips[-1], lips[1])}


def cone(d, h=C.EXIT_MOUND_H):
    """Rows of spoil allowed d columns outside a keep, h rows at most."""
    return max(0, min(h, d))


def broken(world, nest, e):
    """True once a cell of the exit at the old ground row is open."""
    return any(y == nest.ground[x] and world.is_open(x, y) for x, y in e["cells"])


def level(col, keep, force=False, lip=None):
    """Clear the heap round an entrance down to the cone, when any column within
    EXIT_MOUND_H of the keep stands more than a row over it (or force). lip is the (left,
    right) cone height. Only cells above the old ground are touched. True when a cell
    changed."""
    w, ground = col.world, col.nest.ground
    lo = max(0, keep[0] - C.EXIT_MOUND_H)
    hi = min(C.GRID_W - 1, keep[1] + C.EXIT_MOUND_H)
    left, right = lip or (C.EXIT_MOUND_H, C.EXIT_MOUND_H)
    cols = [(x, cone(max(keep[0] - x, x - keep[1]), left if x < keep[0] else right))
            for x in range(lo, hi + 1)]

    def top(x):
        y = 0
        while y < ground[x] and w.material(x, y) == W.AIR:
            y += 1
        return y
    if not force and not any(ground[x] - top(x) > h + 1 for x, h in cols):
        return False
    gone = set()
    for x, h in cols:
        for y in range(ground[x] - h):
            m = w.material(x, y)
            if m == W.AIR:
                continue
            if m == W.SPOIL:
                col.washed += 1
            w.set_cell(x, y, W.AIR)
            gone.add((x, y))
        y = 0
        while y < C.GRID_H - 1 and w.material(x, y) == W.AIR:
            y += 1
        w.surface[x] = y
    if not gone:
        return False
    col.grains = [g for g in col.grains if (g[0], g[1]) not in gone]
    w.surface_rev += 1
    _settle_down(col, lo, hi)
    col.version += 1
    return True


def _settle_down(col, lo, hi):
    """Ants, items and food left hanging above the ground move down to the first walkable
    cell (not to the bottom of the shaft under them)."""
    w, ground = col.world, col.nest.ground

    def hanging(x, y):
        return lo <= x <= hi and y < ground[x] and not walkable(w, x, y)

    def down(x, y):
        while y + 1 < C.GRID_H and not walkable(w, x, y):
            y += 1
        return y
    for a in [col.queen] + col.workers:
        if hanging(a.x, a.y):
            a.y = down(a.x, a.y)
            a.normal = surface_normal(w, a.x, a.y)
    moved = False
    for it in col.items + col.foods:
        if hanging(it["x"], it["y"]):
            it["y"] = down(it["x"], it["y"])
            moved = True
    if moved:
        col.refuse_rev += 1
        FD.reindex(col)


def on_load(col):
    """A loaded colony from before the climbs, known by an exit with cells above the old
    ground: its records are taken again from the mouth at the ground, then the heaps over
    the founding mouth (nest open) and every exit are levelled. Other saves are left as they
    are (an everyday mound stands over the cone too). An exit with no plug cell at the ground
    is left as it was."""
    nest = col.nest
    if nest is None:
        return
    ground = nest.ground
    keeps, repair = [], False
    for e in nest.exits:
        if any(y < ground[x] for x, y in e["cells"]):
            repair = True
            rec = record(nest, e["cells"])
            if rec is None:
                continue
            e.update(rec)
        keeps.append((e["keep"], e.get("lip")))
    if not repair:
        return
    nest.work = [(x, y) for x, y in nest.work if y >= ground[x]]
    if nest.opened:
        keeps.insert(0, (nest.keep, None))
    for keep, lip in keeps:
        level(col, keep, lip=lip)
