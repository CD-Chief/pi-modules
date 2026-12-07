# Phase 2, block 2: BFS fields, digging, the queen's founding chamber

## Goal

After choosing her spot, the queen digs a shaft and a founding chamber one cell at a time. She carries every pellet up and out along a BFS distance field and drops it beside the entrance, where it tumbles down and settles into a spoil mound. The last 12 cells of the chamber are not carried out: she packs them into the top of her shaft, which seals the entrance, then rests on the chamber floor. Distance fields are built by BFS over walkable cells, cached by target and rebuilt at most every 0.25 sim seconds after the world changed. The world gains a walkability cache, a change counter and a SPOIL material.

## Done when

- In tests, for seeds 1 to 6 (`World(seed)`, `Colony(world, random.Random(seed))`, `dt = 0.5`): the queen goes `flying`, `landed`, `shedding`, `searching`, `chosen`, `digging`, `sealing`, `sealed` in that order within 4800 sim seconds; she is never on a solid cell; at the end every planned nest cell that was not STONE is open except the plug cells, which are all SPOIL; no grain is still moving; settled grains plus plug cells equal `nest.dug`; no SPOIL cell lies in the keep-clear columns above the old ground.
- Every reached cell of a BFS field that is not a source has a move to a cell one lower; a field is not rebuilt when the world did not change, nor within `NAV_REBUILD_S` of its last build.
- `world.walk` always equals the walkability rule recomputed from `world.open` (checked after random digs and fills).
- Headless `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --ticks 48000 --speed 1000 --test-workers 50 --data-dir <scratchpad dir>`: `tick_ms_avg` under 2 ms on the Pi, `rss_mb` flat, and the last record has `m_queen` equal to `sealed`.
- Screenshots `digging.png`, `chamber.png`, `sealed.png` in `.screenshots/phase-2-block-2/`, 800x480, match shape A and the colours in `docs/design/phase-2-block-2.html`.
- `python3 -m pytest -q tests` passes; `python3 -m pyflakes main.py runner modules tests tools` is clean.

## Design reference

`docs/design/phase-2-block-2.html`. Its script runs this plan's rules and constants (same names): the nest plan, stand cells with start distances, the level BFS, `arrived`, the queen's task loop, grains and the mound cap. When this plan and the demo disagree, this plan wins; tell the reviewer. Build shape **A** (straight shaft, chamber to one side) and spoil coloured **by layer**. Shapes B (slanted) and C (bent) and the single spoil colour are shown for the owner; not built. Measured in the demo with these constants: every shape sealed after about 49 to 50 sim minutes, 202 cells dug, about 450 field builds, the queen never in a solid cell.

## Steps

Each step is one commit on `dev`. After each step run pyflakes and pytest for the files it touched.

