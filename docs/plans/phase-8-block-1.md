# Phase 8 block 1: a wider and taller world (1200x360), drawn by view

Phase 8 (living surface) in seven blocks (`docs/roadmap.md`):
- Block 1 (this plan): the world grows to 1200x360 cells (3 screens wide, 120 more rows of sky); only the camera's view is drawn; the wide shot follows the nest; trail work stays where trails are; old 400x240 saves are carried into the middle of the new world.
- Block 2: grass and small plants on a back layer.
- Block 3: climbing stems, blades, trunks and branches.
- Block 4: trees with roots.
- Block 5: aphids and honeydew.
- Block 6: passing creatures.
- Block 7: wind on grass, leaves and seeds.

## Why

- Goal: roadmap phase 8 block 1: "the world grows past one screen, wider for more surface and nest room, taller for trees ... Only what is on screen is drawn; navigation and trail work stay limited to where ants are. Older saves (400x240) still load." Owner, 2026-12-09.
- Evidence: the renderer composes the whole 800x480 frame every frame (`Renderer.draw`: `big` is the sky scaled to the screen plus `base`, then every sprite) and crops it for zoom. At 1200x360 that frame is 2400x720 px, 4.5 times today's, so composing it whole would cost about 4.5 times as much per frame; the farm already runs 16 to 18 percent CPU in rain against a 10 percent target. `Trails._step` steps the whole band of rows above the deepest surface cell across the full width. `recolour` costs about 43 ms on the Pi for 384k pixels (decisions, phase 4 block 4); for the whole new layer that would be about 195 ms per light or wet step.
- Alternatives: (a) keep the 800x480 frame and only add a scaled overview: does not give room. (b) Keep `GRID_W`/`GRID_H` per world and run old saves at 400x240: about 100 call sites read the constants, and the live colony would never see the wider world. (c) Start a new world on update: rejected by the owner.
- Risk: memory (layers grow 4.5 times; the blend fields and a full edge build make large temporary arrays), the old-save shift missing a coordinate field, and the camera clamp and director math tied to the old frame. Each step below has a test or a measurement for its risk.
- How we will know: `tools/perf.py` numbers before (step 1) and after (step 7) on the same scenario; the migration test on a real 400x240 save made by today's code; screenshots of the wide shot, a pan to the world's left edge, zoom 2, and the carried-in colony.

## Goal

The world is 1200 by 360 cells. The screen shows the same 400 by 240 cells at zoom 1 as today and the camera pans over the rest. Drawing, trails and memory stay within the budget below, and the live colony's 400x240 save loads into the middle of the new world and keeps running.

## Done when

