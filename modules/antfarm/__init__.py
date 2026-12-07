"""Ant farm module."""
from modules.base import Module

from . import config as C
from . import palette
from .render import Renderer
from .world import World


class AntFarm(Module):
    stats_interval = C.STATS_INTERVAL

    def __init__(self, settings):
        self.settings = settings
        self.seed = settings.get("seed", 0)
        self.sim_time = 0.0
        self.world = None
        self.renderer = None
        self.last_tap = None

    def start(self):
        self.world = World(self.seed)
        self.renderer = Renderer(self.world, palette.WORLD)

    def update(self, dt):
        self.sim_time += dt

    def draw(self, surface):
        self.renderer.draw(surface)

    def handle_touch(self, x, y):
        self.last_tap = (x // C.SCALE, y // C.SCALE)

    def stats(self):
        return {
            "sim_time": round(self.sim_time, 3),
            "seed": self.seed,
            "dirty_cells": len(self.world.dirty) if self.world else 0,
        }


def create(settings):
    return AntFarm(settings)
