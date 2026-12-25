"""Phase 13 caption look sheet: three ways to show what a followed ant is doing.

Run: SDL_VIDEODRIVER=dummy python3 docs/design/phase-13-caption-sheet.py SURFACE.png NEST.png
Writes docs/design/phase-13-captions.png. The two frames are app screenshots at zoom 3
(owner's old colony, 2026-12-25) with the followed ant at the given point.
"""
import os
import sys

import pygame

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from modules.antfarm.palette import UI  # noqa: E402

ALPHA = 215
OUT = os.path.join(os.path.dirname(__file__), "phase-13-captions.png")
# (frame, followed ant point, role, step, seconds left of the follow)
SHOTS = [(0, (410, 224), "Forager", "heading out to search", 74),
         (1, (560, 376), "Nurse", "feeding a larva", 31)]


def hide_badge(s):
    """The manual badge does not show while the director follows an ant."""
    s.blit(s.subsurface((560, 8, 140, 28)).copy(), (660, 8))


def pill(parts, font, pad=9, gap=6):
    imgs = [font.render(t, True, c) for t, c in parts]
    h = max(i.get_height() for i in imgs) + 8
    w = pad * 2 + sum(i.get_width() for i in imgs) + gap * (len(imgs) - 1)
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(s, UI["panel"] + (ALPHA,), s.get_rect(), border_radius=h // 2)
    x = pad
    for i in imgs:
        s.blit(i, (x, (h - i.get_height()) // 2))
        x += i.get_width() + gap
    return s


def brackets(s, p, r=18, l=7, c=(240, 236, 220)):
    x, y = p
    for dx in (-1, 1):
        for dy in (-1, 1):
            cx, cy = x + dx * r, y + dy * r
            pygame.draw.line(s, c, (cx, cy), (cx - dx * l, cy), 2)
            pygame.draw.line(s, c, (cx, cy), (cx, cy - dy * l), 2)


def option_a(s, p, role, step, left, f20, f24):
    """A: a pill bottom left, like the zoom badge. No marker; the ant is in the middle."""
    b = pill([(role, UI["accent"]), (step, UI["text"])], f20)
    s.blit(b, (12, 480 - 12 - b.get_height()))


def option_b(s, p, role, step, left, f20, f24):
    """B: a small card top left, role over step, a thin bar for the time left; corner
    brackets round the ant."""
    r = f24.render(role, True, UI["accent"])
    t = f20.render(step, True, UI["text"])
    w = max(r.get_width(), t.get_width()) + 24
    card = pygame.Surface((w, 56), pygame.SRCALPHA)
    pygame.draw.rect(card, UI["panel"] + (ALPHA,), card.get_rect(), border_radius=8)
    card.blit(r, (12, 8))
    card.blit(t, (12, 30))
    bw = int((w - 24) * left / 120)
    pygame.draw.rect(card, UI["dim"], (12, 50, w - 24, 2))
    pygame.draw.rect(card, UI["accent"], (12, 50, bw, 2))
    s.blit(card, (12, 12))
    brackets(s, p)


def option_c(s, p, role, step, left, f20, f24):
    """C: no panel, text with a dark outline low in the middle; a small pointer over the ant."""
    msg = f"{role}: {step}"
    fg = f24.render(msg, True, UI["text"])
    sh = f24.render(msg, True, UI["panel"])
    x, y = (800 - fg.get_width()) // 2, 480 - 22 - fg.get_height()
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1), (-1, 1), (1, -1)):
        s.blit(sh, (x + dx, y + dy))
    s.blit(fg, (x, y))
    ax, ay = p[0], p[1] - 18
    pygame.draw.polygon(s, UI["panel"], [(ax - 7, ay - 9), (ax + 7, ay - 9), (ax, ay + 1)])
    pygame.draw.polygon(s, UI["accent"], [(ax - 5, ay - 8), (ax + 5, ay - 8), (ax, ay - 1)])


def main(paths):
    pygame.init()
    f20, f24, f32 = (pygame.font.Font(None, n) for n in (20, 24, 32))
    frames = [pygame.image.load(p) for p in paths]
    for f in frames:
        hide_badge(f)
    opts = [("A  pill, bottom left (like the zoom badge)", option_a),
            ("B  card top left, time bar, brackets round the ant", option_b),
            ("C  outlined text, bottom middle, pointer over the ant", option_c)]
    head, gap = 40, 12
    sheet = pygame.Surface((800 * 2 + gap * 3, (480 + head) * 3 + gap * 4))
    sheet.fill((32, 34, 40))
    for row, (label, fn) in enumerate(opts):
        y0 = gap + row * (480 + head + gap)
        sheet.blit(f32.render(label, True, (235, 235, 235)), (gap, y0 + 8))
        for col, (fi, p, role, step, left) in enumerate(SHOTS):
            s = frames[fi].copy()
            fn(s, p, role, step, left, f20, f24)
            sheet.blit(s, (gap + col * (800 + gap), y0 + head))
    pygame.image.save(sheet, OUT)
    print(OUT)


if __name__ == "__main__":
    main(sys.argv[1:3])
