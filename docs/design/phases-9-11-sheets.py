"""Look sheets for phase 9 block 3, phase 10 and phase 11 (owner approval, 2026-12-22).

Draws each option with the game's palette and sprites, headless, into PNGs:
    SDL_VIDEODRIVER=dummy python3 docs/design/phases-9-11-sheets.py [out_dir]
Out dir defaults to docs/design/. Scale: 2 screen px per cell at zoom 1, like the farm;
close-ups are the same drawing scaled 3x (the farm's zoom 3).
"""
import os
import random
import sys

import pygame

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
pygame.init()
pygame.display.set_mode((1, 1))

from modules.antfarm import palette, sprites as S  # noqa: E402

W_ = palette.WORLD
SP = palette.SPECIES[palette.ACTIVE_SPECIES]
BANK = S.SpriteBank()
FONT = pygame.font.Font(None, 22)
FONT_B = pygame.font.Font(None, 30)
BG = (24, 26, 31)
TXT = (216, 220, 228)
DIM = (150, 156, 168)
ACC = (179, 145, 106)


def rgb(h):
    return palette._rgb(h)


def grid_surface(text, colours):
    return S.to_surface(S.parse(text), colours)


# ---------------------------------------------------------------- soil and nests

class Ground:
    """A small cell world: soil shades, a surface line, dug cells. 2 px a cell."""

    def __init__(self, w, h, seed, surface=None, sky=True):
        self.w, self.h = w, h
        self.rng = random.Random(seed)
        self.surface = surface if surface is not None else h  # no sky: all soil
        self.sky = sky
        self.dug = set()
        self.spoil = {}      # cell -> spoil shade index (backfill, mounds)
        self.stones = set()
        for _ in range(w * h // 900):
            x, y = self.rng.randrange(w), self.rng.randrange(self.surface + 8, h) if self.surface + 8 < h else 0
            for dx in range(-1, 2):
                for dy in range(-1, 1):
                    if self.rng.random() < 0.7:
                        self.stones.add((x + dx, y + dy))

    def ground_y(self, x):
        return self.surface

    def soil_colour(self, x, y):
        r = (x * 73856093 ^ y * 19349663) & 0xFFFF
        gy = self.ground_y(x)
        if y - gy < 14:
            sh = W_["topsoil"]
        elif y > self.h * 0.82:
            sh = W_["clay"]
        else:
            sh = W_["dirt"]
        return sh[r % len(sh)]

    def draw(self):
        s = pygame.Surface((self.w * 2, self.h * 2))
        s.fill(W_["sky"])
        for y in range(self.h):
            for x in range(self.w):
                c = (x, y)
                gy = self.ground_y(x)
                if c in self.spoil:
                    col = W_["spoil"][self.spoil[c]]
                elif y < gy:
                    if not self.sky:
                        continue
                    continue
                elif c in self.dug:
                    solid_n = any((x + dx, y + dy) not in self.dug and y + dy >= self.ground_y(x + dx)
                                  for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                    col = W_["tunnel_edge"] if solid_n else W_["tunnel"]
                elif c in self.stones:
                    col = W_["stone"][(x + y) % 2]
                elif y == gy and gy < self.h:
                    col = W_["grass"][x % 2]
                else:
                    col = self.soil_colour(x, y)
                s.fill(col, (x * 2, y * 2, 2, 2))
        return s

    def carve_line(self, a, b, width=4):
        (x0, y0), (x1, y1) = a, b
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            x = round(x0 + (x1 - x0) * i / n)
            y = round(y0 + (y1 - y0) * i / n)
            for dx in range(width):
                for dy in range(width):
                    self.dug.add((x + dx - width // 2, y + dy - width // 2))


def grow_chamber(g, seed_cell, target, half_w, half_h, lobe, rng):
    """Grows a chamber from a seed cell by weighted wall picks (research items 2 and 3).
    Each wall cell's weight falls off outside an ellipse half_w x half_h around the seed;
    recent digging next to a cell (fading marks) raises it by lobe, so work clusters into lobes.
    Returns the cells."""
    sx, sy = seed_cell
    cells = {(sx + dx, sy + dy) for dx in range(-2, 3) for dy in range(-1, 2)}
    marks = {}
    while len(cells) < target:
        wall = set()
        for (x, y) in cells:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c = (x + dx, y + dy)
                if c not in cells and c not in g.stones and c[1] > g.ground_y(c[0]) + 3:
                    wall.add(c)
        wall = sorted(wall)
        ws = []
        for (x, y) in wall:
            d = (((x - sx) / half_w) ** 2 + ((y - sy) / half_h) ** 2) ** 0.5
            mark = sum(marks.get((x + i, y + j), 0) for i in (-1, 0, 1) for j in (-1, 0, 1))
            nb = sum((x + i, y + j) in cells for i in (-1, 0, 1) for j in (-1, 0, 1))
            ws.append((1.0 + lobe * mark * mark) * nb / (1.0 + d ** (6 if lobe == 0 else 3)))
        c = rng.choices(wall, ws)[0]
        cells.add(c)
        for k in list(marks):
            marks[k] *= 0.985
        marks[c] = marks.get(c, 0) + 1.0
    return cells


def mixed_nest(seed, w=400, h=200, surface=40, lobe=1.0, n_hall=2):
    """A nest of the chosen kind: long flat lobed galleries near the top, one or two rounder
    brood halls deeper, shafts leaving from chamber edges, a couple of dead-end side galleries."""
    rng = random.Random(seed)
    g = Ground(w, h, seed, surface)
    ex = rng.randint(w // 3, 2 * w // 3)
    x, y = ex, surface
    chambers = []
    depth_steps = [rng.randint(16, 24), rng.randint(22, 30), rng.randint(26, 36), rng.randint(30, 40)]
    side = rng.choice((-1, 1))
    for i, d in enumerate(depth_steps[:2 + n_hall]):
        nx = max(30, min(w - 30, x + side * rng.randint(8, 26)))
        ny = min(h - 20, y + d)
        g.carve_line((x, y), (nx, ny), 4)
        hall = i >= 2
        if hall:      # rounder brood hall, deeper
            hw, hh = rng.uniform(14, 19), rng.uniform(8, 10)
        else:         # long flat gallery near the top, one to two ants high
            hw, hh = rng.uniform(36, 50), rng.uniform(3.0, 4.0)
        size = int(3.14 * hw * hh * 0.9)
        cells = grow_chamber(g, (nx, ny + 2), size, hw, hh, lobe, rng)
        g.dug |= cells
        chambers.append(cells)
        xs = [c[0] for c in cells]
        # next shaft leaves from an edge of this chamber
        x = max(xs) - 3 if rng.random() < 0.5 else min(xs) + 3
        y = max(c[1] for c in cells if c[0] == x) if any(c[0] == x for c in cells) else ny + 3
        side = -side if rng.random() < 0.6 else side
    # side galleries and dead ends off the galleries
    for cells in chambers[:2]:
        for _ in range(rng.randint(1, 2)):
            c = rng.choice(sorted(cells))
            ln = rng.randint(14, 34)
            dx = rng.choice((-1, 1))
            g.carve_line(c, (c[0] + dx * ln, c[1] + rng.randint(-4, 8)), 3)
    return g, ex, chambers


# ---------------------------------------------------------------- sprites and helpers

def worker(face="E", frame=0, view=((0, 1), 0)):
    key = (view[0], 0 if face == "E" else 4) if view[0] in ((0, 1), (0, -1)) else view
    return BANK.worker_side[frame][key]


def queen(face="E", frame=0):
    return BANK.queen_side[frame][((0, 1), 0 if face == "E" else 4)]


def on_floor(surf, spr, x_px, floor_px):
    surf.blit(spr, (x_px, floor_px - spr.get_height()))


def brood(stage):
    return BANK.brood[-1][stage]


def label(surf, text, pos, font=FONT, col=TXT):
    surf.blit(font.render(text, True, col), pos)


def zoom(s, k):
    return pygame.transform.scale(s, (s.get_width() * k, s.get_height() * k))


def panel(content, title, sub=None, chosen=False):
    pad = 10
    w = content.get_width() + 2 * pad
    h = content.get_height() + 2 * pad + 48
    p = pygame.Surface((w, h))
    p.fill(BG)
    label(p, title, (pad, 8), FONT_B, ACC if chosen else TXT)
    if sub:
        label(p, sub, (pad, 32), FONT, DIM)
    p.blit(content, (pad, 48 + pad))
    if chosen:
        pygame.draw.rect(p, ACC, p.get_rect(), 3)
    return p


def sheet(title, rows, note, out):
    gap = 14
    width = max(sum(p.get_width() for p in r) + gap * (len(r) + 1) for r in rows)
    height = 70 + sum(max(p.get_height() for p in r) + gap for r in rows) + 40
    s = pygame.Surface((width, height))
    s.fill((14, 15, 18))
    label(s, title, (gap, 14), pygame.font.Font(None, 38), TXT)
    label(s, note, (gap, 46), FONT, DIM)
    y = 70
    for r in rows:
        x = gap
        for p in r:
            s.blit(p, (x, y))
            x += p.get_width() + gap
        y += max(p.get_height() for p in r) + gap
    pygame.image.save(s, out)
    print("wrote", out, s.get_size())


def room(w, h, cells_fn, seed=1):
    """A close-up box of soil w x h cells with the dug cells from cells_fn(g)."""
    g = Ground(w, h, seed, surface=-20)
    cells_fn(g)
    return g


def flat_room(g, x0, x1, y0, y1, rng):
    """An uneven flat chamber: floor and ceiling wobble by a cell or two."""
    fl = y1
    cl = y0
    for x in range(x0, x1):
        if rng.random() < 0.25:
            fl = max(y1 - 1, min(y1 + 1, fl + rng.choice((-1, 1))))
        if rng.random() < 0.25:
            cl = max(y0 - 1, min(y0 + 1, cl + rng.choice((-1, 1))))
        taper = min(x - x0, x1 - 1 - x)
        top = cl + max(0, 3 - taper)
        for y in range(top, fl + 1):
            g.dug.add((x, y))
    return fl


# ---------------------------------------------------------------- sheet 1: phase 9 block 3

def sheet_phase9(out_dir):
    panels = []
    # Queen chamber: eggs and larvae with the queen, tenders around her. 6 cells high, as in the game.
    for opt, (name, sub, chosen) in enumerate((
            ("A  tenders in a ring", "3 workers close round her, facing her; eggs by her head, larvae beside, "
             "a nurse feeding a prey bit to a larva", True),
            ("B  tenders at head and gaster", "one feeds at her mouth, one grooms her gaster; piles a little further off",
             False))):
        g = room(100, 16, lambda g: None, seed=11 + opt)
        fl = flat_room(g, 4, 96, 5, 10, random.Random(3 + opt))
        s = g.draw()
        floor = (fl + 1) * 2
        qx = 92
        on_floor(s, queen("E"), qx, floor)
        if opt == 0:
            on_floor(s, worker("E"), qx - 17, floor)
            on_floor(s, worker("W", 1), qx + 25, floor)
            on_floor(s, worker("W"), qx + 41, floor)
        else:
            on_floor(s, worker("W"), qx + 21, floor)
            on_floor(s, worker("E", 1), qx - 13, floor)
        ex = qx + 58 if opt == 0 else qx + 62
        for i in range(9):
            s.blit(brood("egg"), (ex + (i % 5) * 2 + (i // 5), floor - 2 - (i // 5) * 2))
        lx = 16 if opt == 0 else 10
        for i in range(6):
            spr = brood(("larva", 2 - (i % 3)))
            s.blit(spr, (lx + i * 8, floor - spr.get_height()))
        on_floor(s, worker("W"), lx + 50, floor)
        s.blit(BANK.prey_sprite(), (lx + 48, floor - 4))
        panels.append(panel(zoom(s, 5), name, sub, chosen))
    pupae = []
    for opt, (name, sub, chosen) in enumerate((
            ("C  pupae laid in a row", "their own small chamber; cocoons side by side on the floor", True),
            ("D  pupae heaped", "their own small chamber; cocoons piled two or three high against the end wall",
             False))):
        g = room(60, 14, lambda g: None, seed=21 + opt)
        fl = flat_room(g, 3, 57, 4, 9, random.Random(7 + opt))
        s = g.draw()
        floor = (fl + 1) * 2
        p = brood("pupa")
        if opt == 0:
            for i in range(7):
                s.blit(p, (14 + i * 11, floor - 4))
        else:
            for cx, cy in ((0, 0), (9, 0), (18, 0), (27, 0), (4, 1), (13, 1), (22, 1), (9, 2)):
                s.blit(p, (70 + cx, floor - 4 - cy * 3))
        on_floor(s, worker("E"), 30 if opt else 92, floor)
        pupae.append(panel(zoom(s, 5), name, sub, chosen))
    sheet("Phase 9 block 3: brood by stage, queen with tenders, prey to larvae",
          [panels[:1], panels[1:], pupae],
          "Zoom 5 close-ups with the game's own sprites; chambers 6 cells high as in the game. "
          "Gold frame = what the run builds unless you pick another.",
          os.path.join(out_dir, "phase-9-block-3.png"))


# ---------------------------------------------------------------- sheet 2: phase 10

def sheet_phase10(out_dir):
    rows = []
    for lobe, nm, chosen in ((0.0, "A  smoother outlines", False), (3.0, "B  lobed, uneven outlines", True)):
        row = []
        for seed in (1, 2, 3):
            g, ex, _ = mixed_nest(100 + seed, w=280, h=190, surface=30, lobe=lobe)
            s = g.draw()
            row.append(panel(s, f"{nm}, world {seed}" if seed == 1 else f"world {seed}",
                             "galleries near the top, brood halls deeper" if seed == 1 else None,
                             chosen and seed == 1))
        rows.append(row)
    # Close-ups: pantry, entrances, backfill
    close = []
    # Pantry heap options
    for opt, (name, sub, chosen) in enumerate((
            ("P1  pantry: one heap", "seeds, prey bits, drops piled mid-floor; size follows the store", True),
            ("P2  pantry: low spread", "bits spread thin along the floor, a few drops by the walls", False))):
        g = room(80, 26, lambda g: None, seed=31 + opt)
        fl = flat_room(g, 4, 76, 8, 20, random.Random(11 + opt))
        s = g.draw()
        floor = (fl + 1) * 2
        r = random.Random(5)
        seed_s, drop_s, prey_s = BANK.store_sprite("S"), BANK.store_sprite("H"), BANK.prey_sprite()
        if opt == 0:
            for lay, cnt in enumerate((14, 11, 8, 5, 2)):
                for i in range(cnt):
                    spr = r.choice((seed_s, seed_s, drop_s, prey_s))
                    s.blit(spr, (60 + lay * 2 + i * 3 + r.randint(0, 1), floor - 2 - lay * 2 - spr.get_height() + 2))
        else:
            for i in range(26):
                spr = r.choice((seed_s, seed_s, drop_s, prey_s))
                s.blit(spr, (20 + i * 4 + r.randint(0, 2), floor - spr.get_height() - (2 if i % 5 == 0 else 0)))
        on_floor(s, worker("W"), 120, floor)
        close.append(panel(zoom(s, 3), name, sub, chosen))
    # Entrance mound options
    ent = []
    for opt, (name, sub, chosen) in enumerate((
            ("E1  extra entrance: small cone", "about 3 cells high, spoil on both sides of the hole", True),
            ("E2  extra entrance: crescent", "spoil thrown to one side only, flatter", False))):
        g = Ground(80, 40, 41 + opt, surface=16)
        g.carve_line((40, 16), (46, 39), 3)
        prof = ([0, 1, 1, 2, 2, 3, 3, 3, 2, 0, 0, 0, 2, 3, 3, 3, 2, 2, 1, 1, 0] if opt == 0 else
                [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 2, 3, 3, 2, 2, 1, 1, 1, 0])
        for i, hgt in enumerate(prof):
            x = 30 + i
            for k in range(hgt):
                g.spoil[(x, 15 - k)] = (x + k) % 3
        s = g.draw()
        on_floor(s, worker("E"), 98, 32)
        ent.append(panel(zoom(s, 3), name, sub, chosen))
    # Backfill options
    bf = []
    for opt, (name, sub, chosen) in enumerate((
            ("F1  backfilled tunnel shows", "packed spoil, a shade off the soil, readable as an old tunnel", True),
            ("F2  backfill blends in", "fills back to plain soil; only the open parts show", False))):
        g = room(80, 30, lambda g: g.carve_line((4, 8), (40, 12), 4), seed=51 + opt)
        for (x, y) in [(x, y) for x in range(40, 78) for y in range(10, 16)]:
            if abs(y - (12 + (x - 40) * 0.12)) < 2.2:
                if opt == 0:
                    g.spoil[(x, y)] = (x * 7 + y) % 3
        s = g.draw()
        bf.append(panel(zoom(s, 3), name, sub, chosen))
    sheet("Phase 10: mixed nests on three worlds, pantry, entrances, backfill",
          rows + [close, ent, bf],
          "Top rows: zoom 1 (2 px a cell) cross-sections grown by the prototype rule (seed cell, weighted wall picks, "
          "dig marks). Lower rows: zoom 3. Gold = the run's pick.",
          os.path.join(out_dir, "phase-10.png"))


# ---------------------------------------------------------------- sheet 3: phase 11

STEM = rgb("#5b7a34")
STEM_D = rgb("#4a6329")
BARK = rgb("#6b5640")
BARK_D = rgb("#54432f")
ROOT = rgb("#8a6a48")
LEAF = W_["blade"]


def shrub(kind, rng):
    """A shrub on a surface 240 x 200 px (fine px), ground at y 150. Returns the surface."""
    s = pygame.Surface((240, 200), pygame.SRCALPHA)
    gx, gy = 120, 150
    if kind == "bush":
        for i in range(7):
            a = -1.2 + i * 0.4
            ex, ey = gx + int(60 * a), gy - 50 - rng.randint(0, 20)
            pygame.draw.line(s, STEM_D, (gx + i - 3, gy), (ex, ey), 3)
        for _ in range(140):
            x = gx - 5 + int(max(-60, min(60, rng.gauss(0, 30))))
            y = gy - 62 + int(max(-40, min(45, rng.gauss(0, 18)))) + abs(x - gx) // 4
            pygame.draw.ellipse(s, LEAF[rng.randrange(4)], (x, y, 10, 7))
    elif kind == "sapling":
        pygame.draw.line(s, BARK, (gx, gy), (gx + 4, gy - 110), 6)
        pygame.draw.line(s, BARK_D, (gx - 2, gy), (gx + 2, gy - 110), 2)
        for (bx, by, ex, ey) in ((gx + 2, gy - 60, gx - 50, gy - 100), (gx + 3, gy - 80, gx + 55, gy - 115),
                                 (gx + 4, gy - 105, gx - 30, gy - 140)):
            pygame.draw.line(s, BARK, (bx, by), (ex, ey), 3)
            for _ in range(28):
                x = ex + int(rng.gauss(0, 13))
                y = ey + int(rng.gauss(0, 9))
                pygame.draw.ellipse(s, LEAF[rng.randrange(4)], (x, y, 11, 6))
    else:  # twiggy spreading
        for i in range(10):
            ang = -1.4 + i * 0.31
            ln = rng.randint(50, 90)
            ex, ey = gx + int(ln * ang * 0.9), gy - int(ln * (1 - abs(ang) * 0.45))
            pygame.draw.line(s, STEM, (gx, gy), (ex, ey), 2)
            for k in range(6):
                t = 0.4 + k * 0.1
                lx, ly = int(gx + (ex - gx) * t), int(gy + (ey - gy) * t)
                pygame.draw.ellipse(s, LEAF[rng.randrange(4)], (lx - 3, ly - 3, 8, 5))
    # roots below the ground
    for i in range(6):
        ang = -1.0 + i * 0.4
        px, py = gx, gy + 2
        for k in range(8):
            nx = px + int(ang * 6 + rng.randint(-2, 2))
            ny = py + rng.randint(4, 7)
            pygame.draw.line(s, ROOT, (px, py), (nx, ny), max(1, 3 - k // 3))
            px, py = nx, ny
    return s


def surface_scene(w=240, h=200, seed=1, ground=150):
    g = Ground(w // 2, h // 2, seed, surface=ground // 2)
    return g.draw()


# Creature side views, fine px (14 px = one worker ant). Letters map to colours below.
SPRINGTAIL = """
. . . . a a .
. . a a a a a
a a a a a a .
. l . l . l .
"""
SPRINGTAIL_C = {"a": rgb("#8f8a7a"), "l": rgb("#6e6a5e")}
WOODLOUSE = """
. . . . . g h g h g h g h g . . . . .
. . . g h g h g h g h g h g h g . . .
. . g h g h g h g h g h g h g h g a .
. g g g g g g g g g g g g g g g g g a
. . l . l . l . l . l . l . l . l . .
"""
WOODLOUSE_C = {"g": rgb("#5f6266"), "h": rgb("#787c82"), "a": rgb("#4a4c50"), "l": rgb("#3c3d40")}
LADYBIRD = """
. . . . r r r r r . . .
. . r r k r r r k r . .
. r r r r r k r r r w .
. r k r r r r r r k k k
. . r r r r r r r k k .
. . . l . l . . l . . .
"""
LADYBIRD_C = {"r": rgb("#c8321e"), "k": rgb("#141010"), "w": rgb("#f0ece0"), "l": rgb("#1a1414")}
BEETLE = """
. . . . . . . b b b b b b b b b . . . . . . . .
. . . . . b s s b b b b b b b b b b . . . . . .
. . . b b b b s s b b b b b b b b b b . t t . .
. . b b b b b b b b b b b b b b b b b t t t t a
. . . b b b b b b b b b b b b b b b b . t t . .
. . . . l . . l . . . l . . . l . . l . . . . .
. . . l . . . l . . . . l . . . l . . l . . . .
"""
BEETLE_C = {"b": rgb("#15161a"), "s": rgb("#3a3f52"), "t": rgb("#202126"), "a": rgb("#2a2b30"),
            "l": rgb("#26272c")}
APHID_A = """
. g g g .
g G G G g
g G G G g
. l . l .
"""
APHID_B = """
. . k . .
. G G G k
G G G G G
. l . l .
"""
APHID_C1 = {"g": rgb("#6fae4a"), "G": rgb("#9ad46a"), "l": rgb("#4e7a34"), "k": rgb("#4e7a34")}
APHID_C2 = {"g": rgb("#5a9a3c"), "G": rgb("#7cc050"), "l": rgb("#3c5e28"), "k": rgb("#3c5e28")}


def sheet_phase11(out_dir):
    rng = random.Random(11)
    shrubs = []
    for kind, (name, sub, chosen) in (("bush", ("S1  low round bush", "dense leaves, short roots; grass blades for scale", True)),
                                      ("sapling", ("S2  sapling", "thin trunk, three leafy branches", False)),
                                      ("twig", ("S3  spreading twigs", "open, many thin stems, small leaves", False))):
        s = surface_scene(seed=3)
        gr = random.Random(9)
        for bx in (14, 30, 196, 214, 226):
            hgt = gr.randint(70, 140)
            lean = gr.randint(-12, 12)
            pygame.draw.polygon(s, LEAF[gr.randrange(4)], [(bx - 3, 150), (bx + 3, 150), (bx + lean, 150 - hgt)])
        s.blit(shrub(kind, random.Random(4)), (0, 0))
        on_floor(s, worker("E"), 40, 150)
        shrubs.append(panel(zoom(s, 2), name, sub + "  (zoom 2)", chosen))
    # Aphids on a stem with an ant climbing
    aph = []
    for opt, (txt, col, name, sub, chosen) in enumerate((
            (APHID_A, APHID_C1, "A1  pale green, round", "on a stem; ant climbing, honeydew drop", True),
            (APHID_B, APHID_C2, "A2  mid green, with antennae", "a touch darker, reads as an insect closer up", False))):
        s = pygame.Surface((120, 110))
        s.fill(W_["sky"])
        pygame.draw.rect(s, W_["grass"][0], (0, 96, 120, 14))
        pygame.draw.line(s, W_["stalk"], (60, 96), (64, 4), 3)
        a = grid_surface(txt, col)
        r = random.Random(2)
        for i in range(9):
            s.blit(a, (64 + (i % 2) * 5, 18 + i * 6 + r.randint(0, 2)))
        climber = BANK.worker_side[0][((-1, 0), 6)]
        s.blit(climber, (60 - climber.get_width(), 50))
        s.blit(BANK.share_drop[-1], (70, 46))
        aph.append(panel(zoom(s, 4), name, sub, chosen))
    # Creatures
    cre = []
    for txt, col, name, sub in ((SPRINGTAIL, SPRINGTAIL_C, "Springtail", "prey: hops, carried home"),
                                (WOODLOUSE, WOODLOUSE_C, "Woodlouse", "slow, ignored"),
                                (LADYBIRD, LADYBIRD_C, "Ladybird", "near aphids, chased off"),
                                (BEETLE, BEETLE_C, "Ground beetle", "quick, ants avoid it")):
        s = pygame.Surface((80, 30))
        s.fill(W_["sky"])
        pygame.draw.rect(s, W_["grass"][1], (0, 24, 80, 2))
        pygame.draw.rect(s, W_["topsoil"][0], (0, 26, 80, 4))
        c = grid_surface(txt, col)
        on_floor(s, c, 6, 24)
        on_floor(s, worker("W"), 60, 24)
        cre.append(panel(zoom(s, 5), name, sub, True))
    # Wind: leaves and seed fluff
    s = surface_scene(w=240, h=120, seed=6, ground=100)
    r = random.Random(8)
    for i in range(7):
        x, y = 20 + i * 32 + r.randint(-6, 6), 30 + r.randint(0, 50)
        pygame.draw.ellipse(s, (rgb("#8a9a3a"), rgb("#b08a3a"), LEAF[2])[i % 3], (x, y, 7, 4))
    for i in range(5):
        x, y = 30 + i * 44, 20 + r.randint(0, 40)
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, -1), (-1, 1), (1, 1)):
            s.set_at((x + dx, y + dy), (226, 226, 218))
        s.set_at((x, y), (250, 250, 244))
    for i in range(3):
        pygame.draw.ellipse(s, rgb("#7a7a3a"), (40 + i * 70, 98, 7, 3))
    wind = panel(zoom(s, 3), "W  leaves and seed fluff in wind",
                 "leaves green, yellow and brown; fluff white; settled leaves fade", True)
    sheet("Phase 11: shrubs with roots, green aphids, climbing, creatures, wind",
          [shrubs, aph + [wind], cre],
          "Gold = the run's pick. Creatures at zoom 5 next to a worker (14 px long at zoom 1): springtail 7, ladybird 12, "
          "woodlouse 19, beetle 24 px; real ones are 0.5x, 1.5x, 2.5x and 3x an ant, kept smaller so ants stay the focus.",
          os.path.join(out_dir, "phase-11.png"))


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    os.makedirs(out, exist_ok=True)
    sheet_phase9(out)
    sheet_phase10(out)
    sheet_phase11(out)