- `C.GRID_W == 1200`, `C.GRID_H == 360`; a new world has 120 rows of sky above today's terrain profile, ground layers and stones across the full width, and hills the same size as today (not stretched).
- At zoom 1 the screen shows 400x240 cells; swipe pans across the whole world and stops at its edges; zoom 2 to 4 work as before.
- The auto director's wide shot is zoom 1 centred on the nest entrance column, with the same rows as today's picture (surface band near the top third); before a nest exists it is on the queen (flying or landed); with no queen, on the world centre column.
- Each frame composes only the view: the sky and ground for the view rectangle, and only sprites, rain and trail overlay inside it. A frame with no change still returns False and leaves the screen alone.
- A light or wet step recolours only edge tiles inside the view at once; tiles outside are marked stale and recoloured when they come into view. The picture equals a full recolour (test).
- The trail step covers only a box around the cells holding trail (plus a margin for spread), with results equal to a full step (test).
- An old save (format 1, world `w` 400, `h` 240) loads: its cells sit at offset (400, 120) in the new world, every saved coordinate is shifted by the same offset, side land meets the old surface with steps of at most `MAX_STEP`, and the colony runs on (test with a real save made by today's code, committed in step 1).
- Budget, `tools/perf.py` after against before (same machine, same scenario): median and p95 draw ms at zoom 1 and zoom 2 no higher than before plus 10 percent; median tick ms no higher than before plus 10 percent; process CPU percent at 15 fps no higher than before plus 1 point; steady RSS at most 50 MB above before; peak RSS (new world build included) at most 80 MB above before. Any number over budget is written down with the cause and left for the review, not chased past one attempt.
- Light checks pass (pyflakes, py_compile, the named tests).

## Steps

1. Baseline tool, numbers and an old save, on today's code (`tools/perf.py`, `tests/test_perf_tool.py`, `tests/data/save-400x240.json.gz`, `docs/decisions.md`).
   - `tools/perf.py`: builds the module headless (`SDL_VIDEODRIVER=dummy`, a 800x480 dummy screen, `--seed` default 42, `--new-world`, sky fixed at noon with `--at`, `weather` forced to a given state, default `rain`), fast-forwards `--warm` ticks (default 60000, `--brood-speed 200` so a nest with rooms exists), then for `--seconds` real seconds (default 60) runs the real loop pace: 10 ticks per second, 15 draws per second, with the camera on auto. Records per-tick ms, per-draw ms at zoom 1, then the same at zoom 2 (`camera.set_view(2, ...)` on the nest), process CPU percent over the paced part (`time.process_time` over wall time), steady RSS at the end and peak RSS (`resource.getrusage(...).ru_maxrss`, covers the new world build) in MB. Prints one JSON object: `ticks_med`, `ticks_p95`, `draw1_med`, `draw1_p95`, `draw2_med`, `draw2_p95`, `cpu_pct`, `rss_mb`, `peak_mb`, plus `grid` ("400x240"). `--json PATH` writes it too. No pygame window, no saves, no network (weather live off).
   - Test `tests/test_perf_tool.py`: the tool runs with `--warm 200 --seconds 1` and prints the keys above with numbers (mark it quick: about 2 s).
   - Run it on the Pi now, with the farm stopped or not (write which in the row), once with `--weather rain` and once with `--weather clear`; write both JSON objects into a decisions row "Baseline for phase 8 (400x240)".
   - Old save fixture: run `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --new-world --persist --ticks 120000 --speed 1000 --brood-speed 200 --data-dir <scratch>` and copy the save file (find its name in `runner/savefile.py`) gzipped to `tests/data/save-400x240.json.gz`. Check it has a nest with at least one dug room, workers, brood, foods, items and grains; if not, run longer. Keep it under 200 KB.
   - Check: `python3 -m pytest -q tests/test_perf_tool.py`, pyflakes on `tools/perf.py tests/test_perf_tool.py`.

2. World size and terrain (`modules/antfarm/config.py`, `modules/antfarm/world.py`, `modules/antfarm/sky.py`, `modules/antfarm/blend.py`, `modules/antfarm/edges.py` or `render.py` for the full build, `modules/antfarm/rooms.py`, tests that pin 400 or 240).
   - Config: `GRID_W = 1200`, `GRID_H = 360`; new `GROUND_W = 400` (cells over which the hill curves repeat their old size) and `GROUND_H = 240` (the old height that the terrain fractions refer to); `SKY_TOP = GRID_H - GROUND_H` (120, rows added above). Every terrain row that was `fraction * GRID_H` becomes `SKY_TOP + fraction * GROUND_H` (surface min, max, mid and the surface curve amplitude, `CLAY_START` in `world.py` and in `rooms.clay_row`). `SKY_H = SKY_TOP + 72` (the gradient spans the whole sky). `CLOUD_Y = (3, SKY_TOP + 29)`. `QUEEN_FLY_Y` shifted by `SKY_TOP`. `STAR_COUNT` and `MAX_CLOUDS` scaled by `GRID_W / GROUND_W` (so cover looks the same in any view; cover still maps 0..1 onto the count). `STONE_COUNT` scaled by area of the ground (`GRID_W / GROUND_W`). Comment each: why it moved.
   - Surface curve: `f = x / GROUND_W` (not `x / GRID_W`), so hills keep today's width. `_make_surface` takes an optional `pin=(x0, values)`: columns `x0 .. x0 + len(values) - 1` are set to `values` and not changed by the step passes; the left pass runs from the pinned block outward to the left, the right pass outward to the right, so side land meets the pinned edge within `MAX_STEP` per column (used by step 6).
   - Blend fields (`blend.py`): build the noise in float32 and in row strips of at most 64 px, so the temporary arrays stay small; values equal to a one-piece float32 build (test). `PX_H`, `PX_W` follow the new grid.
   - Full edge build: `Renderer.full_redraw` (or `E.build` with a strip helper) builds the layer in strips of one tile row (16 cells plus `EDGE_PAD` context), writing into preallocated `mat2`, `shade2`, `fac2`; result equal to the one-piece build (the existing incremental-equals-full test pattern).
   - `EDGE_TILE` comment: 1200x360 is 75 by 23 tiles (last row 8 cells).
   - Tests: grep `tests/` for `400`, `240`, `800`, `480` used as grid or frame size and replace with `C.GRID_W`, `C.GRID_H`, `camera.FRAME_W`, `FRAME_H` where they mean that (screen size 800x480 stays literal). New tests in `tests/test_world.py`: sky rows above the highest surface cell are at least `SKY_TOP + 0.18 * GROUND_H` rows; a hill's span is about the same as today (count of surface direction changes over 400 columns within 20 percent of the old world's over its width); a pinned surface keeps the pinned values and steps of at most `MAX_STEP` everywhere; stones cover the full width (some in each third).
   - Check: `python3 -m pytest -q tests/test_world.py tests/test_blend.py tests/test_edges.py tests/test_sky.py tests/test_rooms.py tests/test_founding.py tests/test_nest.py`, pyflakes on `modules/antfarm tests`.

