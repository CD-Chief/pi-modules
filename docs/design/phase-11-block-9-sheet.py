"""Prototype sheet for phase 11 block 9: climbs dug by the tunnel rules against today's shaft.

  python3 docs/design/phase-11-block-9-sheet.py stats SEED [SEED ...]   outcomes per world
  python3 docs/design/phase-11-block-9-sheet.py sheet OUT.png SEED ...  one panel a world

The build writes its own code in modules/antfarm; this file only shows the look and the odds.
"""
import os
import random
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]

from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import rooms as RM  # noqa: E402
from modules.antfarm import world as W  # noqa: E402
from modules.antfarm.colony import Colony  # noqa: E402
from modules.antfarm.nest import diggable, plan_nest  # noqa: E402

LEN_MAX = 48        # rows plus sideways columns
SEG = (3, 6)        # rows between two draws of the lean
ROOF = 4            # rows of soil a refused climb leaves
ROWS_MIN = 6


def world_with_rooms(seed, rooms=5):
    from test_brood_rooms import add_room
    w = W.World(seed)
    col = Colony(w, random.Random(seed))
    sx = 500 + seed * 37 % 200
    col.nest = plan_nest(w, (sx, w.surface[sx] - 1), random.Random(seed))
    for c in col.nest.todo:
        w.dig(*c)
    for k in range(rooms):
        try:
            add_room(w, col, seed + k)
        except AssertionError:
            break
    return w, col


def climb(col, tx, ty, room, rng):
    """One climb; a dead end is cut back to ROOF rows of soil under the old ground."""
    cells, why = _climb(col, tx, ty, room, rng)
    if why != "open":
        ground = col.nest.ground
        rows = {}
        for x, y in cells:
            rows[y] = min(rows.get(y, 999), y - ground[x])
        cells = [c for c in cells if rows[c[1]] >= ROOF]
    return cells, why


def _climb(col, tx, ty, room, rng):
    """(cells bottom row first, outcome) of one climb from room top (tx, ty)."""
    w, n = col.world, col.nest
    tw, g, ground = C.TUNNEL_W, C.ROOM_GAP, n.ground
    parent = set(room["cells"])
    others = [n.keep] + [e["keep"] for e in n.exits]
    cx = tx - rng.randrange(tw)
    lean = rng.choice((1, -1))
    d, every, left, since, shift = lean, 3, 0, 0, 0
    out, own, rows, used, y = [], set(), 0, 0, ty - 1

    def blocked(c0, yy):
        for x in range(c0, c0 + tw):
            if not C.ROOM_EDGE <= x < C.GRID_W - C.ROOM_EDGE:
                return "edge"
            for ry in (yy, yy - 1):
                if ry >= ground[x] and w.material(x, ry) == W.STONE:
                    return "stone"
        return None

    while True:
        if left <= 0:
            left = rng.randint(*SEG)
            old = (d, every)
            while (d, every) == old or (d == 0 and old[0] == 0):    # every stretch differs
                r = rng.random()
                d = lean if r < 0.6 else 0 if r < 0.8 else -lean
                every = rng.randint(1, 4) if d else 0
        step = d if since >= every else 0
        since = 0 if step else since + 1
        if blocked(cx + step, y):
            for k in range(1, tw):
                nxt = next((s for s in ((k, -k) if lean > 0 else (-k, k))
                            if abs(shift + s) <= C.BEND_MAX and not blocked(cx + s, y)), None)
                if nxt is not None:
                    step = nxt
                    shift += nxt
                    break
            else:
                return out, blocked(cx + step, y)
        row = [(x, y) for x in range(cx + step, cx + step + tw)]
        cx += step
        kept = [c for c in row if c[1] >= ground[c[0]]]
        if not kept:
            return out, "open"
        if min(y - ground[x] for x, _ in row) == ROOF:
            a, b = cx - C.EXIT_KEEP - 2, cx + tw + C.EXIT_KEEP + 1
            if any(a - k1 < C.EXIT_GAP and k0 - b < C.EXIT_GAP for k0, k1 in others):
                return out, "entrance"
            if any(ground[x] - w.surface[x] > 1 for x in range(a, b + 1)):
                return out, "heap"
        for x, yy in kept:
            if w.is_open(x, yy) and (x, yy) not in parent or not (
                    w.is_open(x, yy) or diggable(w, x, yy)):
                return out, "room"
            for j in range(-g, g + 1):
                for i in range(-g, g + 1):
                    c = (x + i, yy + j)
                    if (w.is_open(*c) and c not in own and c not in parent
                            and c[1] >= ground[c[0]]):
                        return out, "room"
        used += 1 + abs(step)
        if used > LEN_MAX and min(y - ground[x] for x, _ in row) > ROOF:
            return out, "long"
        out += kept
        own.update(kept)
        rows += 1
        left -= 1
        y -= 1


