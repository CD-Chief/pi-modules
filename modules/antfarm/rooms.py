"""New chambers: room need and random site planning (no pygame).

A site is {"kind", "cells", "floor", "side", "near", "far", "floor_y", "path", "done"}:
cells are the tunnel (from its start outward) then the chamber, as (x, y) tuples.
"""
import math

from . import config as C
from . import mouths as MO
from . import traits as TR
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
    n = sum(1 for c in cells if world.is_open(*c))
    return n + len(growing_chamber(world, nest))


def growing(nest):
    """The room being grown (has a seed, not done), or None."""
    if nest is not None and nest.rooms:
        r = nest.rooms[-1]
        if not r["done"] and "seed" in r:
            return r
    return None


def chamber_cells(world, site):
    """Open cells of a grown site's chamber: past the tunnel, or inside the seed blob box."""
    n = site.get("tunnel", 0)
    sx, sy = site["seed"]
    hw, hh = C.GROW_SEED[0] // 2, C.GROW_SEED[1] // 2
    return [c for i, c in enumerate(site["cells"])
            if world.is_open(*c)
            and (i >= n or (abs(c[0] - sx) <= hw and abs(c[1] - sy) <= hh))]


def growing_chamber(world, nest):
    r = growing(nest)
    return chamber_cells(world, r) if r else []


def crowd(col):
    """Room need over the room there is, the room being dug counted."""
    return room_need(col) / max(1, room_cells(col.nest, col.world))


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


def _stone(world, cx, yy, s):
    """True when a tunnel row at column cx (TUNNEL_W wide, s-ward), row yy, or the cells
    right below it touch stone."""
    for i in range(C.TUNNEL_W):
        c = cx + s * i
        if not 0 <= c < C.GRID_W:
            continue
        for ry in (yy, yy + 1):
            if 0 <= ry < C.GRID_H and world.cells[ry, c] == W.STONE:
                return True
    return False


