"""Ant farm module."""
import random

from modules.base import Module
from runner import sun

from . import config as C
from . import palette
from .colony import Colony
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
        self.colony = None
        self.rng = None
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
        self.rng = random.Random(self.seed ^ 0x5A17)
        self.colony = Colony(self.world, self.rng, self.settings.get("test_workers", 0))
        self.renderer = Renderer(self.world, palette.WORLD, self.sky, self.colony)

    def update(self, dt):
        self.sim_time += dt
        if self.colony:
            self.colony.update(dt)

    def draw(self, surface):
        return self.renderer.draw(surface)

    def handle_touch(self, x, y):
        self.last_tap = (x // C.SCALE, y // C.SCALE)

    def stats(self):
        c = self.colony.stats() if self.colony else {}
        return {
            "sim_time": round(self.sim_time, 3),
            "seed": self.seed,
            "dirty_cells": len(self.world.dirty) if self.world else 0,
            "sun_elev": round(self.sky.elev, 1) if self.sky else 0.0,
            "light": self.sky.light if self.sky else 1.0,
            "ants": c.get("ants", 0),
            "walking": c.get("walking", 0),
            "queen": c.get("queen", ""),
            "items": c.get("items", 0),
            "dug": c.get("dug", 0),
            "spoil": c.get("spoil", 0),
            "nav_builds": c.get("nav_builds", 0),
            "nav_ms": c.get("nav_ms", 0.0),
        }


def create(settings):
    return AntFarm(settings)
