# Phase 5 block 2: pheromone trails

Roadmap: `docs/roadmap.md`, "Phase 5: Foraging and pheromones". Phase 5 is split in three blocks; this is the second.

- Block 1 (done, reviewed): food items on the surface, found only by touch.
- Block 2 (this plan): a trail pheromone grid that fades and spreads (numpy); a forager carrying food lays trail on its way home, weaker the longer it has been since it took the food; a searching forager that meets a trail chooses whether to follow it (Deneubourg weight, its role, its hunger, a per-ant liberty); a trail with no food at its end fades away. Stats and a trail overlay for checks (off by default).
- Block 3: the food store and touch. A drawn store pile in the founding chamber that rises and falls with `colony.food`; the colony's eating checked in proportion to its size; a tap on the surface drops a food item; director events for a new trail and a food drop; the phase "Done when" check.

## Goal

Foragers recruit each other to food without knowing where it is. A forager that took a load lays trail on every surface cell it walks on the way home, strongest near the food, so the trail's strength rises toward the food. A searching forager that steps onto a trail decides once whether to follow it: more likely on a strong trail, when it is hungry, and when its own liberty is low; some ants ignore it and keep wandering. A follower walks up the trail at its usual stop-start pace (no rush), finds the food by touch as before, and brings back a load, which renews the trail. When the food is gone nobody renews the trail and it fades below what ants can sense within a known time. The share of food that spoils (0.88 after block 1) should fall.

## Done when

- `modules/antfarm/trails.py` in tests (no pygame): `lay` adds to a cell and caps at `PHER_MAX`; `step` decays the grid by `0.5 ** (dt / PHER_HALF_S)` and spreads it to the four neighbours by `PHER_SPREAD` on walkable cells only; values under `PHER_FLOOR` become 0; an all-zero grid skips the array work (`empty` stays True, no time added); a single laid cell with no new laying is below `PHER_SENSE` everywhere after `fade_s()` sim s, and the grid is empty soon after.
- Laying (tests on the opened colony fixture): only an ant with food (`seed`, `prey`, `crop`) on its way home lays, only above ground, on every cell it stepped on in that update; the amount is `PHER_LAY * 0.5 ** (trail_t / PHER_LAY_HALF_S)` with `trail_t` the sim s since it took the load; cells next to the food end hold more than cells next to the entrance after one trip.
- Following: only a forager in task `search` consults the trail; the choice is made once on meeting a trail (no new choice for `PHER_RECHECK_S` after a refusal); over many meetings both follows and refusals happen (`trail_follows > 0` and `trail_ignores > 0`); the follow chance rises with strength and hunger and falls with liberty (unit test of `follow_p`); a follower moves at most one cell per step, never reverses in one step, and goes back to `search` when the trail under and ahead of it drops below `PHER_SENSE`; every food carry still starts touching an item (the block 1 touch test passes unchanged).
- With laying off (`PHER_LAY = 0`) the seeded forage run is the same as before this block (same finds, same positions): trails add no `rng` draws while no trail exists.
- A trail whose food is gone fades: lay a trail by a forager trip, remove the item and stop spawning; after `fade_s()` sim s, `trail_cells` is 0.
- Stats carry `trail_max`, `trail_cells`, `followers`, `trail_follows`, `trail_ignores`, `trail_ms`, also in headless `--ticks` runs.
- Overlay: `main.py --trails` draws the trail grid over the farm (green, alpha by strength); without the flag nothing changes on screen (render tests pass, plus one new test for the overlay).
- Tuning run (step 6): seed 42 to colony day 60, peak workers within 25 percent of block 1's run (6), `deaths_hunger` no more than 2 above it (0), spoiled share written next to block 1's 0.88, `trail_ms` per colony day written in decisions.
- Screenshot: `.screenshots/phase-5-block-2/trails.png` (a run with `--trails` where a trail is visible).
- Light checks pass: `python3 -m pyflakes modules/antfarm tests main.py` and `python3 -m pytest -q` on the changed and new test files.

