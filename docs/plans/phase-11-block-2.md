# Phase 11 block 2: aphids with climbing

## Goal

Pale green aphid clusters (look A1, `docs/design/phase-11.png`) sit on a few grass blades and shrub stems. Now and then a searching forager that reaches the foot of a stem climbs it, facing up as drawn (A1), and comes back down facing down. A climber that meets a cluster strokes the aphids, a honeydew drop shows at its mouth, its crop fills with one load, and it climbs down and carries the honeydew home in its crop, laying trail like any forager with food. A trail follower that reaches a stem with aphids climbs it every time (an ant going to aphids). Clusters make honeydew again slowly, so the colony's food intake stays about the same (roadmap phase 11 block 2; owner 2026-12-09 and 2026-12-22).

The simulation keeps a climbing ant on its cell at the foot of the stem; how high it is goes in one float (`climb`, frame px along the stem). Navigation, the world grid and food items do not change.

## Done when

- `aphids.stems(seed)` gives the climbable stems of a world (the tallest blade of every grass clump, and stems or the trunk of every shrub) and `aphids.clusters(seed, stems)` the clusters on `APHID_CLUSTERS` of them, the same for the same seed; every cluster point lies on its stem path.
- A searcher at the foot of a shown stem climbs with chance `CLIMB_P` once per stem visit; a trail follower at a stem with a cluster that has honeydew climbs always. A climber goes up to its cluster (or a drawn height on a stem without one), milks for `MILK_S` when the cluster has at least one load, climbs down, and goes home carrying `"crop"` with `FOOD_LOAD` in its crop (books balance, the existing `fill_crop`).
- A climber sent home (storm, shelter, hunger) drops back to the ground: `climb` 0, `perch` -1.
- Clusters refill one load per `APHID_DEW_S` sim s up to `APHID_DEW_MAX`; the stock is saved (`aphid_dew`) and an old save loads with full clusters.
- Aphids are painted on the flora layer over the plants (only on shown plants); a climbing ant is drawn on the left of its stem at its height with the wall sprite facing up or down; a milking ant shows the honeydew drop.
- `stats()` gives `climbs`, `milks`, `climbing` (ants up a stem now) and `aphid_dew` (loads in all clusters).
- Live-save check: no hunger deaths added, mean hunger no worse within noise, `food_in_d` within 10 percent of the base, climbs under 1 in 10 forager trips, at least one milk (numbers in decisions.md).
- pyflakes clean; `tests/test_aphids.py` and `tests/test_climb.py` pass on the Pi; CI push run green; CI lifecycle run started (judged by the review).

## Steps

### 1. Stems and clusters (`modules/antfarm/aphids.py` new, `config.py`, `palette.py`)

