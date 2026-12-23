"""New chambers: room need and random site planning (no pygame).

A site is {"kind", "cells", "floor", "side", "near", "far", "floor_y", "path", "done"}:
cells are the tunnel (from its start outward) then the chamber, as (x, y) tuples.
"""
from . import config as C
from . import world as W
from .nest import diggable

KINDS = tuple(C.ROOM_KINDS)


def founding(nest):
    """The founding chamber as a parent: same keys as a site."""
    s = nest.side
    xs = [x for x, _ in nest.floor]
    near, far = (min(xs), max(xs)) if s > 0 else (max(xs), min(xs))
    top = min((y for _, y in nest.shaft), default=nest.ctop)
    return {"kind": "founding", "cells": list(nest.chamber), "floor": list(nest.floor),
            "side": s, "near": near, "far": far, "floor_y": nest.ctop + C.CHAMBER_H - 1,
            "path": (nest.ctop - top) + C.CHAMBER_W, "done": True}


def room_cells(nest, world=None):
    """Open cells of the founding chamber plus finished new chambers (all when no world)."""
    cells = list(nest.chamber)
    for r in nest.rooms:
        if r["done"]:
            cells.extend(r["cells"])
    if world is None:
        return len(cells)
    return sum(1 for c in cells if world.is_open(*c))


def room_need(col):
    born = sum(1 for a in col.workers if a.role != "test")
    return C.ROOM_QUEEN + C.ROOM_ANT * born + C.ROOM_BROOD * len(col.brood)


def chamber(x_edge, y_floor, s, wdt, h):
    """A rounded chamber from x_edge running s-ward, floor row y_floor."""
    out = []
    for j in range(h):
        y = y_floor - (h - 1) + j
        for i in range(wdt):
            k = wdt - 1 - i
            if (j == 0 and (k <= 2 or i <= 1)) or (j == 1 and (k == 0 or i == 0)):
                continue
            out.append((x_edge + s * i, y))
    return out


