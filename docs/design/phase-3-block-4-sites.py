"""Prototype of mixed chamber sites (phase 3 block 4 planning; owner approved "mixed").
Renders .screenshots/phase-3-block-4/demo-mixed.png. Reference for the build, not production code:
its spacing check is loose (some chambers touch); the plan asks for 3 solid cells."""
import os, random, sys
sys.path.insert(0, "/home/pi/modules")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame
from modules.antfarm import config as C, world as W, palette
from modules.antfarm.world import World
from modules.antfarm.nest import plan_nest
from modules.antfarm.colony import good_site
from modules.antfarm.render import build_lut

TW = 4

def room_cells(x_edge, y_floor, s, wdt, h):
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
    out = []
    for r in range(rows):
        cx = x + s * (r // slant if slant else 0)
        for i in range(TW):
            out.append((cx + s * i, y + r))
    return out

def ok(w, cells, keep_away, surface):
    for x, y in cells:
        if not (3 <= x < C.GRID_W - 3) or y >= int(C.GRID_H * 0.8):
            return False
        if w.material(x, y) == W.STONE:
            return False
        if y < surface[x] + 12:
            return False
    for x, y in cells:          # 3 solid cells between new cells and other open space
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                c = (x + dx, y + dy)
                if c in keep_away:
                    return False
    return True

def candidates(w, rooms, rng):
    """rooms: list of dicts {floor_y, x_near, x_far, side}. Yields (tunnel, room) cell lists."""
    out = []
    for r in rooms:
        for kind in ("chain", "branch", "beside"):
            wdt, h = rng.randint(18, 28), rng.randint(4, 6)
            slant = rng.choice((2, 3, 4))
            rows = rng.randint(9, 16)
            if kind == "chain":       # from the far end, down, chamber runs back
                d = r["side"]
                t = tunnel(r["x_far"] - d * (TW - 1), r["floor_y"] - 1, d, rows, slant)
                ex = (max if d > 0 else min)(c[0] for c in t)
                yf = r["floor_y"] - 1 + rows + 1
                rc = room_cells(ex, yf, -d, wdt, h)
                new_side, near, far = -d, ex, ex - d * (wdt - 1)
            elif kind == "branch":    # from the near (entrance) end, down, chamber runs away
                d = -r["side"]
                t = tunnel(r["x_near"] - (TW - 1 if d > 0 else 0) * 0, r["floor_y"] - 1, d, rows, slant)
                ex = (max if d > 0 else min)(c[0] for c in t)
                yf = r["floor_y"] - 1 + rows + 1
                s2 = rng.choice((1, -1))
                rc = room_cells(ex if s2 == d else ex - d * (TW - 1), yf, s2, wdt, h)
                new_side, near, far = s2, rc[0][0], rc[0][0] + s2 * (wdt - 1)
            else:                     # beside: a short level-ish tunnel out of the far end
                d = r["side"]
                ln = rng.randint(6, 12)
                t = [(r["x_far"] + d * i, r["floor_y"] - j + rng.choice((0, 0, 1)) * 0)
                     for i in range(1, ln) for j in range(TW)]
                ex = r["x_far"] + d * ln
                yf = r["floor_y"] + rng.randint(0, 4)
                t += [(ex, yf - j) for j in range(TW)]
                rc = room_cells(ex, yf, d, wdt, h)
                new_side, near, far = d, ex, ex + d * (wdt - 1)
            out.append((t, rc, {"floor_y": yf, "x_near": near, "x_far": far, "side": new_side}))
    return out

def grow(seed, n_rooms=5):
    w = World(seed)
    rng = random.Random(seed * 7 + 1)
    x = next(x for x in range(150, 330) if good_site(w, x, w.surface[x] - 1))
    n = plan_nest(w, (x, w.surface[x] - 1), random.Random(seed))
    for c in n.shaft + n.chamber:
        w.dig(*c)
    s = n.side
    xs = [c[0] for c in n.floor]
    rooms = [{"floor_y": n.ctop + C.CHAMBER_H - 1, "x_near": min(xs) if s > 0 else max(xs),
              "x_far": max(xs) if s > 0 else min(xs), "side": s}]
    piles = []
    for _ in range(n_rooms):
        opts = []
        for t, rc, meta in candidates(w, rooms, rng):
            # open cells not touched by this tunnel's start
            near_start = set(t[:TW * 3])
            opened = {(cx, cy) for cy in range(40, 220) for cx in range(0, C.GRID_W)
                      if w.is_open(cx, cy) and w.material(cx, cy) == W.TUNNEL}
            keep = opened - {(a + dx, b + dy) for a, b in near_start for dx in range(-4, 5) for dy in range(-4, 5)}
            if ok(w, rc + t[TW * 3:], keep, w.surface):
                opts.append((t, rc, meta))
        if not opts:
            break
        t, rc, meta = rng.choice(opts)
        for c in t + rc:
            w.dig(*c)
        rooms.append(meta)
        piles.append((meta["x_far"], meta["floor_y"]))
    return w, n, rooms

pygame.init()
lut = build_lut(palette.WORLD)
shots = []
for seed in (42, 7, 19):
    w, n, rooms = grow(seed)
    rgb = lut[w.cells, w.shade]
    rgb[w.cells == W.AIR] = palette.WORLD["sky"]
    surf = pygame.Surface((C.GRID_W, C.GRID_H))
    pygame.surfarray.blit_array(surf, rgb.transpose(1, 0, 2))
    cx = n.x0
    x0 = max(0, min(C.GRID_W - 120, cx - 60))
    crop = surf.subsurface((x0, 30, 120, 150))
    shots.append(pygame.transform.scale(crop, (360, 450)))
    print(seed, len(rooms) - 1, "chambers")
sheet = pygame.Surface((360 * 3 + 20, 450))
sheet.fill((21, 23, 28))
for i, s in enumerate(shots):
    sheet.blit(s, (i * 370, 0))
pygame.image.save(sheet, "/home/pi/modules/.screenshots/phase-3-block-4/demo-mixed.png")