## Steps

### 1. The trail grid

Files: `modules/antfarm/trails.py` (new, numpy, no pygame), `modules/antfarm/config.py`, `modules/antfarm/colony.py`, `tests/test_trails.py` (new).

- Config (all sim s, cells, or strength units; one group under a `# Trails` comment):
  - `PHER_MAX = 4.0`, `PHER_LAY = 1.0` (laid per cell at the food), `PHER_LAY_HALF_S = 60.0` (laid amount halves for each 60 s of the trip home), `PHER_HALF_S = 200.0` (grid half-life), `PHER_SPREAD = 0.08` (share passed to the four neighbours per step), `PHER_STEP_S = 2.0` (sim s between grid steps), `PHER_FLOOR = 0.01`, `PHER_SENSE = 0.05`.
  - Following: `PHER_K = 0.3`, `PHER_N = 2` (Deneubourg: `c**n / (c**n + k**n)`), `PHER_HUNGER_MIN = 0.6` (follow factor at hunger 0; 1.0 at hunger 1), `PHER_LIBERTY_MAX = 0.6`, `PHER_RECHECK_S = 30.0`, `PHER_LEAVE_S = 600.0` (mean sim s before a follower of liberty 1 drifts off; scaled by 1 / liberty), `PHER_FOLLOW_S = 120.0` (search time a follower is given at least).
- `trails.py`, class `Trails(world)`:
  - `grid`: `np.zeros((GRID_H, GRID_W), np.float32)`; `acc` (sim s to the next step); `empty = True`; `ms = 0.0` (total ms spent in `step`, like `nav.ms`).
  - `lay(x, y, amount)`: `grid[y, x] = min(PHER_MAX, grid[y, x] + amount)`; `empty = False`. Amount <= 0 does nothing.
  - `at(x, y)`: float strength (0 out of the grid).
  - `step(dt)`: adds to `acc`; while `acc >= PHER_STEP_S`, one step of `PHER_STEP_S`; returns at once when `empty`. A step works only on rows `0 .. band` with `band = max(world.surface) + 1` (trail is laid above ground only): decay by `0.5 ** (PHER_STEP_S / PHER_HALF_S)`; spread `g = g * (1 - s) + s * 0.25 * (up + down + left + right)` with zero padding at the edges (slices, not `np.roll`, so nothing wraps); multiply by the walkable mask of those rows (`np.frombuffer(world.walk, np.uint8)` reshaped); zero values under `PHER_FLOOR`; `empty = not grid.any()`. Times itself into `ms`.
  - `fade_s()`: sim s for `PHER_MAX` to decay below `PHER_SENSE`, `PHER_HALF_S * log2(PHER_MAX / PHER_SENSE)` plus one `PHER_STEP_S` (about 1270 s, 1.5 colony days).
  - `stats()`: `trail_max` (rounded 2), `trail_cells` (cells >= `PHER_SENSE`), `trail_ms` (rounded 1).
- Colony: `self.trails = Trails(world)` in `__init__` and in `colony_from_dict` (not saved, see Left out); `update` calls `self.trails.step(dt)` once, after the workers. A new colony after the end (`number` + 1) gets a fresh grid where the colony is rebuilt (grep for where a new colony replaces the old one and keep it consistent).
- Tests (`tests/test_trails.py`): cap; decay over `PHER_HALF_S` halves a cell within 5 percent (spread off by monkeypatch); spread reaches the 4 neighbours, not diagonals, in one step, never a solid cell, nothing at the far edge wraps; floor; empty grid skips (`ms` unchanged); `fade_s` rule from a single cell at `PHER_MAX`; rows below the band untouched.
- Check: `python3 -m pyflakes modules/antfarm tests/test_trails.py`, `python3 -m pytest -q tests/test_trails.py tests/test_colony.py`.
- Commit: "Trail pheromone grid that fades and spreads".

### 2. Foragers lay trail on the way home

