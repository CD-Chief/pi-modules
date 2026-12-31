"""The caption panel (a turf clod) and the outline round the followed ant.
The look is the approved sheets of phase 13 (docs/design/phase-13-*)."""
import random

import pygame

from .palette import FOLLOW, WORLD


def _walk(rng, n, hi):
    """A ragged edge: a random walk in whole cells, 0 to hi, that moves in runs (chunks)."""
    out, v = [], rng.randint(0, hi)
    while len(out) < n:
        run = rng.randint(1, 4)
        v = max(0, min(hi, v + rng.choice((-2, -1, 1, 2))))
        out += [v] * run
    return out[:n]


def clod(wc, hc, seed, fill, rim, specks, sod=False, bite=3):
    """A ragged soil panel wc x hc cells with a drop shadow, returned at screen size (2x)."""
    rng = random.Random(seed)
    s = pygame.Surface((wc + 2, hc + 2), pygame.SRCALPHA)
    top, bot = _walk(rng, wc, bite), _walk(rng, wc, bite)
    left, right = _walk(rng, hc, bite), _walk(rng, hc, bite)
    inside = set()
    for x in range(wc):
        for y in range(hc):
            if y < top[x] or y >= hc - bot[x] or x < left[y] or x >= wc - right[y]:
                continue
            inside.add((x, y))
    for (x, y) in inside:   # shadow one cell down and right
        s.set_at((x + 1, y + 1), FOLLOW["shadow"])
    for (x, y) in inside:
        edge = any((x + dx, y + dy) not in inside for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        c = rim if edge else (rng.choice(specks) if rng.random() < 0.16 else fill)
        s.set_at((x, y), c)
    if sod:   # grass tufts on the top edge, like a dug-up clod of turf
        g = WORLD["grass"] + WORLD["blade"][1:]
        for x in range(wc):
            y = min((yy for yy in range(hc) if (x, yy) in inside), default=None)
            if y is None:
                continue
            s.set_at((x, y), rng.choice(g))
            if rng.random() < 0.45:
                for k in range(1, rng.randint(2, 4)):
                    if y - k >= 0:
                        s.set_at((x, y - k), rng.choice(g))
    for _ in range(3):   # pebbles
        px, py = rng.randrange(3, wc - 4), rng.choice((hc - 5, 4))
        if (px, py) in inside and (px + 1, py) in inside:
            s.set_at((px, py), WORLD["stone"][0])
            s.set_at((px + 1, py), WORLD["stone"][1])
    return pygame.transform.scale(s, ((wc + 2) * 2, (hc + 2) * 2))


def build_caption(role, step):
    """Option E: a turf clod with the role and the step on one line."""
    if not pygame.font.get_init():
        pygame.font.init()
    font = pygame.font.Font(None, 20)
    r = font.render(role, True, FOLLOW["role"])
    t = font.render(step, True, FOLLOW["step"])
    wc = (r.get_width() + t.get_width() + 40) // 2
    card = clod(wc, 20, 11, WORLD["topsoil"][0], FOLLOW["rim"],
                WORLD["topsoil"][1:] + WORLD["dirt"][:1], sod=True, bite=2)
    y = 22 - r.get_height() // 2
    card.blit(r, (18, y))
    card.blit(t, (18 + r.get_width() + 6, y))
    return card


def ring(mask):
    """Mask of the pixels one step outside mask (8 neighbours), 1 px larger on each side."""
    w, h = mask.get_size()
    big = pygame.mask.Mask((w + 2, h + 2))
    for dx in (0, 1, 2):
        for dy in (0, 1, 2):
            big.draw(mask, (dx, dy))
    big.erase(mask, (1, 1))
    return big


def outline(parts, zoom):
    """The rings round an ant and what it carries. parts: [(sprite, (x, y))] in frame px, the
    ant first. Returns (surface, (dx, dy)), the offset in screen px from parts[0]'s top left
    times zoom."""
    x0 = min(x for _, (x, _) in parts)
    y0 = min(y for _, (_, y) in parts)
    w = max(x + sp.get_width() for sp, (x, _) in parts) - x0
    h = max(y + sp.get_height() for sp, (_, y) in parts) - y0
    mask = pygame.mask.Mask((w, h))
    for sp, (x, y) in parts:
        mask.draw(pygame.mask.from_surface(sp), (x - x0, y - y0))
    m = mask.scale((w * zoom, h * zoom))
    inner = ring(m)
    outer = ring(inner)
    outer.erase(inner, (1, 1))
    outer.erase(m, (2, 2))
    clear = (0, 0, 0, 0)
    surf = outer.to_surface(setcolor=FOLLOW["ring_dark"] + (255,), unsetcolor=clear)
    surf.blit(inner.to_surface(setcolor=FOLLOW["ring"] + (255,), unsetcolor=clear), (1, 1))
    px, py = parts[0][1]
    return surf, ((x0 - px) * zoom - 2, (y0 - py) * zoom - 2)
