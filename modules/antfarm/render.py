"""Draws the world: a 400x240 scene scaled once per change, then fine ants at screen pixels."""
import numpy as np
import pygame

from . import config as C
from . import world as W
from .config import COLORKEY  # noqa: F401
from .brood import pile_layout
from .sprites import SpriteBank, carry_pos, pellet_pos, place_fine


def build_lut(palette, light=1.0):
    lut = np.zeros((8, 3, 3), dtype=np.uint8)
    lut[:] = COLORKEY
    for mat, key in ((W.GRASS, "grass"), (W.TOPSOIL, "topsoil"),
                     (W.DIRT, "dirt"), (W.CLAY, "clay"), (W.STONE, "stone"),
                     (W.SPOIL, "spoil")):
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
    def __init__(self, world, palette, sky, colony=None):
        self.world = world
        self.colony = colony
        self.bank = SpriteBank() if colony is not None else None
        self.drawn_version = None
        self.blit_list = []
        self.blits_light = None
        self.pile_key = None
        self.pile_blits = []
        self.scene = None
        self.scene_builds = 0
        self.palette = palette
        self.sky = sky
        sky.refresh(force=True)
        self.light = sky.light
        self.lut = build_lut(palette, self.light)
        self.base = pygame.Surface((C.GRID_W, C.GRID_H))
        self.base.set_colorkey(COLORKEY)
        self.big = None              # the scene scaled to the screen, rebuilt only on change
        self.big_size = None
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
        if (self.big is None or self.big_size != size
                or self.big.get_bitsize() != screen.get_bitsize()):
            self.big = pygame.Surface(size, 0, screen)
            self.scene = pygame.Surface((C.GRID_W, C.GRID_H), 0, screen)
            self.big_size = size
            changed = True
        col = self.colony
        ants_changed = col is not None and col.version != self.drawn_version
        if not changed and not ants_changed:
            return False
        if changed:
            sc = self.scene
            sc.blit(self.sky.surface, (0, 0))
            for c in self.sky.visible_clouds():
                sc.blit(c.sprite, (c.ix, c.y))
            sc.blit(self.base, (0, 0))
            pygame.transform.scale(sc, size, self.big)
            self.scene_builds += 1
        if col is not None and (ants_changed or not self.blit_list
                                or self.blits_light != self.light):
            self._build_blits()
        screen.blit(self.big, (0, 0))
        if self.blit_list:
            screen.blits(self.blit_list, False)
        if col is not None:
            self.drawn_version = col.version
        return True

    def _build_blits(self):
        """Sprites at screen pixels (the world is drawn 2x)."""
        col, bank = self.colony, self.bank
        out = []
        for it in col.items:
            s = bank.wings_item if it["kind"] == "wings" else bank.refuse_sprite(it, self.light)
            out.append((s, place_fine(s.get_width(), s.get_height(), it["x"], it["y"], (0, -1))))
        key = (col.brood_rev, len(col.brood), self.light)
        if key != self.pile_key:
            self.pile_key = key
            self.pile_blits = [(bank.brood_sprite(b, self.light), (left, top))
                               for b, left, top in pile_layout(col.brood, col.nest)] \
                if col.brood and col.nest is not None else []
        out.extend(self.pile_blits)
        ants = col.workers if col.queen.phase == "dead" else col.workers + [col.queen]
        for a in ants:
            s = bank.sprite_for(a)
            normal = (0, -1) if a.kind == "queen" and a.winged else a.normal
            pos = place_fine(s.get_width(), s.get_height(), a.x, a.y, normal)
            out.append((s, pos))
            b = None
            if a.carrying == "pupa":
                b = bank.carried_pupa(a, self.light)
            elif a.carrying is not None:
                b = bank.carried_body(a)
            if b is not None:
                out.append((b, carry_pos(s.get_width(), s.get_height(), pos[0], pos[1],
                                         b.get_width(), b.get_height(), bank.facing(a))))
                continue
            p = bank.carried(a, self.light) if a.carrying is not None else None
            if p is not None:
                out.append((p, pellet_pos(s.get_width(), s.get_height(), pos[0], pos[1],
                                          bank.facing(a))))
        self.blit_list = out
        self.blits_light = self.light
