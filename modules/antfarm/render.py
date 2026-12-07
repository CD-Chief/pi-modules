"""Draws the world: base surface of cells, scaled to the screen."""
import numpy as np
import pygame

from . import config as C
from . import world as W

COLORKEY = (255, 0, 255)


def build_lut(palette):
    lut = np.zeros((7, 3, 3), dtype=np.uint8)
    lut[:] = COLORKEY
    for mat, key in ((W.GRASS, "grass"), (W.TOPSOIL, "topsoil"),
                     (W.DIRT, "dirt"), (W.CLAY, "clay"), (W.STONE, "stone")):
        colors = palette[key]
        for i in range(3):
            lut[mat, i] = colors[i % len(colors)]
    lut[W.TUNNEL, :] = palette["tunnel"]
    return lut


class Renderer:
    def __init__(self, world, palette):
        self.world = world
        self.palette = palette
        self.lut = build_lut(palette)
        self.base = pygame.Surface((C.GRID_W, C.GRID_H))
        self.base.set_colorkey(COLORKEY)
        self.frame = None
        self.full_redraw()

    def full_redraw(self):
        w = self.world
        rgb = self.lut[w.cells, w.shade]            # (h, w, 3)
        pygame.surfarray.blit_array(self.base, rgb.transpose(1, 0, 2))
        w.dirty.clear()

    def draw(self, screen):
        w = self.world
        if w.dirty:
            for x, y in w.dirty:
                self.base.set_at((x, y), tuple(self.lut[w.cells[y, x], w.shade[y, x]]))
            w.dirty.clear()
        if self.frame is None or self.frame.get_bitsize() != screen.get_bitsize():
            self.frame = pygame.Surface((C.GRID_W, C.GRID_H), 0, screen)
        self.frame.fill(self.palette["sky"])
        self.frame.blit(self.base, (0, 0))
        pygame.transform.scale(self.frame, screen.get_size(), screen)
