# Phase 4 block 3: rounded edges

Roadmap: `docs/roadmap.md`, "Phase 4: Action camera and smoother look". Phase 4 is split in three blocks; blocks 1 (touch, camera, zoomed drawing) and 2 (the auto director) are built and reviewed; this is the third and last.

## Goal

Tunnel, chamber and surface edges, settled spoil and the mound edge read rounded instead of square, at 1x and at 4x, as in Terraria. The simulation does not change: cells, walking and digging stay as they are; only the drawing of the boundary between open cells (air, tunnel) and solid cells changes. The ground is drawn at 2 screen pixels per cell (the frame's own resolution, so the zoom of block 1 scales it like today), with each cell split in four quarters whose open or solid state comes from a smoothed neighbourhood. Underground, a one pixel darker wall line runs along the tunnel side of every wall (option D of the demo). The edge layer is cached and rebuilt only in small tiles around changed cells. The block also fixes the one failing test left from phase 3.

## Done when

- `tests/test_rooms.py::test_no_face_rests_keeps_role` passes, with the same intent (a digger with no face keeps the dig role and goes to rest).
- `modules/antfarm/edges.py` in tests (synthetic grids): a cell far from any open/solid boundary keeps four quarters of its own material and shade; a straight horizontal or vertical wall flips no quarter; the outer corner quarter of a solid cell at a convex corner (open on both sides and the diagonal) opens; a single dug cell in solid ground keeps at least two open quarters; a single solid cell (a spoil grain) on flat ground keeps at least two solid quarters; no cell ever has more than two quarters flipped; a quarter that turned solid takes the material and shade of a solid neighbour cell, one that turned open takes `AIR` or `TUNNEL` from an open neighbour; with `EDGE_LINE` on, the line value appears only on open quarters next to a solid quarter whose own material is `TUNNEL`, never next to `AIR`; with `EDGE_LINE` off it never appears.
- Incremental equals full (test): on a real `World(seed)` with a dug nest, after a batch of `dig` and `set_cell(..., SPOIL, ...)` calls anywhere (edges and corners of the grid included), rebuilding only the tiles from `edges.tiles_for(dirty)` gives arrays equal to a full rebuild.
- The renderer draws the ground from the edge layer: the base surface is the frame size (800x480); a dig redraws only the touched tiles; a light change recolours from the cached layer without rebuilding its geometry (test: geometry build count unchanged after `set_light`); the line colour dims with the ground light like the other materials. Existing render tests pass, the 2x2 block test reworded to cells away from edges.
- Stats carry `edge_ms` (mean ms per frame spent on edge tiles since the last record, 0.0 when none) and `edge_tiles` (tiles rebuilt since the last record), also in headless `--ticks` runs.
- Screenshots at 1x and with `--camera 4,X,Y` on the nest show rounded tunnel ends, chamber corners and surface steps (`.screenshots/phase-4-block-3/`); draw timing (one frame with a dug cell, and a full rebuild) measured before and after on the Pi and written in decisions.
- Light checks pass: `python3 -m pyflakes modules/antfarm tests` and `python3 -m pytest -q` on the changed and new test files.

## Steps

### 1. Fix the failing rooms test

Files: `tests/test_rooms.py`.

- `test_no_face_rests_keeps_role` fails since phase 3 (task `rest`, test expects `home`): the worker picked room 0 and already stands on its floor, so `_go_rest` turns `home` into `rest` in the same update. Keep the intent: assert `a.role == "dig"` and `a.task in ("home", "rest")`. Do not change `workers.py`. If the builder finds the failure has another cause (the worker went somewhere else), stop, write it in the plan's Decisions, and fix the code instead.
- Check: `python3 -m pytest -q tests/test_rooms.py`.
- Commit: "Rooms test: a digger with no face may rest at once".

### 2. The edge layer

Files: `modules/antfarm/edges.py` (new), `modules/antfarm/config.py`, `tests/test_edges.py` (new).

- Config: `EDGE_LINE = True` (option D; False gives option C), `EDGE_TILE = 16` (tile side in cells; 400x240 is 25 by 15 tiles), `EDGE_PAD = 3` (cells of context read around a tile).
- `LINE = 8`: the material value for wall line pixels in the layer (past `SPOIL`; never stored in `World.cells`).
- `build(cells, shade, x0=0, y0=0, x1=GRID_W, y1=GRID_H)` returns `(mat2, shade2)`, uint8 arrays of shape `(2*(y1-y0), 2*(x1-x0))`, for the cell box given, reading a box `EDGE_PAD` cells larger (clamped to the grid; outside the grid counts as the nearest grid cell, as `np.pad(mode="edge")`, so a tile and a full build agree). The prototype that made the demo does this; port it, numpy only, no Python loops over cells:
  1. `openm = (cells == AIR) | (cells == TUNNEL)`.
  2. Blur: the 3x3 mean of `openm` (edge padded).
  3. Sample the blurred field at the four quarter centres of each cell by bilinear weights `9/16` own cell, `3/16` the vertical neighbour toward the quarter, `3/16` the horizontal one, `1/16` the diagonal. A quarter is open when the sample is above 0.5.
  4. Guard: a cell whose quarters would differ from its own state in more than two places keeps all four quarters as the cell (drawn square). This keeps single dug cells and single grains visible.
  5. Material for flipped quarters: try the eight neighbours in the order own-side horizontal, own-side vertical, own-side diagonal, then the other five (as in the prototype), and take the first whose open state matches the quarter's new state; its material and shade go into `mat2`, `shade2`. Unflipped quarters copy their cell.
  6. Line (when `EDGE_LINE`): an open quarter of material `TUNNEL` with a solid quarter above, below, left or right of it (4-neighbour, at quarter resolution) becomes `LINE`, shade 0.
  Note: at quarter resolution, step 6 needs one more quarter of context on each side; the `EDGE_PAD` box covers it.
- `tiles_for(cells_changed)` returns the set of tile indices `(tx, ty)` whose cells lie within 2 cells of any changed cell (a changed cell moves the blur of its neighbours, and the bilinear reads one more ring).
- `tile_box(tx, ty)` returns the cell box `(x0, y0, x1, y1)`.
- Tests (`tests/test_edges.py`, grids built with numpy, plus one real world): every rule in "Done when" for edges, including incremental equals full (dig 40 random cells, set 10 spoil cells on the surface, including cells at x 0, x 399 and the bottom row, then compare full `build` with tile rebuilds pasted into a copy of the old full layer).
- Check: `python3 -m pyflakes modules/antfarm tests/test_edges.py`, `python3 -m pytest -q tests/test_edges.py`.
- Commit: "Edge layer: smoothed open and solid quarters, wall line, tiles".

### 3. The renderer draws the edge layer

Files: `modules/antfarm/render.py`, `tests/test_render.py`.

- `build_lut` gains the `LINE` row (shape `(9, 3, 3)`): all three shades `palette["tunnel_edge"]`, dimmed with the light like the rest. `AIR` stays `COLORKEY`.
- Renderer keeps `self.mat2`, `self.shade2` (the cached layer) and `self.edge_builds` (full builds). `self.base` becomes a frame-size surface `(GRID_W * SCALE, GRID_H * SCALE)` with the colour key.
- `full_redraw()`: `edges.build` of the whole grid into the cache (counts `edge_builds`), then `recolour()`.
- `recolour()`: `rgb = lut[mat2, shade2]` and `blit_array` into `base`. `set_light` calls `recolour()` only (no geometry rebuild).
- Dirty cells in `draw`: `edges.tiles_for(w.dirty)`, for each tile `edges.build` of its box into the cache slice, colour that slice and write it into `base` (`pygame.surfarray.blit_array` on `base.subsurface(rect)`, or `pixels3d`; the builder checks which works with the colour key surface and picks the faster). Time it into `self.edge_ms`, count `self.edge_tiles`. Then `w.dirty.clear()`. If more than `EDGE_FULL` (config, 60) tiles are touched at once, do one full build instead.
- Scene: `scene` keeps the 400x240 sky and clouds, is scaled into `big` as today, then `base` (already frame size) is blitted onto `big`. Ants and the rest are unchanged.
- Tests: reword `test_size_and_blocks` to check 2x2 blocks only on cells whose 3x3 neighbourhood is all open or all solid (and that the edge cells are not all blocks, so rounding is really on); `test_dug_cell_is_tunnel` and the other pixel tests keep passing (a single dug cell keeps at least two tunnel quarters; read one that stays, or dig a 4x4 square and read its centre); new: a light change leaves `edge_builds` unchanged and darkens a `LINE` pixel; a dig touches only its tiles (`edge_tiles` grows by the tile count, `edge_builds` does not); a tunnel's wall line pixel has the `tunnel_edge` colour at day light.
- Check: `python3 -m pyflakes modules/antfarm tests/test_render.py`, `python3 -m pytest -q tests/test_render.py tests/test_edges.py tests/test_camera.py`.
- Commit: "Draw the ground from the edge layer: rounded edges and the wall line".

### 4. Stats and timing

Files: `modules/antfarm/__init__.py`, `tests/test_telemetry.py` (or the test that checks the module's stats keys).

- Stats: `edge_ms` = `renderer.edge_ms / frames drawn since the last record` rounded to 2 places (0.0 when no frame), `edge_tiles` since the last record; both reset at each record, like `cam_zoom_ms`. Headless `--ticks` runs carry them.
- Timing on the Pi, before (the step 1 commit, checked out with `git worktree add` in the scratchpad) and after (this commit): one frame after one dug cell, and one full rebuild, 100 runs each, quartiles, in the same session (the Pi's noise is about 10 percent, decision 2026-12-07). Write both into decisions.
- Check: `python3 -m pyflakes modules/antfarm`, `python3 -m pytest -q` on the stats test file and `tests/test_render.py`.
- Commit: "Edge stats: edge_ms and edge_tiles".

### 5. Screenshots and docs

Files: `docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`, `README.md` (one line, if it lists what the farm draws).

- Screenshots into `.screenshots/phase-4-block-3/`: `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --new-world --ticks 40000 --speed 1000 --test-workers 30 --data-dir <scratch dir> --at 2026-06-01T12:00:00 --screenshot .screenshots/phase-4-block-3/1x.png`, and the same with `--camera 4,X,Y` where X,Y is the nest entrance in frame pixels (seed 42 with these flags: the founding chamber is near cell (27, 69), frame (54, 138); check it on the 1x shot) into `4x.png`. Look at both: tunnel ends, the founding chamber's corners and surface steps rounded, wall line on the tunnel side only, nothing missing (ants, brood, items).
- Decisions rows: the edge layer (2 px per cell, quarters from a 3x3 blur sampled bilinearly, threshold 0.5, at most two quarters flipped, flipped material from the neighbour order), the wall line on tunnel quarters only (option D, provisional overnight), tiles of 16 cells with 3 cells of context, a light change recolours only, `EDGE_FULL`, the timing numbers.
- Owner to-do, "Phase 4 block 3: device check": look at the farm at 1x and pinch to 4x on the nest; say C or D (line off or on: `EDGE_LINE` in `modules/antfarm/config.py`); check CPU while zoomed stays under 10 percent (`top -d 5`, the farm's process) and `edge_ms` in `stats.jsonl`.
- Status rewritten (under 500 words): phase 4 built, open owner decisions gain the line choice.
- Commit: "Docs for phase 4 block 3: decisions, status, device check".

## Data model

None saved. Save format and every saved field unchanged; the edge layer lives only in the renderer and is rebuilt on start.

In memory: `Renderer.mat2`, `Renderer.shade2` (uint8, 480x800), `Renderer.edge_builds`, `Renderer.edge_ms`, `Renderer.edge_tiles`. New material value `edges.LINE = 8` in the layer only.
New config: `EDGE_LINE`, `EDGE_TILE`, `EDGE_PAD`, `EDGE_FULL`.
New stats keys (additive): `edge_ms` (float), `edge_tiles` (int).

## Effects on other areas

- Runner: none. Other modules: none.
- Performance: the base surface grows from 400x240 to 800x480 (about 1.1 MB more as a 24 bit surface, plus the two 384 KB layer arrays). The per-frame compose blits an 800x480 colour-key surface onto `big` instead of a 400x240 one before the scale; measured in step 4. A full build (start, new world, `EDGE_FULL` tiles at once) is about 160 ms in the prototype on the Pi; a light change only recolours (about 25 ms, as today's 400x240 recolour is about 7 ms; happens at most 8 times at dawn and dusk). A dug cell costs one to four tiles. If the frame compose gets slower by more than 1 ms on the Pi, write it in decisions and keep going; the device check decides.
- Sprites: ants, brood and items are drawn on top as today. At a rounded convex corner a standing ant may show 1 screen px of sky under a foot; accepted.
- Camera and zoom: unchanged; the zoom scales the frame, which now holds the rounded ground.
- `docs/design/phase-3-block-4-sites.py` imports `build_lut`; it keeps working (the extra row is unused).

## Skills and rules the builder must load and keep

- CLAUDE.md (workflow, checks, no em dashes, no attribution in commits).
- No topic skills apply (the project skills are the workflow ones).
- Keep: light checks only; long checks (full suite, soak) not run. Numpy and pygame only, no new dependencies. Simulation files (`world.py`, `nest.py`, `workers.py`, `colony.py`) unchanged.

## Out of scope

- Rounding edges between two solid soils (topsoil to dirt, dirt to clay, stones): they stay as today.
- A darker back wall in dug space, light fading with depth (roadmap "Later and parked", Terraria ideas).
- Sharper close-ups drawn at the zoom's own resolution (roadmap: "can come later").
- Ceiling walking or moving ants onto the rounded outline.

## Left out on purpose

- Quarter tiles without smoothing (demo B): chamfers only, slopes stay stepped; the smoothed edge reads rounder for the same cost.
- More than 2 px per cell for the ground: the frame is 800x480, so more detail would only show at zoom and needs the parked sharper close-ups.
- Hand-drawn tile sets: the numpy rule gives the same result for every material without art to keep in step.
- Rounding the AIR side with a line: a line against the sky reads as an outline of the hills, not as a wall.

## Decisions

- Edge look: option D of `docs/design/phase-4-block-3.html`, smoothed edge with the wall line (provisional, overnight, `docs/owner-review.md`). C is the same code with `EDGE_LINE = False`.
- Ground drawn at 2 px per cell (the frame's resolution): planner, so the block 1 zoom path stays as it is.
- The demo is rendered by a prototype from a real world (seed 42) with a test tunnel, a test chamber, a half-dug face and four spoil grains carved in; the prototype's timing (full build about 160 ms on the Pi) is the planning estimate.
- The failing rooms test is fixed in the test (step 1), as the phase 4 block 2 review asked for before the phase merge.
- Build: three flipped quarters (a convex corner cell) flip only the outer corner quarter; four draw square. The plain guard left every convex corner square.
- Build: a changed cell dirties tiles within 3 cells, not 2 (the guard and the wall line reach one ring further); the incremental equals full test checks it.
- Build: a dug cell frame costs about 9 ms on the Pi against 2 ms before (full rebuild 110 ms against 7 ms); over the 1 ms margin, kept, written in decisions; the device check decides.

## Next blocks

None in phase 4: this is its last block. After its review, the phase closes (push `dev`, CI green, lifecycle run, merge into `main`, as `docs/status.md` lists for phase 3, which is still unmerged).

## Next steps

Review round 1: no blocking findings. Phase 4 is done; close it (phase 3 is still unmerged too, so this merge carries both). Push `dev`:

```
git push origin dev
```

Wait for the checks run on the push to pass, then start the lifecycle run (about 3 hours):

```
gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle
```

When it is green, merge into `main`:

```
git checkout main && git merge --no-ff dev -m "Merge dev into main" && git push origin main && git checkout dev
```