def tunnel(x, y, s, rows, slant):
    """A TUNNEL_W wide tunnel down from row y, one step s-ward every slant rows."""
    out = []
    for r in range(rows):
        cx = x + s * (r // slant)
        for i in range(C.TUNNEL_W):
            out.append((cx + s * i, y + r))
    return out


def _site(kind, tun, cells, side, near, wdt, yf, path):
    floor = [c for c in cells if c[1] == yf]
    seen = set()
    all_cells = []
    for c in tun + cells:
        if c not in seen:
            seen.add(c)
            all_cells.append(c)
    return {"kind": kind, "cells": all_cells, "floor": floor, "side": side, "near": near,
            "far": near + side * (wdt - 1),
            "floor_y": yf, "path": path, "done": False, "tunnel": len(tun)}


def candidate(parent, kind, rng, w=None):
    wdt, h = rng.randint(*(w or C.ROOM_W)), rng.randint(*C.ROOM_H)
    tw = C.TUNNEL_W
    fy = parent["floor_y"]
    if kind == "chain":          # down from the far end, the chamber runs back
        d = parent["side"]
        rows, slant = rng.randint(*C.ROOM_DROP), rng.randint(*C.ROOM_SLANT)
        t = tunnel(parent["far"] - d * (tw - 1), fy - 1, d, rows, slant)
        ex = (max if d > 0 else min)(c[0] for c in t)
        yf = fy + rows
        return _site(kind, t, chamber(ex, yf, -d, wdt, h), -d, ex, wdt, yf,
                     parent["path"] + rows + wdt)
    if kind == "branch":         # down from the near end, the chamber runs either way
        d = -parent["side"]
        rows, slant = rng.randint(*C.ROOM_DROP), rng.randint(*C.ROOM_SLANT)
        t = tunnel(parent["near"], fy - 1, d, rows, slant)
        ex = (max if d > 0 else min)(c[0] for c in t)
        yf = fy + rows
        s2 = rng.choice((1, -1))
        edge = ex if s2 == d else ex - d * (tw - 1)
        return _site(kind, t, chamber(edge, yf, s2, wdt, h), s2, edge, wdt, yf,
                     parent["path"] - (parent["far"] - parent["near"]) * parent["side"]
                     + rows + wdt)
    d = parent["side"]            # beside: a level tunnel out of the far end
    ln = rng.randint(*C.ROOM_BESIDE)
    yf = fy + rng.randint(*C.ROOM_BESIDE_DROP)
    t = [(parent["far"] + d * i, fy - j) for i in range(1, ln) for j in range(tw)]
    ex = parent["far"] + d * ln
    t += [(ex, y) for y in range(min(fy, yf) - tw + 1, max(fy, yf) + 1)]
    return _site(kind, t, chamber(ex, yf, d, wdt, h), d, ex, wdt, yf, parent["path"] + ln + wdt)


def parents(nest):
    return [founding(nest)] + [r for r in nest.rooms if r["done"]]


def candidates(world, nest, rng, w=None):
    ps = parents(nest)
    weights = [C.ROOM_KINDS[k] for k in KINDS]
    out = []
    for _ in range(C.ROOM_TRIES):
        p = rng.choice(ps)
        kind = rng.choices(KINDS, weights)[0]
        out.append(candidate(p, kind, rng, w))
    return out


def clay_row():
    return int(C.CLAY_ROW) - C.CLAY_WAVE - C.ROOM_CLAY


def valid(world, nest, site):
    cells = site["cells"]
    new = [c for c in cells if not world.is_open(*c)]
    if not new or site["path"] > C.ROOM_PATH_MAX:
        return False
    surf = world.surface
    clay = clay_row()
    lo, hi = C.ROOM_EDGE, C.GRID_W - C.ROOM_EDGE
    room = cells[site.get("tunnel", 0):]
    for x, y in cells:
        if not (lo <= x < hi) or y >= clay or y < 0:
            return False
    for x, y in new:
        if world.material(x, y) == W.STONE or not diggable(world, x, y):
            return False
    for x, y in room:
        if y < surf[x] + C.ROOM_TOP:
            return False
    # Gap: no open cell within ROOM_GAP of a new cell, apart from open cells near the
    # tunnel's first row (where it leaves its parent).
    g = C.ROOM_GAP
    xs = [x for x, _ in new]
    ys = [y for _, y in new]
    x0, x1 = max(0, min(xs) - g), min(C.GRID_W - 1, max(xs) + g)
    y0, y1 = max(0, min(ys) - g), min(C.GRID_H - 1, max(ys) + g)
    first_y = cells[0][1]
    first = [c for c in cells[:site.get("tunnel", 0)] if c[1] == first_y] or [cells[0]]
    if site["kind"] == "beside":
        fx = cells[0][0]
        first = [c for c in cells[:site.get("tunnel", 0)] if c[0] == fx]
    r = g + C.TUNNEL_W
    fx0 = min(x for x, _ in first) - r
    fx1 = max(x for x, _ in first) + r
    fy0 = min(y for _, y in first) - r
    fy1 = max(y for _, y in first) + r
    own = set(cells)
    for x, y in cells:       # an open cell of the candidate beyond the tunnel start: a clash
        if world.is_open(x, y) and not (fx0 <= x <= fx1 and fy0 <= y <= fy1):
            return False
    opened = set()
    op = world.open
    for y in range(y0, y1 + 1):
        row = y * C.GRID_W
        for x in range(x0, x1 + 1):
            if op[row + x] and (x, y) not in own and not (fx0 <= x <= fx1 and fy0 <= y <= fy1):
                opened.add((x, y))
    if not opened:
        return True
    for x, y in new:
        for dy in range(-g, g + 1):
            for dx in range(-g, g + 1):
                if (x + dx, y + dy) in opened:
                    return False
    return True


def plan_room(world, nest, rng, w=None):
    """A random valid candidate (width range w, default ROOM_W), or None."""
    ok = [s for s in candidates(world, nest, rng, w) if valid(world, nest, s)]
    return rng.choice(ok) if ok else None


def work_cells(world, site):
    """Cells to dig: the tunnel from its start outward, then the chamber by distance from
    the tunnel end. Open cells left out."""
    n = site.get("tunnel", 0)
    tun = [c for c in site["cells"][:n] if not world.is_open(*c)]
    end = site["cells"][n - 1] if n else site["cells"][0]
    rest = sorted((c for c in site["cells"][n:] if not world.is_open(*c)),
                  key=lambda c: (abs(c[0] - end[0]) + abs(c[1] - end[1]), c))
    return tun + rest


def has_work(world, nest):
    return any(diggable(world, *c) for c in nest.work)


def faces(world, nest, k=C.DIG_FACES):
    """The first k diggable cells of nest.work with an open side (open cells drop out)."""
    work = nest.work
    while work and not diggable(world, *work[0]):
        del work[0]
    out = []
    for x, y in work:
        if not diggable(world, x, y):
            continue
        if (world.is_open(x - 1, y) or world.is_open(x + 1, y)
                or world.is_open(x, y - 1) or world.is_open(x, y + 1)):
            out.append((x, y))
            if len(out) >= k:
                break
    return out
