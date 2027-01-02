"""The colony: the founding queen and, for checks, walking workers."""
import math
import random

from . import alarm as AL
from . import aphids as AP
from . import creatures as CR
from . import earthworm as EW
from . import spider as SP
from . import bigprey as BP
from . import burrow as BR
from . import hollows as HO
from . import honeypot as HP
from . import intruder as IN
from . import brood as B
from . import config as C
from . import flight as FL
from . import flood as FO
from . import food as FD
from . import mouths as MO
from . import queens as QN
from . import roles as R
from . import shelter as SH
from . import store as ST
from . import share as SR
from . import rooms as RM
from . import seasons as SE
from . import traits as TR
from . import water as WA
from . import winged as WG
from . import workers as WK
from . import world as W
from .events import Events
from .ants import Ant, POSE_FLIPS, quantise, surface_normal
from .nav import arrived, Nav
from .trails import Trails
from .roles import on_midden, refuse_inside
from .nest import diggable, fall, next_cell, plan_nest, plug_open_column, stand_cells


def good_site(world, x, y):
    if not (20 <= x < C.GRID_W - 20):
        return False
    if y != world.surface[x] - 1:
        return False
    if world.material(x, y + 1) != W.GRASS or world.material(x, y + 2) != W.TOPSOIL:
        return False
    s = world.surface[x]
    return all(abs(world.surface[c] - s) <= 1 for c in range(x - 3, x + 4))


class Queen(Ant):
    __slots__ = ("phase", "fx", "fy", "sx", "sy", "lx", "ly", "side", "winged",
                 "wing_frame", "extra", "delay", "t", "site", "shed_at",
                 "dx", "task_speed",
                 "reserve", "laid", "eaten", "next_lay", "sealed_t", "alone_t", "cause",
                 "walk_at")

    @classmethod
    def arrive(cls, world, rng):
        side = rng.choice((1, -1))
        sx = -14 if side > 0 else C.GRID_W + 13
        sy = rng.uniform(*C.QUEEN_FLY_Y)
        lx = rng.randint(C.QUEEN_LAND_MARGIN, C.GRID_W - 1 - C.QUEEN_LAND_MARGIN)
        ly = world.surface[lx] - 1
        q = cls("queen", sx, round(sy), 0 if side > 0 else 4, C.QUEEN_SPEED, rng)
        q.phase = "flying"
        q.fx = float(sx)
        q.fy = sy
        q.sx, q.sy = sx, sy
        q.lx, q.ly = lx, ly
        q.side = side
        q.winged = True
        q.wing_frame = 0
        q.timer = 0.0
        q.extra = 0.0
        q.delay = rng.uniform(*C.QUEEN_ENTER_DELAY_S)
        q.t = 0.0
        q.site = None
        q.shed_at = None
        q.task = ""
        q.target = None
        q.dx = 0
        q.carrying = None
        q.task_speed = C.QUEEN_TASK_SPEED * q.speed / C.QUEEN_SPEED
        q.normal = (0, -1)
        q.pause = 0.0
        q.reserve = 1.0
        q.laid = 0
        q.eaten = 0
        q.next_lay = 0.0
        q.sealed_t = 0.0
        q.life_d = rng.uniform(*C.QUEEN_LIFE_D)
        q.age = 0.0
        q.alone_t = 0.0
        q.cause = ""
        q.walk_at = 0.0
        return q

    def _snap(self):
        return (self.x, self.y, self.dir, self.frame, self.wing_frame, self.winged,
                self.carrying)

    def update(self, dt, world, rng, col=None):
        before = self._snap()
        getattr(self, "_" + self.phase)(dt, world, rng, col)
        return self._snap() != before

    def _flying(self, dt, world, rng, col):
        if self.delay > 0:
            self.delay -= dt
            return
        if self.t == 0.0 and col is not None:
            col.events.emit("arrive", self.lx, self.ly, self)
        self.fx += self.side * C.QUEEN_FLY_SPEED * dt
        self.t += dt
        span = abs(self.lx - self.sx)
        prog = min(1.0, abs(self.fx - self.sx) / span)
        y = self.sy + (self.ly - self.sy) * prog
        surf = world.surface
        if abs(self.fx - self.lx) > C.QUEEN_FINAL_CELLS:
            c = round(self.fx)
            cols = [surf[i] for i in range(c - 6, c + 7) if 0 <= i < C.GRID_W]
            lo = min(cols) if cols else C.GRID_H
            bob = round(math.sin(2 * math.pi * self.t / C.QUEEN_BOB_PERIOD_S))
            y = min(y, lo - C.QUEEN_CLEARANCE) + bob
        else:
            col = round(self.fx)
            if 0 <= col < C.GRID_W:
                y = min(y, surf[col] - 1)
        self.x, self.y = round(self.fx), round(y)
        self.wing_frame = int(self.t / C.WING_FLAP_S) % 2
        if (self.fx - self.lx) * self.side >= 0:
            self.x, self.y = self.lx, self.ly
            self.phase = "landed"
            self.timer = rng.uniform(*C.QUEEN_LANDED_S)
            self.wing_frame = 0

    def _landed(self, dt, world, rng, col):
        self.timer -= dt
        if self.timer <= 0:
            self.phase = "shedding"
            self.timer = rng.uniform(*C.QUEEN_SHED_S)
            self.t = 1.5

    def _shedding(self, dt, world, rng, col):
        self.t -= dt
        if self.t <= 0:
            self.side = -self.side
            self.dir = 0 if self.side > 0 else 4
            self.t = rng.uniform(*C.QUEEN_GROOM_TURN_S)
        self.timer -= dt
        if self.timer <= 0:
            self.shed_at = (self.x, self.y)
            self.winged = False
            self.phase = "searching"
            self.timer = rng.uniform(*C.QUEEN_SEARCH_S)
            self.extra = C.QUEEN_SEARCH_EXTRA_S
            self.heading = self.dir
            self.pause = 1.0
            self.frame = 0
            self.normal = surface_normal(world, self.x, self.y)

    def _searching(self, dt, world, rng, col):
        Ant.update(self, dt, world, rng)
        self.timer -= dt
        if self.timer <= 0:
            if good_site(world, self.x, self.y) or self.extra <= 0:
                self.phase = "chosen"
                self.timer = C.CHOSEN_S
                self.site = (self.x, self.y)
                self.pause = 0
                self.frame = 0
            else:
                self.extra -= dt

    def _chosen(self, dt, world, rng, col):
        self.timer -= dt
        if self.timer <= 0:
            col.nest = plan_nest(world, self.site, rng)
            self.phase = "digging"
            self.task = "go"

    def _digging(self, dt, world, rng, col):
        self._work(dt, world, rng, col)

    def _sealing(self, dt, world, rng, col):
        self._work(dt, world, rng, col)

    def _seal_done(self):
        self.phase = "sealed"
        self.task = "home"

    def _work(self, dt, world, rng, col):
        nest, nav = col.nest, col.nav
        task = self.task
        if task == "go":
            if self.phase == "digging" and len(nest.todo) <= len(nest.plug):
                self.phase = "sealing"
            c = next_cell(world, nest)
            if c is None:
                self._seal_done()
                return
            f = nav.field(("face", c[0], c[1]), lambda: stand_cells(world, c[0], c[1]))
            if arrived(world, f.dist, self.x, self.y):
                self.task = "dig"
                self.target = c
                self.timer = rng.uniform(*C.DIG_CELL_S) * world.dig_mult(*c)
                self.frame = 0
                q = quantise(c[0] - self.x, c[1] - self.y)
                if q is not None:
                    self.dir = q
            else:
                self.seek(dt, world, rng, f.dist, self.task_speed)
        elif task == "dig":
            self.timer -= dt
            if self.timer > 0:
                return
            c = self.target
            old = world.dig(*c)
            if c in nest.todo:
                nest.todo.remove(c)
            if old is None:
                self.task = "go"
                return
            if self.phase == "digging":
                col.events.emit("dig", c[0], c[1])
            nest.dug += 1
            self.carrying = W.spoil_shade(old)
            if self.phase == "digging":
                self.dx = col.drop_x(nest)
            else:
                self.target = next((p for p in nest.plug if world.is_open(*p)), None)
                if self.target is None:
                    self.carrying = None
                    self._seal_done()
                    return
            self.task = "carry"
        elif task == "carry":
            if self.phase == "digging":
                f = col.drop_field(self.dx)
            else:
                t = self.target
                f = nav.field(("plug", t[0], t[1]),
                              lambda: stand_cells(world, t[0], t[1], nest.plug_below))
            if arrived(world, f.dist, self.x, self.y):
                self.task = "drop"
                self.timer = C.DROP_S
                self.frame = 0
            else:
                self.seek(dt, world, rng, f.dist, self.task_speed)
        elif task == "drop":
            self.timer -= dt
            if self.timer > 0:
                return
            if self.phase == "digging":
                col.spawn_grain(self.x, self.y, self.carrying)
            else:
                t = self.target
                if world.is_open(*t):
                    world.set_cell(t[0], t[1], W.SPOIL, self.carrying)
                    col.lift()
            self.carrying = None
            self.heading = (self.heading + 4) % 8
            if self.phase == "sealing" and not any(world.is_open(*p) for p in nest.plug):
                self._seal_done()
            else:
                self.task = "go"

    def _dead(self, dt, world, rng, col):
        pass

    def _colony(self, dt, world, rng, col):
        self._sealed(dt, world, rng, col)

    def _sealed(self, dt, world, rng, col):
        self.sealed_t += dt
        nest = col.nest
        task = self.task
        if task == "home":
            f = col.nav.field(("chamber",), lambda: [
                (x, y, 0) for x, y in nest.floor if world.walk[y * C.GRID_W + x]])
            if arrived(world, f.dist, self.x, self.y):
                self._rest(rng)
            else:
                self.seek(dt, world, rng, f.dist, self.task_speed)
        elif task == "rest":
            self.timer -= dt
            if self.timer > 0:
                return
            if self.phase == "colony":
                if self is col.queen and col.nest.home_to is not None:
                    self.task = "relocate"
                    self.timer = C.HOME_MOVE_MAX_S
                elif not col.hold and B.want_lay_open(self, col.brood, *col.lay_counts(),
                                                       *col.lay_food()):
                    self._visit("lay")
                elif self._start_walk(world, rng, col,
                                      col.room_floor(col.queen_pile(self))):
                    pass
                else:
                    self.dir = 4 if self.dir == 0 else 0
                    self.heading = self.dir
                    self.timer = rng.uniform(*C.SEALED_REST_S)
            elif B.want_lay(self, col.brood):
                self._visit("lay")
            elif B.want_eat(self, col.brood):
                self._visit("eat")
            elif B.hungry(col.brood):
                self._visit("tend")
            else:
                self.dir = 4 if self.dir == 0 else 0
                self.heading = self.dir
                self.timer = rng.uniform(*C.SEALED_REST_S)
        elif task == "relocate":
            self.timer -= dt
            to = col.nest.home_to
            f = col.pile_field(to) if to is not None else None
            if to is None or self.timer <= 0:
                col.home_giveup()
                self._rest(rng)
            elif arrived(world, f.dist, self.x, self.y):
                col.nest.home, col.nest.home_to = to, None
                col.home_moves += 1
                col.events.emit("home", self.x, self.y, self)
                self._rest(rng)
            else:
                self.seek(dt, world, rng, f.dist, C.QUEEN_WALK_SPEED)
        elif task == "walk":
            self.timer -= dt
            tx, ty = self.target
            if self.timer <= 0 or self.walk_to(dt, world, rng, tx, ty, C.QUEEN_WALK_SPEED) is None:
                self._rest(rng)
        elif self.timer < 0:
            pile = col.queen_pile(self)
            f = col.pile_field(pile)
            if arrived(world, f.dist, self.x, self.y):
                self.frame = 0
                self.pause = 0
                self.dir = 0 if col.pile_anchor(pile)[0] >= self.x else 4
                self.heading = self.dir
                self.timer = rng.uniform(*(C.LAY_S if task == "lay" else C.TEND_S))
            else:
                self.seek(dt, world, rng, f.dist, self.task_speed)
        else:
            self.timer -= dt
            if self.timer > 0:
                return
            if task == "lay":
                col.brood.append(B.new_egg(self.phase == "sealed", col.queen_pile(self)))
                self.reserve = max(0.0, self.reserve - C.EGG_COST)
                self.laid += 1
                if self.phase == "colony":
                    gap = rng.uniform(*C.LAY_OPEN_D) * col.traits["lay_pace"] * QN.layers(col)
                else:
                    gap = rng.uniform(*C.LAY_EVERY_D)
                self.next_lay = B.day(self) + gap
            elif task == "eat":
                for i in range(len(col.brood) - 1, -1, -1):
                    if col.brood[i]["stage"] == "egg":
                        del col.brood[i]
                        self.eaten += 1
                        self.reserve = min(1.0, self.reserve + C.EGG_COST / 2)
                        break
            self._rest(rng)

    def _start_walk(self, world, rng, col, floor=None):
        """From rest, colony phase: every QUEEN_WALK_EVERY_S a short slow walk along her
        chamber floor (an extra queen: the floor of her room). The first rest only sets the time. True when a walk starts."""
        if self.walk_at <= 0:
            self.walk_at = self.sealed_t + rng.uniform(*C.QUEEN_WALK_EVERY_S)
            return False
        if self.sealed_t < self.walk_at:
            return False
        self.walk_at = self.sealed_t + rng.uniform(*C.QUEEN_WALK_EVERY_S)
        dx = rng.randint(*C.QUEEN_WALK_CELLS)
        cells = []
        for x, y in col.room_floor() if floor is None else floor:
            if abs(x - self.x) == dx and world.walk[y * C.GRID_W + x]:
                cells.append((x, y))
        if not cells:
            return False
        self.target = rng.choice(sorted(cells))
        self.task = "walk"
        self.timer = C.QUEEN_WALK_MAX_S
        self.pause = 0
        col.queen_walks += 1
        return True

    def _rest(self, rng):
        self.task = "rest"
        self.pause = 0
        self.frame = 0
        self.timer = rng.uniform(*C.SEALED_REST_S)

    def _visit(self, task):
        """Walk to the pile (timer < 0 while walking), then stand there."""
        self.task = task
        self.timer = -1.0


