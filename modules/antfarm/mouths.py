"""Entrance mouths at the old ground: exit records and the spoil around them (no pygame).

nest.ground is the old ground; world.surface rises with spoil.
"""
from . import config as C
from . import food as FD
from . import world as W
from .ants import surface_normal, walkable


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


def cone(d):
    """Rows of spoil allowed d columns outside a keep."""
    return max(0, min(C.EXIT_MOUND_H, d))


def level(col, keep, force=False):
    """Clear the heap round an entrance down to the cone, when any column within
    EXIT_MOUND_H of the keep stands more than a row over it (or force). Only cells above
    the old ground are touched. True when a cell changed."""
    w, ground = col.world, col.nest.ground
    lo = max(0, keep[0] - C.EXIT_MOUND_H)
    hi = min(C.GRID_W - 1, keep[1] + C.EXIT_MOUND_H)
    cols = [(x, cone(max(keep[0] - x, x - keep[1]))) for x in range(lo, hi + 1)]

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
        keeps.append(e["keep"])
    if not repair:
        return
    nest.work = [(x, y) for x, y in nest.work if y >= ground[x]]
    if nest.opened:
        keeps.insert(0, nest.keep)
    for keep in keeps:
        level(col, keep)