def attempts(col, rng, k):
    ground = col.nest.ground
    tops = [(t[1], t[2], t[3]) for t in RM.exit_tops(col.world, col.nest)
            if t[2] - ground[t[1]] <= C.EXIT_DEPTH]
    keeps = [col.nest.keep] + [e["keep"] for e in col.nest.exits]
    far = [t for t in tops if all(t[0] < a - C.EXIT_GAP or t[0] > b + C.EXIT_GAP for a, b in keeps)]
    tops = far or tops
    by = {}
    for x, y, r in tops:
        by.setdefault(r, []).append((x, y))
    out = []
    for _ in range(k if by else 0):
        r = rng.choice(sorted(by))
        x, y = rng.choice(by[r])
        cells, why = climb(col, x, y, col.nest.rooms[r - 1], rng)
        out.append((cells, why, r))
    return out


def rows_of(cells):
    return len({y for _, y in cells})


def main(argv):
    if argv[0] == "save":           # odds on a copy of a save
        import json
        from modules.antfarm import state
        _, col, _ = state.restore(json.load(open(argv[1])))
        n = {}
        for cells, why, r in attempts(col, random.Random(1), 200):
            key = (r, why if rows_of(cells) >= ROWS_MIN else "short")
            n[key] = n.get(key, 0) + 1
        print(n)
        return
    if argv[0] == "stats":
        for seed in map(int, argv[1:]):
            _, col = world_with_rooms(seed)
            res = attempts(col, random.Random(seed), 60)
            n = {}
            for cells, why, _r in res:
                key = why if rows_of(cells) >= ROWS_MIN or why == "open" else "short"
                n[key] = n.get(key, 0) + 1
            print("seed", seed, "rooms", len(col.nest.rooms), n, flush=True)
        return
    import pygame
    out, seeds = argv[1], list(map(int, argv[2:]))
    pw, ph, z = 100, 80, 4
    sheet = pygame.Surface((pw * z * 3 + 8, (ph * z + 4) * ((len(seeds) + 2) // 3)))
    colour = {W.AIR: (150, 190, 220), W.GRASS: (90, 140, 60), W.TOPSOIL: (105, 75, 50),
              W.DIRT: (135, 98, 62), W.CLAY: (160, 95, 65), W.STONE: (140, 140, 145),
              W.TUNNEL: (45, 32, 24), W.SPOIL: (170, 125, 80)}
    for i, seed in enumerate(seeds):
        w, col = world_with_rooms(seed)
        res = [r for r in attempts(col, random.Random(seed), 30) if rows_of(r[0]) >= ROWS_MIN]
        good = [r for r in res if r[1] == "open"]
        pick = (good if i % 3 != 2 else [r for r in res if r[1] != "open"]) or res
        if not pick:
            continue
        cells, why, _r = pick[0]
        for c in cells:
            w.dig(*c)
        mx = cells[-1][0]
        x0, y0 = mx - pw // 2, min(col.nest.ground[mx - 20:mx + 20]) - 12
        for yy in range(ph):
            for xx in range(pw):
                m = w.material(x0 + xx, y0 + yy)
                sheet.fill(colour[m], (i % 3 * (pw * z + 4) + xx * z, i // 3 * (ph * z + 4) + yy * z, z, z))
        print("panel", i + 1, "seed", seed, why, rows_of(cells), "rows")
    pygame.image.save(sheet, out)


if __name__ == "__main__":
    main(sys.argv[1:])
