"""Phase 14 seasons look sheet: one spot of the farm in the four colony seasons.

Run: SDL_VIDEODRIVER=dummy python3 docs/design/phase-14-season-sheet.py FULL.png EMPTY.png SAVE VX VY Z
  FULL.png: app screenshot (zoom Z, view top left VX,VY in frame px); EMPTY.png: the same with
  the surface ants taken out of the save (winter); SAVE: the save, for the soil line.
Writes docs/design/phase-14-seasons.png. The season looks are drawn over real frames by recolouring
the plant greens and the sky; in the game they would be palette sets per season, swapped at a
season change (no per-frame cost).
"""
import json
import os
import random
import sys

import numpy as np
import pygame

OUT = os.path.join(os.path.dirname(__file__), "phase-14-seasons.png")


def hx(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


# Ramps, dark to light: plant greens map onto these by brightness.
RAMPS = {
    "spring": [hx(c) for c in ("#4f8a2c", "#69a83a", "#86c24a", "#a6d862")],
    "autumn": [hx(c) for c in ("#6e5a24", "#9a7a2e", "#c09a3c", "#d8b85a")],
    "autumn_leaf": [hx(c) for c in ("#8a3a1e", "#b4552a", "#d07a2c", "#e4a83a")],
    "winter": [hx(c) for c in ("#5f6656", "#787e6c", "#959a88", "#b2b5a6")],
}
SKY = {"spring": hx("#86b8e4"), "winter": hx("#b4c3cf")}
SNOW, SNOW_SHADE, FROST = hx("#f4f8fa"), hx("#d6e0ea"), hx("#e6eef4")
LEAVES = [hx(c) for c in ("#c8642a", "#d88e2e", "#a8442a", "#e0b040")]
FLOWERS = [hx(c) for c in ("#f4f0e0", "#f2d04a", "#f4f0e0")]


def masks(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    green = (g > r + 12) & (g > b + 5)
    sky = (b > g) & (g > r) & (b > 170) & (b - r > 50)
    return green, sky


def ramp(a, m, colours):
    """Recolour pixels m by brightness onto the ramp (keeps the blade shading)."""
    lum = a[..., 1][m]
    lo, hi = np.percentile(lum, 3), np.percentile(lum, 97)
    t = np.clip((lum - lo) / max(1.0, hi - lo), 0, 0.999) * (len(colours) - 1)
    i = t.astype(int)
    f = (t - i)[:, None]
    c = np.array(colours)
    a[m] = c[i] * (1 - f) + c[np.minimum(i + 1, len(colours) - 1)] * f


def hide_badge(s):
    s.blit(s.subsurface((700, 40, 100, 30)).copy(), (700, 6))


def soil_line(save, vx, vy, z):
    """Screen y of the soil top for every screen column."""
    sf = save["world"]["surface"]
    return [int((2 * sf[int((vx + x / z) // 2)] - vy) * z) for x in range(800)]


def cell(a, x, y, colour, z=2):
    a[x - x % z:x - x % z + z, y - y % z:y - y % z + z] = colour


def season(name, src, top, rng):
    a = pygame.surfarray.array3d(src).astype(float)   # [x, y, rgb]
    green, sky = masks(a)
    above_soil = np.zeros_like(green)
    for x in range(800):
        above_soil[x, :max(0, top[x] + 5)] = True
    plants = green & above_soil
    if name == "spring":
        ramp(a, plants, RAMPS["spring"])
        a[sky] = a[sky] * 0.6 + SKY["spring"] * 0.4
        for _ in range(70):   # small flowers on blade tips and in the grass
            x = rng.randrange(0, 800)
            ys = np.nonzero(plants[x])[0]
            if len(ys):
                y = int(ys[0]) if rng.random() < 0.5 else int(rng.choice(ys[ys > top[x] - 24])) \
                    if (ys > top[x] - 24).any() else int(ys[0])
                cell(a, x, y, FLOWERS[rng.randrange(3)])
    elif name == "autumn":
        shrub = plants.copy()
        shrub[:690] = False
        shrub[:, :70] = False
        shrub &= a[..., 1] < 175   # the shrub's leaves and stems, not the pale blades
        clover = plants.copy()
        clover[:220] = False
        clover[430:] = False
        clover[:, 160:] = False
        leafy = shrub | clover
        ramp(a, plants & ~leafy, RAMPS["autumn"])
        ramp(a, leafy, RAMPS["autumn_leaf"])
        for _ in range(26):   # fallen leaves on the soil, a few blowing
            x = rng.randrange(0, 798)
            y = top[x] - 2 if rng.random() < 0.75 else rng.randrange(40, max(41, top[x] - 30))
            c = LEAVES[rng.randrange(4)]
            cell(a, x, y, c)
            cell(a, x + 2, y, c * 0.85)
    elif name == "winter":
        ramp(a, plants, RAMPS["winter"])
        # frost on the upper edges of plants (sky just above)
        up = np.zeros_like(plants)
        up[:, 2:] = sky[:, :-2]
        a[plants & up] = FROST
        a[sky] = a[sky] * 0.3 + SKY["winter"] * 0.7
        # snow on the soil, in cells, ragged, 3 to 7 cells deep
        depth = 5
        for x in range(0, 800, 2):
            if rng.random() < 0.35:
                depth = max(3, min(7, depth + rng.choice((-1, 1))))
            t = top[x]
            for k in range(depth * 2):
                y = t - 1 - k
                if 0 <= y < 480:
                    c = SNOW_SHADE if k < 2 else (SNOW if k < depth * 2 - 1 else hx('#ffffff'))
                    a[x:x + 2, y] = c
        for _ in range(60):   # falling flakes
            x, y = rng.randrange(0, 800), rng.randrange(0, 200)
            if sky[x, y]:
                cell(a, x, y, SNOW)
    out = pygame.Surface((800, 480))
    pygame.surfarray.blit_array(out, np.clip(a, 0, 255).astype(np.uint8))
    return out


def main(full_p, empty_p, save_p, vx, vy, z):
    pygame.init()
    f22, f32 = pygame.font.Font(None, 22), pygame.font.Font(None, 32)
    full, empty = pygame.image.load(full_p), pygame.image.load(empty_p)
    for s in (full, empty):
        hide_badge(s)
    top = soil_line(json.load(open(save_p)), vx, vy, z)
    rows = [("Spring", "about 20 real hours", "fresh light greens, flowers; the queen lays again, brood grows fast", full),
            ("Summer", "about 36 real hours", "today's look, the busiest time", full),
            ("Autumn", "about 21 real hours", "grass turns gold, leaves rust and fall, foragers stock the pantry", full),
            ("Winter", "about 12 real hours", "frost and snow (real rain shows as snow), nobody outside, the colony waits deep down with larvae", empty)]
    head, gap = 56, 12
    sheet = pygame.Surface((800 * 2 + gap * 3, (480 + head) * 2 + gap * 3))
    sheet.fill((32, 34, 40))
    rng = random.Random(14)
    for i, (name, length, note, src) in enumerate(rows):
        x0, y0 = gap + (i % 2) * (800 + gap), gap + (i // 2) * (480 + head + gap)
        sheet.blit(f32.render(f"{name}  ({length})", True, (235, 235, 235)), (x0, y0 + 4))
        sheet.blit(f22.render(note, True, (170, 176, 188)), (x0, y0 + 32))
        img = src.copy() if name == "Summer" else season(name.lower(), src, top, rng)
        sheet.blit(img, (x0, y0 + head))
    pygame.image.save(sheet, OUT)
    print(OUT)


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], a[2], float(a[3]), float(a[4]), int(a[5]))
