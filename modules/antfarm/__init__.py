"""Ant farm module."""
import json
import logging
import os
import random
import sys
import time

from modules.base import Module
from runner import openmeteo, savefile, sun

from . import config as C
from . import flight as FL
from . import winged as WG
from . import food as FD
from . import palette
from . import traits as TR
from . import workers as WK
from . import spider as SP
from . import bigprey as BP
from . import flood as FO
from . import earthworm as EW
from . import hollows as HO
from . import intruder as IN
from . import state
from . import camera as camera_mod
from .camera import Camera
from .colony import Colony
from .director import Director
from .follow import build_caption
from .sky import Sky, daylight
from .render import Renderer, build_badge
from .sign import Sign
from .sign_look import Board
from .weather import Weather
from .world import World


class AntFarm(Module):
    stats_interval = C.STATS_INTERVAL
    save_interval = C.SAVE_INTERVAL

    def __init__(self, settings, mono=time.monotonic):
        self.settings = settings
        self.mono = mono         # real clock for the tap-to-drop wait (injectable for tests)
        self.drop_at = None      # (cell x, cell y, tap time) of a pending food drop
        self.seed = settings.get("seed", 0)
        self.sim_time = 0.0
        self.world = None
        self.renderer = None
        self.sky = None
        self.colony = None
        self.rng = None
        self.last_tap = None
        self.sign_tap = False    # the last tap was for the sign
        self.save_path = settings.get("save_path")
        self.saves = 0
        self.save_ms = 0.0
        self.save_kb = 0.0
        self.resumed = False
        self.end_left = 0.0      # sim s of the end card left
        self.summary = None      # the ended colony's numbers while the card shows
        self.camera = None       # in memory only; a restart starts on auto
        self.badges = {}         # zoom step -> manual badge surface
        self.captions = {}       # (role, step) -> follow caption surface
        self.follows_seen = 0    # director follows at the last stats record
        self.cam_seen = (0, 0)   # camera touches and backs at the last stats record
        self.director = None     # in memory only; a restart starts on a wide shot
        self.sign = Sign()       # what comes next, and the news (saved)
        self.board = Board(mono)
        self.weather = None      # simulated or live weather, not saved
        self.fetcher = None      # live weather source (Open-Meteo), kept across new worlds
        self.wx_src = None       # weather source at the last source-change check
        self.shots_seen = 0      # director shots at the last stats record
        if "brood_speed" in settings:      # checks and screenshots only; not saved
            C.LIFE_DAY_S = C.LIFE_DAY_BASE / float(settings["brood_speed"] or 1.0)

    def start(self):
        loc = self.settings.get("location")
        if loc:
            location = (loc["lat"], loc["lon"])
        else:
            location = sun.default_location(sun.local_offset_hours())
        clock = sun.SkyClock(self.settings.get("sky_at"), self.settings.get("sky_speed", 1.0))
        self.camera = Camera()
        self.director = Director(self.seed)
        self._build_world()
        self.director.reset(self.colony)
        self.camera.set_target(*self.director.target())
        self.camera.snap()
        at = self.settings.get("camera_at")
        if at:
            self.camera.set_view(*at)
        if self.weather is None:      # a new world keeps the weather and the sky
            self.fetcher = self._live_source(loc, clock)
            self.weather = Weather(self.seed, self.settings.get("weather_fixed"),
                                   live=self.fetcher, lat=location[0],
                                   water=self.settings.get("water", False))
        self.sky = Sky(self.seed, location, clock, weather=self.weather,
                       water=self.settings.get("water", False))
        self.renderer = Renderer(self.world, palette.WORLD, self.sky, self.colony,
                                     trails=self.settings.get("trails", False),
                                     season=self.settings.get("season"))

    def _live_source(self, loc, clock):
        """A started live weather fetcher, or None when live weather is off."""
        if not (self.settings.get("weather_live") and loc and clock.live):
            return None
        lat, lon = loc["lat"], loc["lon"]
        if (lat, lon) == (0.0, 0.0):
            return None
        factory = self.settings.get("live_factory") or openmeteo.Fetcher
        fetcher = factory(lat, lon)
        fetcher.start()
        return fetcher

    def stop(self):
        if self.fetcher is not None:
            self.fetcher.stop()

    def _build_world(self):
        if self.save_path and not self.settings.get("new_world"):
            got, src = savefile.read(self.save_path,
                                     lambda d: (state.restore(d), state.end_of(d),
                                                state.news_of(d)))
            if got is not None:
                (self.world, self.colony, self.sim_time), (self.end_left, self.summary), news = got
                self.sign.news = news
                self.seed = self.world.seed
                self.resumed = True
                if self.settings.get("spider"):
                    SP.demo(self.colony)
                if self.settings.get("hunt"):
                    BP.demo(self.colony, self.settings["hunt"])
                if self.settings.get("beetle"):
                    IN.demo(self.colony)
                if self.settings.get("flood"):
                    FO.demo(self.colony)
                if self.settings.get("hollow"):
                    HO.demo(self.colony)
                if self.settings.get("worm"):
                    EW.demo(self.colony)
                if self.settings.get("flight"):
                    FL.demo(self.colony)
                if self.settings.get("winged"):
                    WG.demo(self.colony)
                name = "save" if src == "save" else "save.prev"
                print(f"resumed from {name}, sim time {self.sim_time:.0f} s")
                self._realign_clock()
        if not self.resumed:
            self.sim_time = 0.0
            self.new_world(self.seed)
        how = "new" if getattr(self.colony, "traits_saved", None) is None else \
            ("saved" if self.colony.traits_saved else "rolled on load")
        logging.getLogger("farm").info("traits %s (%s)", TR.line(self.colony.traits), how)

    def _realign_clock(self):
        """Events are stamped on start_t + t but the director ages them on sim_time. A
        colony whose save lacked t (or lags otherwise) would score every event as old."""
        col = self.colony
        if self.summary is not None or col is None:
            return
        off = col.start_t + col.t - self.sim_time
        if abs(off) > 1.0:
            col.start_t = self.sim_time - col.t
            logging.getLogger("farm").info("colony clock realigned by %.0f s", -off)

    def new_world(self, seed, number=1):
        """A fresh world and colony (a new queen flying in); the sky stays. The old world,
        colony and renderer are dropped."""
        self.world = self.colony = self.renderer = None
        self.seed = seed
        self.world = World(seed)
        rng = random.Random(seed ^ 0x5A17)
        self.colony = Colony(self.world, rng, self.settings.get("test_workers", 0))
        if C.HOLLOWS_ON:
            HO.place(self.world, self.colony.queen.lx)
            self.world.dirty.clear()         # no renderer yet: the first one builds it all
        self.world.worms = C.WORMS_ON
        self.colony.traits = TR.roll(seed) if C.TRAITS_ON else TR.base()
        self.colony.traits_saved = None
        self.colony.number = number
        self.colony.start_t = self.sim_time
        if self.settings.get("spider"):
            SP.demo(self.colony)
        if self.settings.get("hunt"):
            BP.demo(self.colony, self.settings["hunt"])
        if self.settings.get("beetle"):
            IN.demo(self.colony)
        if self.settings.get("flood"):
            FO.demo(self.colony)
        if self.settings.get("hollow"):
            HO.demo(self.colony)
        if self.settings.get("worm"):
            EW.demo(self.colony)
        if self.settings.get("flight"):
            FL.demo(self.colony)
        if self.settings.get("winged"):
            WG.demo(self.colony)
        self.rng = self.colony.rng
        self.sign.reset()
        if number > 1:
            self.sign.note("A new queen flew in")
        self.end_left = 0.0
        self.summary = None
        if self.camera is not None:
            self.camera.to_auto()
        if self.director is not None:
            self.director.reset(self.colony)
        self._feed_weather()
        if self.sky is not None:
            self.renderer = Renderer(self.world, palette.WORLD, self.sky, self.colony,
                                     trails=self.settings.get("trails", False),
                                     season=self.settings.get("season"))

    def history_path(self):
        return os.path.join(os.path.dirname(os.path.abspath(self.save_path)), "colonies.jsonl") \
            if self.save_path else None

    def write_history(self, summary):
        """Append one line to colonies.jsonl beside the save, keeping the last HISTORY_MAX."""
        path = self.history_path()
        if path is None:
            return
        try:
            lines = []
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    lines = [ln for ln in f.read().splitlines() if ln.strip()]
            lines.append(json.dumps(summary, separators=(",", ":")))
            lines = lines[-C.HISTORY_MAX:]
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
            os.replace(tmp, path)
        except OSError as e:
            print(f"history write failed ({type(e).__name__})", file=sys.stderr)

    def end_colony(self):
        self.summary = self.colony.summary()
        nest = self.colony.nest
        x = WK.entrance_x(nest) if nest is not None else C.GRID_W // 2
        self.colony.events.emit("end", x, self.world.surface[x])
        self.write_history(self.summary)
        self.sign.note("The colony died out")
        self.end_left = C.END_S

    def save(self):
        if not self.save_path or self.colony is None:
            return
        t0 = time.perf_counter()
        try:
            n = savefile.write(self.save_path, state.snapshot(
                self.world, self.colony, self.sim_time, self.end_left, self.summary,
                self.sign.news))
        except OSError as e:
            print(f"save failed ({type(e).__name__})", file=sys.stderr)
            return
        self.save_ms = round((time.perf_counter() - t0) * 1000, 1)
        self.save_kb = round(n / 1024, 1)
        self.saves += 1

    def update(self, dt):
        self.sim_time += dt
        self._drop_pending()
        if self.summary is not None:
            self.end_left = max(0.0, self.end_left - dt)
            if self.end_left <= 0:
                self.new_world(self.colony.rng.randrange(2 ** 31), self.colony.number + 1)
                self.save()
            self._direct()
            return
        if self.colony:
            self._feed_weather()
            self.colony.update(dt)
            self.sign.step(self.colony)
            if self.colony.ended():
                self.end_colony()
            self._direct()

    def _feed_weather(self):
        """The colony sees the weather (it moves only when the sky refreshes, on draw)."""
        w = self.weather
        if w is not None and self.colony is not None:
            sun = day = None
            if self.sky is not None:
                day = daylight(self.sky.elev)
                sun = day * (1 - w.cover)
            self.colony.set_weather(w.state, w.strength, w.rain, w.wind, w.temp, sun, day,
                                    w.wet, self.sky.dew if self.sky is not None else 0.0)
        if w is not None and self.fetcher is not None and w.src != self.wx_src:
            log = logging.getLogger("farm")
            if w.src == "live":
                log.info("weather live")
            elif self.wx_src == "live":
                log.info("weather offline (%s)", self.fetcher.error or "stale")
            self.wx_src = w.src

    def _direct(self):
        if self.director is None or self.colony is None:
            return
        col = self.colony
        target = self.director.step(self.sim_time, col.events,
                                    lambda a: a is col.queen or a in col.workers or a is col.creature
                                    or a is col.spider or a is col.quarry
                                    or a is col.intruder or a is col.worm or a in col.flyers
                                    or a in col.winged or a in col.extra_queens, col)
        if self.camera is not None:
            self.camera.set_target(*target)

    def draw(self, surface):
        self.renderer.set_end(self.summary, self.end_left)
        cam = self.camera
        if cam.last_tick is None and cam.mode == "auto" and self.director is not None:
            cam.set_target(*self.director.target())     # the first frame is on the shot,
            cam.snap()                                  # not easing toward it from the start
        cam.tick()
        view = cam.view() + (cam.zoom,)
        badge = None
        if cam.mode == "manual" and self.summary is None:
            badge = self.badges.get(cam.zoom)
            if badge is None:
                badge = self.badges[cam.zoom] = build_badge(cam.zoom)
        ant, caption = None, None
        d = self.director
        if (cam.mode == "auto" and self.summary is None and d is not None
                and d.kind == "follow" and d.ant is not None):
            ant, caption = d.ant, self._caption(d.caption)
        signs = self.board.blits(None if self.summary is not None else self.sign.line,
                                 self.sign.rows)
        return self.renderer.draw(surface, view, badge, ant, caption, signs)

    def _caption(self, text):
        if text is None:
            return None
        surf = self.captions.get(text)
        if surf is None:
            if len(self.captions) >= C.CAPTIONS_MAX:
                self.captions.clear()
            surf = self.captions[text] = build_caption(*text)
        return surf

    def _drop_pending(self):
        if self.drop_at is None:
            return
        cx, cy, t = self.drop_at
        if self.mono() - t < C.FOOD_TAP_WAIT_S:
            return
        self.drop_at = None
        if self.summary is None and self.colony is not None:
            FD.drop(self.colony, cx, cy)

    def to_cell(self, sx, sy):
        """A screen point to the cell under it, through the camera's view (zoom and pan)."""
        cam = self.camera
        if cam is None:     # no camera: the screen-sized view on the frame centre
            vx = (C.GRID_W * C.SCALE - camera_mod.SCREEN_W) // 2
            vy = (C.GRID_H * C.SCALE - camera_mod.SCREEN_H) // 2
            zoom = 1
        else:
            vx, vy, _, _ = cam.view()
            zoom = cam.zoom
        fx, fy = vx + sx / zoom, vy + sy / zoom
        return int(fx // C.SCALE), int(fy // C.SCALE)

    def handle_touch(self, x, y):
        self.sign_tap = self.board.hit(x, y)
        if self.sign_tap:
            self.board.tap()
            return
        self.last_tap = self.to_cell(x, y)
        if self.summary is not None:
            return
        cx, cy = self.to_cell(x, y)
        self.drop_at = (cx, cy, self.mono())

    def handle_gesture(self, kind, *args):
        if kind == "double_tap":
            if self.sign_tap:        # its first tap was for the sign: no zoom
                return
            self.drop_at = None
        cam = self.camera
        if cam is None:
            return
        if kind == "drag":
            cam.pan(*args)
        elif kind == "pinch":
            cam.pinch(*args)
        elif kind == "double_tap":
            mode = (self.settings.get("touch") or {}).get("gestures", "fallback")
            cam.double_tap(args[0], args[1], mode)
        elif kind == "release":
            cam.release()

    def _cam_stats(self):
        cam, r = self.camera, self.renderer
        d = self.director
        shots, follows = 0, 0
        if d is not None:
            shots, self.shots_seen = d.shots - self.shots_seen, d.shots
            follows, self.follows_seen = d.follows - self.follows_seen, d.follows
        director = {"cam_kind": d.kind if d is not None else "wide", "cam_shots": shots,
                    "cam_follows": follows,
                    "cam_events": len(self.colony.events.items) if self.colony else 0}
        if cam is None:
            return {"cam_mode": "auto", "cam_zoom": 1, "cam_touches": 0, "cam_back": 0,
                    "cam_zoom_ms": 0.0, **director}
        t0, b0 = self.cam_seen
        self.cam_seen = (cam.touches, cam.backs)
        ms = 0.0
        if r is not None:
            ms = round(r.zoom_ms / r.zoom_draws, 2) if r.zoom_draws else 0.0
            r.zoom_ms, r.zoom_draws = 0.0, 0
        return {"cam_mode": cam.mode, "cam_zoom": cam.zoom, "cam_touches": cam.touches - t0,
                "cam_back": cam.backs - b0, "cam_zoom_ms": ms, **director}

    def _edge_stats(self):
        """Edge layer cost since the last record: mean ms per drawn frame, tiles rebuilt."""
        r = self.renderer
        if r is None:
            return {"edge_ms": 0.0, "edge_tiles": 0, "recolour_tiles": 0, "plants": 0,
                    "flora_ms": 0.0, "flora_builds": 0, "shrubs": 0, "root_ms": 0.0,
                    "sway_ms": 0.0, "sway_builds": 0, "leaves": 0}
        ms = round(r.edge_ms / r.frames, 2) if r.frames else 0.0
        out = {"edge_ms": ms, "edge_tiles": r.edge_tiles, "recolour_tiles": r.recolour_tiles}
        r.edge_ms, r.edge_tiles, r.recolour_tiles, r.frames = 0.0, 0, 0, 0
        out.update({"plants": r.flora_shown, "flora_ms": round(r.flora_ms, 2),
                    "flora_builds": r.flora_builds, "shrubs": r.shrubs_shown,
                    "root_ms": round(r.root_ms, 2), "sway_ms": round(r.sway_ms, 2),
                    "sway_builds": r.sway_builds, "leaves": len(r.drift.items)})
        r.sway_ms = 0.0
        r.flora_ms = 0.0
        r.root_ms = 0.0
        return out

    def stats(self):
        c = self.colony.stats() if self.colony else {}
        return {
            "sim_time": round(self.sim_time, 3),
            "seed": self.seed,
            "season": c.get("season", "summer"),
            "season_d": c.get("season_d", 0.0),
            "year": c.get("year", 1),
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
            "food_items": c.get("food_items", 0),
            "food_loads": c.get("food_loads", 0),
            "food_spawned": c.get("food_spawned", 0),
            "food_expired": c.get("food_expired", 0),
            "trail_max": c.get("trail_max", 0.0),
            "trail_cells": c.get("trail_cells", 0),
            "followers": c.get("followers", 0),
            "trail_follows": c.get("trail_follows", 0),
            "trail_ignores": c.get("trail_ignores", 0),
            "trail_ms": c.get("trail_ms", 0.0),
            "opened": c.get("opened", 0),
            "deaths_age": c.get("deaths_age", 0),
            "deaths_hunger": c.get("deaths_hunger", 0),
            "deaths_spider": c.get("deaths_spider", 0),
            "deaths_beetle": c.get("deaths_beetle", 0),
            "flights": c.get("flights", 0),
            "flyers": c.get("flyers", 0),
            "mated": c.get("mated", 0),
            "winged": c.get("winged", 0),
            "winged_brood": c.get("winged_brood", 0),
            "winged_out": c.get("winged_out", 0),
            "winged_lost": c.get("winged_lost", 0),
            "queens": c.get("queens", 0),
            "queens_back": c.get("queens_back", 0),
            "queens_lost": c.get("queens_lost", 0),
            "heirs": c.get("heirs", 0),
            "raids": c.get("raids", 0),
            "routs": c.get("routs", 0),
            "defenders": c.get("defenders", 0),
            "alarms_n": c.get("alarms_n", 0),
            "big_n": c.get("big_n", 0),
            "big_kills": c.get("big_kills", 0),
            "big_away": c.get("big_away", 0),
            "biters": c.get("biters", 0),
            "beetles": c.get("beetles", 0),
            "beetle": c.get("beetle", 0),
            "burrow": c.get("burrow", 0),
            "beetle_ate": c.get("beetle_ate", 0),
            "rescued": c.get("rescued", 0),
            "hollows": c.get("hollows", 0),
            "hollows_open": c.get("hollows_open", 0),
            "hollow_rooms": c.get("hollow_rooms", 0),
            "hollow_in": c.get("hollow_in", 0),
            "worms": c.get("worms", 0),
            "worm": c.get("worm", 0),
            "worm_tunnels": c.get("worm_tunnels", 0),
            "worm_open": c.get("worm_open", 0),
            "flood": c.get("flood", 0),
            "floods": c.get("floods", 0),
            "flood_wet": c.get("flood_wet", 0),
            "flood_carried": c.get("flood_carried", 0),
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
            "crowd": c.get("crowd", 0.0),
            "room_grow": c.get("room_grow", 0),
            "pantry": c.get("pantry", 0),
            "pieces": c.get("pieces", 0),
            "honey": c.get("honey", 0.0),
            "food_rooms": c.get("food_rooms", 0),
            "store_cap": c.get("store_cap", 0.0),
            "pots": c.get("pots", 0),
            "pot_honey": c.get("pot_honey", 0.0),
            "pot_fills": c.get("pot_fills", 0),
            "pot_drinks": c.get("pot_drinks", 0),
            "pantry_cells": c.get("pantry_cells", 0),
            "exits": c.get("exits", 0),
            "exit_fails": c.get("exit_fails", 0),
            "climb_ends": c.get("climb_ends", 0),
            "mouth_n": c.get("mouth_n", 0),
            "rest_stack": c.get("rest_stack", 0),
            "pose_flips": c.get("pose_flips", 0),
            "relaxed": c.get("relaxed", 0),
            "forage_range": c.get("forage_range", 0),
            "scouts": c.get("scouts", 0),
            "far_loads": c.get("far_loads", 0),
            "reach_max": c.get("reach_max", 0),
            "forage_far": c.get("forage_far", 0),
            "out_n": c.get("out_n", 0),
            "sips": c.get("sips", 0),
            "drinking": c.get("drinking", 0),
            "puddles": c.get("puddles", 0),
            "dew": c.get("dew", 0.0),
            "shares": c.get("shares", 0),
            "share_food": c.get("share_food", 0.0),
            "share_others": c.get("share_others", 0.0),
            "nurse_feeds": c.get("nurse_feeds", 0),
            "queen_feeds": c.get("queen_feeds", 0),
            "nurse_food": c.get("nurse_food", 0.0),
            "queen_walks": c.get("queen_walks", 0),
            "court_n": c.get("court_n", 0),
            "prey_fed": c.get("prey_fed", 0),
            "prey_food": c.get("prey_food", 0.0),
            "feed_cover": c.get("feed_cover", 1.0),
            "asks": c.get("asks", 0),
            "crop_food": c.get("crop_food", 0.0),
            "sharing": c.get("sharing", 0),
            "colony_n": c.get("colony_n", 0),
            "queen_age_d": c.get("queen_age_d", 0.0),
            "queen_life_d": c.get("queen_life_d", 0.0),
            "peak": c.get("peak", 0),
            "dead_eggs": c.get("dead_eggs", 0),
            "dead_larvae": c.get("dead_larvae", 0),
            "dead_pupae": c.get("dead_pupae", 0),
            "food_back": c.get("food_back", 0.0),
            "food_in": c.get("food_in", 0.0),
            "food_used": c.get("food_used", 0.0),
            "food_over": c.get("food_over", 0.0),
            "food_in_d": c.get("food_in_d", 0.0),
            "food_use_d": c.get("food_use_d", 0.0),
            "food_need_d": c.get("food_need_d", 0.0),
            "food_dropped": c.get("food_dropped", 0),
            "larva_hunger": c.get("larva_hunger", 0.0),
            "workers": c.get("workers", 0),
            "born": c.get("born", 0),
            "washed": c.get("washed", 0), "slid": c.get("slid", 0),
            "laying_ok": c.get("laying_ok", 0),
            "shelter": c.get("shelter", 0),
            "plugged": c.get("plugged", 0),
            "plugs": c.get("plugs", 0),
            "shelters": c.get("shelters", 0),
            "ended": 1 if self.summary is not None else 0,
            **(self.weather.stats() if self.weather else
               {"weather": "clear", "weather_src": "sim", "rain": 0.0, "wind": 0.0,
                "cover": 0.0, "wet": 0.0, "temp_c": 0.0, "wx_ok": 0, "wx_fail": 0, "wx_age": -1}),
            "sign": self.sign.line[0] if self.sign.line else 0,
            "news_n": len(self.sign.news),
            "end_left": round(self.end_left, 1),
            "saves": self.saves,
            "save_ms": self.save_ms,
            "save_kb": self.save_kb,
            **self._cam_stats(),
            **self._edge_stats(),
        }


def create(settings):
    return AntFarm(settings)