3. Draw only the view (`modules/antfarm/render.py`, `tests/test_render.py`).
   - `Renderer.draw(screen, view, badge)`: `view` is now always given (zoom 1 too); `None` means the camera view at zoom 1 on the frame centre (for old callers and tests). Compose into a view-sized surface `vw x vh` (frame pixels): sky cells covering the view (`self.scene` becomes the sky layer, `GRID_W x SKY_H`, clouds blitted at their world x) scaled 2x from the covering cell rectangle (round the view outward to whole cells and blit with the half-cell offset), then `self.base.subsurface(view)`. Cache this as `big` keyed by view and scene changes, as today.
   - Sprites: `_build_blits` still builds frame positions; at compose time blit only those whose rect meets the view, offset by `(-vx, -vy)` (one list comprehension per frame; no per-sprite Python work beyond the rect test).
   - Rain: drops live in view coordinates (`vw x vh`); the landing test reads `world.surface[(vx + x) // SCALE]` and `(vy + y)`; the drop list stays at `RAIN_DROPS_MAX`.
   - Trail overlay (`--trails`): cut to the view.
   - Zoom 1: the composed view is blitted to the screen as is. Zoom 2 to 4: scaled as today.
   - Lazy recolour: `recolour()` repaints only tiles that meet the current view and marks the others stale (a boolean array of tiles); a view change repaints stale tiles that now meet it before composing. `_redraw_tiles` clears the stale mark of a tile it repaints. Stat `recolour_tiles` per record (tiles repainted by recolour) beside `edge_tiles`.
   - Tests: a zoom 1 draw at two views shows the right part of the world (pixel at a known cell); sprites outside the view are not blitted (count blits through a spy); rain drops land on the surface under them in view coordinates; lazy recolour after a light change then a pan equals a full recolour pixel for pixel; a draw with nothing changed returns False.
   - Check: `python3 -m pytest -q tests/test_render.py tests/test_camera.py tests/test_sprites.py tests/test_weather.py`, pyflakes on `modules/antfarm tests/test_render.py`.