- Config (one line each, comments say provisional overnight):
  - `APHID_CLUSTERS = 6` per world (rounded with `GRID_W / 1200` like the shrubs, at least 1), `APHID_N = (5, 9)` aphids in a cluster, `APHID_AT = (0.45, 0.8)` of the stem length.
  - `APHID_DEW_MAX = 4` loads, `APHID_DEW_S = 240.0` sim s per load refilled.
  - `CLIMB_P = 0.1` per stem visit for a searcher, `CLIMB_SPEED = 6.0` frame px per sim s (half a walker's 12), `CLIMB_TO = (0.3, 0.9)` of the stem length for a stem without a cluster, `CLIMB_WAIT_S = (2.0, 6.0)` at the top before coming down, `MILK_S = 6.0`.
  - `APHID_MIX = 0xA71D` in `aphids.py` (own random stream, so plants and shrubs stay the same).
- Palette: `aphid` two pale greens ("#a8d67a", "#c4e59a" highlight), next to the plant colours.
- `aphids.stems(seed)`: from `plants.make(seed)` and `plants.shrubs(seed)`, no pygame. One dict per stem: `{"src": ("clump", i) | ("shrub", i), "x": base column, "bx": frame px x of the base centre minus 2 * x (so it adds to 2 * x), "pts": [(dx, dy), ...] frame px from the base centre up (dy < 0), "len": float path length}`. Clump: the tallest blade's midrib (`plants.blade_outline`, from (0, 0)) shifted by the blade's `dx`. Bush and twigs: the longest stem; sapling: the trunk then its highest branch. Points every few px are not needed: the polyline as given, walked by length.
- `aphids.point(stem, s)`: frame px offset (dx, dy) at path length s (clamped to 0..len), linear between points.
- `aphids.clusters(seed, stems)`: `random.Random(seed ^ APHID_MIX)` picks `APHID_CLUSTERS` distinct stems (half from shrubs when there are enough, the rest clumps), cluster at `APHID_AT` of the length, `n` aphids at offsets along the path (2 to 4 px apart, alternating 2 and 4 px right of the stem). One dict per cluster: `{"stem": index, "s": float path length, "aphids": [(dx, dy)]}`; `stem_cluster` map stem index to cluster index.
- `aphids.shown(world, stem)`: the clump rule (`plants.shown`) or `plants.shrub_shown`.
- Tests (`tests/test_aphids.py`, new): same seed same stems and clusters, another seed differs; `plants.make(42)` and `plants.shrubs(42)` unchanged by the module (it reads them only); cluster count on seeds 1, 2, 3, 42; every cluster's `s` inside its stem; `point(stem, 0)` is the base, `point(stem, len)` the tip; aphid offsets within 6 px of the path.
- Check: `python3 -m pyflakes modules/antfarm/aphids.py modules/antfarm/config.py modules/antfarm/palette.py tests/test_aphids.py`, `timeout 300 python3 -m pytest -q tests/test_aphids.py`.

### 2. Colony state, refill, save (`colony.py`, `ants.py`, `state.py`, `__init__.py`)

- Ant slots `climb` (float, 0.0), `perch` (int, -1), `climb_to` (float, 0.0; the height the ant goes to, 0 when coming down); add to `Ant.__init__` and `state.ANT_DEFAULTS`.
- Colony: `self.stems`, `self.clusters` from `aphids` on the world seed (runtime, rebuilt in `colony_from_dict`, not saved), `self.stem_at` {base column: [stem indexes]}; `self.aphid_dew` list of floats, one per cluster, starting at `APHID_DEW_MAX`; stats counters `climbs`, `milks`.
- `aphids.step(col, dt)` in the colony step next to `FD.step`: each cluster gains `dt / APHID_DEW_S` up to the max.
- Save: `aphid_dew`, `climbs`, `milks` in `colony_to_dict`; read with defaults (full, 0, 0); a stored list of the wrong length (another seed's clusters) is replaced by full clusters.
- `go_home` in `workers.py` sets `climb` 0.0 and `perch` -1 (a climber sent home drops to the ground).
- `stats()`: `climbs`, `milks`, `climbing` (workers with `climb > 0`), `aphid_dew` (sum, 2 decimals); add the keys to the stat key list in `tests/test_colony.py`.
- Tests (`tests/test_aphids.py`): refill caps at the max; save and load keep `aphid_dew`, the ant slots and counters; an old save without the keys loads with full clusters and climb 0; `go_home` clears the climb.
- Check: pyflakes on the changed files; `timeout 300 python3 -m pytest -q tests/test_aphids.py tests/test_colony.py`.

### 3. Climb and milk (`workers.py`)

- Searcher hook (`_run_forage`, task `"search"`, after the food touch misses and the scout's way out is over): when above ground, the ant's column is in `col.stem_at`, a stem there is shown, and that column is not `a.perch` (one roll per visit: set `a.perch` to the column when rolled, back to -1 once the ant has left the column), roll `col.rng.random() < CLIMB_P`. On a hit start the climb on that stem (the one with a cluster first, else a random one there).
- Trail hook (`_run_trail`, after the food touch misses): at a column with a shown stem whose cluster has at least one load, climb always.
- Start: `a.task = "climb"`, `a.perch` the stem index, `a.climb` 0.0, `a.climb_to` the cluster's `s` or `CLIMB_TO` times the stem length, `col.climbs += 1`.
- Task `"climb"` (new branch in `_run_forage`): going up, `a.climb += CLIMB_SPEED * dt`; at `climb_to`: with a cluster on the stem, at its height, and `a.carrying is None`, and its dew at least 1: task `"milk"` with `timer = MILK_S`; otherwise wait `CLIMB_WAIT_S` (in `timer`) then come down (`climb_to` 0). Coming down, `a.climb -= CLIMB_SPEED * dt`; at 0: `perch` -1, then `go_home` if carrying, else back to task `"search"` (the trip timer goes on).
- Task `"milk"`: `a.frame` 0, `timer -= dt`; at 0: dew -= 1, `a.carrying = "crop"`, `fill_crop(a, col)`, `a.trail_t = 0.0`, `col.milks += 1`, `col.version += 1`, `col.events.emit("aphids", cx, cy)` with the cluster's cell (no ant), then come down. A cluster emptied by another ant meanwhile: come down empty.
- The trip timer does not run while climbing or milking; hunger does (as everywhere).
- `CAM_EVENTS["aphids"] = (3.0, 60.0, 3)` in config.
- Tests (`tests/test_climb.py`, new, on the opened-colony fixture the forage tests use): a searcher put at a shown stem's foot with `CLIMB_P` 1 starts a climb and its `climb` rises; with `CLIMB_P` 0 it never climbs; one roll per visit (`CLIMB_P` 0.5, the ant held on the column, at most one roll); a climber at a cluster with dew milks and comes down carrying crop with `FOOD_LOAD`, dew down by 1, `milks` 1, books balance (`food_in` identity as `test_share.py` checks it); a cluster with dew 0 sends it down empty and back to search; a trail follower at a stem with dew climbs; `go_home` mid climb puts it on the ground.
- Pinned-seed tests: a test about something else that breaks because a searcher now climbs gets `CLIMB_P` 0 in its fixture (the cause: its premise has no climbing), never another seed.
- Check: pyflakes on `workers.py`, `config.py`, the test; `timeout 300 python3 -m pytest -q tests/test_climb.py tests/test_forage.py`.

### 4. Drawing (`render.py`, `sprites.py`)

- Aphids: in `_paint_flora`, after every plant and shrub, for each cluster on a shown stem: each aphid a 3x3 px round blob (`aphid` colour 0, one highlight px of colour 1) at the stem's base frame px plus the offset, toned with `self._tone`; clipped to the painted span like the plants. The band already reaches the tallest stem.
- Climbers: in `_build_blits`, an ant with `climb > 0` is drawn at its stem point (base frame px from `2 * x + bx`, `2 * surface[x] + 1`, plus `aphids.point(stem, climb)`): `bank.climb_sprite(a, up)` returns the wall sprite with the solid on its right (the key the wall sprites already use for a wall on the right), facing N going up or milking, S coming down; its right edge 1 px left of the stem point, centred on it vertically. A milking ant gets the honeydew drop (`bank.share_drop` at the light level) just above its head; a carried crop draws nothing (as today). Ants on the ground are unchanged.
- The blit list is rebuilt every frame for ants already, so no new cache; aphids add nothing per frame.
- Tests (`tests/test_climb.py`): a renderer on seed 42 with a cluster on a shown stem paints an aphid colour at the first aphid's pixel in the flora layer; a climber with `climb` 40 gets a blit whose box is near the stem point (not at its cell), facing N going up and S coming down; a milking ant gets one more blit (the drop).
- Check: pyflakes on `render.py`, `sprites.py`, the test; `timeout 300 python3 -m pytest -q tests/test_climb.py tests/test_shrubs.py`.

### 5. Live-save check, perf, screenshot, docs

- Live-save check (balance: a new food source): copy `/home/pi/farm-data/antfarm/save.json` into a scratch dir under the scratchpad, never writing to `/home/pi/farm-data`; run 2592 sim s at dt 0.1 headless on the base commit (this plan's parent, `git worktree add <scratch>/base <sha>`) and on the new code, same seed. Record in one decisions.md row: workers, hunger deaths, mean hunger, store, `food_in_d`, `food_use_d`, foragers outside, forager trips (`scouts` / `SCOUT_P` as an estimate, or count `new_trip` calls in the run script), `climbs`, `milks`, `aphid_dew` at the end, tick mean. Pass: no hunger deaths added, mean hunger no worse within noise, `food_in_d` within 10 percent of the base, climbs under 1 in 10 trips, at least one milk.
  - If `food_in_d` is more than 10 percent up: double `APHID_DEW_S` once and re-run the new side only; if still over, record it for the owner. If climbs are 1 in 10 trips or more: halve `CLIMB_P` once and re-run. At most one re-run in all (time budget); otherwise record and go on.
- Perf (the block adds drawing): `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain --json <scratch>/after.json` on the head and the same in the base worktree; record draw and tick medians, CPU, RSS against the phase's 10 percent rule.
- Screenshot: one `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --new-world --screenshot .screenshots/phase-11-block-2/aphids.png --camera 3,X,Y` on the first cluster's frame point (printed from `aphids.clusters(42, aphids.stems(42))`). A climber is unlikely in a short run; climbers on the device (owner-todo).
- decisions.md: the live-save row, perf numbers, the climb model (climber on its cell, `climb` in frame px), dew saved, no change to `FOOD_KINDS` weights unless the check forced one.
- owner-todo.md: device check "aphids on blades and shrubs at zoom 2 and 3, an ant climbing up and down, the honeydew drop, the aphids camera shot".
- status.md: block 2 built, next review.
- After the step: push `dev`, wait once for the CI push run (`gh run list --branch dev --limit 3`, `gh run watch <id> --exit-status`), fix failing tests at most twice; start the lifecycle job (`gh workflow run checks.yml --ref dev -f job=lifecycle -f ref=dev`) without waiting; record both run ids in status.md.
- Check: pyflakes on files touched in this step.

## Time budget

About 30 minutes. One headless run on the Pi: the live-save check (base and new, 2592 sim s each, under 15 minutes in all; one re-run of the new side at most). Two short `tools/perf.py` runs. One screenshot. No new-world grow runs, no extra seeds. The CI lifecycle run is started by the build and judged by the review. Never fix a failing test by pinning another seed.

## Data model

Additive, save format stays 1.

- Ant: `climb` float (frame px up its stem; 0 on the ground), `perch` int (stem index while climbing, the column rolled while searching, -1 none), `climb_to` float (target height; 0 coming down). Defaults 0.0, -1, 0.0. Note: `perch` holds a column on the ground and a stem index while climbing; the task tells which (`"climb"` and `"milk"` mean a stem).
- Colony: `aphid_dew` [float] one per cluster (default full), `climbs` int, `milks` int (default 0).
- Runtime only (from the seed, not saved): `col.stems`, `col.clusters`, `col.stem_at`, renderer copies.
- Stem dict: `{"src": (str, int), "x": int, "bx": int, "pts": [(dx, dy)], "len": float}`. Cluster dict: `{"stem": int, "s": float, "aphids": [(dx, dy)]}`.

## Effects on other areas

- Runner, other modules, autostart: none.
- Simulation: searchers and trail followers spend some time on stems; a new honeydew source. Pinned-seed tests whose searchers pass a stem foot may change paths (step 3 rule).
- Drawing: a few more circles per flora repaint; a climber's blit takes a stem lookup. Perf measured in step 5.
- Director: one new event kind (`aphids`, zoom 3).
- Saves: three ant keys and three colony keys, read with defaults.

## Skills and rules the builder must load and keep

- `CLAUDE.md` (workflow, checks, no em dashes, no attribution in commits), `.claude/skills/build/SKILL.md`.
- Food books rule (grep decisions.md "books"): every load counted once in `food_in`; use `fill_crop` for the honeydew take.
- Plants rules (grep "Plants (phase 8 block 2)", "Plant repaint") and phase 11 block 1's shrub rows: frame px, base at the surface row, flora layer order.
- Light on the Pi: only `tests/test_aphids.py`, `tests/test_climb.py`, plus `test_colony.py`, `test_forage.py`, `test_shrubs.py` where a step names them; the rest on CI.

## Out of scope

- Creatures, the ladybird near aphids (block 3); wind sway of stems with climbers (block 4); the phase check (block 5).
- Climbing anything but the one stem path per plant (no leaves, no branch to branch).

## Left out on purpose

- Climbers as world cells: stems are frame px drawings; a float height on the ant's cell keeps navigation and the grid unchanged.
- Aphid numbers that grow or shrink: the honeydew stock is the state that matters; the drawn cluster stays fixed, so the flora layer is not repainted for it.
- A camera shot for plain climbs: only milking emits an event; plain climbs would be frequent, empty shots.
- Lowering ground honeydew up front: the check decides; changing `FOOD_KINDS` weights moves every pinned seed.
- A smooth jump down for a climber sent home in a storm: it drops to the ground at once (rare, short).

## Decisions

- Looks: A1 pale green aphids clustered on a stem, the climbing pose up and down, the honeydew drop (owner, 2026-12-22, `docs/design/phase-11.png`). No new demo.
- Climbing joins aphids, kept rare, mostly exploring foragers; an ant going to aphids climbs (owner, 2026-12-09).
- Food intake about the same (roadmap).
- Provisional (overnight): 6 clusters per world on blades and shrub stems; 4 loads per cluster, one back per 240 sim s, stock saved; `CLIMB_P` 0.1 per stem visit for searchers, trail followers to a stem with honeydew climb always; climb at 6 frame px per sim s; milk 6 s for one `FOOD_LOAD`; a climber sent home drops at once; no change to ground honeydew unless the live-save check needs it; the `aphids` camera event at weight 3, zoom 3. See `docs/owner-review.md`.

## Next blocks

- Block 3: passing creatures (springtail as prey, woodlouse, ladybird near aphids, ground beetle), one at a time, 2 to 4 crossings per real hour, director cuts.
- Block 4: wind (sway from cached frames, leaves and seed fluff drift and settle, settled leaves fade).
- Block 5: phase check (lifecycle and soak on CI, perf against the pre-phase numbers).

## Next steps

No blocking findings (`docs/plans/phase-11-block-2-review.md`). Next block:

```
/clear
```
```
/model opus
```
```
/plan-next phase 11
```
```
pwsh scripts/run-block.ps1 -Phase "phase 11" -MaxBlocks 1 -OpusEffort medium
```
