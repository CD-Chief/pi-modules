"""Ant farm module."""
import random
import sys
import time

from modules.base import Module
from runner import savefile, sun

from . import config as C
from . import palette
from . import state
from .colony import Colony
from .sky import Sky
from .render import Renderer
from .world import World


class AntFarm(Module):
    stats_interval = C.STATS_INTERVAL
    save_interval = C.SAVE_INTERVAL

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
        self.save_path = settings.get("save_path")
        self.saves = 0
        self.save_ms = 0.0
        self.save_kb = 0.0
        self.resumed = False
        if "brood_speed" in settings:      # checks and screenshots only; not saved
            C.LIFE_DAY_S = C.LIFE_DAY_BASE / float(settings["brood_speed"] or 1.0)

    def start(self):
        loc = self.settings.get("location")
        if loc:
            location = (loc["lat"], loc["lon"])
        else:
            location = sun.default_location(sun.local_offset_hours())
        clock = sun.SkyClock(self.settings.get("sky_at"), self.settings.get("sky_speed", 1.0))
        self._build_world()
        self.sky = Sky(self.seed, location, clock)
        self.renderer = Renderer(self.world, palette.WORLD, self.sky, self.colony)

    def _build_world(self):
        if self.save_path and not self.settings.get("new_world"):
            got, src = savefile.read(self.save_path, state.restore)
            if got is not None:
                self.world, self.colony, self.sim_time = got
                self.seed = self.world.seed
                self.resumed = True
                name = "save" if src == "save" else "save.prev"
                print(f"resumed from {name}, sim time {self.sim_time:.0f} s")
        if not self.resumed:
            self.world = World(self.seed)
            rng = random.Random(self.seed ^ 0x5A17)
            self.colony = Colony(self.world, rng, self.settings.get("test_workers", 0))
            self.sim_time = 0.0
        self.rng = self.colony.rng

    def save(self):
        if not self.save_path or self.colony is None:
            return
        t0 = time.perf_counter()
        try:
            n = savefile.write(self.save_path, state.snapshot(self.world, self.colony, self.sim_time))
        except OSError as e:
            print(f"save failed ({type(e).__name__})", file=sys.stderr)
            return
        self.save_ms = round((time.perf_counter() - t0) * 1000, 1)
        self.save_kb = round(n / 1024, 1)
        self.saves += 1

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
            "grains": c.get("grains", 0),
            "nav_cache": len(self.colony.nav.cache) if self.colony else 0,
            "eggs": c.get("eggs", 0),
            "larvae": c.get("larvae", 0),
            "pupae": c.get("pupae", 0),
            "nanitics": c.get("nanitics", 0),
            "reserve": c.get("reserve", 0.0),
            "laid": c.get("laid", 0),
            "eaten": c.get("eaten", 0),
            "nurses": c.get("nurses", 0),
            "diggers": c.get("diggers", 0),
            "foragers": c.get("foragers", 0),
            "idle": c.get("idle", 0),
            "food": c.get("food", 0.0),
            "finds": c.get("finds", 0),
            "opened": c.get("opened", 0),
            "deaths_age": c.get("deaths_age", 0),
            "deaths_hunger": c.get("deaths_hunger", 0),
            "cleaners": c.get("cleaners", 0),
            "refuse_in": c.get("refuse_in", 0),
            "midden": c.get("midden", 0),
            "hunger": c.get("hunger", 0.0),
            "rooms": c.get("rooms", 0),
            "room_cells": c.get("room_cells", 0),
            "room_need": c.get("room_need", 0),
            "room_work": c.get("room_work", 0),
            "room_fails": c.get("room_fails", 0),
            "pupae_moved": c.get("pupae_moved", 0),
            "saves": self.saves,
            "save_ms": self.save_ms,
            "save_kb": self.save_kb,
        }


def create(settings):
    return AntFarm(settings)