4. Camera and director over the bigger frame (`modules/antfarm/camera.py`, `modules/antfarm/director.py`, `modules/antfarm/__init__.py`, `tests/test_camera.py`, `tests/test_director.py`, `tests/test_touch_wiring.py`).
   - `FRAME_W`, `FRAME_H` follow the grid (they already read the constants). `Camera` starts at the wide target given by the module, not the frame centre. Pan, pinch and clamp unchanged (they already clamp to the frame).
   - Director: `WIDE` becomes `wide_target(colony)`: zoom 1; `cx` = the nest entrance column (`WK.entrance_x(nest)`) in frame px, else the queen's x, else the world centre; `cy` = the view centre that puts frame row `2 * SKY_TOP` at the view top (today's picture: 120 rows of sky above it are off screen), clamped by the camera. `_start_wide` and `reset` use it; while a wide shot runs, its target follows the queen before the nest exists (she flies in from off screen: the camera must find her) and stays on the entrance after.
   - `AntFarm.screen_to_cell` and tap to drop: unchanged math through the view; test a tap at a panned view maps to the right cell. `handle_touch`'s `last_tap` fallback (no camera): divide through the view too.
   - Event `end` at `(GRID_W // 2, GRID_H // 2)` becomes the nest entrance or the world centre at surface height.
   - Tests: wide shot centred on a nest at x 900 shows column 900 in the middle; before a nest it is on the queen; pan to x 0 clamps at the left edge and to the far right at `FRAME_W - vw`; double tap back to auto returns to the wide target; screen to cell at a panned zoom 1 view.
   - Check: `python3 -m pytest -q tests/test_camera.py tests/test_director.py tests/test_touch_wiring.py tests/test_event_hooks.py tests/test_modules.py`, pyflakes on `modules/antfarm tests`.

5. Trail work in a box (`modules/antfarm/trails.py`, `tests/test_trails.py`).
   - `Trails` keeps a box `(x0, y0, x1, y1)` of cells that may hold trail: `lay` grows it to include the cell; `_step` runs on the box grown by one cell each side (spread reaches one cell per step), clipped to the band and grid, and after the step shrinks it to the bounding box of non-zero cells (numpy `any` on rows and columns of the box only). Empty grid: no box. `_mask` unchanged; the `above` mask is sliced to the box.
   - Navigation: unchanged (BFS is already bounded by `NAV_MAX_DIST`); measure `nav_ms` in step 7 and write it down. Each cached field grows from 192 KB to 864 KB (24 fields: about 21 MB); if step 7's steady RSS is over budget, the first remedy is `NAV_CACHE` 24 to 12, measured.
   - Tests: box step equals a full step over 200 steps from random lays (same grid to 1e-6); box empties when the trail fades; a lay at the grid edge; stats unchanged.
   - Check: `python3 -m pytest -q tests/test_trails.py tests/test_forage.py tests/test_food.py`, pyflakes on `modules/antfarm/trails.py tests/test_trails.py`.

