# Phase 2, block 1: Ant sprites, walking and the queen's landing

## Goal

Ants appear in the farm. Hand-drawn 8-direction sprites (worker and queen) are baked once at start. An ant entity walks stop-start over any open cell that touches ground or a wall, with small turns, pauses and moving legs. Every new world opens with a winged queen flying in, landing on the surface, shedding her wings (left lying on the ground) and walking about until she picks a digging spot, where she waits for block 2. A `--test-workers N` option puts N walking workers on the surface for looking at the sprites and for CPU checks. The renderer draws ants on top of a cached scene, so the sky and soil are not recomposed when only ants move.

## Done when

- `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --at 2026-12-07T12:00 --ticks T --screenshot .screenshots/phase-2-block-1/<name>.png` gives, for tick counts the builder finds for seed 42: `flying.png` (winged queen in the sky), `shedding.png` (winged queen on the ground), `searching.png` (wingless queen walking, shed wings on the ground), and with `--test-workers 20 --ticks 300`: `workers.png` (20 workers on the surface). All 800x480, sprites match shape A in `docs/design/phase-2-block-1.html`.
- In tests, an ant run for 10 sim minutes never stands on a cell that is not walkable and never moves more than one cell per step; it spends time both walking and paused; its leg frame is 0 whenever it is paused.
- The queen goes `flying`, `landed`, `shedding`, `searching`, `chosen` in that order for seeds 1 to 20 within 400 sim seconds; in flight she never enters a solid cell; at `chosen` her site passes `good_site` or her extra search time ran out.
- A `draw` with no ant or scene change returns False; a change in an ant's cell, direction or leg frame makes the next `draw` return True without rebuilding the scene.
- Headless `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --ticks 36000 --speed 1000 --test-workers 50 --data-dir <scratchpad dir>`: `tick_ms_avg` under 2 ms on the Pi, `rss_mb` flat across records.
- `python3 -m pytest -q tests` passes; `python3 -m pyflakes main.py runner modules tests tools` is clean.

## Design reference

`docs/design/phase-2-block-1.html`. Build shape **A** (the slim shape from the size demo, legs on both sides) and the queen as shown. Shapes B (side profile) and C (A with antennae) are alternatives shown for the owner; not built. The demo's walking and queen code follows this plan's rules and constants, so its motion is what the build should look like. The demo's world, tunnels and panel edges are only for show.

## Steps

Each step is one commit on `dev`. After each step run pyflakes and pytest for the files it touched.

