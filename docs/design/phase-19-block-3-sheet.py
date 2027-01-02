"""Look sheet for phase 19 block 3 (honeypot ants) in the real renderer, and the prototype of
the hanging places.

Run from the repo root: SDL_VIDEODRIVER=dummy python3 docs/design/phase-19-block-3-sheet.py
Writes docs/design/phase-19-block-3.png from the test save with a grown food room.
With --places CELLS SEED it only prints how many places a food room of that size has.
`places`, `belly` and `hang` are the prototype of modules/antfarm/honeypot.py.
"""
import gzip
import json
import math
import os
import random
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))

import pygame  # noqa: E402

from modules import load_module  # noqa: E402
from modules.antfarm import config as C  # noqa: E402
from modules.antfarm import rooms as RM  # noqa: E402
from modules.antfarm import state as S  # noqa: E402
from modules.antfarm import store as ST  # noqa: E402
from modules.antfarm import world as W  # noqa: E402

GOLD = [pygame.Color(c) for c in ("#8f6414", "#c98f1f", "#eab63a", "#ffd869", "#fff6cf")]
SAVE = os.path.join(HERE, "../../tests/data/save-400x240.json.gz")
BODY = 9                # px of the ant above its belly
GRIP = 5                # px columns the ant holds on to


def grow(col, seed, size):
    """A finished food room of size cells (0: a first food room). Its pile index, or None."""
    w, n = col.world, col.nest
    for k in range(60):
        site = RM.plan_room(w, n, random.Random(seed * 13 + k), False, size or True, col.traits)
        if site:
            break
    else:
        return None
    for c in RM.work_cells(w, site):
        w.dig(*c)
    cache, rng = RM.new_cache(), random.Random(seed)
    while len(RM.chamber_cells(w, site)) < site["target"]:
        faces = RM.grow_faces(w, site, cache, rng, 1)
        if not faces:
            break
        w.dig(*faces[0])
        RM.grow_dug(site, faces[0], cache)
    RM.grow_finish(w, site)
    site["done"] = True
    n.rooms.append(site)
    return len(n.rooms)


