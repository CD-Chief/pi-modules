"""Look sheet: how brood lies in a chamber (owner, 2026-12-23: the stacks look too organised).

Draws today's layout (the game's own brood.pile_layout) next to looser options, with the
game's sprites, headless:
    SDL_VIDEODRIVER=dummy python3 docs/design/brood-look-sheet.py [out_dir]
Writes brood-look.png (out dir defaults to docs/design/). Close-ups at zoom 5.
"""
import importlib.util
import os
import random
import sys
from types import SimpleNamespace

import pygame

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("sheets", os.path.join(HERE, "phases-9-11-sheets.py"))
SH = importlib.util.module_from_spec(spec)
spec.loader.exec_module(SH)

from modules.antfarm import brood as B, config as C  # noqa: E402

W, H = 110, 16          # room box in cells


def make_items(rng, eggs=12, larvae=10, pupae=8):
    out = [{"stage": "egg", "age": 0.0, "pile": 0} for _ in range(eggs)]
    d0, d1 = C.LARVA_SIZE_D
    for i in range(larvae):
        d = (d0 * 0.5, (d0 + d1) / 2, d1 * 1.3)[i % 3]
        out.append({"stage": "larva", "age": d * C.LIFE_DAY_S, "pile": 0})
    out += [{"stage": "pupa", "age": 0.0, "pile": 0} for _ in range(pupae)]
    for b in out:
        b["v"] = rng.choice((0, 0, 1, 2, 3, 4, 5)) if b["stage"] == "pupa" else 0
        b["f"] = rng.random() < 0.5
        b["t"] = rng.choice((0.0, 0.0, 0.3, 0.55, 0.8))
    rng.shuffle(out)
    return out


def chamber(seed):
    g = SH.room(W, H, lambda g: None, seed=seed)
    SH.flat_room(g, 4, W - 4, 5, 10, random.Random(seed))
    floor = {}
    for x, y in g.dug:
        floor[x] = max(floor.get(x, -1), y)
    top = min(y for _, y in g.dug)
    return g, floor, top


S = SH.S
BR = SH.SP["brood"]
COCOONS = [   # C silk, c shade, h light silk, M meconium (the dark tip of an older pupa)
    """
. C C C C C C C .
C C C C C C C C M
c C C C C C C C M
. c c c c c c c .
""", """
. . C C C C . .
. C C h C C C .
C C C C C C C M
c C C C C C c M
. c c c c c . .
""", """
. . C C C C C C . .
. C h C C C C C C M
c c C C C C C C c M
. . c c c c c c . .
""", """
. C C C C C C .
C C h C C C C C
c C C C C C C c
. c c c c c c .
""", """
. . . . . C C . .
. . . C C C C C M
. C C h C C C c M
C C C C C c c . .
. c c c . . . . .
""", """
. . C C C . . . .
C C C C C C C . .
c C C h C C C C .
. c c C C C C C M
. . . . c c c c M
""",
]
VARIED = {"on": False}
_cache = {}


def cocoon(v, flip, tone):
    key = (v, flip, tone)
    if key not in _cache:
        g = S.parse(COCOONS[v])
        if flip:
            g = S.flip_x(g)
        base = S.mix(BR["cocoon"], BR["cocoon_shade"], tone)
        cols = {"C": base, "c": S.mix(BR["cocoon_shade"], (120, 95, 65), tone * 0.5),
                "h": S.mix(base, (255, 250, 235), 0.35), "M": BR["meconium"]}
        _cache[key] = S.to_surface(g, cols)
    return _cache[key]


def spr(item):
    if VARIED["on"] and item["stage"] == "pupa":
        return cocoon(item["v"], item["f"], item["t"])
    if VARIED["on"] and item["stage"] == "larva" and item["f"]:
        return pygame.transform.flip(SH.brood(B.size_key(item)), True, False)
    return SH.brood(B.size_key(item))


def current(items, floor, top):
    cells = sorted(floor.items())
    nest = SimpleNamespace(floor=cells, side=1, ctop=top, rooms=[])
    return B.pile_layout(items, nest)