1. **Sprite grids and the sprite bank.**
   - `modules/antfarm/config.py`: move `COLORKEY = (255, 0, 255)` here; `render.py` imports it from config (keep the name `render.COLORKEY` working through the import).
   - New `modules/antfarm/sprites.py`. Grids are text, one row per line, cells separated by spaces, `.` transparent. Copy these exactly (they are the demo's grids):
     - Legend: `B` worker body, `T` worker thorax, `s` worker sheen, `L` worker leg (from `palette.SPECIES[ACTIVE_SPECIES]["worker"]`: `body`, `thorax`, `sheen`, `leg`); `Q` queen body, `D` queen dark, `S` queen sheen (from `["queen"]`: `body`, `dark`, `sheen`); `W` wing (`["wing"]`). Queen legs use `L`.
     - `WORKER_E` frames 0 and 1 (7 wide, 4 tall):
       ```
       . . . . L . .      . . . L . L .
       T s T . . . B      T s T . . . B
       B B B L B B B      B B B L B B B
       . . . L . L .      . . . . L . .
       ```
     - `WORKER_NE` frames 0 and 1 (6 by 6):
       ```
       . . . . . B      . . . L . B
       . . L . B B      . . . . B B
       . . . B . L      . L . B . .
       . . L . . .      . . L . L .
       T s B L . .      T s B . . .
       B B . . . .      B B . . . .
       ```
     - `QUEEN_E` frames 0 and 1 (11 wide, 5 tall):
       ```
       . . . . . . L . L . .      . . . . . . . L . . .
       . Q S S . . D D . D .      . Q S S . . D D . D .
       Q Q Q Q Q L D D L D D      Q Q Q Q Q L D D L D D
       . Q Q Q . . D D . D .      . Q Q Q . . D D . D .
       . . . . . . . L . . .      . . . . . . L . L . .
       ```
     - `QUEEN_NE` frames 0 and 1 (8 by 8):
       ```
       . . . . . . D D      . . . . . L D D
       . . . . L . L D      . . . . . . L D
       . . . . D D . L      . . . L D D . .
       . . . . D D . .      . . . . D D L .
       . . S L . L . .      . . S L . . . .
       . S Q Q . . . .      . S Q Q . . . .
       Q Q Q . . . . .      Q Q Q . . . . .
       Q Q . . . . . .      Q Q . . . . . .
       ```
     - `winged(frame)`: `QUEEN_E` frame 0 with one empty row added above and below (11 wide, 7 tall, rows 0 to 6), then `W` set at: frame 0 (folded): x 0 to 5 in rows 1 and 5; frame 1 (beating): x 3 to 6 in rows 1 and 5, and x 4 to 8 in rows 0 and 6. Wing cells overwrite what was there.
     - `WINGS_ITEM` (shed wings on the ground, 6 by 2):
       ```
       W W W W . .
       . . W W W W
       ```
   - Pure grid functions (lists of lists of one-character strings): `parse(text)`, `flip_x`, `flip_y`, `rot_cw` (quarter turn clockwise: east becomes south), `rot_ccw`. Directions are indices 0 to 7: E, SE, S, SW, W, NW, N, NE (screen y down). `eight(e, ne)` returns the 8 grids in that order: `[e, flip_y(ne), rot_cw(e), flip_x(flip_y(ne)), flip_x(e), flip_x(ne), rot_ccw(e), ne]`. No rotation by other angles anywhere.
   - `to_surface(grid, colours)`: a `pygame.Surface((w, h))` filled with `COLORKEY`, `set_colorkey(COLORKEY)`, one `set_at` per cell. Made once, never per frame.
   - `class SpriteBank(species=None)` (default: the active species): `worker[frame][dir]`, `queen[frame][dir]`, `winged[side][frame]` (side 0 faces east, 1 is the `flip_x` mirror facing west), `wings_item`. `sprite_for(ant)`: a queen with `winged` True gives `winged[0 if ant.side > 0 else 1][ant.wing_frame]`; a queen otherwise `queen[ant.frame][ant.dir]`; a worker `worker[ant.frame][ant.dir]`.
   - `place(w, h, x, y, normal) -> (left, top)`, the anchor rule: the sprite box touches the anchor cell on the side that faces the solid. Normal `(0, -1)` (floor below): `(x - w // 2, y - h + 1)`. `(1, 0)` (wall on the left): `(x, y - h // 2)`. `(-1, 0)` (wall on the right): `(x - w + 1, y - h // 2)`. `(0, 0)`: `(x - w // 2, y - h // 2)`. On slopes and corners a sprite may overlap a soil cell; it is drawn on top, which is fine.
   - Tests `tests/test_sprites.py` (`SDL_VIDEODRIVER=dummy`): every grid has equal row lengths; sizes: worker E 7x4, worker NE 6x6, queen E 11x5, queen NE 8x8, winged 11x7, wings item 6x2; `eight()` gives W equal to `flip_x(E)`, N equal to `rot_ccw(E)` (4 wide, 7 tall), S equal to `rot_cw(E)`; `rot_cw(rot_ccw(g)) == g`; on the worker E surface the pixel at (0, 2) is the worker body colour and (0, 0) is the colour key; `winged(1)` has `W` at (8, 0) and `winged(0)` does not; `place` for each of the four normals with a 7x4 box at (100, 50).

2. **Walkable cells and the walking ant.**
   - `world.py`: `World.open`, a `bytearray(GRID_W * GRID_H)`, 1 where the cell is AIR or TUNNEL, built at the end of `__init__`; `dig()` sets its entry to 1. `is_solid(x, y)`: in bounds and not open. (Block 2's BFS uses the same flat array, per the flat-lists decision.)
   - `config.py`, new section `# Ants`: `WORKER_SPEED = 6.0` (cells per sim second), `QUEEN_SPEED = 3.0`, `SPEED_JITTER = 0.2` (each ant gets a speed factor from 0.8 to 1.2), `TURN_WEIGHTS = (10.0, 4.0, 1.0, 0.2, 0.05)` (for turns of 0, 45, 90, 135, 180 degrees), `WALK_BOUT_S = 4.0` (mean walking bout, exponential), `PAUSE_S = (0.3, 2.0)` (pause length, uniform), `DEAD_END_PAUSE_S = 0.5`, `DIR_HISTORY = 3` (steps averaged for the drawn direction).
   - New `modules/antfarm/ants.py` (no pygame import):
     - `DX = (1, 1, 0, -1, -1, -1, 0, 1)`, `DY = (0, 1, 1, 1, 0, -1, -1, -1)`.
     - `walkable(world, x, y)`: in bounds, open, and solid below, left or right (out of bounds is neither open nor solid). Ceilings alone do not count: ants do not walk upside down.
     - `surface_normal(world, x, y)`: `(0, -1)` if solid below, else `(1, 0)` if solid on the left, else `(-1, 0)` if solid on the right, else `(0, 0)`.
     - `turn(a, b)`: smallest number of 45 degree turns between two directions, 0 to 4. `quantise(dx, dy)`: direction index nearest to the vector's angle, or None for (0, 0).
     - `class Ant` with `__slots__`: `kind` ("worker" or "queen"), `x`, `y` (int cell, the anchor), `heading` (direction of the last step), `dir` (drawn direction), `frame` (leg frame 0 or 1), `normal`, `speed` (base times `rng.uniform(1 - SPEED_JITTER, 1 + SPEED_JITTER)`), `acc`, `pause`, `bout`, `hist` (last `DIR_HISTORY` step directions). `Ant(kind, x, y, heading, base_speed, rng)`; at creation `pause = rng.uniform(0, PAUSE_S[1])` (staggered starts), `dir = heading`, `normal = surface_normal(...)`.
     - `walking` property: `pause <= 0`.
     - `update(dt, world, rng) -> bool`, True when `x`, `y`, `dir` or `frame` changed:
       - Paused: `pause -= dt`; when it reaches 0, `bout = rng.expovariate(1 / WALK_BOUT_S)`. Return False.
       - Walking: `bout -= dt`; when it reaches 0, start a pause: `pause = rng.uniform(*PAUSE_S)`, `frame = 0`, `acc = 0`. Otherwise `acc += speed * dt` and take one step per whole cell in `acc`.
     - Step: candidates are the 8 neighbours that are `walkable`; a diagonal also needs at least one of its two side cells open (no squeezing through a solid corner). Weight each by `TURN_WEIGHTS[turn(heading, d)]`, pick with one `rng.random()` against the running total. No candidate: `heading = (heading + 4) % 8`, `pause = DEAD_END_PAUSE_S`, `frame = 0`. After a step: move, `heading = d`, `frame ^= 1`, push `d` to `hist` (keep the last `DIR_HISTORY`), `dir = quantise(sum of DX, sum of DY over hist)` unless None, `normal = surface_normal(...)`.
     - All randomness through the `rng` passed in (the colony's one `random.Random`); no per-ant rng objects.
   - Tests `tests/test_ants.py` (plain `World(seed)`, cells dug with `world.dig` where a test needs a room): the air cell just above `surface[x]` is walkable, two above is not, a soil cell is not; in a dug 6 wide by 4 tall room the floor cells and the side wall cells are walkable and the middle of the ceiling row is not; `surface_normal` gives the floor and both wall normals; `quantise((3, -1)) == 0`, `quantise((2, -2)) == 7`, `quantise((0, 3)) == 2`, `quantise((0, 0)) is None`; `turn(0, 4) == 4`, `turn(7, 1) == 2`; a worker on the surface with `random.Random(5)` updated 6000 times at `dt = 0.1`: every position walkable, every step one cell (Chebyshev), x changed, some ticks paused and some walking, `frame == 0` on every paused tick; a lone dug cell inside soil (no walkable neighbour) reverses the heading and pauses; two runs with the same seed give the same path.

3. **Colony and the queen's landing.**
   - `config.py`, section `# Queen founding`: `QUEEN_FLY_SPEED = 12.0` (cells per sim second), `QUEEN_FLY_Y = (8, 24)` (start row), `QUEEN_ENTER_DELAY_S = (1.0, 4.0)`, `QUEEN_LAND_MARGIN = 60` (landing x at least this far from both edges), `QUEEN_CLEARANCE = 6` (rows kept above the nearby ground in flight), `QUEEN_FINAL_CELLS = 8` (last stretch where she drops to the ground), `QUEEN_BOB_PERIOD_S = 0.8`, `WING_FLAP_S = 0.1`, `QUEEN_LANDED_S = (2.0, 4.0)`, `QUEEN_SHED_S = (6.0, 10.0)`, `QUEEN_GROOM_TURN_S = (1.0, 2.5)`, `QUEEN_SEARCH_S = (30.0, 90.0)`, `QUEEN_SEARCH_EXTRA_S = 60.0`, `MAX_TEST_WORKERS = 200`.
   - New `modules/antfarm/colony.py`:
     - `class Queen(Ant)` (kind "queen", base speed `QUEEN_SPEED`), extra slots: `phase`, `fx`, `fy` (float flight position), `sx`, `sy` (flight start), `lx`, `ly` (landing cell), `side` (+1 flying east, -1 west), `winged`, `wing_frame`, `timer`, `extra`, `delay`, `t`, `site`, `shed_at`.
     - `Queen.arrive(world, rng)` (classmethod): `side = rng.choice((1, -1))`; start `sx = -14` for east or `GRID_W + 13` for west; `sy = rng.uniform(*QUEEN_FLY_Y)`; `lx = rng.randint(QUEEN_LAND_MARGIN, GRID_W - 1 - QUEEN_LAND_MARGIN)`, `ly = world.surface[lx] - 1`; `delay = rng.uniform(*QUEEN_ENTER_DELAY_S)`; `phase = "flying"`, `winged = True`, `normal = (0, -1)` (winged sprites always sit with their bottom row on the anchor), `dir` 0 or 4 from `side`.
     - `update(dt, world, rng) -> bool` (True when `x`, `y`, `dir`, `frame`, `wing_frame` or `winged` changed), by phase:
       - `flying`: while `delay > 0` count it down and return False. Then `fx += side * QUEEN_FLY_SPEED * dt`, `t += dt`. `prog = min(1, abs(fx - sx) / abs(lx - sx))`, `y = sy + (ly - sy) * prog`. If `abs(fx - lx) > QUEEN_FINAL_CELLS`: `y = min(y, lo - QUEEN_CLEARANCE)` where `lo` is the lowest `surface` row (the highest ground) over in-bound columns `round(fx) - 6` to `round(fx) + 6` (`GRID_H` if none are in bounds), plus a bob of `round(sin(2 * pi * t / QUEEN_BOB_PERIOD_S))` rows. Otherwise, over the last stretch, `y = min(y, surface[col] - 1)` for her column when in bounds. `x, y = round(fx), round(y)`; `wing_frame = int(t / WING_FLAP_S) % 2`. Arrived when `fx` reaches or passes `lx` in her direction: `x, y = lx, ly`, `phase = "landed"`, `timer = rng.uniform(*QUEEN_LANDED_S)`, `wing_frame = 0`.
       - `landed`: count `timer` down, then `phase = "shedding"`, `timer = rng.uniform(*QUEEN_SHED_S)`, `t = 1.5` (time to the first turn).
       - `shedding` (grooming): count `t` down; at 0 turn round (`side = -side`, `dir` follows) and `t = rng.uniform(*QUEEN_GROOM_TURN_S)`. When `timer` runs out: `shed_at = (x, y)`, `winged = False`, `phase = "searching"`, `timer = rng.uniform(*QUEEN_SEARCH_S)`, `extra = QUEEN_SEARCH_EXTRA_S`, `heading = dir`, `pause = 1.0`, `frame = 0`, `normal = surface_normal(...)`.
       - `searching`: `Ant.update`. `timer -= dt` (sim time, walking or not). Once it is at or below 0: if `good_site(world, x, y)` or `extra <= 0`, then `phase = "chosen"`, `site = (x, y)`, `pause = 0`, `frame = 0`; else `extra -= dt`.
       - `chosen`: nothing; return False. Block 2 starts the digging from here.
     - `good_site(world, x, y)`: `20 <= x < GRID_W - 20`, `y == surface[x] - 1`, the cell below is GRASS and the one below that TOPSOIL, and `surface` for columns `x - 3` to `x + 3` differs from `surface[x]` by at most 1.
     - `class Colony(world, rng, test_workers=0)`: `queen = Queen.arrive(world, rng)`; `workers`: `min(test_workers, MAX_TEST_WORKERS)` workers at `x = rng.randrange(10, GRID_W - 10)`, `y = surface[x] - 1`, heading `rng.choice((0, 4))`, base speed `WORKER_SPEED`; `items` (list of dicts, `{"kind": "wings", "x": int, "y": int}`); `version` (int). `update(dt)`: update the queen, then each worker; when the queen's `shed_at` is set, append the wings item and clear it; if anything changed (any update returned True, or an item was added), `version += 1`. `stats()`: `{"ants": 1 + len(workers), "walking": count of workers walking plus the queen when flying (after her delay) or searching and walking, "queen": phase, "items": len(items)}`.
   - Tests `tests/test_colony.py`: for seeds 1 to 20 (`World(seed)`, `random.Random(seed)`), run at `dt = 0.1` for up to 4000 ticks: phases appear in the order flying, landed, shedding, searching, chosen and `chosen` is reached; during flight, once inside the grid columns, `y < surface[x]` every tick; exactly one wings item, at the shedding position; at `chosen` the site passes `good_site` or the extra time was spent; `version` rises while she flies and stops rising once `chosen` (with no workers); `test_workers=5` makes 5 workers on walkable surface cells and `test_workers=999` is capped at 200; `stats()` keys and values.

4. **Ant layer in the renderer.**
   - `render.py`: `Renderer(world, palette, sky, colony=None)`. With a colony it builds one `SpriteBank` at init.
   - Split the composition: `scene`, a 400x240 surface in the screen's format (made with `frame`, rebuilt with it on a size or bit depth change), holds sky, clouds and base. It is recomposed only when the existing checks say the scene changed (sky rebuilt, cloud moved, light changed, dirty cells, new frame). Count rebuilds in `self.scene_builds`.
   - `draw(screen)`: `ants_changed = colony is not None and colony.version != self.drawn_version`. If neither the scene nor the ants changed, return False as now. Otherwise blit `scene` to `frame`, then `frame.blits(...)` the items (wings) first, then the workers, then the queen, each from `bank.sprite_for(ant)` at `place(w, h, ant.x, ant.y, ant.normal)` (items use the floor normal and `WINGS_ITEM`); scale to the screen as now; remember `drawn_version`; return True. Rebuild the blit list only when `colony.version` changed (keep it between frames).
   - Ants are not dimmed at night (they are near black already); left out on purpose below.
   - Tests in `tests/test_render.py`: a renderer with a colony, the queen advanced until she has landed: after a draw, some screen pixel near `(lx * 2, ly * 2)` is the queen body or dark colour; a second draw returns False; after colony updates that change `version`, `draw` returns True and `scene_builds` did not change; existing tests still pass with `colony=None`.

5. **Module wiring, option and stats.**
   - `main.py`: `--test-workers N` (int, default 0, "walking workers on the surface, for checks"), stored as `settings["test_workers"]`.
   - `modules/antfarm/__init__.py`: `start()` makes `self.rng = random.Random(self.seed ^ 0x5A17)` (terrain keeps its own rng) and `Colony(world, rng, settings.get("test_workers", 0))`, and passes the colony to the renderer. `update(dt)` also calls `colony.update(dt)`. `stats()` adds the colony's `ants`, `walking`, `queen`, `items` (recorded as `m_ants`, `m_walking`, `m_queen`, `m_items`).
   - Tests: `tests/test_modules.py` or a new test: `load_module("antfarm", settings)` with `test_workers=3`, `start()`, 100 updates, `stats()` has the four keys with `ants == 4`; `parse_args(["--test-workers", "7"]).test_workers == 7`.
   - Screenshots into `.screenshots/phase-2-block-1/`, all `--seed 42 --at 2026-12-07T12:00`: `flying.png`, `shedding.png`, `searching.png` (find tick counts for seed 42 from the queen's phase in a short script or the stats; write them in the build notes), `workers.png` (`--test-workers 20 --ticks 300`), and `night.png` (`--at 2026-12-07T23:00 --test-workers 20 --ticks 300`). Compare with shape A in the demo; list any difference.

6. **Performance check, docs.**
   - Headless: `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --ticks 36000 --speed 1000 --test-workers 50 --data-dir <scratchpad dir>`, then `python3 tools/stats.py <that dir>/antfarm/stats.jsonl`: `tick_ms_avg` under 2 ms, `rss_mb` flat. Write the numbers in status.md. If over 2 ms, profile the step (`python3 -m cProfile -s cumtime`) and note what dominates; do not optimise beyond the plan without a note in decisions.md.
   - README: what a new world shows (the queen lands, sheds her wings, looks for a spot; digging comes next), `--test-workers N`, and the new stats keys.
   - `docs/owner-todo.md`, under "Phase 2 block 1: device checks": fullscreen with `--test-workers 20`, CPU with `top` for 30 s (browser closed; target under 10 percent, record the number); look at the ants on the real screen at arm's length and confirm shape A or pick B or C from the demo.

## Data model

- No save files (save and resume is block 3).
- Run-time only, in memory: `Ant` fields as in step 2; `Queen` extra fields as in step 3; `Colony.items` entries `{"kind": "wings", "x": int, "y": int}`; `Colony.version` int. Block 3 saves these; keep them plain ints, floats, strings and tuples so they serialise.
- `World.open` bytearray, derived from `cells` (not saved separately).
- Settings at run time, additive: `test_workers` (int) from the CLI.
- Stats records, additive: `m_ants` (int), `m_walking` (int), `m_queen` (string), `m_items` (int).

## Effects on other areas

- Runner: one new CLI option; nothing ant-specific in the runner.
- Module interface: unchanged.
- Performance: while any ant walks, frames change about 6 to 10 times a second, so the screen is flipped that often (before this block only cloud moves flipped it). Each changed frame is one 400x240 scene blit, a few small sprite blits, the scale and the flip; the sky, clouds and soil are not recomposed. Ant updates are plain Python on a flat bytearray, a few microseconds per step. Fullscreen CPU must be measured on the device (owner-todo).
- Memory: about 40 small sprite surfaces made once; no per-frame surfaces. The blit list is rebuilt only when an ant changed.
- Autostart (phase 5): none.

## Skills and rules for the builder

- CLAUDE.md rules: work on `dev`, one commit per step, plain messages, no attribution, no em dashes in docs or comments.
- No new dependencies: standard library, pygame 2.1.2 and numpy 1.24 from the system.
- Sprites only from the grids above and only through mirrors and quarter turns; no `pygame.transform.rotate` by other angles, no `smoothscale`.
- No per-frame allocations of surfaces; sprites made once in `SpriteBank`.
- Sim code (`ants.py`, `colony.py`) does not import pygame; all randomness through the colony's `random.Random`.
- Never put `settings.local.json` values or the location in output, tests or commits.

## Out of scope

- Digging, BFS distance fields, the spoil mound, the founding chamber and sealing (block 2).
- Save and resume, the new-world-on-request option, the 1,000,000 tick soak (block 3).
- Roles, brood, food, pheromones (phases 3 and 4).

## Left out on purpose

- Pauses when two ants meet: few ants in this phase; add in phase 3 with real workers and a cell occupancy map.
- Walking on ceilings: the roadmap rule is ground or a wall; upside-down sprites would double the sprite set.
- Dimming ants at night: the sprites are already near black, and the pale shed wings stay readable.
- Side-profile sprites (shape B): they need separate sprites per wall side; shown in the demo for the owner.
- Smooth sub-cell motion on the 800x480 layer: ants step one cell (2 screen pixels) at a time, which looked fine in the demo; revisit only if the owner finds it jerky.
- Shed wings fading away: one small item per world, kept; it can fade in a later phase if it looks odd.

## Decisions

- Ant shape A (the size demo's slim shape, legs on both sides), hand-drawn east and north-east, the rest by mirrors and quarter turns: provisional (overnight). B and C shown in `docs/design/phase-2-block-1.html`. Changing it later means swapping grids in `sprites.py` (C: small; B: plus a sprite variant per wall side).
- Walking pace and rhythm: workers 6 cells per sim second, queen 3, bouts about 4 s, pauses 0.3 to 2 s: provisional (overnight). Constants in `config.py`.
- Queen landing sequence: enters 1 to 4 s after start, flies at 12 cells/s, rests 2 to 4 s, grooms and sheds for 6 to 10 s, searches 30 to 90 s (up to 60 s more for a flat topsoil spot), shed wings stay on the ground: provisional (overnight). Constants in `config.py`.
- Sprite placement: the sprite box touches the anchor cell on the side facing the ground or wall, so ants stand on the surface instead of sinking into it.
- `--test-workers N` is a check option, not a feature: workers without roles that only walk, for sprite looks and CPU numbers.

## Next blocks

- Phase 2 block 2: BFS distance fields on `World.open` (rebuilt at most a few times a second after digging), digging (take one soil cell, carry it out, drop it on a spoil mound beside the entrance, settling), the queen digs her shaft and founding chamber cell by cell from her `chosen` site and seals herself in.
- Phase 2 block 3: save and resume (world and colony every few minutes, restored on start, new world when asked), object counts in stats, and the 1,000,000 tick headless soak through the test-runner.

## Next steps

Review round 1: no blocking findings. Next block: plan phase 2 block 2.

```
/clear
```
```
/model opus
```
```
/plan-next phase 2
```