6. Carry old saves into the new world (`modules/antfarm/state.py`, `modules/antfarm/world.py`, new `tests/test_migrate.py`).
   - `state.migrate(d)` on the plain save dict, called by `restore` when `d["world"]["w"], d["world"]["h"] == (400, 240)` and the grid is bigger; any other size mismatch still raises `ValueError`. Offset `OX = (GRID_W - 400) // 2` (400), `OY = GRID_H - 240` (120).
   - World: `World(seed, pin=(OX, [s + OY for s in old_surface]))` builds the new terrain with the pinned surface (step 2); then the old `cells` and `shade` arrays are pasted at `[OY:OY+240, OX:OX+400]`; `surface` is the pinned new surface; `version` kept. Side columns come from the seed with no stone cut at the seam (a cut stone is fine).
   - Colony coordinates shifted by `(OX, OY)` (x and y) or `OX` (x only), listed explicitly in two module tables, `SHIFT_XY` and `SHIFT_X`, per owner of the field: ant `x`, `y`, `target`, `site`, `shed_at`; queen `fx`, `fy`, `sx`, `sy`, `lx`, `ly`, `dx` (a column); nest `x0`, `x1`, `back` (columns), `base`, `ctop`, `plug_below` (rows), `shaft`, `chamber`, `plug`, `floor`, `todo`, `work` (pairs), `keep` (two columns), `ground` (a per-column list: pad to `GRID_W` with the new surface, then old values + `OY` in the old block); rooms `cells`, `floor` (pairs), `near`, `far` (check: column or pair, read `rooms.py`), `floor_y` (row); `items`, `foods` `x`, `y`; `grains` `[x, y, shade]`; any `held` brood with a position. The builder reads every slot and saved key and puts each in a table or in `NOT_COORD` (headings, speeds, timers, counters, `shift`, `side`, `path`, `hist`, `normal`).
   - Coverage test: every ant and queen slot, every nest field, every room key, and the keys of items, foods and brood in the fixture are in `SHIFT_XY`, `SHIFT_X` or `NOT_COORD`; a new field breaks the test until it is classified.
   - Fixture tests (`tests/data/save-400x240.json.gz`): `restore` gives a 1200x360 world; the pasted block equals the old cells; every ant, item, food and grain sits on a cell whose material equals the old material at the old position; nest cells are open; surface steps at most `MAX_STEP` across the seams; the colony runs 20000 ticks at `--speed` scale with no exception, ants stay in bounds and the queen stays in the chamber; save then load again round trips (a migrated save is a normal 1200x360 save, format 1).
   - Check: `python3 -m pytest -q tests/test_migrate.py tests/test_state.py tests/test_resume.py tests/test_savefile.py`, pyflakes on `modules/antfarm tests/test_migrate.py`.

7. Measure, screenshots, docs (`docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`, `docs/live-farm.md` only if the update steps change).
   - Run `tools/perf.py` with `--weather rain` and `--weather clear` as in step 1; write both JSON objects and the comparison against the step 1 baseline in a decisions row "Phase 8 block 1 against the baseline", with `nav_ms` and `trail_ms` from the stats of the same run. Over budget: one attempt at the named remedy (`NAV_CACHE`, strip sizes), then write down and leave.
   - Screenshots to `.screenshots/phase-8-block-1/`: `wide.png` (auto wide shot of a new seed 42 world with a nest), `left-edge.png` (`--camera` panned to x 0), `zoom2.png`, `migrated.png` (the fixture loaded: the old colony in the middle with new land each side, wide shot on its nest). Read each: no seams, no gaps at the view edges, clouds and stars spread across the sky, sprites only where expected.
   - Owner to-do: device check "Phase 8 block 1": swipe to both world edges, the wide shot returns to the nest after 30 s, pinch still works, CPU in rain against the baseline (`tools/health.py` CPU median), and the live colony carried over after the farm update (take a backup of the data folder first, as in `docs/live-farm.md`).
   - Status: block built, light checks, numbers; not run: full suite, soak, lifecycle (CI), device check.
   - Decisions rows: grid 1200x360 and offsets; terrain rows from `SKY_TOP + fraction * GROUND_H`; clouds and stars scaled by width; draw by view and lazy recolour; trail box; migration offset and field tables; budget numbers.

## Data model

- Config: `GRID_W` 1200, `GRID_H` 360, new `GROUND_W` 400, `GROUND_H` 240, `SKY_TOP` 120; `SKY_H`, `CLOUD_Y`, `QUEEN_FLY_Y`, `STAR_COUNT`, `MAX_CLOUDS`, `STONE_COUNT` derived as in step 2.
- Save: format stays 1. A world saved by this block has `w` 1200, `h` 360 and arrays of that size. A save with `w` 400, `h` 240 is migrated on load (shifted by (400, 120), surface pinned, side land generated from the seed); the next save writes the new size. No new keys.
- Stats: `recolour_tiles` added (renderer, per record).
- Not saved: camera, director, trail box (rebuilt from the grid on first lay; the trail grid is not saved).