Files: `modules/antfarm/ants.py`, `modules/antfarm/workers.py`, `modules/antfarm/colony.py` (hatch), `modules/antfarm/state.py` (`ANT_DEFAULTS`), `tests/test_trails.py` or `tests/test_forage.py`.

- `Ant` gains slots `liberty` (0 to `PHER_LIBERTY_MAX`, default 0.0), `trail_t` (sim s since it took its load, default 0.0), `trail_wait` (sim s before it may choose again, default 0.0). They save with the other slots; `ANT_DEFAULTS` gets the three defaults so old saves load. Old saves' workers get liberty 0.0 from the default; note in Decisions if the builder prefers otherwise.
- Liberty is set in `Colony.hatch` with no `rng` draw (keeps seeded runs unchanged): `a.liberty = (self.born * 0.618034) % 1.0 * C.PHER_LIBERTY_MAX` (before `born` is bumped), an even spread over workers.
- `_run_forage`: on a take, `a.trail_t = 0.0`. In the `home` branch while `a.carrying` is food (`seed`, `prey`, `crop`): `trail_t += dt`; remember `(x, y)` before `a.seek`, and after it lay `PHER_LAY * 0.5 ** (a.trail_t / PHER_LAY_HALF_S)` on every cell of the line from the old to the new cell (a short Bresenham helper in `trails.py`, `line(x0, y0, x1, y1)`), only cells above ground (`y < world.surface[x]`).
- Tests: one forager made to take an item at a known spot (place an item, put the ant on it in `search`), run until it is home: cells near the item hold more than cells near the entrance; no cell below the surface holds trail; a cleaner carrying refuse lays nothing; `PHER_LAY = 0` gives the same seeded forage run as without trails (compare `finds`, `food_spawned` and ant positions after 600 s with a run where `Trails.lay` is patched out).
- Check: `python3 -m pyflakes modules/antfarm tests`, `python3 -m pytest -q tests/test_trails.py tests/test_forage.py tests/test_state.py tests/test_resume.py`.
- Commit: "Foragers lay trail on the way home".

### 3. Searching foragers choose to follow

Files: `modules/antfarm/trails.py`, `modules/antfarm/ants.py`, `modules/antfarm/workers.py`, `modules/antfarm/colony.py` (counters), `modules/antfarm/state.py` (counters), `tests/test_trails.py`.

- `trails.follow_p(c, hunger, liberty)`: `c**N / (c**N + K**N) * (HUNGER_MIN + (1 - HUNGER_MIN) * hunger) * (1 - liberty)`.
- In `_run_forage`, task `search`, after the walk and the touch check (touch first: an ant on food takes it): `a.trail_wait -= dt`; if `a.role == "forage"`, above ground, `a.trail_wait <= 0` and `col.trails.at(a.x, a.y) >= PHER_SENSE` (only then is `rng` drawn): roll `follow_p`; yes: `a.task = "trail"`, `a.timer = max(a.timer, PHER_FOLLOW_S)`, `col.trail_follows += 1`; no: `a.trail_wait = PHER_RECHECK_S`, `col.trail_ignores += 1`.
- Task `trail` (new branch in `_run_forage`): `Ant.follow(dt, world, rng, grid)`, a sibling of `seek` with the same stop-start bouts and pauses: candidates are `moves()` with `turn(heading, d) <= 2` (no reversal), weight `TURN_WEIGHTS[turn] * grid[ny, nx] ** 2`; no candidate above `PHER_SENSE` means lost: return a flag so the worker goes back to `search` (heading kept, `trail_wait = PHER_RECHECK_S`). After the step: the same touch check as `search` (take, prey event, `go_home`); the `FORAGE_RANGE` turn-back as in `search` (back to `search`); drift off with chance `dt * liberty / PHER_LEAVE_S` (back to `search`, `trail_wait = PHER_RECHECK_S`); `timer` counts down and ends in `go_home` as in `search`.
- Colony: `trail_follows`, `trail_ignores` (ints, 0); saved and read with `.get` (0).
- Tests: `follow_p` rises with strength and hunger, falls with liberty, is 0 at liberty 1; a forager on a laid trail with `rng` forced to follow walks toward the stronger end and reaches an item placed there within a bound (cells / speed times 3); a follower never reverses in one step and steps one cell at a time; lost when the grid is cleared under it; over a seeded run with several foragers and a laid trail, `trail_follows > 0` and `trail_ignores > 0`; a refusal blocks a new choice for `PHER_RECHECK_S`; the block 1 touch test still passes.
- Check: `python3 -m pyflakes modules/antfarm tests`, `python3 -m pytest -q tests/test_trails.py tests/test_forage.py tests/test_hunger.py tests/test_food.py tests/test_event_hooks.py tests/test_state.py`.
- Commit: "Searching foragers choose whether to follow a trail".