def tunnel(x, y, s, rows, slant, world=None):
    """A TUNNEL_W wide tunnel down from row y, one step s-ward every slant rows. With a
    world, a row touching stone shifts 1 to TUNNEL_W - 1 columns (the slant's way first, then
    back), up to BEND_MAX columns in all from the line, and the shift stays for the rows below."""
    out = []
    shift = 0
    cells = getattr(world, "cells", None)
    for r in range(rows):
        base = x + s * (r // slant)
        if cells is not None and _stone(world, base + s * shift, y + r, s):
            for k in range(1, C.TUNNEL_W):       # k < TUNNEL_W keeps the rows joined
                for nxt in (shift + k, shift - k):
                    if abs(nxt) <= C.BEND_MAX and not _stone(world, base + s * nxt, y + r, s):
                        shift = nxt
                        break
                else:
                    continue
                break
        cx = base + s * shift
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


def _seed_blob(edge, yl, s):
    """The seed cavity: GROW_SEED wide and high, floor row yl, running s-ward from edge."""
    sw, sh = C.GROW_SEED
    return [(edge + s * i, yl - j) for j in range(sh) for i in range(sw)]


def _grown(world, kind, tun, edge, s, yl, rng, parent_path, tunnel_path, small, pantry=False,
           traits=None):
    """A site whose chamber is only the seed blob; diggers grow the rest (grow_faces)."""
    blob = _seed_blob(edge, yl, s)
    site = _site(kind, tun, blob, s, edge, C.GROW_SEED[0], yl, 0)
    tr = traits or TR.base()
    sx = edge + s * (C.GROW_SEED[0] // 2)
    sy = yl - C.GROW_SEED[1] // 2
    gallery = sy - world.surface[min(max(sx, 0), C.GRID_W - 1)] < tr["gallery_depth"]
    if pantry:
        hw, hh = tr["pantry_hw"], C.PANTRY_HALF[1]
        target = int(0.9 * math.pi * hw * hh)
    elif small:
        hw, hh = C.SMALL_HALF
        target = C.PUPA_ROOM_CELLS
    else:
        (wlo, whi), (hlo, hhi) = C.GALLERY_HALF if gallery else C.HALL_HALF
        hw, hh = rng.uniform(wlo, whi), rng.uniform(hlo, hhi)
        target = int(0.9 * math.pi * hw * hh)
    site.update({"seed": (sx, sy), "shape": "pantry" if pantry else ("gallery" if gallery else "hall"),
                 "half": [hw, hh], "target": target, "exp": tr["grow_exp"],
                 "path": parent_path + tunnel_path + int(hw)})
    return site


def candidate(parent, kind, rng, small=False, world=None, pantry=False, traits=None):
    """A planned tunnel and seed blob. world gives the surface for gallery or hall."""
    if world is None:
        world = _FLAT
    tw = C.TUNNEL_W
    fy = parent.get("far_y", parent["floor_y"])
    if kind == "chain":          # down from the far end, the chamber runs back
        d = parent["side"]
        rows, slant = rng.randint(*C.ROOM_DROP), rng.randint(*C.ROOM_SLANT)
        t = tunnel(parent["far"] - d * (tw - 1), fy - 1, d, rows, slant, world)
        ex = (max if d > 0 else min)(c[0] for c in t)
        yl = max(c[1] for c in t)
        return _grown(world, kind, t, ex, -d, yl, rng, parent["path"], rows, small, pantry, traits)
    if kind == "branch":         # down from the near end, the chamber runs either way
        d = -parent["side"]
        ny = parent.get("near_y", parent["floor_y"])
        rows, slant = rng.randint(*C.ROOM_DROP), rng.randint(*C.ROOM_SLANT)
        t = tunnel(parent["near"], ny - 1, d, rows, slant, world)
        ex = (max if d > 0 else min)(c[0] for c in t)
        yl = max(c[1] for c in t)
        s2 = rng.choice((1, -1))
        edge = ex if s2 == d else ex - d * (tw - 1)
        base = parent["path"] - abs(parent["far"] - parent["near"])
        return _grown(world, kind, t, edge, s2, yl, rng, base, rows, small, pantry, traits)
    d = parent["side"]            # beside: a level tunnel out of the far end
    ln = rng.randint(*C.ROOM_BESIDE)
    yf = fy + rng.randint(*C.ROOM_BESIDE_DROP)
    t = [(parent["far"] + d * i, fy - j) for i in range(1, ln) for j in range(tw)]
    ex = parent["far"] + d * ln
    t += [(ex, y) for y in range(min(fy, yf) - tw + 1, max(fy, yf) + 1)]
    return _grown(world, kind, t, ex, d, max(c[1] for c in t), rng, parent["path"], ln, small, pantry, traits)


class _Flat:
    surface = [0] * C.GRID_W


_FLAT = _Flat()


def parents(nest):
    return [founding(nest)] + [r for r in nest.rooms if r["done"]]


def candidates(world, nest, rng, small=False, pantry=False, traits=None):
    ps = parents(nest)
    weights = [C.ROOM_KINDS[k] for k in KINDS]
    out = []
    for _ in range(C.ROOM_TRIES):
        p = rng.choice(ps)
        kind = rng.choices(KINDS, weights)[0]
        out.append(candidate(p, kind, rng, small, world, pantry, traits))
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


def plan_room(world, nest, rng, small=False, pantry=False, traits=None):
    """A random valid candidate (small: the pupa room; pantry: the one with the shortest
    path, first on a tie), or None."""
    ok = [s for s in candidates(world, nest, rng, small, pantry, traits) if valid(world, nest, s)]
    if pantry:
        return min(ok, key=lambda s: s["path"]) if ok else None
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


def work_left(world, nest):
    return any(diggable(world, *c) for c in nest.work)


def has_work(world, nest):
    return work_left(world, nest) or growing(nest) is not None


def grow_note(nest, cache, x, y):
    """A cell was dug: when it borders the growing chamber it joins the room."""
    r = growing(nest)
    if r is None:
        return
    own = cache["own"] if cache.get("n") == len(r["cells"]) and "own" in cache \
        else set(r["cells"])
    if (x, y) in own:
        return
    if any((x + dx, y + dy) in own for dx, dy in N4):
        grow_dug(r, (x, y), cache)


def faces(world, nest, k=C.DIG_FACES, cache=None, rng=None):
    """The first k diggable cells of nest.work with an open side (open cells drop out);
    once the planned cells are dug, wall cells of the growing room drawn by weight."""
    work = nest.work
    while work and not diggable(world, *work[0]):
        del work[0]
    if not work:
        r = growing(nest)
        if r is not None and cache is not None and rng is not None:
            return grow_faces(world, r, cache, rng, k)
        return []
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


# Grown chambers: the wall of the room kept in a cache {"wall", "marks", "own", "n"}.

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def grow_ok(world, site, x, y, own=None):
    """May a chamber cell be dug at (x, y)? Own cells are the site's."""
    if not (C.ROOM_EDGE <= x < C.GRID_W - C.ROOM_EDGE):
        return False
    if y < world.surface[x] + C.ROOM_TOP or y >= clay_row():
        return False
    if not diggable(world, x, y) or world.material(x, y) == W.STONE:
        return False
    if own is None:
        own = set(site["cells"])
    g = C.ROOM_GAP
    op = world.open
    for yy in range(max(0, y - g), min(C.GRID_H - 1, y + g) + 1):
        row = yy * C.GRID_W
        for xx in range(max(0, x - g), min(C.GRID_W - 1, x + g) + 1):
            if op[row + xx] and (xx, yy) not in own:
                return False
    return True


def grow_weight(site, x, y, own, marks, world=None):
    """Pick weight of a wall cell: near the seed, near recent digging, next to own cells."""
    sx, sy = site["seed"]
    hw, hh = site["half"]
    d = (((x - sx) / hw) ** 2 + ((y - sy) / hh) ** 2) ** 0.5
    m = 0.0
    nb = 0
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            c = (x + i, y + j)
            m += marks.get(c, 0.0)
            if c in own:
                nb += 1
    soft = 1.0 if world is None else 1.0 + C.HARD_GROW * world.hard(x, y)
    return (1.0 + C.GROW_LOBE * m * m) * nb / ((1.0 + d ** site.get("exp", C.GROW_EXP)) * soft)


def new_cache():
    return {"wall": set(), "marks": {}, "own": set(), "n": -1}


def _rebuild(world, site, cache):
    own = set(site["cells"])
    wall = set()
    n, sy = site.get("tunnel", 0), site["seed"][1]
    for i, (x, y) in enumerate(site["cells"]):
        if not world.is_open(x, y) or (i < n and y < sy - 1):
            continue                # the tunnel above the seed does not grow
        for dx, dy in N4:
            c = (x + dx, y + dy)
            if c not in own and not world.is_open(*c):
                wall.add(c)
    cache["wall"], cache["own"], cache["n"] = wall, own, len(site["cells"])


def grow_faces(world, site, cache, rng, k):
    """Up to k distinct wall cells to dig next, drawn by weight; [] when none is valid."""
    if cache.get("n") != len(site["cells"]) or "wall" not in cache:
        cache.setdefault("marks", {})
        _rebuild(world, site, cache)
    wall, own, marks = cache["wall"], cache["own"], cache["marks"]
    items = sorted(wall)
    ws = [grow_weight(site, x, y, own, marks, world) for x, y in items]
    out = []
    while items and len(out) < k:
        i = rng.choices(range(len(items)), ws)[0]
        c = items.pop(i)
        ws.pop(i)
        if grow_ok(world, site, c[0], c[1], own):
            out.append(c)
        else:
            wall.discard(c)
    return out


def grow_dug(site, cell, cache):
    """A chamber cell was dug: it joins the site, the wall and the marks follow."""
    ok = "wall" in cache and cache.get("n") == len(site["cells"])
    site["cells"].append(cell)
    if not ok:
        return                      # the cache is rebuilt on the next grow_faces
    own, wall, marks = cache["own"], cache["wall"], cache["marks"]
    own.add(cell)
    wall.discard(cell)
    for dx, dy in N4:
        c = (cell[0] + dx, cell[1] + dy)
        if c not in own:
            wall.add(c)
    for c in list(marks):
        v = marks[c] * C.GROW_DECAY
        if v < 0.05:
            del marks[c]
        else:
            marks[c] = v
    marks[cell] = marks.get(cell, 0.0) + 1.0
    cache["n"] = len(site["cells"])


def grow_finish(world, site):
    """A grown room is done: floor, near and far ends (3 cells in), path, done."""
    n = site.get("tunnel", 0)
    cells = site["cells"]
    chamber = chamber_cells(world, site)
    floor = [c for c in chamber if not world.is_open(c[0], c[1] + 1)]
    if not floor:
        floor = [max(chamber, key=lambda c: c[1])] if chamber else [cells[-1]]
    xs = sorted({x for x, _ in floor})
    end_x = cells[n - 1][0] if n else cells[0][0]
    mean = sum(x for x, _ in chamber) / max(1, len(chamber))
    s = 1 if mean > end_x else -1 if mean < end_x else site["side"]
    lo, hi = xs[0], xs[-1]
    t_near, t_far = (lo + 3, hi - 3) if s > 0 else (hi - 3, lo + 3)

    def pick(t):
        x = min(xs, key=lambda v: (abs(v - t), v))
        return x, max(y for fx, y in floor if fx == x)

    near, near_y = pick(t_near)
    far, far_y = pick(t_far)
    tunnel_path = site["path"] - int(site["half"][0])
    site.update({"floor": floor, "side": s, "near": near, "far": far, "near_y": near_y,
                 "far_y": far_y, "floor_y": far_y, "done": True,
                 "path": tunnel_path + abs(far - near)})


def exit_shaft(world, bx, ytop, s, slant):
    """Cells of an exit shaft from row ytop - 1 upward, bottom row first: row r at columns
    bx + s * (r // slant), EXIT_W wide. It stops after the first row whose every cell is above
    the surface; cells above the surface are left out."""
    surf = world.surface
    out = []
    r = 0
    y = ytop - 1
    while y >= 0:
        cx = bx + s * (r // slant)
        row = [(cx + i, y) for i in range(C.EXIT_W)]
        if all(0 <= x < C.GRID_W for x, _ in row):
            kept = [c for c in row if c[1] >= surf[c[0]]]
        else:
            return out + row            # off the grid: the caller's edge test fails it
        if not kept:
            break
        out.extend(kept)
        r += 1
        y -= 1
    return out


def exit_tops(world, nest):
    """(depth, x, y, room index) of the open cells with solid above in each finished room
    (the founding chamber left out), shallowest first."""
    ground = nest.ground
    seen, out = set(), []
    for i, r in enumerate(nest.rooms):
        if not r["done"]:
            continue
        for x, y in r["cells"]:
            if (x, y) in seen or not world.is_open(x, y) or y < 1 or not world.is_solid(x, y - 1):
                continue
            seen.add((x, y))
            out.append((y - ground[x], x, y, i + 1))
    out.sort()
    return out


def _exit_ok(col, cells, ytop, room, keep):
    world, nest = col.world, col.nest
    surf = world.surface
    lo, hi = C.ROOM_EDGE, C.GRID_W - C.ROOM_EDGE
    if not cells or len({y for _, y in cells}) > C.EXIT_DEPTH:
        return False
    for x, y in cells:
        if not (lo <= x < hi) or y < 0:
            return False
        if world.is_open(x, y) or world.material(x, y) == W.STONE or not diggable(world, x, y):
            return False
    if y_clay_blocks(cells):
        return False
    # Keep columns: far from every other entrance.
    others = [nest.keep] + [e["keep"] for e in nest.exits]
    for k0, k1 in others:
        if not (keep[0] - k1 >= C.EXIT_GAP or k0 - keep[1] >= C.EXIT_GAP):
            return False
    # Nothing on the keep columns or two beside them.
    a, b = keep[0] - 2, keep[1] + 2
    if any(a <= it["x"] <= b for it in col.foods) or any(a <= it["x"] <= b for it in col.items):
        return False
    if any(a <= g[0] <= b for g in col.grains):
        return False
    # Gap: no open cell near a new cell, except the room below the bottom row and the sky.
    g = C.ROOM_GAP
    parent = set(room["cells"])
    own = set(cells)
    xs = [x for x, _ in cells]
    ys = [y for _, y in cells]
    x0, x1 = max(0, min(xs) - g), min(C.GRID_W - 1, max(xs) + g)
    y0, y1 = max(0, min(ys) - g), min(C.GRID_H - 1, max(ys) + g)
    op = world.open
    opened = set()
    for y in range(y0, y1 + 1):
        row = y * C.GRID_W
        for x in range(x0, x1 + 1):
            if op[row + x] and (x, y) not in own and y >= surf[x] \
                    and not ((x, y) in parent and y >= ytop):
                opened.add((x, y))
    if not opened:
        return True
    for x, y in cells:
        for dy in range(-g, g + 1):
            for dx in range(-g, g + 1):
                if (x + dx, y + dy) in opened:
                    return False
    return True


def y_clay_blocks(cells):
    return any(y >= clay_row() for _, y in cells)


def plan_exit(col):
    """An extra entrance: a shaft from the top of a finished room up to the surface, or None.
    Returns {"cells", "plug", "keep", "x0", "x1", "room", "done": False}, cells bottom row
    first."""
    world, nest, rng = col.world, col.nest, col.rng
    surf = world.surface
    keeps = [nest.keep] + [e["keep"] for e in nest.exits]

    def far_enough(t):
        # A cheap pre-test on the room top: the shaft slants at most depth // 2 + 1 columns.
        reach = C.EXIT_GAP - t[0] // 2 - C.EXIT_W - 1
        return all(t[1] < k0 - reach or t[1] > k1 + reach for k0, k1 in keeps)
    tops = [t for t in exit_tops(world, nest) if t[0] <= C.EXIT_DEPTH and far_enough(t)]
    by_room = {}
    for t in tops:                      # shallowest first inside each room
        by_room.setdefault(t[3], []).append(t)
    order = list(by_room)
    rng.shuffle(order)
    lists = [sorted(by_room[ri]) for ri in order]
    tops = []
    for k in range(max((len(v) for v in lists), default=0)):     # round robin over rooms
        tops += [v[k] for v in lists if k < len(v)]
    tops = tops[:C.EXIT_TRIES]
    for depth, tx, ty, ri in tops:
        s = rng.choice((1, -1))
        slant = rng.randint(*C.EXIT_SLANT)
        bx = tx - rng.randrange(C.EXIT_W)
        cells = exit_shaft(world, bx, ty, s, slant)
        plug = [(x, y) for x, y in cells if y < surf[x] + C.PLUG_ROWS]
        if not plug:
            continue
        x0, x1 = min(x for x, _ in plug), max(x for x, _ in plug)
        keep = (x0 - C.EXIT_KEEP, x1 + C.EXIT_KEEP)
        if _exit_ok(col, cells, ty, nest.rooms[ri - 1], keep):
            return {"cells": cells, "plug": plug, "keep": keep, "x0": x0, "x1": x1,
                    "room": ri, "done": False}
    return None


def _climb_blocked(world, ground, x0, y):
    """Why the climb row starting at column x0, row y, cannot go: "edge", "stone" (in it
    or right above, under the old ground) or None."""
    for x in range(x0, x0 + C.TUNNEL_W):
        if not C.ROOM_EDGE <= x < C.GRID_W - C.ROOM_EDGE:
            return "edge"
        for ry in (y, y - 1):
            if ry >= ground[x] and world.material(x, ry) == W.STONE:
                return "stone"
    return None


def _near_keep(keeps, a, b):
    """True when the columns a..b are within EXIT_GAP of one of the keeps."""
    return any(a - k1 < C.EXIT_GAP and k0 - b < C.EXIT_GAP for k0, k1 in keeps)


def _climb_room(world, ground, x, y, own, parent):
    """True when the new cell (x, y) is at an open space or cannot be dug."""
    if (world.is_open(x, y) and (x, y) not in parent) or not (
            world.is_open(x, y) or diggable(world, x, y)):
        return True
    g = C.ROOM_GAP
    for yy in range(y - g, y + g + 1):
        for xx in range(x - g, x + g + 1):
            if (world.is_open(xx, yy) and (xx, yy) not in own and (xx, yy) not in parent
                    and yy >= ground[xx]):
                return True
    return False


def _climb(col, tx, ty, room, rng):
    """(cells bottom row first, why) of one climb from the room top (tx, ty), uncut."""
    world, nest = col.world, col.nest
    tw, ground = C.TUNNEL_W, nest.ground
    parent = set(room["cells"])
    keeps = [nest.keep] + [e["keep"] for e in nest.exits]
    cx = tx - rng.randrange(tw)
    lean = rng.choice((1, -1))
    main, up, _ = C.CLIMB_LEAN
    d, every, left, since, shift = lean, 0, 0, 0, 0
    out, own, used, checked, y = [], set(), 0, False, ty - 1
    while True:
        if left <= 0:
            left = rng.randint(*C.CLIMB_SEG)
            old = (d, every)
            while (d, every) == old or (d == 0 and old[0] == 0):    # every stretch differs
                r = rng.random()
                d = lean if r < main else 0 if r < main + up else -lean
                every = rng.randint(*C.CLIMB_EVERY) if d else 0
        step = d if since >= every else 0
        since = 0 if step else since + 1
        if _climb_blocked(world, ground, cx + step, y):
            for k in range(1, tw):              # round the stone, the lean's way first
                nxt = next((s for s in ((k, -k) if lean > 0 else (-k, k))
                            if abs(shift + s) <= C.BEND_MAX
                            and not _climb_blocked(world, ground, cx + s, y)), None)
                if nxt is not None:
                    step = nxt
                    shift += nxt
                    break
            else:
                return out, _climb_blocked(world, ground, cx + step, y)
        cx += step
        row = [(x, y) for x in range(cx, cx + tw)]
        kept = [c for c in row if c[1] >= ground[c[0]]]
        if not kept:
            return out, "open"
        height = min(y - ground[x] for x, _ in row)
        if not checked and height <= C.CLIMB_ROOF:
            checked = True
            a, b = cx - C.EXIT_KEEP - 2, cx + tw + C.EXIT_KEEP + 1
            if _near_keep(keeps, a, b):
                return out, "entrance"
            if any(ground[x] - world.surface[x] > 1 for x in range(a, b + 1)):
                return out, "heap"
        if any(yy >= clay_row() for _, yy in kept):
            return out, "clay"
        if any(_climb_room(world, ground, x, yy, own, parent) for x, yy in kept):
            return out, "room"
        used += 1 + abs(step)
        if used > C.CLIMB_LEN and height > C.CLIMB_ROOF:
            return out, "long"
        out += kept
        own.update(kept)
        left -= 1
        y -= 1


def climb(col, tx, ty, room, rng):
    """One climb by the tunnel rules, upward from the room top (tx, ty): (cells bottom row
    first, why). why is "open" when it broke the surface; a dead end ("stone", "clay",
    "edge", "room", "long", "entrance", "heap") keeps CLIMB_ROOF rows under the old ground."""
    cells, why = _climb(col, tx, ty, room, rng)
    nest = col.nest
    if why == "open":
        rec = MO.record(nest, cells)
        keeps = [nest.keep] + [e["keep"] for e in nest.exits]
        if rec is not None and _near_keep(keeps, *rec["keep"]):
            why = "entrance"            # it drifted toward another one near the top
    if why != "open":
        height = {}
        for x, y in cells:
            height[y] = min(height.get(y, C.GRID_H), y - nest.ground[x])
        cells = [c for c in cells if height[c[1]] >= C.CLIMB_ROOF]
    return cells, why


def straight(cells):
    """True for a climb of 12 rows or more whose left column moves one way only, at equal
    row distances, or never. Rows cut by the ground line are left out."""
    rows = {}
    for x, y in cells:
        rows.setdefault(y, []).append(x)
    if len(rows) < 12:
        return False
    left = [min(rows[y]) for y in sorted(rows, reverse=True) if len(rows[y]) == C.TUNNEL_W]
    moves = [(i, left[i] - left[i - 1]) for i in range(1, len(left)) if left[i] != left[i - 1]]
    if len({d > 0 for _, d in moves}) > 1:
        return False
    return len({b[0] - a[0] for a, b in zip(moves, moves[1:])}) <= 1


def _clear_of_things(col, keep):
    """No food, refuse or grain on the keep columns or two beside them."""
    a, b = keep[0] - 2, keep[1] + 2
    return not (any(a <= it["x"] <= b for it in col.foods)
                or any(a <= it["x"] <= b for it in col.items)
                or any(a <= g[0] <= b for g in col.grains))


def plan_climb(col):
    """An extra entrance attempt from the top of a finished room: {"cells", "room", "why"},
    cells bottom row first, or None."""
    nest, rng = col.nest, col.rng
    keeps = [nest.keep] + [e["keep"] for e in nest.exits]
    tops = [t for t in exit_tops(col.world, nest) if t[0] <= C.EXIT_DEPTH]
    far = [t for t in tops if all(t[1] < k0 - C.EXIT_GAP or t[1] > k1 + C.EXIT_GAP
                                  for k0, k1 in keeps)]
    by_room = {}
    for _, x, y, ri in far or tops:
        by_room.setdefault(ri, []).append((x, y))
    if not by_room:
        return None
    for _ in range(C.EXIT_TRIES):
        ri = rng.choice(sorted(by_room))
        x, y = rng.choice(by_room[ri])
        cells, why = climb(col, x, y, nest.rooms[ri - 1], rng)
        if straight(cells):
            continue
        if why == "open":
            rec = MO.record(nest, cells)
            if rec is None or not _clear_of_things(col, rec["keep"]):
                continue
        elif len({c[1] for c in cells}) < C.CLIMB_ROWS_MIN:
            continue
        return {"cells": cells, "room": ri, "why": why}
    return None


def _spur_room_floor(world, nest, i):
    """Open cells of room i (0 founding) that have solid ground below: its floor."""
    if i == 0:
        cells = nest.chamber
    else:
        r = nest.rooms[i - 1]
        cells = r["cells"][r.get("tunnel", 0):]
    return [(x, y) for x, y in cells if world.is_open(x, y) and world.is_solid(x, y + 1)]


def spur_starts(world, nest):
    """Where a spur may leave a finished room: its two outermost floor columns (near and far
    ends) when the wall beside is solid. [(x, y, d, room)], d the outward direction."""
    out = []
    rooms = [0] + [i + 1 for i, r in enumerate(nest.rooms) if r["done"]]
    for i in rooms:
        fl = _spur_room_floor(world, nest, i)
        if not fl:
            continue
        for d, pick in ((-1, min), (1, max)):
            x = pick(c[0] for c in fl)
            y = max(c[1] for c in fl if c[0] == x)
            if world.is_solid(x + d, y) and world.is_solid(x + d, y - 1):
                out.append((x, y, d, i))
    return out


def _spur_cell_ok(world, x, y):
    return (C.ROOM_EDGE <= x < C.GRID_W - C.ROOM_EDGE
            and world.surface[x] + C.ROOM_TOP <= y < clay_row()
            and not world.is_open(x, y) and world.material(x, y) != W.STONE
            and diggable(world, x, y))


def _spur_gap_ok(world, cells, sx, parent):
    g = C.ROOM_GAP
    own = set(cells)
    op = world.open
    for x, y in cells:
        for yy in range(max(0, y - g), min(C.GRID_H - 1, y + g) + 1):
            for xx in range(max(0, x - g), min(C.GRID_W - 1, x + g) + 1):
                if op[yy * C.GRID_W + xx] and (xx, yy) not in own:
                    if (xx, yy) in parent and abs(xx - sx) <= g + 1:
                        continue
                    return False
    return True


def plan_spur(col):
    """A dead-end side passage off a finished room: {"cells", "room", "done": False}, cells
    from the start outward, or None. 2 high; the floor steps at most a row per column."""
    world, nest, rng = col.world, col.nest, col.rng
    starts = spur_starts(world, nest)
    if not starts:
        return None
    for _ in range(C.SPUR_TRIES):
        sx, sy, d, room = rng.choice(starts)
        ln = rng.randint(*C.SPUR_LEN)
        cells, fy, x = [], sy, sx
        for _k in range(ln):
            x += d
            level_h, down_h = world.hard(x, fy), world.hard(x, fy + 1)
            go_down = level_h - down_h > 0.3 or rng.random() < C.SPUR_DOWN
            opts = [fy + 1, fy] if go_down else [fy, fy + 1]
            if fy > sy and rng.random() < C.SPUR_DOWN:
                opts.insert(0, fy - 1)
            for ny in opts:
                if _spur_cell_ok(world, x, ny) and _spur_cell_ok(world, x, ny - 1):
                    fy = ny
                    cells += [(x, fy), (x, fy - 1)]
                    break
            else:
                break
        if len(cells) // 2 < C.SPUR_LEN[0]:
            continue
        parent = set(nest.chamber) if room == 0 else set(nest.rooms[room - 1]["cells"])
        if _spur_gap_ok(world, cells, sx, parent):
            return {"cells": cells, "room": room, "done": False}
    return None
