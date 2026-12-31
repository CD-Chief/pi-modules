"""Phase 13 caption look sheet 3: option E (turf clod, owner's pick 2026-12-26) with the
followed ant outlined, in three outline colours.

Frames: app screenshots from docs/design/phase-13-outline-shot.py (the outline is drawn from the
ant sprite's mask, as the game would), camera at zoom 3 on the followed ant.
Run: SDL_VIDEODRIVER=dummy python3 docs/design/phase-13-caption-sheet-3.py DIR
  DIR holds os{cream,grass,white}.png (surface) and on{cream,grass,white}.png (nest).
Writes docs/design/phase-13-captions-outline.png and -outline-close.png.
"""
import importlib.util
import os
import sys

import pygame

HERE = os.path.dirname(__file__)
_spec = importlib.util.spec_from_file_location("sheet2", os.path.join(HERE, "phase-13-caption-sheet-2.py"))
sheet2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sheet2)

OUT = os.path.join(HERE, "phase-13-captions-outline.png")
COLOURS = ("cream", "grass", "white")
SHOTS = [("os", "Forager", "following a trail"), ("on", "Forager", "carrying prey home")]
MID = (400, 240)     # the camera holds the followed ant in the middle


def main(d):
    pygame.init()
    f20, f24, f32 = (pygame.font.Font(None, n) for n in (20, 24, 32))
    head, gap, cw, ch = 40, 12, 300, 180
    sheet = pygame.Surface((800 * 2 + gap * 3, (480 + head) * 3 + gap * 4))
    sheet.fill((32, 34, 40))
    close = pygame.Surface((2 * cw + 3 * gap, 3 * (ch + head) + gap * 2))
    close.fill((32, 34, 40))
    for row, name in enumerate(COLOURS):
        y0 = gap + row * (480 + head + gap)
        label = f"E with a {name} outline round the followed ant"
        sheet.blit(f32.render(label, True, (235, 235, 235)), (gap, y0 + 8))
        cy0 = gap + row * (ch + head)
        close.blit(f24.render(name, True, (235, 235, 235)), (gap, cy0 + 10))
        for col, (pre, role, step) in enumerate(SHOTS):
            s = pygame.image.load(os.path.join(d, f"{pre}{name}.png"))
            sheet2.hide_badge(s)
            sheet2.option_e(s, MID, role, step, 0, f20, f24)
            sheet.blit(s, (gap + col * (800 + gap), y0 + head))
            crop = s.subsurface((MID[0] - 75, MID[1] - 45, 150, 90))
            close.blit(pygame.transform.scale(crop, (cw, ch)),
                       (gap + col * (cw + gap), cy0 + head))
    pygame.image.save(sheet, OUT)
    pygame.image.save(close, OUT.replace(".png", "-close.png"))
    print(OUT)


if __name__ == "__main__":
    main(sys.argv[1])