class Colony(ST.Larder):
    hatch_cam_t = float("-inf")     # sim s of the last hatch cut (runtime only, set on the instance)
    # Seasons (runtime only, from t; class attributes so a loaded colony has them)
    season = "summer"
    winter = False
    hold = False                    # no laying, larvae do not pupate
    pace = 1.0                      # hunger, ageing and brood speed

    def __init__(self, world, rng, test_workers=0):
        self.world = world
        self.rng = rng
        self.look_rng = random.Random(world.seed * 7919 + 17)   # brood looks only (not saved)
        self.traits = TR.base()
        self.events = Events()
        self.pose_flips = 0
        self.scouts = 0             # scout trips started (phase 8 fix 5)
        AP.setup(self)
        CR.init(self)
        WA.init(self)
        FO.init(self)
        SP.init(self)
        BP.init(self)
        IN.init(self)
        EW.init(self)
        FL.init(self)
        WG.init(self)
        QN.init(self)
        AL.init(self)
        self.aphid_dew = [float(C.APHID_DEW_MAX)] * len(self.clusters)
        self.climbs = 0             # climbs started (phase 11 block 2)
        self.milks = 0              # loads milked from aphids
        self.dug_keen = 0           # cells dug by keen born workers (not saved)
        self.dug_by = 0             # cells dug by born workers (not saved)
        self.far_loads = 0          # loads taken past SCOUT_FAR[0] cells out (phase 9 fix 2)
        self.share_acc = 0.0        # food passed mouth to mouth (phase 9 block 1)
        self.shares = 0             # shares that passed food
        self.share_food = 0.0       # food passed (eaten and kept)
        self.share_others = 0.0     # food eaten by recipients that are not foragers
        self.asks = 0               # asks by hungry ants
        self.nurse_feeds = 0        # holds feeding larvae at the pile (phase 9 block 2)
        self.queen_feeds = 0        # holds feeding the queen
        self.feed_cover = 1.0       # food given to larvae over the last day / what they needed (not saved)
        self.cover_need_d = 0.0
        self.cover_given_d = 0.0
        self.nurse_food = 0.0       # food passed from nurse crops to larvae and the queen
        self.queen_walks = 0        # walks the queen started (phase 9 block 3)
        self.prey_fed = 0           # prey bits that fed larvae at the pile (phase 9 block 3)
        self.prey_food = 0.0        # food the larvae took from prey bits
        self.reach_now = self.reach_last = 0   # farthest worker above ground, this and last minute
        self.reach_t = 0.0
        self.relax_cols, self.relax_acc, self.relaxed = set(), 0.0, 0   # not saved
        self.relax_busy, self.relax_busy_t = set(), 0.0   # busy columns, rechecked each sim s
        self.queen = Queen.arrive(world, rng)
        self.workers = []
        for _ in range(min(test_workers, C.MAX_TEST_WORKERS)):
            x = rng.randrange(10, C.GRID_W - 10)
            self.workers.append(Ant("worker", x, world.surface[x] - 1, rng.choice((0, 4)),
                                    C.WORKER_SPEED, rng, world))
        self.items = []
        self.version = 0
        self.nest = None
        self.nav = Nav(world)
        self.trails = Trails(world)
        self.grains = []          # [x, y, shade]
        self.spoil = 0            # grains come to rest
        self.lost = 0
        self.settle_acc = 0.0
        self.washed = 0           # spoil grains washed away by rain
        self.slid = 0             # spoil grains slid to a lower neighbour in rain
        self.wash_acc = 0.0
        self.brood = []
        self.born = 0
        self.brood_acc = 0.0
        self.brood_rev = 0        # bumped on every drawn brood change (not saved)
        self.larder()
        self.foods = []
        self.food_at = {}         # {x: [items]}, runtime index of foods (food.reindex)
        self.food_key = (id(self.foods), 0)
        self.food_next = C.FOOD_EVERY_S
        self.food_spawned = 0
        self.food_expired = 0
        self.trail_follows = 0
        self.trail_ignores = 0
        self.finds = 0
        self.deaths_age = 0
        self.deaths_hunger = 0
        self.deaths_spider = 0
        self.deaths_beetle = 0
        self.dead_eggs = 0
        self.dead_larvae = 0
        self.dead_pupae = 0
        self.food_back = 0.0
        self.food_in = 0.0
        self.food_dropped = 0
        self.food_used = 0.0
        self.food_in_d = 0.0      # smoothed food per colony day brought in
        self.food_use_d = 0.0     # smoothed food per colony day eaten
        self.food_over = 0.0
        self.refuse_rev = 0       # bumped on every refuse change (not saved)
        self.refuse_acc = 0.0
        self.room_fails = 0
        self.exit_fails = 0       # exit plans that found no shaft
        self.exit_wait = 0.0      # sim s before the next exit plan after a failed one
        self.backfills = 0        # spurs packed solid
        self.fill_wait = 0.0      # sim s until the next spur cell is offered
        self.pupae_moved = 0
        self.room_acc = 0.0
        self.grow_cache = RM.new_cache()   # wall and dig marks of the growing room (not saved)
        self.number = 1           # colonies so far in this run
        self.peak = 0             # most born workers at once
        self.start_t = 0.0        # sim time the colony began
        self.t = 0.0              # sim s since then
        self.shelter = False      # sheltering from rain
        self.shelter_t = 0.0      # sim s in this shelter
        self.brave = False        # the cap or hunger ended this shelter
        self.rain_plug = False    # the storm plug is (partly) in place
        self.plug_hold = 0.0      # sim s left before unplugging
        self.plugs = 0            # plug cells placed
        self.shelters = 0         # shelters started
        self.warm = False         # warm sunny air: brood goes up (saved in step 5)
        self.home_moves = 0       # times the queen moved her pile
        self.brood_carried = 0    # eggs and larvae carried between piles
        self.home_acc = 0.0
        self.home_wait = 0.0      # sim s before another move is tried
        self.weather_init()

    def weather_init(self):
        """In-memory weather state (not saved)."""
        self.wx = {"state": "clear", "strength": 0.0, "rain": 0.0, "wind": 0.0,
                   "wet": 0.0, "dew": 0.0}
        self.wx_prev = {"rain": False, "storm": False, "wind": False}
        self.recruit_acc = 0.0
        self.hollow_acc = 0.0     # sim s since a last ant was sent to an old hollow
        self.hollow_demo = None   # the --hollow flag (checks)
        self.unplug_said = False
        self.day = None           # daylight 0 to 1 (None counts as day)

    def set_weather(self, state, strength, rain, wind, temp=None, sun=None, day=None,
                    wet=0.0, dew=0.0):
        """The weather seen this update; called by the module before every update. temp (C)
        and sun (0 to 1) drive `warm`: on at WARM_C with sun, off when cool or dark."""
        wx = self.wx
        wx["state"], wx["strength"], wx["rain"], wx["wind"] = state, strength, rain, wind
        wx["wet"], wx["dew"] = wet, dew
        self.day = day
        if temp is None or sun is None:
            self.warm = False
        elif temp >= C.WARM_C and sun >= C.WARM_SUN:
            self.warm = True
        elif temp < C.COOL_C or sun < C.NIGHT_SUN:
            self.warm = False

    def season_step(self):
        """Set season, winter, hold and pace from t. A sealed founding nest is never put
        into winter. When winter starts, ants outside are called in."""
        self.season = SE.at(self.t)[0]
        opened = getattr(self.nest, "opened", False)
        winter = opened and self.season == "winter"
        self.hold = opened and SE.holding(self.t)
        self.pace = C.WINTER_PACE if winter else 1.0
        started = winter and not self.winter
        self.winter = winter
        if winter:
            self.warm = False
        if started:
            SH.recall(self)

    def decide(self):
        return R.decide(self)

    def pick_role(self, a):
        if a.pot is not None:
            return   # a honeypot keeps its job
        if a.carrying in WK.FOOD_CARRIES:
            return   # the trip home finishes first; role_t stays due, so it picks after unloading
        stim = self.decide()
        if self.nest is not None and self.nest.opened and not self.winter:
            stim = dict(stim, forage=max(stim["forage"], a.hunger))   # hungry ants go out
        a.role = R.pick_role(a, stim, self.rng)
        a.role_t = self.rng.uniform(*C.ROLE_CHECK_S)
        a.task = ""
        a.timer = 0.0

    # Brood

    def home(self):
        """The queen's pile: nest.home when it names a finished room, else 0."""
        n = self.nest
        i = getattr(n, "home", 0)
        if n is not None and 0 < i <= len(n.rooms) and n.rooms[i - 1]["done"]:
            return i
        return 0

    def queen_pile(self, q):
        """The pile queen q lays at: the home pile for col.queen, else her room's."""
        return self.home() if q is self.queen else q.room

    def laid(self):
        """Eggs of all queens, those gone included."""
        return self.laid_gone + self.queen.laid + sum(q.laid for q in self.extra_queens)

    def room_floor(self, i=None):
        return B.pile_floor(self.nest, self.home() if i is None else i)[0]

    def pile_anchor(self, i=None):
        """The floor cell of pile i (default the home pile) farthest from where its chamber is entered."""
        return B.pile_anchor(self.nest, self.home() if i is None else i)

    def pile_stand(self, i=None):
        """Floor cells PILE_STAND cells in from pile i's anchor, as nav sources. A ragged room
        may have no floor there: then the floor nearest to that, or whoever carries brood to it
        would never find the way."""
        if i is None:
            i = self.home()
        ax = self.pile_anchor(i)[0]
        lo, hi = C.PILE_STAND
        w = self.world
        floor = [(x, y, 0) for x, y in self.room_floor(i) if w.walk[y * C.GRID_W + x]]
        near = [c for c in floor if lo <= abs(c[0] - ax) <= hi]
        if near or not floor:
            return near
        return sorted(floor, key=lambda c: (abs(abs(c[0] - ax) - hi), c))[:hi - lo + 1]

    def pile_field(self, i=None):
        if i is None:
            i = self.home()
        return self.nav.field(("pile", i), lambda: self.pile_stand(i))

    def finished(self):
        """Indices of finished new chambers (1-based, as piles), a flooded one left out."""
        wet = self.flood["room"] if self.flood else 0
        return [i + 1 for i, r in enumerate(self.nest.rooms) if r["done"] and i + 1 != wet] \
            if self.nest is not None else []

    def pantry(self):
        """Index of the first finished pantry room, else 0."""
        return next(iter(self.pantries()), 0)

    def pantries(self):
        """Indices of all finished food rooms, the first one first."""
        if self.nest is None:
            return []
        return [i + 1 for i, r in enumerate(self.nest.rooms)
                if r["done"] and r.get("shape") == "pantry"]

    def pantry_cells(self):
        """Open chamber cells of the finished pantry, 0 without one."""
        i = self.pantry()
        return len(RM.chamber_cells(self.world, self.nest.rooms[i - 1])) if i else 0

    def pantry_due(self):
        """Open nest and PANTRY_N born workers for the first food room; another one whenever
        they have been full for PANTRY_FULL_S and hold less than the colony needs, or for the
        honeypots when no room is tall enough (honeypot.room_due). Never two at once."""
        n = self.nest
        if n is None or not n.opened:
            return False
        pans = [r for r in n.rooms if r.get("shape") == "pantry"]
        if pans:
            return self._pantry_full() or HP.room_due(self)
        return sum(1 for a in self.workers if a.role != "test") >= C.PANTRY_N

    def _pantry_full(self):
        """All food rooms done, full for PANTRY_FULL_S and holding less than is needed."""
        return (all(r["done"] for r in self.nest.rooms if r.get("shape") == "pantry")
                and self.full_s >= C.PANTRY_FULL_S and ST.cap(self) < ST.need(self))

    def warm_room(self):
        """The shallowest finished gallery that is not home and tops within WARM_ROWS of
        the surface above its seed, or None (rooms without a shape never count)."""
        n = self.nest
        if n is None:
            return None
        h = self.home()
        surf = self.world.surface
        best = None
        for i in self.finished():
            r = n.rooms[i - 1]
            if i == h or r.get("shape") != "gallery" or "seed" not in r:
                continue
            top = B.chamber_top(n, i)
            sx = min(max(r["seed"][0], 0), C.GRID_W - 1)
            if top - surf[sx] <= C.WARM_ROWS and (best is None or (top, i) < best):
                best = (top, i)
        return best[1] if best else None

    def pupa_target(self):
        """The nearest finished room (by path) whose pile holds fewer than PILE_CAP
        items, counting pupae on their way there, or None. Home is left out; a queen's
        room is taken only when no other has space; the warm room not while it is warm,
        and when another room has space."""
        n = self.nest
        if n is None:
            return None
        count = {}
        for b in self.brood:
            count[b.get("pile", 0)] = count.get(b.get("pile", 0), 0) + 1
        for a in self.workers:
            if a.held is not None and a.target:
                count[a.target[0]] = count.get(a.target[0], 0) + 1
        h = self.home()
        pans = self.pantries()
        ok = [i for i in self.finished() if i != h and i not in pans and count.get(i, 0) < C.PILE_CAP]
        theirs = QN.piles(self)[1:]
        ok = [i for i in ok if i not in theirs] or ok
        wr = self.warm_room()
        if wr is not None:          # the warm room is warmth's, unless it is the only room
            rest = [i for i in ok if i != wr]
            ok = rest if (rest or self.warm) else ok
        return min(ok, key=lambda i: (n.rooms[i - 1]["path"], i)) if ok else None

    def lay_food(self):
        """(store, food_in_d, food_use_d, the store's limit) for the laying gate."""
        return self.food, self.food_in_d, self.food_use_d, ST.cap(self)

    def food_need_d(self):
        return B.food_need_d(len(self.brood), self.food_use_d)

    def lay_counts(self):
        """(nurses, born workers) for the laying rules; test workers left out."""
        nurses = workers = 0
        for a in self.workers:
            if a.role != "test":
                workers += 1
                nurses += a.role == "nurse"
        return nurses, workers

    def hatch(self, out):
        """Turn pupae that came out into workers on the pile stand cells (small when laid
        while sealed). Every pupa becomes a worker."""
        for b in out:
            if "caste" in b:
                WG.emerge(self, b)
                continue
            i = B.pile_of(b, self.nest)
            cells = self.pile_stand(i) or [(self.queen.x, self.queen.y, 0)]
            away = 4 if B.pile_floor(self.nest, i)[1] > 0 else 0
            x, y, _ = self.rng.choice(cells)
            a = Ant("worker", x, y, away, C.WORKER_SPEED, self.rng, self.world)
            a.small = b.get("small", True)
            a.age = 0.0
            a.life_d = self.rng.uniform(*C.WORKER_LIFE_D) * (0.5 if a.small else 1.0)
            a.hunger = 0.0
            a.role = "idle"
            a.role_t = 0.0
            a.liberty = (self.born * 0.618034) % 1.0 * C.PHER_LIBERTY_MAX
            a.side = 1 if self.born % 2 == 0 else -1
            a.keen = (self.born * C.KEEN_STEP + 0.5) % 1 < self.traits["keen_share"]
            a.emerge = C.EMERGE_S
            self.workers.append(a)
            self.born += 1
            if self.events.t - self.hatch_cam_t >= C.HATCH_CAM_S:
                self.hatch_cam_t = self.events.t
                self.events.emit("hatch", x, y, a)
            self.add_refuse("case", x, y, False)

    # Death and refuse

    def add_refuse(self, kind, x, y, dumped, **extra):
        it = {"kind": kind, "x": x, "y": y, "t": 0.0, "dumped": dumped}
        it.update(extra)
        self.items.append(it)
        self.refuse_rev += 1
        return it

    def mark_fallen(self, it):
        """A body the spider left outside near the nest: a cleaner fetches it."""
        n, x = self.nest, it["x"]
        if (n is None or it["y"] >= self.world.surface[x] or n.in_keep(x)
                or abs(x - WK.entrance_x(n)) > WK.forage_range(self)):
            return
        it["fallen"] = True
        it["dumped"] = True     # it fades as dropped refuse if nobody comes
        self.refuse_rev += 1

    def kill(self, a, cause, body=True):
        """A worker dies: it leaves a body below it and drops what it carried. body False:
        the spider has the body (phase 16)."""
        w = self.world
        if a.pot is not None:
            HP.unhang(self, a)              # its honeydew stays, as drops
        self.workers.remove(a)
        if a.crop > 0 and a.carrying != "crop":
            self.food_used += a.crop        # the crop is lost with the body (books balance)
        if cause == "age":
            self.deaths_age += 1
        elif cause == "spider":
            self.deaths_spider += 1
        elif cause == "beetle":
            self.deaths_beetle += 1
        else:
            self.deaths_hunger += 1
        x, y = fall(w, a.x, a.y)
        outside = y < w.surface[x]
        c = a.carrying
        a.carrying = a.load = None
        if a.held is not None:          # a carried pupa goes back to its pile
            B.undress(a.held)
            self.brood.append(a.held)
            a.held = None
            self.brood_rev += 1
        if c in ("pupa", "brood"):
            pass
        elif isinstance(c, int) and not isinstance(c, bool):
            if self.nest is not None:
                self.spawn_grain(a.x, a.y, c)
        elif c in ("body", "body_s", "case", "husk"):
            kind = "body" if c.startswith("body") else c
            extra = {"dir": 0 if a.hface > 0 else 4, "small": c == "body_s"} \
                if kind == "body" else {}
            self.add_refuse(kind, x, y, outside, **extra)
        if body:
            it = self.add_refuse("body", x, y, outside, dir=0 if a.hface > 0 else 4,
                                 small=a.small)
            if cause == "spider":
                self.mark_fallen(it)

    def kill_queen(self, cause):
        """The queen dies where she stands and leaves her body (cleaners never carry it)."""
        q, w = self.queen, self.world
        q.phase = "dead"
        q.cause = cause
        q.alone_t = 0.0             # the time without her (queens.heir)
        q.task = ""
        q.carrying = None
        x, y = fall(w, q.x, q.y)
        self.add_refuse("body", x, y, False, dir=0 if q.hface > 0 else 4, queen=True)

    def queen_check(self, dt):
        """Age the queen after her flight and take her upkeep from her reserve; she dies
        at her life, or by chance once the reserve is below QUEEN_LOW (starved). True when
        she died."""
        q = self.queen
        if q.phase in ("flying", "dead"):
            return False
        cause = self.queen_toll(q, dt)
        if cause:
            self.kill_queen(cause)
        return bool(cause)

    def queen_toll(self, q, dt):
        """Age and upkeep of one queen over dt: "age" or "starved" when she dies of it,
        else ""."""
        q.age += dt
        days = dt / C.LIFE_DAY_S
        # Upkeep counts base days: --brood-speed does not make her hungrier.
        q.reserve = max(0.0, q.reserve - C.QUEEN_UPKEEP_D * dt * self.pace / C.LIFE_DAY_BASE)
        if q.age / C.LIFE_DAY_S >= q.life_d:
            return "age"
        if q.reserve < C.QUEEN_LOW:
            x = (C.QUEEN_LOW - q.reserve) / C.QUEEN_LOW
            if B.chance(self.rng, C.QUEEN_DIE_D * x * x, days):
                return "starved"
        return ""

    def add_husk(self):
        cells = self.pile_stand() or [(self.queen.x, self.queen.y, 0)]
        x, y, _ = self.rng.choice(cells)
        self.add_refuse("husk", x, y, False)

    def refuse_step(self, dt):
        """Age refuse and the shed wings; dropped refuse decays after its days, at most
        REFUSE_MAX dropped; the wings fade after WINGS_D.
        True when anything went."""
        dry = C.DRY_D * C.LIFE_DAY_S
        dried = False
        for it in self.items:
            t = it.get("t", 0.0)
            it["t"] = t + dt
            if it["kind"] == "body" and t < dry <= t + dt:
                dried = True        # redraw in the dried colours
        if dried:
            self.refuse_rev += 1
        self.refuse_acc += dt

        if self.refuse_acc < C.BROOD_STEP_S:
            return dried
        self.refuse_acc = 0.0
        n = len(self.items)
        surf = self.world.surface
        wings = C.WINGS_D * C.LIFE_DAY_S
        self.items = [it for it in self.items
                      if not (on_midden(it, surf)
                              and it.get("t", 0.0) >= C.DECAY_D[it["kind"]] * C.LIFE_DAY_S)
                      and not (it["kind"] == "wings" and it.get("t", 0.0) >= wings)
                      and not (it.get("extra")      # an extra queen's body: the colony goes on
                               and it.get("t", 0.0) >= C.DECAY_D["body"] * C.LIFE_DAY_S)]
        dumped = [it for it in self.items if on_midden(it, surf)]
        if len(dumped) > C.REFUSE_MAX:
            dumped.sort(key=lambda it: -it.get("t", 0.0))
            gone = {id(it) for it in dumped[:len(dumped) - C.REFUSE_MAX]}
            self.items = [it for it in self.items if id(it) not in gone]
        if len(self.items) != n:
            self.refuse_rev += 1
            return True
        return dried

    def deaths(self, dt=0.0):
        """Born workers past their life die; at hunger 1 they starve, above WORKER_HUNGRY
        by chance over dt sim s. True when any died."""
        dead = []
        day, hungry = C.LIFE_DAY_S, C.WORKER_HUNGRY
        days = dt / day
        for a in self.workers:
            if a.role == "test":
                continue
            if a.age / day >= a.life_d:
                dead.append((a, "age"))
            elif a.hunger >= 1.0:
                dead.append((a, "hunger"))
            elif a.hunger > hungry:
                x = (a.hunger - C.WORKER_HUNGRY) / (1.0 - C.WORKER_HUNGRY)
                if B.chance(self.rng, C.WORKER_DIE_D * x * x, days):
                    dead.append((a, "hunger"))
        for a, cause in dead:
            self.kill(a, cause)
        return bool(dead)

    # New chambers

    def room_check(self, dt):
        """Every ROOM_CHECK_S: finish the room being dug once no cell is left, then plan a
        new one when the nest is open, none is being dug and the need passes ROOM_FILL."""
        self.room_acc += dt
        if self.room_acc < C.ROOM_CHECK_S:
            return False
        self.room_acc = 0.0
        self.exit_wait = max(0.0, self.exit_wait - C.ROOM_CHECK_S)
        n, w = self.nest, self.world
        if n is None or not n.opened:
            return False
        ST.step(self, C.ROOM_CHECK_S)
        changed = False
        if n.work and not RM.work_left(w, n):
            n.work = []
        r = RM.growing(n)
        if r is not None and not n.work:
            if self.grow_done(r):
                RM.grow_finish(w, r)
                self.grow_cache = RM.new_cache()
                changed = True
        elif not n.work and n.rooms and not n.rooms[-1]["done"]:
            n.rooms[-1]["done"] = True
            changed = True
        e = self.exit_digging()
        if e is not None and not n.work:
            e["done"] = True
            MO.level(self, e["keep"], force=True, lip=e.get("lip"))
            self.events.emit("exit", e["x0"], min(y for _, y in e["cells"]))
            self.version += 1
            changed = True
        sp = self.spur_digging()
        if sp is not None and not n.work:
            sp["done"] = True
            sp["used"] = self.t
            self.version += 1
            changed = True
        self.fill_check()
        if HO.adopt(self):
            changed = True
        if n.work or RM.growing(n) is not None or self.flood is not None:
            return changed
        self.pot_wait = max(0.0, self.pot_wait - C.ROOM_CHECK_S)
        pantry = self.pantry_due()
        if not pantry and self.exit_due():
            if self.climb_start():
                return True
            self.exit_fails += 1
            self.exit_wait = C.EXIT_RETRY_S
        if self.dug_rooms() >= C.ROOM_MAX and not pantry:
            return self.spur_check() or changed
        small = False
        if not pantry and RM.crowd(self) <= C.ROOM_FILL:
            # A young nest has no finished room yet: its pupae get a small one of their own.
            if self.finished() or not any(
                    b["stage"] == "pupa" or (b["stage"] == "larva" and b["fed"] >= 1.0)
                    for b in self.brood):
                return self.spur_check() or changed
            small = True
        pots = False
        if pantry and self.pantries():           # as big as what is missing
            pots = HP.room_due(self)
            pantry = (ST.need(self) - ST.cap(self)) / C.FOOD_LOAD * C.PIECE_CELLS
            if pots:
                pantry = max(C.POT_ROOM, pantry)
        site = RM.plan_room(w, n, self.rng, small, pantry, self.traits)
        if site is None:
            self.room_fails += 1
            if pantry:                              # other digging gets its turn
                self.full_s = min(self.full_s, C.ROOM_CHECK_S)
                if pots:
                    self.pot_wait = C.PANTRY_FULL_S
            return changed
        n.rooms.append(site)
        self.grow_cache = RM.new_cache()
        n.work = RM.work_cells(w, site)
        if not n.work:
            site["done"] = True
        return True

    def dug_rooms(self):
        """The rooms that count towards ROOM_MAX: an adopted hollow needed no digging, and of
        the food rooms only the first counts."""
        rooms = self.nest.rooms
        return sum(1 for r in rooms if r.get("shape") != "hollow") - RM.more_pantries(rooms)

    def climb_start(self):
        """Plan an extra entrance: a climb that reaches the surface. False when none."""
        n = self.nest
        a = RM.plan_climb(self)
        if a is None:
            return False
        site = dict(a, done=False)
        n.exits.append(site)
        n.work = [c for c in site["cells"] if diggable(self.world, *c)]
        if not n.work:
            site["done"] = True
        self.version += 1
        return True

    def climbs_tried(self):
        """Extra entrances started so far."""
        return len(self.nest.exits)

    def fill_check(self):
        """Note when each done spur was last used; now and then start packing the oldest
        idle one (one at a time, never in a storm)."""
        n = self.nest
        if not n.spurs:
            return
        busy = set()
        for a in self.bodies():
            busy.add((a.x, a.y))
        for it in self.items:
            busy.add((it["x"], it["y"]))
        idle = []
        filling = False
        for sp in n.spurs:
            if not sp["done"] or sp.get("beetle") or sp.get("hollow"):
                continue
            if sp.get("fill"):
                filling = True
            if sp.get("used") is None or any(tuple(c) in busy for c in sp["cells"]):
                sp["used"] = self.t
            if self.t - sp["used"] >= C.BACKFILL_IDLE_S:
                idle.append(sp)
        if filling or not idle or SE.indoors(self) or self.rain_plug:
            return
        if self.rng.random() < C.BACKFILL_P:
            min(idle, key=lambda sp: sp["used"])["fill"] = True

    def fill_target(self):
        """The next spur cell to pack, or None. Walks the filling spur from its tip inward;
        skips protected cells, cells with an item, and any cell with an ant on it or past it.
        A spur with no open unprotected cell left is removed (and counted). The beetle's
        burrow comes first; its cells are only what was dug, so none is protected."""
        n = self.nest
        if n is None or self.fill_wait > 0.0 or SE.indoors(self) or self.rain_plug:
            return None
        sp = n.burrow()
        if sp is None or not sp["fill"]:
            sp = next((s for s in n.spurs
                       if s.get("fill") and s["done"] and not s.get("beetle")), None)
        if sp is None:
            return None
        w = self.world
        burrow = sp.get("beetle", False)
        prot = set()
        if not burrow:
            prot.update(n.chamber)
            prot.update(n.shaft)
            prot.update(n.plug)
            for r in n.rooms:
                prot.update(r["cells"])
            for e in n.exits:
                prot.update(e["cells"])
            for o in n.spurs:
                if o is not sp:
                    prot.update(o["cells"])
        busy = {(a.x, a.y) for a in self.bodies()}
        items = {(it["x"], it["y"]) for it in self.items}
        guard = False
        found = None
        left = False
        for c in (sp["cells"] if burrow else reversed(sp["cells"])):
            c = tuple(c)
            if not w.is_open(*c):
                continue
            if not burrow and (n.in_keep(c[0]) or c in prot):
                continue
            left = True
            if c in busy:
                guard = True
            if found is None and not guard and c not in items:
                found = c
                break
        if not left:
            n.spurs.remove(sp)
            self.backfills += 1
            self.version += 1
            return None
        return found

    def spur_check(self):
        """A short dead-end side passage, with chance SPUR_P per check once the colony has
        room enough (the caller returns before planning a room). True when one is planned."""
        n = self.nest
        if not self.spur_due() or self.rng.random() >= C.SPUR_P:
            return False
        sp = RM.plan_spur(self)
        if sp is None:
            return False
        n.spurs.append(sp)
        n.work = [c for c in sp["cells"] if diggable(self.world, *c)]
        if not n.work:
            sp["done"] = True
        self.version += 1
        return True

    def spur_due(self):
        """Open nest, nothing being dug, born workers enough, room for another spur, and no
        room needed now."""
        n = self.nest
        if n is None or not n.opened or n.work \
                or sum(1 for sp in n.spurs
                       if not sp.get("climb") and not sp.get("beetle")) >= C.SPUR_MAX \
                or self.spur_digging() is not None or self.exit_digging() is not None \
                or RM.growing(n) is not None or any(not r["done"] for r in n.rooms):
            return False
        if self.pantry_due() or self.exit_due():
            return False
        if self.dug_rooms() < C.ROOM_MAX and RM.crowd(self) > C.ROOM_FILL:
            return False
        born = sum(1 for a in self.workers if a.role != "test")
        return born >= C.SPUR_AT

    def spur_digging(self):
        """The spur being dug, or None."""
        if self.nest is not None:
            for sp in self.nest.spurs:
                if not sp["done"]:
                    return sp
        return None

    def exit_due(self):
        """Open nest, room for another entrance, no exit or spur being dug, enough born
        workers, and no wait left after a failed plan."""
        n = self.nest
        at = self.traits["exit_at"]
        if n is None or not n.opened or self.exit_wait > 0.0 or self.exit_digging() is not None \
                or self.spur_digging() is not None or n.burrow() is not None:
            return False
        tried = self.climbs_tried()
        if tried >= min(len(at), C.EXIT_MAX):
            return False
        born = sum(1 for a in self.workers if a.role != "test")
        return born >= at[tried]

    def exit_digging(self):
        """The extra entrance being dug, or None."""
        if self.nest is not None:
            for e in self.nest.exits:
                if not e["done"]:
                    return e
        return None

    def exit_drop_x(self, e):
        """Where spoil of exit e goes: EXIT_MOUND_DIST columns past its keep (LOOSE_DIST
        with chance LOOSE_P), the side drawn by the lip heights, walking outward past every
        keep, 3 columns beside other entrances' keeps and columns already as high as the
        cone there."""
        w, nest = self.world, self.nest
        lip = e.get("lip")
        s = self.rng.choices((-1, 1), lip)[0] if lip else self.rng.choice((-1, 1))
        h = lip[0 if s < 0 else 1] if lip else C.EXIT_MOUND_H
        d = self.rng.randint(*C.EXIT_MOUND_DIST)
        if lip and self.rng.random() < C.LOOSE_P:
            d = self.rng.randint(*C.LOOSE_DIST)
        k0, k1 = e["keep"]
        x = k0 - d if s < 0 else k1 + d
        others = [nest.keep] + [o["keep"] for o in nest.exits if o is not e]
        while 1 < x < C.GRID_W - 2 and (
                nest.in_keep(x) or any(a - 3 <= x <= b + 3 for a, b in others)
                or nest.ground[x] - w.surface[x] >= MO.cone(max(k0 - x, x - k1, 0), h)):
            x += s
        return max(1, min(C.GRID_W - 2, x))

    def brood_up(self):
        """Brood items lying on the warm room now."""
        wr = self.warm_room()
        if wr is None:
            return 0
        return sum(1 for b in self.brood if B.pile_of(b, self.nest) == wr)

    def home_giveup(self):
        """The queen did not get there: forget the move, try again after HOME_RETRY_S."""
        self.nest.home_to = None
        self.home_wait = C.LIFE_DAY_S

    def home_check(self, dt):
        """Every ROOM_CHECK_S: with HOME_MOVE_N workers and a finished hall HOME_DEEPER rows
        below the home floor, send the queen to the deepest such hall (one move at a time)."""
        self.home_acc += dt
        self.home_wait = max(0.0, self.home_wait - dt)
        if self.home_acc < C.ROOM_CHECK_S:
            return
        self.home_acc = 0.0
        n = self.nest
        if n is None or not n.opened or n.home_to is not None or self.home_wait > 0 \
                or self.queen.phase != "colony":
            return
        if sum(1 for a in self.workers if a.role != "test") < C.HOME_MOVE_N:
            return
        h = self.home()
        row = max(y for _, y in self.room_floor(h))
        taken = QN.rooms_taken(self)
        best = None
        for i in self.finished():
            r = n.rooms[i - 1]
            if i == h or i in taken or r.get("shape") != "hall":
                continue
            far = r.get("far_y", r["floor_y"])
            if far - row >= C.HOME_DEEPER and (best is None or (-far, r["path"], i) < best[0]):
                best = ((-far, r["path"], i), i)
        if best is not None:
            n.home_to = best[1]

    def grow_done(self, r):
        """A growing room is done at its target, when crowding is low enough after
        ROOM_MIN_CELLS, or when no valid wall cell is left."""
        have = len(RM.chamber_cells(self.world, r))
        if have >= r["target"]:
            return True
        if have >= C.ROOM_MIN_CELLS and not r.get("wanted") and RM.crowd(self) < C.ROOM_STOP:
            return True
        return not RM.grow_faces(self.world, r, self.grow_cache, self.rng, 1)

    def opened_check(self):
        n = self.nest
        if n is not None and not n.opened and plug_open_column(self.world, n):
            n.opened = True
            if self.queen.phase == "sealed":
                self.queen.phase = "colony"

    # Spoil

    def drop_x(self, nest):
        w = self.world
        d = self.rng.randint(*C.MOUND_DIST)
        s = -nest.side
        x = nest.x0 - d if s < 0 else nest.x1 + d
        m = C.MOUND_MAX_H            # a full heap with 1 row steps ends before an exit's keep
        while 1 < x < C.GRID_W - 2 and (
                nest.ground[x] - w.surface[x] >= m
                or any(e["keep"][0] - m <= x <= e["keep"][1] + m for e in nest.exits)):
            x += s
        return max(1, min(C.GRID_W - 2, x))

    def drop_field(self, dx):
        """Nav field to the open cells above ground in column dx (where spoil is dropped)."""
        w = self.world
        return self.nav.field(("drop", dx), lambda: [
            (dx, y, 0) for y in range(w.surface[dx]) if w.walk[y * C.GRID_W + dx]])

    def push_out(self, shade, x=None):
        """A grain from the plug appears on the grass past the keep, on the mound side. With
        x in an open exit's columns it goes just past that exit's keep, on the side with the
        lower surface (right on a tie)."""
        nest, w = self.nest, self.world
        e = next((e for e in nest.open_exits() if x is not None and e["x0"] <= x <= e["x1"]),
                 None)
        if e is not None:
            lx, rx = max(0, e["keep"][0] - 1), min(C.GRID_W - 1, e["keep"][1] + 1)
            x = lx if w.surface[lx] < w.surface[rx] else rx
        else:
            x = nest.keep[0] - 1 if nest.side > 0 else nest.keep[1] + 1
        x = max(0, min(C.GRID_W - 1, x))
        y = w.surface[x] - 1
        while y > 0 and w.material(x, y) != W.AIR:
            y -= 1
        if w.material(x, y) != W.AIR:
            self.lost += 1
            return False
        w.set_cell(x, y, W.SPOIL, shade)
        self.grains.append([x, y, shade])
        return True

    def spawn_grain(self, x, y, shade):
        nest, w = self.nest, self.world
        e0, e1 = nest.near_entrance(x)
        s = 1 if x > (e0 + e1) / 2 else -1
        for gx, gy in ((x + s, y), (x + s, y - 1), (x, y - 1), (x - s, y), (x - s, y - 1)):
            if w.in_bounds(gx, gy) and not nest.in_keep(gx) and w.material(gx, gy) == W.AIR:
                w.set_cell(gx, gy, W.SPOIL, shade)
                self.grains.append([gx, gy, shade])
                return True
        self.lost += 1
        return False

    def settle(self, dt):
        """Move grains down and sideways until they rest. True when anything changed."""
        if not self.grains:
            self.settle_acc = 0.0
            return False
        self.settle_acc += dt
        w, rng = self.world, self.rng
        nest = self.nest
        changed = False
        while self.settle_acc >= C.SETTLE_STEP_S and self.grains:
            self.settle_acc -= C.SETTLE_STEP_S
            rest = []
            for g in self.grains:
                x, y, shade = g
                nx, ny = x, y
                if y + 1 < C.GRID_H and w.material(x, y + 1) == W.AIR:
                    ny = y + 1
                else:
                    sides = (-1, 1) if rng.random() < 0.5 else (1, -1)
                    for sd in sides:
                        cx = x + sd
                        if (0 <= cx < C.GRID_W and not (nest and nest.in_keep(cx))
                                and y + 1 < C.GRID_H
                                and w.material(cx, y + 1) == W.AIR
                                and w.material(cx, y) == W.AIR):
                            nx, ny = cx, y + 1
                            break
                if (nx, ny) == (x, y):
                    self.relax_mark(x)
                    w.surface[x] = min(w.surface[x], y)
                    w.surface_rev += 1
                    self.spoil += 1
                    continue
                w.set_cell(x, y, W.AIR)
                w.set_cell(nx, ny, W.SPOIL, shade)
                g[0], g[1] = nx, ny
                rest.append(g)
            self.grains = rest
            changed = True
        return changed

    def _mound_top(self, x, nest):
        """Row of the first non-air cell of column x above nest.ground[x] when it is
        SPOIL, else None."""
        col = self.world.cells[:max(0, nest.ground[x]), x]
        filled = col != W.AIR
        if not filled.any():
            return None
        y = int(filled.argmax())
        return y if col[y] == W.SPOIL else None

    def wash_step(self, dt):
        """In rain (eased rain >= WASH_RAIN) the wash timer runs at dt * rain; every
        WASH_S of it the top grain of the highest free spoil column slides to a
        neighbour SLIDE_STEP or more rows lower, else washes away. At most one grain
        per step. True when a cell changed."""
        nest = self.nest
        if nest is None:
            return False
        rain = self.wx["rain"]
        if rain < C.WASH_RAIN:
            return False
        self.wash_acc += dt * rain
        if self.wash_acc < C.WASH_S:
            return False
        self.wash_acc -= C.WASH_S
        if self.wash_acc >= C.WASH_S:
            self.wash_acc = self.wash_acc % C.WASH_S     # at most one per step
        if self.grains:
            return False
        free = self._free_fn(nest)
        best, cols = None, []
        for x in range(C.GRID_W):
            if not free(x):
                continue
            y = self._mound_top(x, nest)
            if y is None:
                continue
            if best is None or y < best:
                best, cols = y, [x]
            elif y == best:
                cols.append(x)
        if not cols:
            return False
        x = cols[0] if len(cols) == 1 else self.rng.choice(cols)
        y = best
        dest = self._slide(x, y, C.SLIDE_STEP, free, wash=True)
        if dest is not None:
            self.slid += 1
        else:
            self.washed += 1
        self.relax_mark(x)
        return True

    def _free_fn(self, nest):
        """A column test: not a keep column and no ant, item or food item on it."""
        busy = {a.x for a in self.bodies()}
        busy.update(it["x"] for it in self.items)
        busy.update(f["x"] for f in self.foods)

        def free(x):
            return not nest.in_keep(x) and x not in busy
        return free

    def _land(self, x):
        """Row of the open cell on top of column x."""
        w = self.world
        ly = 0
        while ly < C.GRID_H and not w.is_solid(x, ly):
            ly += 1
        return ly - 1

    def _slide(self, x, y, step, free, wash=False):
        """Move the top grain (x, y) to the free neighbour whose landing cell is step
        or more rows lower (the lowest). With wash the grain is removed even when no
        neighbour takes it. Returns the column it went to, or None."""
        w = self.world
        sides = [x - 1, x + 1]
        if wash:
            self.rng.shuffle(sides)     # relax uses no rng: the colony's stream stays as before
        dest, dest_y = None, None
        for nx in sides:
            if not (1 <= nx <= C.GRID_W - 2 and free(nx)):
                continue
            ly = self._land(nx)
            if ly - y >= step and (dest_y is None or ly > dest_y):
                dest, dest_y = nx, ly
        if dest is None and not wash:
            return None
        shade = int(w.shade[y, x])
        w.set_cell(x, y, W.AIR)
        yy = y + 1
        while yy < C.GRID_H and not w.is_solid(x, yy):
            yy += 1
        w.surface[x] = yy
        if dest is not None:
            w.set_cell(dest, dest_y, W.SPOIL, shade)
            w.surface[dest] = min(w.surface[dest], dest_y)
            self.relax_mark(dest)
        w.surface_rev += 1
        return dest

    # The mound relaxes (phase 8 fix 4)

    def relax_mark(self, x):
        """Column x's spoil top changed: check it and its neighbours."""
        self.relax_cols.update((x - 1, x, x + 1))

    def relax_all(self):
        """Check once every column whose top is above the original ground (a world loaded):
        only those can hold a mound."""
        nest = self.nest
        self.relax_busy, self.relax_busy_t = set(), 0.0
        if nest is None:
            self.relax_cols = set()
            return
        surf, ground = self.world.surface, nest.ground
        self.relax_cols = {x for x in range(min(C.GRID_W, len(ground))) if surf[x] < ground[x]}

    def relax(self, dt):
        """A resting spoil grain on top of a column above the original ground slides
        to a free neighbour whose top is 2 or more rows lower. Only marked columns are
        checked; busy ones wait in relax_busy and are marked again once a sim s. At most
        RELAX_MAX grains per sim s. True when a cell changed."""
        nest = self.nest
        if self.relax_busy:
            self.relax_busy_t += dt
            if self.relax_busy_t >= 1.0:
                self.relax_busy_t = 0.0
                self.relax_cols |= self.relax_busy
                self.relax_busy = set()
        if nest is None or not self.relax_cols:
            self.relax_acc = 0.0
            return False
        self.relax_acc = min(self.relax_acc + dt * C.RELAX_MAX, float(C.RELAX_MAX))
        if self.relax_acc < 1.0 or self.grains:
            return False
        free = self._free_fn(nest)
        todo, self.relax_cols = sorted(self.relax_cols), set()
        changed = False
        for i, x in enumerate(todo):
            if self.relax_acc < 1.0:
                self.relax_cols.update(todo[i:])
                break
            if not 1 <= x <= min(C.GRID_W - 2, len(nest.ground) - 1):
                continue
            if not free(x):
                self.relax_busy.add(x)
                continue
            y = self._mound_top(x, nest)
            if y is None:
                continue
            if self._slide(x, y, 1, free) is not None:
                self.relax_acc -= 1.0
                self.relaxed += 1
                self.relax_mark(x)
                changed = True
        return changed

    def lift(self):
        """Move ants and items out of solid cells, one row up at a time."""
        w = self.world
        op, gw, gh = w.open, C.GRID_W, C.GRID_H
        changed = False
        walkers = [f for f in self.flyers if f.state in FL.ON_FOOT + ("shed",)]
        for a in self.bodies() + walkers:
            x, y = a.x, a.y
            if 0 <= x < gw and 0 <= y < gh and not op[y * gw + x]:
                while a.y > 0 and w.is_solid(a.x, a.y):
                    a.y -= 1
                a.normal = surface_normal(w, a.x, a.y)
                changed = True
        for it in self.items:
            x, y = it["x"], it["y"]
            if 0 <= x < gw and 0 <= y < gh and not op[y * gw + x]:
                while it["y"] > 0 and w.is_solid(it["x"], it["y"]):
                    it["y"] -= 1
                changed = True
        if FD.lift(self):
            changed = True
        return changed

    def bodies(self):
        """Every ant living in the nest: the queen, workers, waiting winged ants and extra
        queens."""
        return [self.queen] + self.workers + self.winged + self.extra_queens

    # The end of a colony

    def ended(self):
        """Nothing is alive: the queen is dead, no other queen lives or is on her way in, and
        no born worker, brood item, waiting winged ant or carried pupa is left (brood left
        alone rots or starves by itself)."""
        return (self.queen.phase == "dead" and not self.extra_queens and not QN.coming(self)
                and not self.brood and not self.winged
                and not any(a.role != "test" or a.held is not None for a in self.workers))

    def summary(self):
        q = self.queen
        return {"colony": self.number, "seed": self.world.seed, "start_t": self.start_t,
                "end_t": round(self.start_t + self.t, 3), "queen_cause": q.cause,
                "queen_life_y": round(q.age / C.LIFE_DAY_S / 365.0, 2),
                "screen_days": round(self.t / 86400.0, 1), "born": self.born,
                "peak": self.peak, "laid": self.laid(), "heirs": self.heirs,
                "rooms": len(FO.done(self)) if self.nest is not None else 0,
                "finds": self.finds, "deaths_age": self.deaths_age,
                "deaths_hunger": self.deaths_hunger,
                "deaths_spider": self.deaths_spider, "deaths_beetle": self.deaths_beetle,
                "brood_lost": self.dead_eggs + self.dead_larvae + self.dead_pupae}

    def update(self, dt):
        w, rng = self.world, self.rng
        flips = POSE_FLIPS[0]
        self.t += dt
        self.season_step()
        self.events.t = self.start_t + self.t
        self.nav.tick(dt)
        q = self.queen
        before = (len(self.brood), q.laid, q.eaten)
        changed = self.queen.update(dt, w, rng, self)
        if q.laid > before[1]:
            self.events.emit("lay", q.x, q.y, q)
        if self.queen_check(dt):
            changed = True
        if (len(self.brood), q.laid, q.eaten) != before:
            changed = True
            self.brood_rev += 1
        far = WK.entrance_x(self.nest) if self.nest is not None else None
        self.reach_t += dt
        if self.reach_t >= 60.0:
            self.reach_t = 0.0
            self.reach_last, self.reach_now = self.reach_now, 0
        grown = C.CALLOW_D * C.LIFE_DAY_S       # from this age on the colour stays
        for a in self.workers:
            if a.role == "test":
                if a.update(dt, w, rng):
                    changed = True
                if not a.small:
                    continue
            elif WK.update(a, dt, self):
                changed = True
            if far is not None and a.y < w.surface[a.x]:
                d = abs(a.x - far)
                if d > self.reach_now:
                    self.reach_now = d
            age = a.age
            a.age = age + dt * self.pace
            if a.small and age < grown and B.callow_level(a.age) != B.callow_level(age):
                changed = True
        if SR.step(self, dt):
            changed = True
        if SH.step(self, dt):
            changed = True
        self.trails.step(dt, self.wx["rain"])
        if self.deaths(dt):
            changed = True
        if len(self.workers) > self.peak:
            born = sum(1 for a in self.workers if a.role != "test")
            if born > self.peak:
                self.peak = born
        if self.refuse_step(dt):
            changed = True
        if FD.step(self, dt):
            changed = True
        AP.step(self, dt)
        WA.step(self, dt)
        FO.step(self, dt)
        CR.step(self, dt)
        SP.step(self, dt)
        BP.step(self, dt)
        IN.step(self, dt)
        if FL.step(self, dt):
            changed = True
        AL.step(self, dt)
        BR.step(self, dt)
        EW.step(self, dt)
        HO.step(self, dt)
        HP.step(self, dt)
        if self.fill_wait > 0.0:
            self.fill_wait = max(0.0, self.fill_wait - dt)
        if self.room_check(dt):
            changed = True
        self.home_check(dt)
        out, ch = B.step(self, dt)
        if ch:
            changed = True
            self.brood_rev += 1
        if out:
            self.hatch(out)
        if WG.step(self, dt):
            changed = True
        if QN.step(self, dt):
            changed = True
        if q.shed_at is not None:
            self.items.append({"kind": "wings", "x": q.shed_at[0], "y": q.shed_at[1]})
            q.shed_at = None
            changed = True
        if self.settle(dt):
            changed = True
        if self.wash_step(dt):
            changed = True
        if self.relax(dt):
            changed = True
        if self.lift():
            changed = True
        self.pose_flips += POSE_FLIPS[0] - flips
        if changed:
            self.version += 1

    def stats(self):
        q = self.queen
        walking = sum(1 for a in self.workers if a.walking)
        if (q.phase == "flying" and q.delay <= 0) or (q.phase == "searching" and q.walking):
            walking += 1
        season, season_d, year = SE.at(self.t)
        return {"ants": 1 + len(self.workers), "walking": walking,
                "season": season, "season_d": round(season_d, 1), "year": year,
                "queen": q.phase, "items": len(self.items),
                "warm": 1 if self.warm else 0,
                "home": self.home(), "home_moves": self.home_moves,
                "brood_carried": self.brood_carried,
                "brood_up": self.brood_up(),
                "dug": self.nest.dug if self.nest else 0, "spoil": self.spoil,
                "grains": len(self.grains), "nav_builds": self.nav.builds,
                "nav_ms": round(self.nav.ms, 1),
                **B.counts(self.brood),
                "nanitics": sum(1 for a in self.workers if a.small),
                "reserve": round(q.reserve, 2), "laid": self.laid(), "eaten": q.eaten,
                **self.role_counts(),
                "food": round(self.food, 2), "finds": self.finds,
                "pieces": len(self.pieces), "honey": round(self.honey, 2),
                "food_rooms": len(self.pantries()), "store_cap": round(ST.cap(self), 2),
                "pots": len(self.pots), "pot_honey": round(sum(a.pot for a in self.pots), 3),
                "pot_fills": self.pot_fills, "pot_drinks": self.pot_drinks,
                "food_items": len(self.foods),
                "food_loads": sum(f["left"] for f in self.foods),
                "food_spawned": self.food_spawned, "food_expired": self.food_expired,
                **self.trails.stats(),
                "followers": sum(1 for a in self.workers if a.task == "trail"),
                "trail_follows": self.trail_follows, "trail_ignores": self.trail_ignores,
                "opened": 1 if self.nest is not None and self.nest.opened else 0,
                **self.refuse_stats(), **self.room_stats(),
                "colony_n": self.number, "queen_age_d": round(q.age / C.LIFE_DAY_S, 1),
                "queen_life_d": round(q.life_d, 1), "peak": self.peak,
                "ended": 1 if self.ended() else 0,
                "shelter": 1 if self.shelter else 0, "plugged": 1 if self.rain_plug else 0,
                "plugs": self.plugs, "shelters": self.shelters, **self.brood_deaths(),
                **self.level_stats(), "rest_stack": self.rest_stack(),
                "pose_flips": self.pose_flips, "relaxed": self.relaxed,
                "forage_range": WK.forage_range(self), **self.reach_stats(),
                "sips": self.sips, "drinking": sum(1 for a in self.workers if a.sip > 0),
                "puddles": len(self.puddles), "dew": round(self.wx["dew"], 2),
                **self.share_stats(), **self.aphid_stats(), **self.creature_stats(),
                "spiders": self.spiders, "spider": 0 if self.spider is None else 1,
                "raids": self.raids, "routs": self.routs,
                "defenders": 0 if self.spider is None else len(self.spider.foes),
                "alarms_n": self.alarms_n,
                "big_n": self.big_n, "big_kills": self.big_kills, "big_away": self.big_away,
                "biters": 0 if self.quarry is None else len(self.quarry.foes),
                "beetles": self.beetles, "beetle": 0 if self.intruder is None else 1,
                "burrow": 0 if self.nest is None or self.nest.burrow() is None else 1,
                "beetle_ate": self.beetle_ate, "rescued": self.rescued,
                "flood": 0 if self.flood is None else 1, "floods": self.floods,
                "flood_wet": len(self.flood_cells), "flood_carried": self.flood_carried,
                "hollows": sum(1 for h in self.world.hollows if h["kind"] != "worm"),
                "hollows_open": sum(1 for h in self.world.hollows
                                    if h["open"] and h["kind"] != "worm"),
                "worms": self.worms, "worm": 0 if self.worm is None else 1,
                "worm_tunnels": len(EW.tunnels(self)),
                "worm_open": sum(1 for h in EW.tunnels(self) if h["open"]),
                "hollow_rooms": 0 if self.nest is None else len(self.nest.rooms) - self.dug_rooms(),
                "hollow_in": sum(1 for a in self.workers if a.task == "explore"),
                "flights": self.flights, "flyers": len(self.flyers), "mated": self.mated,
                "winged": len(self.winged),
                "winged_brood": sum(1 for b in self.brood if "caste" in b),
                "winged_out": self.winged_out, "winged_lost": self.winged_lost,
                "queens": (q.phase != "dead") + len(self.extra_queens),
                "queens_back": self.queens_back, "queens_lost": self.queens_lost,
                "heirs": self.heirs}

    def creature_stats(self):
        return {"creatures": self.creatures, "creature": self.creature.kind if self.creature else "",
                "caught": self.caught, "chased": self.chased, "avoids": self.avoids}

    def aphid_stats(self):
        return {"climbs": self.climbs, "milks": self.milks,
                "climbing": sum(1 for a in self.workers if a.climb > 0),
                "aphid_dew": round(sum(self.aphid_dew), 2)}

    def share_stats(self):
        """Food passed mouth to mouth (cumulative), crops and ants in a share now."""
        return {"shares": self.shares, "share_food": round(self.share_food, 3),
                "share_others": round(self.share_others, 3), "asks": self.asks,
                "crop_food": round(sum(a.crop for a in self.workers), 3),
                "sharing": sum(1 for a in self.workers if a.share_t > 0),
                "nurse_feeds": self.nurse_feeds, "queen_feeds": self.queen_feeds,
                "nurse_food": round(self.nurse_food, 3),
                "queen_walks": self.queen_walks,
                "court_n": sum(1 for a in self.workers if a.task == "court"),
                "prey_fed": self.prey_fed, "prey_food": round(self.prey_food, 3),
                "feed_cover": round(self.feed_cover, 3)}

    def reach_stats(self):
        """Scout trips, the farthest worker above ground this minute, searchers above
        ground past the colony range now, and workers above ground now (out_n)."""
        far = out = 0
        if self.nest is not None:
            cx, r, surf = WK.entrance_x(self.nest), WK.forage_range(self), self.world.surface
            far = sum(1 for a in self.workers
                      if a.task == "search" and a.y < surf[a.x] and abs(a.x - cx) > r)
            out = sum(1 for a in self.workers if a.y < surf[a.x])
        return {"scouts": self.scouts, "far_loads": self.far_loads, "reach_max": max(self.reach_now, self.reach_last),
                "forage_far": far, "out_n": out}

    def rest_stack(self):
        """The most resting workers on one cell."""
        n = {}
        for a in self.workers:
            if a.task == "rest":
                k = (a.x, a.y)
                n[k] = n.get(k, 0) + 1
        return max(n.values(), default=0)

    def level_stats(self):
        nurses, workers = self.lay_counts()
        return {"workers": workers, "born": self.born, "washed": self.washed, "slid": self.slid,
                "laying_ok": 1 if not self.hold and B.brood_ok(self.brood, nurses, workers)
                and B.food_ok(len(self.brood), *self.lay_food()) else 0,
                "food_in_d": round(self.food_in_d, 3), "food_use_d": round(self.food_use_d, 3),
                "food_need_d": round(self.food_need_d(), 3)}

    def brood_deaths(self):
        larvae = [b.get("hunger", 0.0) for b in self.brood if b["stage"] == "larva"]
        return {"dead_eggs": self.dead_eggs, "dead_larvae": self.dead_larvae,
                "dead_pupae": self.dead_pupae, "food_back": round(self.food_back, 3),
                "food_in": round(self.food_in, 3), "food_used": round(self.food_used, 3),
                "food_over": round(self.food_over, 3), "food_dropped": self.food_dropped,
                "larva_hunger": round(sum(larvae) / len(larvae), 2) if larvae else 0.0}

    def room_stats(self):
        n = self.nest
        if n is None:
            return {"rooms": 0, "room_cells": 0, "room_need": RM.room_need(self),
                    "room_work": 0, "room_fails": self.room_fails,
                    "pupae_moved": self.pupae_moved, "crowd": 0.0, "room_grow": 0,
                    "pantry": 0, "pantry_cells": 0, "exits": 0,
                    "exit_fails": self.exit_fails, "climb_ends": 0, "mouth_n": 0, "spurs": 0, "backfills": self.backfills, "keen_dig": 0.0}
        return {"rooms": sum(1 for r in n.rooms if r["done"]),
                "room_cells": RM.room_cells(n, self.world), "room_need": RM.room_need(self),
                "room_work": len(n.work), "room_fails": self.room_fails,
                "pupae_moved": self.pupae_moved, "crowd": round(RM.crowd(self), 2),
                "room_grow": len(RM.growing_chamber(self.world, n)),
                "pantry": self.pantry(), "pantry_cells": self.pantry_cells(),
                "exits": len(n.open_exits()), "exit_fails": self.exit_fails,
                "climb_ends": sum(1 for sp in n.spurs if sp["done"] and sp.get("climb")),
                "mouth_n": self.mouth_n(),
                "spurs": sum(1 for sp in n.spurs if sp["done"] and not sp.get("beetle")),
                "backfills": self.backfills,
                "keen_dig": round(self.dug_keen / self.dug_by, 3) if self.dug_by else 0.0}

    def mouth_n(self):
        """Born workers within 6 columns of an open extra entrance, no deeper than 6 rows
        under the old ground."""
        n = self.nest
        exits, ground = n.open_exits(), n.ground
        return sum(1 for a in self.workers if a.role != "test"
                   and any(e["x0"] - 6 <= a.x <= e["x1"] + 6 for e in exits)
                   and a.y <= ground[a.x] + 6)

    def refuse_stats(self):
        born = [a for a in self.workers if a.role != "test"]
        surf = self.world.surface
        return {"deaths_age": self.deaths_age, "deaths_hunger": self.deaths_hunger,
                "deaths_spider": self.deaths_spider, "deaths_beetle": self.deaths_beetle,
                "cleaners": sum(1 for a in born if a.role == "clean"),
                "refuse_in": len(refuse_inside(self)),
                "midden": sum(1 for it in self.items if on_midden(it, surf)),
                "hunger": round(sum(a.hunger for a in born) / len(born), 2) if born else 0.0}

    def role_counts(self):
        out = {"nurses": 0, "diggers": 0, "foragers": 0, "idle": 0}
        names = {"nurse": "nurses", "dig": "diggers", "forage": "foragers", "idle": "idle"}
        for a in self.workers:
            k = names.get(a.role)
            if k:
                out[k] += 1
        return out