def places(world, pile, r, gap=2):
    """[(px column of the ant's middle, px row it holds on at)], from the middle outward: an
    even ceiling over the ant, and room for a belly of radius r under it, off
    the floor, and not under a stone."""
    out = []
    mid = (pile.lo + pile.hi) // 2
    for x in sorted(range(pile.lo, pile.hi + 1), key=lambda x: (abs(x - mid), x)):
        grip = [pile.roof.get(c) for c in range(x - GRIP // 2, x + GRIP // 2 + 1)]
        if None in grip or max(grip) - min(grip) > 2:
            continue
        if any(world.material(c // 2, pile.roof[c] // 2 - 1) == W.STONE
               for c in range(x - GRIP // 2, x + GRIP // 2 + 1)):
            continue
        top = max(grip)
        cols = range(x - r, x + r + 1)
        if any(c not in pile.roof or pile.roof[c] > top + BODY
               or pile.floor[c] < top + BODY + 2 * r + 2 for c in cols):
            continue
        if all(abs(x - o) >= 2 * r + 1 + gap for o, _ in out):
            out.append((x, top))
    return out


def belly(r):
    s = pygame.Surface((2 * r + 1, 2 * r + 1), pygame.SRCALPHA)
    for y in range(-r, r + 1):
        for x in range(-r, r + 1):
            d = math.hypot(x, y)
            if d > r + .3:
                continue
            li = (-x * .5 - y * .8) / r
            s.set_at((x + r, y + r), GOLD[0] if d > r - .8 else GOLD[1] if li < -.35
                     else GOLD[2] if li < .3 else GOLD[3])
    if r >= 4:
        s.fill(GOLD[4], (r - r // 2, r - r // 2 - 1, 2, 1))
    return s


def hang(bank, r):
    """The ant head up with its belly of radius r."""
    a = bank.worker_side[0][((-1, 0), 6)]
    w, h = a.get_size()
    s = pygame.Surface((max(w, 2 * r + 1) + 2, h - 5 + 2 * r + 1), pygame.SRCALPHA)
    mid = s.get_width() // 2
    s.blit(a, (mid - 3, 0), (0, 0, w, h - 5))
    s.blit(belly(r), (mid - r, h - 5))
    return s, mid


def measure(size, seed):
    with gzip.open(SAVE) as f:
        _, col, _ = S.restore(json.load(f))
    i = grow(col, seed, size)
    if i is None:
        print(size, seed, "no site")
        return
    pile = ST.Pile(ST.room_cells(col, i))
    print(size, seed, "px wide", pile.hi - pile.lo + 1, "places by belly radius",
          {r: len(places(col.world, pile, r)) for r in (3, 4, 5, 6, 7)})


def scene(size, seed, honey):
    """The real module on the test save with a grown food room, 40 pieces in it. (module, room)."""
    with gzip.open(SAVE) as f:
        world, col, t = S.restore(json.load(f))
    i = grow(col, seed, size)
    col.food = honey
    for k in range(40):
        kind = ("caterpillar", "seed", "worm", "insect", "grub")[k % 5]
        ST.add(col, {"kind": kind, "look": k * 997, "left": C.FOOD_LOAD}, i)
    tmp = os.path.join(tempfile.mkdtemp(prefix="sheet-"), "save.json")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(S.snapshot(world, col, t), f)
    m = load_module("antfarm", {"seed": 42, "save_path": tmp, "new_world": False, "data_dir": "data",
                                "sky_at": "2026-06-21T12:00:00+00:00", "sky_speed": 1.0,
                                "weather_fixed": "clear", "weather_live": False,
                                "touch": {"gestures": "fallback"},
                                "location": {"lat": 51.5, "lon": 0.0}})
    m.start()
    return m, i


def panel(screen, m, i, radii, r_full, visit=None):
    """Draw room i at zoom 4 with bellies of these radii hanging in it."""
    r, z = m.renderer, 4
    pile = ST.Pile(ST.room_cells(m.colony, i))
    cx = (pile.lo + pile.hi) // 2
    cy = (min(pile.roof.values()) + max(pile.floor.values())) // 2
    view = (cx - 100, cy - 60, 200, 120, z)
    r.full_redraw()
    r.draw(screen, view)

    def put(s, x, y):
        screen.blit(pygame.transform.scale(s, (s.get_width() * z, s.get_height() * z)),
                    ((x - view[0]) * z, (y - view[1]) * z))

    spots = sorted(places(m.colony.world, pile, r_full)) if radii else []
    for (x, top), rad in zip(spots, radii * 3):
        s, mid = hang(r.bank, rad)
        put(s, x - mid, top)
    if visit is not None and spots:
        x, top = spots[visit]
        a = r.bank.worker_top[0][5]
        put(a, x + 4, top + 2)
        put(r.bank.share_drop[-1], x + 2, top + 2)
    return len(spots)


def main():
    pygame.init()
    screen = pygame.display.set_mode((800, 480))
    C.SEASONS_ON = False
    font = pygame.font.Font(None, 28)
    big, i = scene(850, 3, 0.0)
    small, j = scene(0, 3, 1.0)
    shots = [("A (built): full belly 11 px", big, i, [5], 5, None),
             ("B: full belly 13 px, fewer fit", big, i, [6], 6, None),
             ("C: full belly 15 px, fewest fit", big, i, [7], 7, None),
             ("A filling up: 7, 9 and 11 px", big, i, [3, 4, 5], 5, None),
             ("A: an ant beside the mouth, a drop passes", big, i, [4, 5, 5], 5, 1),
             ("First food room: too low, drops as now", small, j, [], 5, None)]
    cw, ch = 560, 300
    out = pygame.Surface((3 * (cw + 12) + 12, 2 * (ch + 44) + 8))
    out.fill((32, 34, 40))
    for k, (label, m, room, radii, full, visit) in enumerate(shots):
        n = panel(screen, m, room, radii, full, visit)
        ox, oy = 12 + k % 3 * (cw + 12), 8 + k // 3 * (ch + 44)
        text = f"{label} ({n} places)" if k < 3 else label
        out.blit(font.render(text, True, (235, 235, 235)), (ox, oy + 8))
        out.blit(screen, (ox, oy + 36), (120, 90, cw, ch))
    pygame.image.save(out, os.path.join(HERE, "phase-19-block-3.png"))


if __name__ == "__main__":
    if "--places" in sys.argv:
        at = sys.argv.index("--places")
        for sd in sys.argv[at + 2:]:
            measure(int(sys.argv[at + 1]), int(sd))
    else:
        main()
