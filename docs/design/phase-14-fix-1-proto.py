"""Prototype behind phase-14-fix-1.png, run on a copy of the save (never the live data dir):
SDL_VIDEODRIVER=dummy python3 docs/design/phase-14-fix-1-proto.py old|new TICKS CAMERA OUT.png DATA_DIR
Left out here: the winter rule and the pantry rule of pick_room."""
import sys, runpy
sys.path.insert(0, "/home/pi/modules")
from modules.antfarm import workers as WK, config as C, render as RN, brood as BR
mode, ticks, cam, out, data = sys.argv[1:6]
if mode == "new":
    def crowd(col, a, spots_of, cells, r, k=14):
        rng = col.rng
        picks = rng.sample(cells, min(k, len(cells)))
        def n(c):
            return sum(1 for s in spots_of if abs(s[0]-c[0]) <= r[0] and abs(s[1]-c[1]) <= r[1])
        return min(picks, key=lambda c: (n(c), rng.random()))
    def taken(col, a):
        return [SPOT.get(id(b)) or (b.x, b.y)
                for b in col.workers if b is not a and b.task in ("rest", "settle", "feed", "tend", "prey", "court")]
    SPOT = {}
    def chamber(col, i):
        n = col.nest
        cells = n.rooms[i-1]["cells"][n.rooms[i-1].get("tunnel", 0):] if i and i <= len(n.rooms) and n.rooms[i-1]["done"] else n.chamber
        return [tuple(c) for c in cells if col.world.walk[c[1]*C.GRID_W+c[0]]]
    def rest_spot(a, col):
        cells = chamber(col, a.room)
        if a.room == col.home() and col.brood:      # leave the air over the brood to the nurses
            xs = [l // 2 for b, l, t in BR.pile_layout(col.brood, col.nest) if BR.pile_of(b, col.nest) == a.room]
            if xs:
                free = [c for c in cells if not min(xs)-3 <= c[0] <= max(xs)+4]
                cells = free or cells
        return crowd(col, a, taken(col, a), cells, (5, 3)) if cells else (a.x, a.y)
    WK.rest_spot = rest_spot
    def pick_room(a, col):
        ids = [0] + col.finished()
        n = {i: 0 for i in ids}
        for b in col.workers:
            if b is not a and b.task in ("home", "rest", "settle") and b.room in n: n[b.room] += 1
        h = col.home()
        w = [(len(chamber(col, i)) * (0.4 if i == h else 1)) / (1 + n[i]) for i in ids]
        a.room = col.rng.choices(ids, w)[0]
    WK.pick_room = pick_room
    def nurse_spot(a, col, i):
        lay = [(l // 2, t // 2) for b, l, t in BR.pile_layout(col.brood, col.nest) if BR.pile_of(b, col.nest) == i]
        if not lay: return (a.x, a.y)
        cells = set(chamber(col, i))
        opts = [(x + 1, t - 4) for x, t in lay if (x + 1, t - 4) in cells and (x+1, t-7) in cells]
        used = taken(col, a)
        free = [o for o in opts if not any(abs(u[0]-o[0]) <= 3 and abs(u[1]-o[1]) <= 3 for u in used)]
        if free: return col.rng.choice(free)
        xs = [x for x, t in lay]        # no place left: wait out of the way in the same room
        side = [c for c in chamber(col, i) if not min(xs)-3 <= c[0] <= max(xs)+4]
        return crowd(col, a, used, side or list(cells), (5, 3))
    def at_spot(a, dt, col, i):
        """True when standing at its own place round the brood."""
        key = id(a)
        if key not in SPOT: SPOT[key] = nurse_spot(a, col, i)
        s = SPOT[key]
        if (a.x, a.y) != s and a.walk_to(dt, col.world, col.rng, s[0], s[1], a.speed) is not None:
            return False
        a.dir = a.heading = 2                        # head down to the larva
        return True
    of, on, op, ou = WK._run_feed, WK._run_nurse, WK._run_prey, WK.update
    def run_feed(a, dt, col):
        if at_spot(a, dt, col, a.target[0] if a.target else col.home()):
            of(a, dt, col); a.dir = 2
        else: a.timer -= dt
    def run_nurse(a, dt, col):
        if a.task == "tend" and not at_spot(a, dt, col, col.home()): return
        on(a, dt, col)
    def run_prey(a, dt, col):
        if a.share_food and not at_spot(a, dt, col, col.home()): a.timer -= dt; return
        op(a, dt, col)
    def update(a, dt, col):
        r = ou(a, dt, col)
        if a.task not in ("feed", "tend", "prey"): SPOT.pop(id(a), None)
        return r
    WK._run_feed, WK._run_nurse, WK._run_prey, WK.update = run_feed, run_nurse, run_prey, update
    ob = RN.Renderer._build_blits
    def rank(a):
        if a.kind == "queen": return 3
        if a.share_t > 0 or a.carrying or a.task in ("feed", "prey", "court", "queen"): return 2
        return 0 if a.task in ("rest", "settle") else 1
    def build(self):
        w = self.colony.workers
        self.colony.workers = sorted(w, key=rank)
        try: ob(self)
        finally: self.colony.workers = w
    RN.Renderer._build_blits = build
sys.argv = ["main.py", "--ticks", ticks, "--persist", "--data-dir", data, "--weather", "clear", "--at", "2026-12-30T12:00", "--camera", cam, "--screenshot", out]
runpy.run_path("/home/pi/modules/main.py", run_name="__main__")
