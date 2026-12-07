"""Ant farm module."""
from modules.base import Module
from runner import sun

from . import config as C
from . import palette
from .sky import Sky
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
        self.sky = None
        self.last_tap = None

    def start(self):
        self.world = World(self.seed)
        loc = self.settings.get("location")
        if loc:
            location = (loc["lat"], loc["lon"])
        else:
            location = sun.default_location(sun.local_offset_hours())
        clock = sun.SkyClock(self.settings.get("sky_at"), self.settings.get("sky_speed", 1.0))
        self.sky = Sky(self.seed, location, clock)
        self.renderer = Renderer(self.world, palette.WORLD, self.sky)

    def update(self, dt):
        self.sim_time += dt

    def draw(self, surface):
        return self.renderer.draw(surface)

    def handle_touch(self, x, y):
        self.last_tap = (x // C.SCALE, y // C.SCALE)

    def stats(self):
        return {
            "sim_time": round(self.sim_time, 3),
            "seed": self.seed,
            "dirty_cells": len(self.world.dirty) if self.world else 0,
            "sun_elev": round(self.sky.elev, 1) if self.sky else 0.0,
            "light": self.sky.light if self.sky else 1.0,
        }


def create(settings):
    return AntFarm(settings)