## Effects on other areas

- Runner: none (it passes the screen; the module draws its view).
- Autostart and the live farm: the first start after the update migrates the save and writes it back at the new size; the backup before the update is the way back (`docs/live-farm.md`). An older build cannot read the new save.
- Performance: per-frame compose stays screen-sized; per-change sky scale stays screen-sized; full terrain builds (new world, more than `EDGE_FULL` dirty tiles) take about 4.5 times longer, once; tick cost grows only where loops run over all columns (wash, settle scans, food range) and the nav field allocation. Step 7 measures it.
- Memory: layers grow 4.5 times (base surface about 7 MB, edge arrays about 5 MB, blend fields about 15 MB, nav cache up to about 21 MB); the budget allows 50 MB steady and 80 MB peak more.
- Soak and lifecycle on CI: the same commands; their baselines (RSS 73.6 MB) move up once with this block. `tools/health.py` peak limit 300 MB still holds.
- Later blocks: grass, trees and creatures build on the view-only compose and the `SKY_TOP` rows.

## Skills and rules the builder must load and keep

- `CLAUDE.md` (dev branch, light checks only, plain commits with no attribution, no em dashes, screenshots folder).
- Ground rules in `docs/roadmap.md`: light CPU, no memory growth, only changed cells redrawn, the runner knows nothing about ants.
- `docs/decisions.md` rows on edge tiles (phase 4 block 3), blended terrain (phase 4 block 4), camera numbers (phase 4 block 1 and 2), trail band (phase 5 block 2 and 3).
- Existing patterns: incremental-equals-full edge test, `.get` defaults in `state.py`, `surface_rev` bump after surface changes.

## Out of scope

- Grass, plants, trees, roots, climbing, aphids, creatures, wind (blocks 2 to 7).
- A zoom below 1 (a whole-world overview).
- Changing ant behaviour for the bigger world (forage range, food range, room placement rules stay; the colony simply has more room).
- Saving the camera.

## Left out on purpose

- A screen-fixed (parallax) sky: the sky stays a world layer so the gradient sits right over the ground at any pan; one layer, no second cache.
- Per-world grid sizes: one size for all worlds keeps every call site as is; old saves migrate once instead.
- Windowed BFS fields: `NAV_MAX_DIST` already bounds the search; only the allocation grows, and `NAV_CACHE` is the cheaper lever if memory needs it.
- Slow drift on wide shots: the owner chose a wide shot centred on the nest.

## Decisions

- World size 1200 x 360 cells (3 screens wide, 120 more rows of sky), from screenshots of `docs/design/phase-8-block-1.html` (options A 800x320, B 1200x320, C 800x360; the owner asked for 1200x360). Owner, 2026-12-09.
- The live colony is carried in: today's world in the middle, new land on both sides, more sky on top. Owner, 2026-12-09.
- Wide shot: zoom 1, centred on the nest entrance, same rows as today's picture; before a nest, on the queen. Owner, 2026-12-09.
- Budget for "no heavier": draw and tick time within 10 percent, CPU within 1 point, steady RSS at most 50 MB and peak at most 80 MB more than the 400x240 baseline. Planner, for the review to confirm.
- Clouds and stars scale with the width; hills keep today's size. Planner.

## Next steps

Review round 1: no blocking findings (two minor ones wait, see `docs/plans/phase-8-block-1-review.md`). Next: plan phase 8 block 2.

```
/clear
```
```
/model opus
```
```
/plan-next phase 8
```
```
pwsh scripts/run-block.ps1 -Phase "phase 8" -MaxBlocks 1 -OpusEffort medium
```
```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 8" -MaxBlocks 1 -NoQuestions -OpusEffort medium > .run-block/phase-8.log 2>&1 &
```
