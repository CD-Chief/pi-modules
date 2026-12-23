# Phase 10 block 1: chambers that grow, room set by crowding, the overlap fix

## Why

- Goal: the core of phase 10 (`docs/roadmap.md`, owner 2026-12-09, 11 and 22). A new chamber stops being a stamped rectangle: it is planned as a seed and a size, and diggers grow it one wall cell at a time by a weighted pick (near recent digging, near the seed, not into stone or other rooms), so outlines come out lobed and uneven (look B). Long flat galleries near the top, rounder brood halls deeper. Digging starts and stops with crowding, so the nest grows with the colony and ends up roomier than today.
- Evidence in the code: `rooms.candidate` builds the whole chamber up front with `rooms.chamber` (a rounded rectangle, `ROOM_W` 18 to 28 by `ROOM_H` 4 to 6) and `work_cells` only orders it, so every nest looks alike. `room_check` plans a room only when `room_need` passes `ROOM_FILL` of the finished room cells and never counts the room being dug. `rooms.valid` puts every candidate cell into `own`, so open cells of an existing room inside a candidate are not seen as a clash: the live nest's rooms 3 and 4 are one chamber.
- Research (`docs/research-digging.md`, items 1 to 4): area follows workers and digging stops past an area per ant (Buhl 2005, Toffin 2009); shapes grow from a cavity by wall picks (Toffin 2009, 2010); Lasius niger digs where others dug, through a fading mark (Khuong 2016); chambers about one ant high, long near the top, compact deeper. The approved sheet's generator (`docs/design/phases-9-11-sheets.py`, `grow_chamber`) is a working prototype of the rule; take its weights.
- Looks approved (owner, 2026-12-22, `docs/design/phase-10.png`, look B). That sheet is the demo for this block; no new HTML demo.
- Alternative: grow the outline once at plan time (prototype style) and dig it in order. Rejected: the roadmap asks for diggers picking the next face, and growth that stops with crowding needs the live pick anyway; the cost is a pick per dig, not per tick.
- Risk: a growing chamber never finishing (no valid wall left, stuck targets), or blocking child tunnels on an uneven floor; per-dig cost at high speed; more digging pulling workers from foraging. Guarded by finish rules, `far_y`/`near_y` for child tunnels, a cached wall set, perf and a live-save check.
- How we will know: unit tests per step; screenshots of three seeds; perf flat within noise; the live-save check (rooms, room cells, crowding, diggers, hunger).

## Goal

A new room is a planned tunnel plus a small seed cavity; after that, diggers grow its chamber by weighted wall picks with fading dig marks until it reaches its size or the colony is no longer crowded. Galleries near the top, halls deeper. Room is planned and grown by a crowding number that counts the room being dug. A candidate may no longer overlap open cells of another chamber.

## Done when

