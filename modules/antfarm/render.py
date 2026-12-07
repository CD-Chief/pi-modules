"""Draws the world: base surface of cells, scaled to the screen."""
import numpy as np
import pygame

from . import config as C
from . import world as W
from .config import COLORKEY  # noqa: F401


def build_lut(palette, light=1.0):
    lut = np.zeros((7, 3, 3), dtype=np.uint8)
    lut[:] = COLORKEY
    for mat, key in ((W.GRASS, "grass"), (W.TOPSOIL, "topsoil"),
                     (W.DIRT, "dirt"), (W.CLAY, "clay"), (W.STONE, "stone")):
        colors = palette[key]
        for i in range(3):
            lut[mat, i] = colors[i % len(colors)]
    lut[W.TUNNEL, :] = palette["tunnel"]
    if light != 1.0:
        keep = lut[W.AIR].copy()
        lut = np.rint(lut * light).astype(np.uint8)
        lut[W.AIR] = keep
    return lut


class Renderer:
    def __init__(self, world, palette, sky):
        self.world = world
        self.palette = palette
        self.sky = sky
        sky.refresh(force=True)
        self.light = sky.light
        self.lut = build_lut(palette, self.light)
        self.base = pygame.Surface((C.GRID_W, C.GRID_H))
        self.base.set_colorkey(COLORKEY)
        self.frame = None
        self.frame_size = None
        self.full_redraw()

    def full_redraw(self):
        w = self.world
        rgb = self.lut[w.cells, w.shade]            # (h, w, 3)
        pygame.surfarray.blit_array(self.base, rgb.transpose(1, 0, 2))
        w.dirty.clear()

    def set_light(self, light):
        """Rebuild the colour table when the ground light level changed."""
        if light == self.light:
            return False
        self.light = light
        self.lut = build_lut(self.palette, light)
        self.full_redraw()
        return True

    def draw(self, screen):
        """Returns False when nothing changed and the screen was left alone."""
        w = self.world
        changed = self.sky.refresh()
        if self.sky.move():
            changed = True
        if self.set_light(self.sky.light):
            changed = True
        if w.dirty:
            for x, y in w.dirty:
                self.base.set_at((x, y), tuple(self.lut[w.cells[y, x], w.shade[y, x]]))
            w.dirty.clear()
            changed = True
        size = screen.get_size()
        if (self.frame is None or self.frame_size != size
                or self.frame.get_bitsize() != screen.get_bitsize()):
            self.frame = pygame.Surface((C.GRID_W, C.GRID_H), 0, screen)
            self.frame_size = size
            changed = True
        if not changed:
            return False
        self.frame.blit(self.sky.surface, (0, 0))
        for c in self.sky.visible_clouds():
            self.frame.blit(c.sprite, (c.ix, c.y))
        self.frame.blit(self.base, (0, 0))
        pygame.transform.scale(self.frame, size, screen)
        return True