### 4. Fading trails and stats

Files: `modules/antfarm/colony.py`, `tests/test_trails.py`.

- `stats()` gains `**self.trails.stats()`, `followers` (workers in task `trail`), `trail_follows`, `trail_ignores`.
- Test: the fade rule of "Done when" on the opened fixture (a forager trip lays a trail, then `foods` cleared, `FOOD_EVERY_S` huge, run `fade_s()` plus 10 s: `trail_cells` 0, no ant in task `trail`).
- Headless check: `SDL_VIDEODRIVER=dummy python3 main.py --seed 1 --new-world --ticks 20000 --speed 1000 --data-dir /tmp/claude-1000/pf5b2-stats`; the last line of `antfarm/stats.jsonl` has the six keys.
- Commit: "Trail stats; trails fade when the food is gone".

### 5. Trail overlay for checks

Files: `main.py`, `modules/antfarm/__init__.py`, `modules/antfarm/render.py`, `modules/antfarm/palette.py`, `tests/test_render.py`.

- `main.py --trails` (store_true, help "draw the trail pheromone over the farm (checks)"); `settings["trails"] = args.trails`; the module passes it to the renderer.
- Palette `UI["trail"] = (120, 255, 120)`.
- Render: when on, after the blits and before the zoom, an overlay of the grid cells >= `PHER_SENSE`, each cell its 2x2 pixels (the farm's cell size; read it from the renderer, do not assume), colour `UI["trail"]`, alpha `min(200, 60 + 140 * v / PHER_MAX)`. Build it with `pygame.surfarray.pixels_alpha` on a cached `SRCALPHA` surface, rebuilt only when the grid stepped (keep a step counter on `Trails`). Off: no surface, no work.
- Test: with the flag and a laid cell, a pixel at that cell is greener than without; without the flag the frame is the same as before.
- Screenshot: a run long enough for a trail (for example `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --new-world --ticks T --speed 1000 --trails --screenshot .screenshots/phase-5-block-2/trails.png`, `T` past opening and the first finds; read `trail_cells` from the stats to pick T). Look at it.
- Check: `python3 -m pyflakes modules/antfarm tests main.py`, `python3 -m pytest -q tests/test_render.py tests/test_modules.py`.
- Commit: "Trail overlay for checks".

### 6. Tuning run and docs

Files: `modules/antfarm/config.py` (only if tuned), `docs/decisions.md`, `docs/status.md`.

- The 60 colony day run of block 1 step 6 on the new code: `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --new-world --persist --ticks T --speed 1000 --data-dir /tmp/claude-1000/pf5b2-tune` with the same `T` as block 1 (in its decisions row or recompute: 60 * 864 sim s at the tick length of `main.py`). Compare with block 1 (peak 6, deaths_hunger 0, spoiled share 0.88, finds 66): peak within 25 percent, `deaths_hunger` at most 2 above. Write peak, workers, food, finds, deaths_hunger, spoiled share, trail_follows, trail_ignores, trail_ms, nav_ms in one decisions row.
- If follows are near 0 (trails too weak to meet) raise `PHER_LAY` or `PHER_HALF_S`; if ignores are near 0 (everyone follows) raise `PHER_K` or `PHER_LIBERTY_MAX`; at most two tries, each in the same decisions row. A spoiled share not lower than 0.88 is written down, not chased (small colony at day 60; block 3 may revisit).
- `trail_ms` divided by colony days: above 50 ms per colony day is a performance note for the review.
- Commit: "Tune trails" (only if values changed), then "Docs for phase 5 block 2" with decisions and status.

## Data model

Additive, save format stays 1.

- ant `liberty`: float 0 to `PHER_LIBERTY_MAX`, default 0.0. ant `trail_t`, `trail_wait`: float sim s, default 0.0. Ant `task` gains the value `"trail"`.
- colony `trail_follows`, `trail_ignores`: int, default 0.
- The trail grid is not saved (in memory only; a restart starts with no trails).
- Stats keys: `trail_max`, `trail_cells`, `followers`, `trail_follows`, `trail_ignores`, `trail_ms`.
- Settings (in memory, from the command line only): `trails` (bool).

## Effects on other areas

- Runner: none. Other modules: none. Autostart: none.
- Performance: one numpy step every 2 sim s on the band above ground (about 400 x 60 cells), skipped while the grid is empty; laying and sensing are a few cell reads per ant step. Memory: one 384 KB float32 grid. `trail_ms` makes the cost visible in stats and the soak.
- Director: no new events in this block (block 3 adds "new trail").
- Lifecycle check on CI: depends on food intake; step 6 guards it.
- Seeded runs: no change before the first trail exists (no new `rng` draws, liberty from the birth number).

## Skills and rules the builder must keep

- No project topic skills exist; keep CLAUDE.md rules: work on `dev`, plain commit messages with no attribution, no em dashes, light checks only (no full suite, no soak).
- `trails.py` imports no pygame. Every new saved field read with `.get` or `ANT_DEFAULTS`.
- Ants sense only what is under and next to them: a follower reads the grid at its own and neighbour cells only; nobody is steered to food it has not touched or a trail it is not on.

## Out of scope

- Food store pile, eating in proportion to size, tap to drop food, director events (block 3).
- Alarm or other pheromones (phase 8). Trails inside the nest (the way home is the nav field).

## Left out on purpose

- Saving the grid: 96k floats in the JSON save for a trail that fades in about 1.5 colony days; a restart costing the current trail is acceptable.
- Followers laying trail too: only a load carried home confirms a trail, so trails to empty spots fade.
- A separate "home" pheromone: foragers already find home by the nav field.
- A design demo: nothing new is drawn by default; the overlay is for checks only and its screenshot is the check.

## Decisions

- Trail values (half-life 200 sim s, so a trail fades in about 1.5 colony days; Deneubourg k 0.3, n 2; liberty spread 0 to 0.6; refusal blocks a new choice for 30 s): provisional (overnight), see `docs/owner-review.md`. Step 6 may tune them.
- Trails are not saved: provisional (overnight), the safest and easiest to change (adding a save later is additive).
- Liberty from the birth number with no `rng` draw, so seeded runs and tests stay the same until a trail exists.

## Build notes

Built 2026-12-09. Steps 2 and 3 share one commit. Tuning run: no values changed (decisions). Screenshot `.screenshots/phase-5-block-2/trails.png` (seed 42, 493800 ticks, sim 49380 s, 78 trail cells): the trail is a faint green band on the surface left of the entrance; at night it is faint against the dark sky (crop `trails-crop.png`). No demo to compare.

## Next steps

Review round 1: no blocking findings (two minor, can wait). Next: plan phase 5 block 3 (food store and touch).

```
/clear
```
```
/model opus
```
```
/plan-next phase 5
```
```
pwsh scripts/run-block.ps1 -Phase "phase 5" -MaxBlocks 1 -OpusEffort medium
```
```
setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 5" -MaxBlocks 1 -NoQuestions -OpusEffort medium > .run-block/phase-5-block-3.log 2>&1 &
```