1. **World: SPOIL, walkability cache, change counter.**
   - `world.py`: `AIR, GRASS, TOPSOIL, DIRT, CLAY, STONE, TUNNEL, SPOIL = range(8)`; `VARIANTS[SPOIL] = 3`. Spoil shade is the source layer, not random: `SPOIL_SHADE = {GRASS: 0, TOPSOIL: 0, DIRT: 1, CLAY: 2}` (spoil dug again keeps its shade).
   - `World.walk`: a `bytearray(GRID_W * GRID_H)`, 1 where the cell is open and has a solid cell below, left or right (out of bounds is neither open nor solid). Build it at the end of `__init__` with numpy from `open` (shifted masks), in the same way as `open`.
   - `World.version` (int, 0 at start). `World.set_cell(x, y, mat, shade=0)`: sets `cells`, `shade`, `open`, recomputes `walk` for the 3 by 3 block around (x, y) (in bounds), adds (x, y) to `dirty`, `version += 1`.
   - `dig(x, y)`: now accepts GRASS, TOPSOIL, DIRT, CLAY and SPOIL (refuses AIR, STONE, TUNNEL); returns the old material, or `SPOIL_DIG + shade` for spoil, with `SPOIL_DIG = 100`, so the caller can keep the shade; it goes through `set_cell(x, y, TUNNEL)`. Add `spoil_shade(old)` in world.py mapping the return value of `dig` to a spoil shade.
   - `ants.py`: `walkable(world, x, y)` becomes the in-bounds check plus `world.walk[y * GRID_W + x]`. New `moves(world, x, y)`: list of directions d whose target is walkable and, for a diagonal, one of the two side cells is open. `Ant._step` uses `moves`.
   - `palette.py`: `WORLD["spoil"] = _rgbs("#4d3524", "#6e4b31", "#80603f")` (from topsoil, dirt, clay). `render.py`: `build_lut` makes an (8, 3, 3) table and fills SPOIL from `palette["spoil"]`.
   - Tests: in `tests/test_world.py` GRASS is now diggable (update the refusal test to STONE, AIR, TUNNEL), `dig` of SPOIL with shade 2 returns `SPOIL_DIG + 2` and `spoil_shade` gives 2; `version` rises on dig and `set_cell`; after 300 random `dig` and `set_cell(..., SPOIL, ...)` calls on `World(3)`, `world.walk` equals the rule recomputed for every cell (numpy is fine in the test); a SPOIL cell with shade 1 renders in `WORLD["spoil"][1]` (in `tests/test_render.py`); the block 1 ant tests still pass.

2. **Distance fields and walking down them.**
   - `config.py`, new section `# Navigation`: `NAV_MAX_DIST = 96`, `NAV_REBUILD_S = 0.25`, `NAV_CACHE = 6`.
   - New `modules/antfarm/nav.py` (no pygame):
     - `bfs(world, sources, max_dist=NAV_MAX_DIST) -> array('h')` of length `GRID_W * GRID_H`, -1 for unreached. `sources` are `(x, y, start)` tuples. Level by level: at level d, sources with `start <= d` not yet reached join the front with distance d; each front cell gives distance d + 1 to every unreached cell it can move to (`moves`; the rule is symmetric, so this is also the way back); stop after level `max_dist`. Sources on non-walkable cells are ignored. Inline the move rule in the loop for speed if you like, but a test must show it gives the same fields as `moves`.
     - `arrived(world, dist, x, y)`: `dist` at (x, y) is at least 0 and no move from (x, y) reaches a cell with a lower non-negative distance. (Every reached cell that is not a source has a move one lower, so this is true exactly on a source.)
     - `class Field`: `dist`, `version` (the world version it was built from), `built_at` (nav time).
     - `class Nav(world)`: `t` (sim seconds, `tick(dt)` adds), `builds` (int), `ms` (float, total build time from `time.perf_counter`), `cache` (dict in insertion order). `field(key, sources_fn)`: a cached field is returned when its `version` equals `world.version` or `t - built_at < NAV_REBUILD_S`; otherwise build a new one from `sources_fn()`, move the key to the end, and drop the oldest entry past `NAV_CACHE`. Keys are tuples: `("face", x, y)`, `("plug", x, y)`, `("drop", x)`, `("chamber",)`.
   - `config.py`, `# Ants`: `TASK_BOUT_S = 8.0`, `TASK_PAUSE_S = (0.2, 0.8)`.
   - `ants.py`: `Ant.seek(dt, world, rng, dist, speed) -> bool` (True when `x`, `y`, `dir` or `frame` changed). Same stop-start rhythm as `update` but with `TASK_BOUT_S` and `TASK_PAUSE_S`, and `speed` given by the caller. Each whole cell of `acc`: stop (acc = 0) if `arrived`; else candidates are `moves` whose target has `0 <= dist < dist here` (all `moves` when this cell is unreached or none is lower: a stale field); weight by `TURN_WEIGHTS[turn(heading, d)]` and pick with one `rng.random()`; no moves at all: reverse heading and pause `DEAD_END_PAUSE_S` as in `_step`. Put the shared "take step d" code (position, heading, frame, history, drawn direction, normal) in one helper used by `_step` and `seek`.
   - Tests `tests/test_nav.py`: on `World(5)` from one source on the surface, distances along the surface row grow by 1 per column; the property "every reached non-source cell has a move one lower" holds on a world with a dug shaft and room; `bfs` equals a slow reference BFS built on `moves` for that world; two sources, one with start 0 walled off and one reachable with start 4: an ant seeking from far away ends where `arrived` is true, on the reachable source; cells beyond `max_dist` are -1; `Nav.field` returns the same object while the world is unchanged, the same object after a `set_cell` until `tick(0.3)`, then a new one; the cache never holds more than `NAV_CACHE` fields; an ant seeking a field on the surface reaches the source and its position does not change over 100 more `seek` calls.

