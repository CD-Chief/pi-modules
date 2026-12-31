"""Phase 13: a real app screenshot with one ant outlined, drawn from its sprite's mask.

Run: SDL_VIDEODRIVER=dummy python3 docs/design/phase-13-outline-shot.py CELL_X CELL_Y R,G,B \
        <main.py args incl. --screenshot>
Outlines the ant standing at cell (CELL_X, CELL_Y) in the save, at screen resolution after the
zoom: a 1 px ring in the colour given with a 1 px dark ring outside it, only on pixels outside the
ant (and what it carries), so the ant itself and the gaps between its legs stay as drawn. In the
game: the zoomed sprite's mask, cached per sprite frame and zoom step, drawn after the zoom.
"""
import os
import sys

import pygame

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import main  # noqa: E402
from modules.antfarm import render  # noqa: E402

DARK = (28, 18, 10)


def ring(mask):
    """Mask of the pixels one step outside mask (8 neighbours)."""
    w, h = mask.get_size()
    big = pygame.mask.Mask((w + 2, h + 2))
    for dx in (0, 1, 2):
        for dy in (0, 1, 2):
            big.draw(mask, (dx, dy))
    big.erase(mask, (1, 1))
    return big


def run(cx, cy, colour, argv):
    real_place = render.place_fine
    marks, got = {}, {}

    def place(w, h, x, y, normal):
        pos = real_place(w, h, x, y, normal)
        if (int(x), int(y)) == (cx, cy):
            marks[pos] = (w, h)
        return pos

    real_build = render.Renderer._build_blits

    def build(self):
        marks.clear()
        render.place_fine = place
        try:
            real_build(self)
        finally:
            render.place_fine = real_place
        # the ant's sprite and every blit drawn over its box (what it carries)
        for sp, pos in self.blit_list:
            if pos in marks:
                got["box"] = (pos[0] - 6, pos[1] - 6, sp.get_width() + 12, sp.get_height() + 12)
        if "box" in got:
            bx, by, bw, bh = got["box"]
            m = pygame.mask.Mask((bw, bh))
            for sp, (x, y) in self.blit_list:
                if (x, y) in marks:
                    m.draw(pygame.mask.from_surface(sp), (x - bx, y - by))
                    i = self.blit_list.index((sp, (x, y)))
                    for sp2, (x2, y2) in self.blit_list[i + 1:i + 4]:   # carried, drop
                        if abs(x2 - x) < 12 and abs(y2 - y) < 12:
                            m.draw(pygame.mask.from_surface(sp2), (x2 - bx, y2 - by))
                    break
            got["mask"] = m

    real_draw = render.Renderer.draw

    def draw(self, screen, view=None, badge=None):
        r = real_draw(self, screen, view, badge)
        if "mask" in got and view is not None:
            vx, vy, vw, vh, z = view
            bx, by, bw, bh = got["box"]
            m = got["mask"].scale((bw * z, bh * z))
            inner = ring(m)
            outer = ring(inner)
            outer.erase(inner, (1, 1))
            outer.erase(m, (2, 2))
            ox, oy = round((bx - vx) * z) - 2, round((by - vy) * z) - 2
            screen.blit(outer.to_surface(setcolor=DARK + (255,), unsetcolor=(0, 0, 0, 0)), (ox, oy))
            screen.blit(inner.to_surface(setcolor=colour + (255,), unsetcolor=(0, 0, 0, 0)),
                        (ox + 1, oy + 1))
        return r

    render.Renderer._build_blits = build
    render.Renderer.draw = draw
    main.main(argv)


if __name__ == "__main__":
    col = tuple(int(v) for v in sys.argv[3].split(","))
    run(int(sys.argv[1]), int(sys.argv[2]), col, sys.argv[4:])