- `rooms.valid` rejects a candidate whose chamber part (past the tunnel's first rows) contains an open cell that is not its own tunnel start; a test rebuilds the rooms 3 and 4 overlap and fails on today's code.
- A grown room's chamber: connected, never within `ROOM_GAP` of another chamber's or tunnel's open cells (its own tunnel excepted), never in stone, clay or the `ROOM_TOP` rows, inside `ROOM_EDGE`; same seed gives the same outline; two seeds give different outlines; a gallery is at least 3 times as wide as it is high and a hall under 2 times (measured on test rooms grown in a plain world).
- Planning and finishing go by `crowd = room_need / room_cells` (room cells now include the open chamber cells of the room being dug): plan at `crowd > ROOM_FILL`, finish a growing room at `crowd < ROOM_STOP` once it has `ROOM_MIN_CELLS`, at its `target`, or when no valid wall cell is left.
- Saves load: finished rooms and an old stamped room still being dug keep working (no `seed` key: the old path); a grown room in progress round-trips through a save.
- pyflakes clean; the step test files pass; CI green after the push; tick ms within 10 percent of before on `tools/perf.py`; live-save check passes (below).

## Steps

One commit each. Checks per step: `python3 -m pyflakes modules/antfarm tests/<the step's test files>` and `timeout 300 python3 -m pytest -q <the step's test files>`. Wider batches run on CI after the push. A new stat key may break the key-set tests in `tests/test_colony.py` and `tests/test_modules.py`; update those sets in the same step (run those two files when a step adds a key).

1. **Overlap fix.** Files: `modules/antfarm/rooms.py` (`valid`), `tests/test_rooms.py`.
   - In `valid`, an already open cell of the candidate outside the tunnel's first-row window (the `first` box built today) counts as a clash: return False. Keep the window so a tunnel may still leave its parent.
   - Test: a world with a founding nest and one dug room; a candidate whose chamber runs into that room is rejected (it is accepted on today's code: check by running the test before the fix); an ordinary candidate leaving its parent is still accepted.

2. **The growth rule (pure functions).** Files: `modules/antfarm/rooms.py`, `modules/antfarm/config.py`, new `tests/test_room_grow.py`.
   - `candidate` keeps the three kinds and the tunnel as today, but the chamber part becomes a seed blob: a 5 by 3 block (`GROW_SEED`) at the tunnel end, floor row at the tunnel's last row, running `side`-ward from the tunnel end. Site gains `"seed": (x, y)` (blob centre), `"shape"`: `"gallery"` when the seed is less than `GALLERY_DEPTH` (45) rows below `world.surface[x]`, else `"hall"`; `"half": [hw, hh]` drawn with the colony rng from `GALLERY_HALF` ((36, 50), (3.0, 4.0)) or `HALL_HALF` ((14, 19), (8.0, 10.0)); `"target"`: `int(0.9 * pi * hw * hh)`; `"path"`: parent path + rows + `int(hw)`. `candidate(..., w)` from block 3's pupa room becomes `small=True`: `half` (8, 3.5) and target `PUPA_ROOM_CELLS` (90). `ROOM_W`/`ROOM_H` and `chamber()` stay only for old saves and tests that use them.
   - `grow_ok(world, site, x, y)`: diggable, not stone, `y >= surface[x] + ROOM_TOP`, `y < clay_row()`, inside `ROOM_EDGE`, and no open cell within `ROOM_GAP` (square) that is not in the site's own cells. Use `world.open` rows as `valid` does.
   - `grow_weight(site, x, y, own, marks)`: the prototype's `(1 + GROW_LOBE * m * m) * nb / (1 + d ** 3)`, `d` the ellipse distance from `seed` by `half`, `m` the sum of marks in the 3 by 3 round the cell, `nb` own chamber cells in that 3 by 3. `GROW_LOBE` 1.0.
   - `grow_faces(world, site, cache, rng, k)`: the room's wall (solid 4-neighbours of its open chamber cells) kept in `cache` (a dict: `wall` set, `marks` dict, `n` the chamber size it was built for); rebuilt from scratch when `n` does not match. Draw up to k distinct cells by weight; a drawn cell failing `grow_ok` leaves the wall and is redrawn; returns the list (empty: no valid wall).
   - `grow_dug(site, cell, cache)`: append the cell to `site["cells"]`, update the wall incrementally (drop the cell, add its solid 4-neighbours), add 1.0 to its mark, multiply every mark by `GROW_DECAY` (0.985) and drop marks under 0.05.
   - `grow_finish(world, site)`: `floor` = chamber cells whose cell below is solid; `near`/`far` = floor columns 3 cells in from each end, ordered by `side` (`side` = sign from the tunnel end to the chamber's mean x, or the planned side if level); `near_y`/`far_y` = the floor row at those columns; `floor_y` = `far_y`; `path` = tunnel rows + `abs(far - near)` added to the parent's path as planned; `done` True.
   - `candidate`: a child tunnel starts at `p.get("far_y", fy) - 1` (chain) or `p.get("near_y", fy) - 1` (branch, beside uses `far_y`), so it begins at an open cell of an uneven floor.
   - Tests (plain test world without stones, fixed seeds): growing a gallery and a hall to target by repeated `grow_faces` / `grow_dug` gives connected cells, the width-to-height rules in Done when, no cell failing `grow_ok`; same seed same outline, other seed different; a cell next to recent digs is drawn more often than one at the same distance without marks (counted over many draws); an existing open room within `ROOM_GAP` is never grown into; `grow_finish` floor cells all have solid below and `far_y` is an open floor row.

3. **Diggers grow the room.** Files: `modules/antfarm/rooms.py` (`has_work`, `faces`, `work_cells`), `modules/antfarm/workers.py` (`_start_dig`, the `cut` branch of `_run_dig`), `modules/antfarm/colony.py` (`room_check`, in-memory `grow_cache` set in `weather_init`'s sibling or `__init__`, not saved), `modules/antfarm/roles.py` (no change expected: it calls `has_work`), tests in `tests/test_rooms.py` and `tests/test_brood_rooms.py`.
   - `n.work` holds the tunnel and the seed blob of a grown room (fixed list, as today). When it is empty and the last room is not done and has a `seed`, `faces(world, nest, k, cache, rng)` returns `grow_faces(...)`; `has_work` is True for such a room until `room_check` finishes it. Rooms without `seed` keep today's path.
   - `_start_dig` passes `col.grow_cache` and `col.rng`. When a `cut` finishes on a cell next to the growing chamber (a 4-neighbour in its cells), call `grow_dug` on the colony's cache after `world.dig`.
   - `room_check` finishes a growing room by the rules in Done when and calls `grow_finish`; the cache is cleared when a room finishes or a new one is planned. A drawn face that another digger already dug is skipped as today (`not world.is_solid`).
   - Tests: a colony with a planned grown room and diggers (headless `update` loop, fixed seed, `--speed`-like dt) grows the chamber past the seed blob; the room finishes at `target`; it finishes early when `crowd` falls under `ROOM_STOP` after `ROOM_MIN_CELLS`; finished grown rooms work as piles (`pile_floor`, `pile_anchor`, `chamber_top`, `pupa_target`); an old-style site (no `seed`) still digs its `work` and finishes.

4. **Room by crowding, a roomier nest.** Files: `modules/antfarm/rooms.py` (`room_cells`, new `crowd`), `modules/antfarm/colony.py` (`room_check`, `room_stats`), `modules/antfarm/config.py`, tests in `tests/test_rooms.py`, `tests/test_colony.py`, `tests/test_modules.py`.
   - `room_cells` also counts the open chamber cells of the room being dug. `crowd(col) = room_need(col) / max(1, room_cells)`. Plan at `crowd > ROOM_FILL` (0.8, unchanged); `ROOM_STOP` 0.6; `ROOM_MIN_CELLS` 120.
   - Roomier nest (owner 2026-12-11: 50 to 70 ants need more and larger chambers): `ROOM_ANT` 10 to 16, `ROOM_MAX` 8 to 10, `ROOM_PATH_MAX` 140 to 220 (wider chambers lengthen paths). Provisional (overnight).
   - Block 3's pupa room rule stays: no finished room and a pupa or grown larva plans a `small` room even under `ROOM_FILL`.
   - Stats: `crowd` (2 decimals), `room_grow` (open chamber cells of the room being dug, 0 if none). Key sets updated.
   - Tests: `crowd` counts the growing room; a colony at crowd 0.9 plans a room, at 0.7 none; key sets.

5. **Save keys.** Files: `modules/antfarm/state.py`, tests in `tests/test_state.py` and `tests/test_migrate.py`.
   - Room keys `seed` (pair), `shape`, `half`, `target`, `near_y`, `far_y`: saved as plain lists or numbers, read back as tuples where they are cells (`seed`), defaults by absence (old rooms have none and take the old path). Add them to the coord tables: `seed` shifted as a pair, `near_y`/`far_y` as rows (with `floor_y`), `shape`, `half`, `target` in `NOT_COORD["room"]`. The cache is not saved: after a load the wall is rebuilt from the cells, marks start empty.
   - Tests: a nest with a grown room in progress round-trips (cells, seed, half, target, shape) and keeps growing after load; an old save room without the keys loads and finishes as before; migration classifies every new key.

6. **Checks, screenshots, docs.** No new code unless a check fails.
   - Three worlds: headless runs with `--seed 1`, `2`, `3` `--new-world` (scratch data dir) until about 30 to 40 workers or 400 sim days at `--speed 1000`, whichever first, then `--screenshot` of the nest at zoom 1 into `.screenshots/phase-10-block-1/`; list per seed: rooms, shapes (gallery or hall), room cells, crowd. Compare with look B: lobed, uneven, galleries long and flat near the top, halls rounder deeper. If one run takes over 15 minutes on the Pi, stop at what it has and say so.
   - Live-save check (balance: more digging takes workers from other roles): copy `/home/pi/farm-data/antfarm/save.json` into a scratch dir under the scratchpad, never writing to `/home/pi/farm-data`; run 2592 sim s at dt 0.1 headless on 9d10295 and on the new code (same seed). Record in one decisions row: rooms planned and finished, room cells, `crowd`, `room_grow`, diggers mean, foragers mean, mean hunger, hunger deaths, store, `food_in_d`. Pass: no hunger deaths added, mean hunger no worse than 9d10295 within noise, the room being dug grows (lobes visible in a screenshot of the live nest at zoom 2).
   - Perf: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain` before and after; record tick ms; the growing room is dug during the run if one is planned.
   - Decisions rows (the provisional values, the check numbers), status, Next steps; push `dev`; note the CI push run id in status.

## Live-save check

Yes (step 6): room need and digging change how workers are split between digging and foraging.

## Data model

All additive, read by absence or `.get`; save format stays 1.
- Room (site dict): `seed` [x, y]; `shape` "gallery" | "hall"; `half` [hw, hh] floats; `target` int; `near_y`, `far_y` int rows (set when a grown room finishes). Old rooms have none of them.
- Colony, not saved: `grow_cache` {"wall": set of cells, "marks": {cell: float}, "n": int}.
- Stats (not saved): `crowd`, `room_grow`.
- Config: `GROW_SEED` (5, 3), `GROW_LOBE` 1.0, `GROW_DECAY` 0.985, `GALLERY_DEPTH` 45, `GALLERY_HALF`, `HALL_HALF`, `PUPA_ROOM_CELLS` 90, `ROOM_STOP` 0.6, `ROOM_MIN_CELLS` 120; changed `ROOM_ANT` 16, `ROOM_MAX` 10, `ROOM_PATH_MAX` 220.

## Effects on other areas

- Navigation: chambers are 3 to 4 times larger (galleries about 70 to 100 cells wide, halls about 30 to 40 by 16 to 20), so the nav fields have more cells; fields rebuild on every dig as today. Watch tick ms in step 6.
- Brood piles: anchors and floors come from `grow_finish`; an uneven floor gives piles on several rows; `PILE_CAP` unchanged.
- Roles: `DIG_ROOM_STIM` runs longer while a room grows; the live-save check watches foragers and hunger.
- Director and render: no change (dig events as today).
- Runner, other modules, autostart: none.

## Skills and rules the builder must load and keep

- No topic skills exist; keep CLAUDE.md: no em dashes, plain commits with no attribution, light checks only, push `dev` at the end.
- Keep the food, nurse and lifecycle rules of phase 9 as they are; keep block 3's pupa room rule.
- New save fields read by absence or `.get` and listed in the `state.py` coord tables.
- Deterministic by seed: every random draw goes through the colony rng.

## Out of scope

- Queen and brood moving deeper, brood moved with temperature (block 2).
- Pantry chamber and its heap, more entrances with spoil cones (block 3).
- Side galleries, dead ends, quiet passages, backfill (look F1), soil bands and stones bending tunnels, keen diggers, the three-worlds-to-60-workers check (block 4).
- Reshaping rooms already dug in a save.
- Deploying to the live farm (after the review).

## Left out on purpose

- Per-chamber crowding counts: where ants rest depends on the settle code; the colony-wide number with the room being dug counted is enough to start and stop digging.
- Saving dig marks: they fade within a few dozen digs; an empty start after a load is not visible.
- Roughening outlines with a cave smoothing pass (research item 7): the weighted pick already gives the lobes of look B.
- A new HTML demo: the approved sheet `docs/design/phase-10.png` is the demo.

## Decisions

- Owner, 2026-12-22: chambers mixed (long flat galleries near the top, one or two larger rounded brood halls deeper), grown by the research's digging rules, not stamped; look B (lobed, uneven) approved.
- Owner, 2026-12-11: a bigger nest with less crowding for 50 to 70 ants.
- Planner, 2026-12-23, provisional (overnight, `docs/owner-review.md`): sizes from the prototype (gallery half sizes 36 to 50 by 3 to 4, hall 14 to 19 by 8 to 10, target 0.9 of the ellipse); gallery above 45 rows deep, hall below; crowding colony-wide with the growing room counted, plan at 0.8, stop at 0.6 after 120 cells; `ROOM_ANT` 16, `ROOM_MAX` 10, `ROOM_PATH_MAX` 220; pupa room 90 cells.

## Next blocks

- Block 2: the queen and her egg and larva pile move to a deeper hall as the nest grows; brood moved with temperature (live Open-Meteo temperature and the sun, simulated offline): pupae and larvae up to a warm upper gallery on warm sunny days, down at night and in the cold.
- Block 3: pantry chamber with its heap (look P1) that follows the store; up to 3 entrances where a gallery nears the surface from about 40 workers, each with a small spoil cone (look E1).
- Block 4: side galleries and dead ends, quiet passages, old tunnels slowly backfilled (look F1), soil bands and stones bending tunnels, keen diggers; the phase check: three seeded worlds grown to 60 workers.

## Next steps

```
/clear
```
```
/model sonnet
```
```
/build docs/plans/phase-10-block-1.md
```
```
pwsh scripts/run-block.ps1 docs/plans/phase-10-block-1.md
```
```
setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-10-block-1.md -NoQuestions > .run-block/phase-10-block-1.log 2>&1 &
```