3. **The nest plan.**
   - `config.py`, section `# Nest founding`: `CHOSEN_S = 2.0`, `SHAFT_W = 6`, `SHAFT_DEPTH = 14`, `CHAMBER_W = 18`, `CHAMBER_H = 7`, `PLUG_ROWS = 2`, `NEST_SHIFTS = (0, -3, 3, -6, 6, -9, 9, -12, 12)`, `NEST_MARGIN = 2`, `KEEP_CLEAR = 2` (columns beside the shaft no grain may enter), `QUEEN_REACH = 5`, `QUEEN_TASK_SPEED = 6.0`, `DIG_CELL_S = (1.0, 2.0)`, `DROP_S = 0.5`, `SEALED_REST_S = (5.0, 20.0)`.
   - New `modules/antfarm/nest.py` (no pygame):
     - `class Nest` with plain fields: `x0`, `x1` (shaft columns), `side` (+1: chamber extends to larger x), `back` (`x0` if side > 0 else `x1`, the shaft's back wall column), `base` (largest `surface` over `x0..x1`), `ctop` (`base + SHAFT_DEPTH`), `shaft`, `chamber`, `plug`, `floor`, `todo` (lists of `(x, y)` tuples), `plug_below` (int), `ground` (copy of `world.surface` at plan time), `keep` (`(x0 - KEEP_CLEAR, x1 + KEEP_CLEAR)`), `shift` (the offset used), `dug` (int).
     - Cells for a candidate (site x `sx`, offset `off`, side `s`): `x0 = sx - 2 + off`, `x1 = x0 + SHAFT_W - 1`. Shaft: for each row from the smallest `surface` over `x0..x1` up to `ctop - 1`, the columns from `back` towards the front (`back + s * i`, i = 0 to 5) whose `surface[c] <= row`. Chamber: for j = 0 to `CHAMBER_H - 1` and i = 0 to `CHAMBER_W - 1`, cell `(back + s * i, ctop + j)` unless cut, where with `k = CHAMBER_W - 1 - i` a cell is cut when `(j == 0 and k <= 3) or (j == 1 and k <= 1) or (j == 2 and k == 0) or (j == CHAMBER_H - 1 and k == 0)`. So the back wall runs straight from the surface to the chamber floor (the queen's way down) and the far end is rounded. 118 chamber cells.
     - `plug`: the shaft cells with `y < surface[x] + PLUG_ROWS`, in shaft order; `plug_below` = largest plug row + 1. `floor`: chamber cells with `j == CHAMBER_H - 1`. `todo` = shaft + chamber.
     - `plan_nest(world, site, rng) -> Nest`: `s0 = rng.choice((1, -1))`; for `off` in `NEST_SHIFTS`, for `s` in `(s0, -s0)`: skip a candidate with any nest column outside `NEST_MARGIN .. GRID_W - 1 - NEST_MARGIN`; take the first whose shaft and chamber hold no STONE. If none is stone-free, take the first in bounds and remove its STONE cells from the lists. (Measured: 150 of 150 seeds find a stone-free nest, 144 with no shift.)
     - `next_cell(world, nest)`: drop cells from the front of `todo` while they are not diggable (GRASS, TOPSOIL, DIRT, CLAY, SPOIL); return the first cell in `todo` that is diggable and has an open 4-neighbour, or None.
     - `stand_cells(world, x, y, min_y=-1)`: `(sx, sy, start)` for every walkable cell within Chebyshev distance `QUEEN_REACH` of (x, y), other than (x, y), with `sy >= min_y`; `start` is the Chebyshev distance minus 1. With these as BFS sources the queen goes to the nearest stand cell she can actually reach (a near one cut off from the nest never traps her).
   - Tests `tests/test_nest.py`: on `World(seed)` for seeds 1 to 20 with the site at `x = 200`, `y = surface[200] - 1`: all nest columns inside the margins; 118 chamber cells; 12 plug cells; shaft width 6 in every row below the grass; the back column is in the chamber on every chamber row; no STONE in the lists for those seeds; with a 5 by 5 block of STONE set (via `set_cell`) in the middle of the unshifted shaft, the plan has a non-zero `shift` and no STONE; `next_cell` on a fresh world gives the back column's grass cell; `stand_cells` on flat ground gives start 0 for the cell beside the target and 4 for one 5 away, and honours `min_y`.

4. **Spoil grains, the mound and the lift rule.**
   - `config.py`, section `# Spoil`: `MOUND_DIST = (10, 16)` (cells from the shaft edge), `MOUND_MAX_H = 6` (rows above the old ground), `SETTLE_STEP_S = 0.04`.
   - `colony.py`, `Colony`: `grains` (list of `[x, y, shade]`), `spoil` (int, grains come to rest), `settle_acc` (float), `nav = Nav(world)`, `nest = None`.
     - `drop_x(nest)`: `d = rng.randint(*MOUND_DIST)`; `s = -nest.side` (the back side: ants walk on floors and walls only, so once the chamber opens under the shaft's front wall that wall ends in mid-air and the ground on the chamber's side is cut off from the nest); `x = x0 - d` if `s < 0` else `x1 + d`; while `1 < x < GRID_W - 2` and `nest.ground[x] - world.surface[x] >= MOUND_MAX_H`: `x += s`; clamp to `1 .. GRID_W - 2`.
     - `spawn_grain(x, y, shade)` (the queen's cell and her pellet): `s = 1 if x > (x0 + x1) / 2 else -1`; the first AIR cell of `(x + s, y)`, `(x + s, y - 1)`, `(x, y - 1)` gets `set_cell(SPOIL, shade)` and a grain; if none is AIR the pellet is dropped without a grain (count it in `lost`).
     - `settle(dt)`: `settle_acc += dt`; per whole `SETTLE_STEP_S`, for each grain: if the cell below is in bounds and AIR, move down; else, sides in an order from one `rng.random()`, move to `(x + s, y + 1)` when that column is outside `keep`, and both `(x + s, y + 1)` and `(x + s, y)` are in bounds and AIR; else the grain rests: `surface[x] = min(surface[x], y)`, `spoil += 1`, drop it from the list. A move is `set_cell(x, y, AIR)` then `set_cell(nx, ny, SPOIL, shade)`. Grains never move into TUNNEL cells.
     - `lift()`: every ant (queen and workers) and every item whose cell is solid moves up one row at a time until it is open (or row 0); an ant's `normal` is recomputed. Called after `settle` and after a plug cell is placed. Any change counts for `version`.
   - Tests in `tests/test_colony.py` or a new `tests/test_spoil.py` (a `Colony` with `nest` set from `plan_nest` on a fresh world, queen left in flight): a grain spawned 5 rows above flat ground falls and rests on it, `surface` updated, `spoil == 1`; 60 grains spawned at one column at least 30 cells from the nest make a pile where every grain rests on a solid cell and no column of the pile rises more than one row above both neighbours (45 degree slopes); no grain rests in the `keep` columns; a worker standing where a grain comes to rest is lifted to the open cell above; `drop_x` walks outwards once a column is 6 above the old ground.

5. **The queen digs and seals.**
   - `colony.py`, `Queen`: new slots `task`, `target` (cell tuple or None), `dx` (drop column), `carrying` (spoil shade or None), `task_speed` (`QUEEN_TASK_SPEED * speed / QUEEN_SPEED`, keeps her jitter). `_snap` adds `carrying`. `update(dt, world, rng, col=None)`; `Colony.update` passes itself.
   - `searching` now ends in `chosen` with `timer = CHOSEN_S` (she pauses; the block 1 rules for picking the site stay). `chosen`: count down, then `col.nest = plan_nest(world, (x, y), rng)`, `phase = "digging"`, `task = "go"`.
   - `digging` and `sealing`, by task (fields from `col.nav`, `dist` checks via `arrived`):
     - `go`: if phase is `digging` and `len(nest.todo) <= len(nest.plug)`, `phase = "sealing"`. `c = next_cell(world, nest)`; None: `phase = "sealed"`, `task = "home"`. Field `("face", *c)` from `stand_cells(world, *c)`. Arrived: `task = "dig"`, `timer = rng.uniform(*DIG_CELL_S)`, `frame = 0`, `dir = quantise(c[0] - x, c[1] - y)` (keep `dir` if None). Else `seek`.
     - `dig`: count down; then `old = world.dig(*c)`, remove c from `todo`; None: `task = "go"`. Else `nest.dug += 1`, `carrying = spoil_shade(old)`; `digging`: `dx = col.drop_x(nest)`; `sealing`: `target` = the first open plug cell (None: go to `sealed` as below); `task = "carry"`.
     - `carry`: `digging`: field `("drop", dx)` from the walkable cells `(dx, y, 0)` with `y < surface[dx]`; `sealing`: field `("plug", *target)` from `stand_cells(world, *target, nest.plug_below)` (the plug is filled from inside). Arrived: `task = "drop"`, `timer = DROP_S`, `frame = 0`. Else `seek`.
     - `drop`: count down; then `digging`: `col.spawn_grain(x, y, carrying)`; `sealing`: `world.set_cell(*target, SPOIL, carrying)` and `col.lift()`. `carrying = None`, `heading = (heading + 4) % 8`. If `sealing` and no plug cell is open: `phase = "sealed"`, `task = "home"`; else `task = "go"`.
   - `sealed`: `home`: field `("chamber",)` from the walkable floor cells with start 0; arrived: `task = "rest"`, `pause = 0`, `frame = 0`, `timer = rng.uniform(*SEALED_REST_S)`; else `seek`. `rest`: count down, then turn round (`dir` 0 and 4 swap, `heading = dir`) and a new timer.
   - `Colony.update(dt)`: `nav.tick(dt)`, queen, workers, wings item, `settle(dt)`, `lift()`, then `version`. `stats()` adds `dug` (`nest.dug` or 0), `spoil`, `grains` (moving), `nav_builds`, `nav_ms` (rounded to 0.1).
   - Tests: update `test_queen_sequence` (block 1): the run now stops at `chosen`, and the old "version stops rising" check becomes "version does not change during the `chosen` pause" (she pauses `CHOSEN_S`). New `tests/test_founding.py`, seeds 1 to 6 at `dt = 0.5` for up to 9600 ticks: the full order up to `sealed` and `rest`; never on a solid cell; the end state of Done when; while carrying in `digging` she reaches the drop column; `carrying` is None at the end. Also run seeds 1 to 20 once at `dt = 0.1` with a scratch script (not a test) and note the smallest and largest sealed time in the build notes.

6. **Pellet sprite, module stats, screenshots, performance, docs.**
   - `sprites.py`: `pellet_pos(w, h, left, top, dir)`: `(left + w // 2 + DX[dir] * (w // 2 + 1) - 1, top + h // 2 + DY[dir] * (h // 2 + 1) - 1)` (import `DX`, `DY` from ants); `SpriteBank.pellet[shade]`: 2x2 surfaces filled with `palette.WORLD["spoil"][shade]`, made once. `render.py` `_build_blits`: after the queen, when `queen.carrying is not None`, the pellet at `pellet_pos` of her sprite box.
   - Module `stats()` adds `dug`, `spoil`, `nav_builds`, `nav_ms` (recorded as `m_dug`, `m_spoil`, `m_nav_builds`, `m_nav_ms`).
   - Tests: `pellet_pos(11, 5, 0, 0, 0) == (10, 1)` and `pellet_pos(5, 11, 0, 0, 6) == (1, -2)`; a renderer with a queen carrying shade 0 shows `WORLD["spoil"][0]` at the pellet's screen pixel; the module stats test checks the four new keys.
   - Screenshots, all `--seed 42 --at 2026-12-07T12:00` into `.screenshots/phase-2-block-2/`: `digging.png` (shaft half dug, queen carrying), `chamber.png` (chamber half dug, mound visible), `sealed.png` (sealed, queen resting). Find the tick counts from the stats or a short script; write them in the build notes. Compare with shape A and the spoil colours in the demo; list any difference.
   - Headless run from Done when; `python3 tools/stats.py <dir>/antfarm/stats.jsonl`; write `tick_ms_avg`, `rss_mb`, `m_nav_builds`, `m_nav_ms` and the sealed time in status.md. Over 2 ms: profile (`python3 -m cProfile -s cumtime`), note what dominates, do not optimise beyond the plan without a decisions.md row.
   - README: what a new world shows now (the queen digs her shaft and chamber, carries the soil to a mound, seals herself in; about 50 minutes at normal speed) and the new stats keys. `docs/owner-todo.md`, "Phase 2 block 2: device checks": watch the founding at `--speed 10` on the real screen for 5 minutes (about 50 sim minutes) and confirm shape A and the spoil colours, or pick from the demo; CPU with `top` while she digs (target under 10 percent).

## Data model

- No save files yet (block 3). Everything below stays plain ints, floats, strings, tuples and lists so block 3 can save it.
- World, run time: material `SPOIL = 7` (shade 0 to 2 = source layer); `World.walk` bytearray and `World.version` int, both derived (not saved); `World.surface` now rises where spoil settles (block 3 must save it with the cells and shades).
- `Nest`: `x0`, `x1`, `side`, `back`, `base`, `ctop`, `shift`, `dug`, `plug_below` (ints), `shaft`, `chamber`, `plug`, `floor`, `todo` (lists of `(x, y)` tuples), `ground` (list of ints), `keep` (tuple).
- `Queen` adds `task` (string), `target` (tuple or None), `dx` (int), `carrying` (int or None), `task_speed` (float). Phases add `digging`, `sealing`, `sealed`.
- `Colony` adds `nest`, `grains` (list of `[x, y, shade]`), `spoil`, `lost` (ints), `settle_acc` (float), `nav` (derived, not saved).
- Stats records, additive: `m_dug`, `m_spoil`, `m_nav_builds` (ints), `m_nav_ms` (float).

## Effects on other areas

- Runner, module interface, CLI: unchanged.
- Performance: one field build per dug cell plus the drop and plug fields, about 450 builds per founding at about 1 to 1.5 ms each on the Pi (measured in a prototype: 187 to 266 cells reached at `NAV_MAX_DIST = 96`). A tick that builds a field costs a few ms more; at 15 fps that is well inside a frame. Digging, falling grains and plug cells mark dirty cells, so the base redraws only those cells and the scene is recomposed once in that frame, the existing dirty path. While she walks the screen flips as in block 1.
- Memory: at most `NAV_CACHE` fields of 192 KB each (about 1.2 MB), fixed; nest lists about 200 tuples; grains a handful at a time.
- `--test-workers`: workers keep walking at random; they may wander into the nest and can be sealed in. Check option only.
- Block 1 test `test_queen_sequence` changes (see step 5); `test_world` dig refusal changes (step 1).

## Skills and rules for the builder

- CLAUDE.md rules: work on `dev`, one commit per step, plain messages, no attribution, no em dashes in docs or comments.
- No new dependencies: standard library, pygame 2.1.2 and numpy 1.24 from the system.
- Sim code (`ants.py`, `nav.py`, `nest.py`, `colony.py`, `world.py` apart from the existing numpy setup) does not import pygame; all randomness through the colony's `random.Random` (world terrain keeps its own).
- BFS on flat arrays (decision 2026-12-07), no per-element numpy.
- Sprites made once; no per-frame surfaces.
- Never put `settings.local.json` values or the location in output, tests or commits.

## Out of scope

- Save and resume, new world on request, object counts, the 1,000,000 tick soak (block 3).
- Workers that dig, crowding at the dig face, a depth target that grows with the colony (phase 3).
- Eggs, brood and the queen's reserves (phase 3).

## Left out on purpose

- Walking on ceilings: the block 1 rule (upside-down sprites would double the sprite set). It is why the mound sits on one side only and why the plug is at the top of the shaft.
- A ring-shaped crater on both sides of the entrance: needs ceiling walking (see above); the demo showed the other side is cut off once the chamber opens.
- Plug just above the chamber: the shaft's front cells there can only be reached from the ceiling.
- Grains rolling into the shaft and being dug out again: the keep-clear columns stop it; worth adding with worker diggers.
- Pellet colour at night: ants and pellets are not dimmed, as in block 1.
- Mound erosion or rain settling: weather is phase 6.
- Shapes B and C and a single spoil colour: shown for the owner in the demo; each is a small change (B and C one shift function in `nest.py`, single colour one palette line).

## Decisions

- Nest shape A (straight shaft 6 wide and 14 deep, chamber 18 by 7 to one side, flat floor, rounded far end): provisional (overnight). B and C in `docs/design/phase-2-block-2.html`. Changing it means a per-row column shift in `nest.py` (small).
- Spoil coloured by the layer it came from (topsoil, dirt, clay, each a little lighter and looser): provisional (overnight). Single colour shown in the demo. Change: `palette.WORLD["spoil"]` (one line).
- Mound on the back side only, 10 to 16 cells from the shaft, at most 6 rows above the old ground: provisional (overnight). Follows from floor-and-wall walking; both sides needs ceiling walking. Constants in `config.py`.
- Founding takes about 50 minutes at normal speed; the queen walks at 6 cells per sim second (the worker pace) while digging and carrying, 1 to 2 s per cell: provisional (overnight). Constants `QUEEN_TASK_SPEED`, `DIG_CELL_S`, `MOUND_DIST`.
- Entrance sealed at the top of the shaft with a 2-row plug made from the last 12 chamber cells: provisional (overnight). Constant `PLUG_ROWS`.
- Stand cells within 5 cells of the dig or plug cell, seeded into the BFS with start distances, so the queen uses the nearest one she can reach. Her body spans the shaft, so 5 is within her reach on screen; with reach 1 only, the plug could not be finished from the back wall (found in the demo).

## Next blocks

- Phase 2 block 3: save and resume (world cells, shades, surface, colony, nest, grains every few minutes, restored on start, new world when asked), object counts in stats, and the 1,000,000 tick headless soak through the test-runner.

## Next steps

Review round 1: no blocking findings (two minor test notes can wait). Next block: plan phase 2 block 3.

```
/clear
```
```
/model opus
```
```
/plan-next phase 2
```