def mid_rest(surf, x, sw):
    """Where an item of width sw at x comes to rest: on the highest point under its middle
    half, so its centre always sits on something and only its ends may hang over."""
    a = x + sw // 4
    b = max(a + 1, x + sw - sw // 4)
    return min(surf[c] for c in range(a, b))


def settle(groups, floor, top, rng, reach=11):
    """Drop each item at a random x around its group's centre; it rests on whatever is
    highest under it (floor or brood already there), sinking 1 px into soft brood.
    groups: [(items, centre_px, spread_px)]."""
    xs = sorted(floor)
    lo, hi = 2 * xs[0] + 2, 2 * xs[-1]
    surf = {}
    for x in range(lo, hi + 1):
        surf[x] = 2 * floor[x // 2] + 2
    ceiling = max(2 * top + 4, 2 * max(floor.values()) + 2 - reach)   # what an ant on the floor reaches
    out = []
    for items, centre, spread in groups:
        for b in items:
            sw = spr(b).get_width()
            sh = spr(b).get_height()
            best = None
            for _ in range(12):
                x = int(round(rng.gauss(centre, spread))) - sw // 2
                x = max(lo, min(hi - sw, x))
                # slide: roll off a high spot towards the lower side, like sand
                for _ in range(16):
                    here = mid_rest(surf, x, sw)
                    left = mid_rest(surf, x - 1, sw) if x - 1 >= lo else -1
                    right = mid_rest(surf, x + 1, sw) if x + sw + 1 <= hi else -1
                    if max(left, right) >= here + 2:
                        x += -1 if left > right or (left == right and rng.random() < 0.5) else 1
                    else:
                        break
                cols = range(x, x + sw)
                rest = mid_rest(surf, x, sw)
                soft = 1 if rest < max(surf[c] for c in cols) or rng.random() < 0.5 else 0
                t = rest - sh + soft
                if best is None or t > best[1]:
                    best = (x, t)
                if t >= ceiling:
                    break
            x, t = best
            cols = range(x, x + sw)
            for c in cols:
                # a soft top: the middle rises to the item's top, the edges a pixel lower
                edge = c in (x, x + sw - 1)
                surf[c] = min(surf[c], t + (1 if edge else 0))
            out.append((b, x, t))
    return out


def flat_centre(floor):
    """Twice the middle x of the longest run of one floor row (as the food heap)."""
    xs = sorted(floor)
    best, run = None, [xs[0]]
    for x in xs[1:] + [None]:
        if x is not None and x == run[-1] + 1 and floor[x] == floor[run[0]]:
            run.append(x)
            continue
        if best is None or len(run) > len(best):
            best = run
        run = [x] if x is not None else run
    return best[0] + best[-1] + 1


def opt_low(items, floor, rng):
    """Like the food heap: one low heap on the flattest floor, pupae in the middle, larvae
    either side, eggs in a small clump at one end; at most two deep (reach 8 px)."""
    st = by_stage(items)
    c = flat_centre(floor)
    side = rng.choice((-1, 1))
    strays = [b for b in st["larva"] if rng.random() < 0.15]
    larvae = [b for b in st["larva"] if b not in strays]
    xs = sorted(floor)
    return [(st["pupa"], c, 6), (larvae, c - side * 20, 10), (st["egg"], c + side * 26, 3)] + \
        [([b], rng.randint(2 * xs[0] + 8, 2 * xs[-1] - 8), 2) for b in strays]


def by_stage(items):
    st = {"egg": [], "larva": [], "pupa": []}
    for b in items:
        st[b["stage"]].append(b)
    st["larva"].sort(key=lambda b: -b["age"])     # big larvae down first, small on top
    return st


def opt_clumps(items, floor, rng):
    st = by_stage(items)
    right = 2 * max(floor)
    return [(st["pupa"], right - 26 + rng.randint(-4, 4), 7),
            (st["larva"], right - 62 + rng.randint(-6, 6), 9),
            (st["egg"], right - 92 + rng.randint(-4, 4), 3)]


def opt_scatter(items, floor, rng):
    xs = sorted(floor)
    lo, hi = 2 * xs[0] + 10, 2 * xs[-1] - 10
    groups = []
    pool = list(items)
    rng.shuffle(pool)
    while pool:
        n = rng.randint(1, 4)
        groups.append((pool[:n], rng.randint(lo, hi), 4))
        pool = pool[n:]
    return groups


def opt_mixed(items, floor, rng):
    groups = opt_clumps(items, floor, rng)
    xs = sorted(floor)
    lo, hi = 2 * xs[0] + 8, 2 * xs[-1] - 8
    out = []
    strays = []
    for its, c, s in groups:
        keep = []
        for b in its:
            (strays if rng.random() < 0.15 else keep).append(b)
        # a few items wander into the next clump's edge
        out.append((keep, c, s * 1.4))
    for b in strays:
        out.append(([b], rng.randint(lo, hi), 2))
    return out


def draw(layout, seed, workers=()):
    g, floor, top = chamber(seed)
    s = g.draw()
    for b, left, t in layout:
        s.blit(spr(b), (left, t))
    fl = 2 * max(floor.values()) + 2
    for x, face in workers:
        SH.on_floor(s, SH.worker(face), x, fl)
    return SH.zoom(s, 5)


def strip():
    """Every cocoon variant, both ways round, in three tones, at zoom 8."""
    VARIED["on"] = True
    s = pygame.Surface((12 * len(COCOONS) * 2 + 4, 3 * 8 + 4))
    s.fill(SH.W_["tunnel"])
    for i in range(len(COCOONS)):
        for f in (0, 1):
            for j, t in enumerate((0.0, 0.4, 0.8)):
                s.blit(cocoon(i, f, t), (2 + (2 * i + f) * 12, 2 + j * 8))
    VARIED["on"] = False
    return SH.zoom(s, 8)


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else HERE
    seed = 5
    rng = random.Random(seed)
    items = make_items(rng)
    g, floor, top = chamber(seed)
    rows = [[SH.panel(strip(), "Cocoon variants (zoom 8)",
                      "6 shapes: today's, plump, long, young (no dark tip), tilted up, tilted down; "
                      "either way round; three silk tones")]]
    for varied in (False, True):
        VARIED["on"] = varied
        r = random.Random(seed * 7 + 3)
        lay = settle(opt_mixed(items, floor, r), floor, top, r)
        rows.append([SH.panel(draw(lay, seed), "C with " + ("varied cocoons and larvae" if varied
                              else "today's sprites"),
                              "the same pile; larvae also face either way" if varied else
                              "every cocoon the same box, dark tip the same end")])
    VARIED["on"] = True
    fl_c = flat_centre(floor)
    r = random.Random(seed * 7 + 5)
    lay = settle(opt_low(items, floor, r), floor, top, r, reach=7)
    rows.append([SH.panel(draw(lay, seed, workers=((fl_c - 58, "E"), (fl_c + 44, "W"))),
                          "D  low heap like the food (recommended)",
                          "on the flattest floor, pupae in the middle, larvae beside, eggs at one end; "
                          "never deeper than an ant can reach (7 px, an ant's height)", True)])
    pr = random.Random(3)
    pupae = [{"stage": "pupa", "age": 0.0, "pile": 1, "v": pr.choice((0, 0, 1, 2, 3, 4, 5)),
              "f": pr.random() < 0.5, "t": pr.choice((0.0, 0.0, 0.3, 0.55, 0.8))} for _ in range(12)]
    g2, floor2, top2 = chamber(seed + 1)
    c2 = flat_centre(floor2)
    r = random.Random(11)
    soft = settle([(pupae, c2, 9)], floor2, top2, r, reach=7)
    rows.append([SH.panel(draw(soft, seed + 1, workers=((c2 - 50, "E"),)),
                          "Pupa room, low heap", "12 varied cocoons, two deep at most", True)])
    SH.sheet("Brood: varied cocoons", rows,
             "Zoom 5 piles, the game's palette. Gold frame = what I recommend.",
             os.path.join(out_dir, "brood-cocoons.png"))


if __name__ == "__main__":
    main()
