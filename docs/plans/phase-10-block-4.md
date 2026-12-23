# Phase 10 block 4: extra entrances

## Why

- Goal: the owner's entrance rule of phase 10 (`docs/roadmap.md`, owner 2026-12-22): up to 3 entrances; a new one opens where a gallery comes near the surface once the colony has about 40 workers; each gets its own small spoil mound (look E1, `docs/design/phase-10.png`, approved 2026-12-22: a narrow slanted shaft, a cone about 3 cells high on both sides of the hole).
- Evidence in the code: the nest has one entrance. `Nest.keep` (one column range) guards it in grain settling (`Colony.settle`), wash and relax (`Colony._free_fn`), food spawn and drop (`food.spawn`, `food.drop`), the out field and refuse dumping (`workers.out_field`, `_run_forage` task `out`, `_run_clean` tasks `out` and `dump`). The storm plug fills `nest.plug` tops only (`shelter.plug_tops`), and unplug grains go beside the founding shaft (`Colony.push_out`). Spoil goes to one mound (`Colony.drop_x`). Navigation is distance fields over walkable cells, so ants use any open shaft by themselves: going out and home need no change.
- Live nest (2026-12-23, `/home/pi/farm-data/antfarm/save.json`): 40 born workers, 4 rooms dug before block 1 (no `shape`). So exits are planned from any finished room, shallowest top first, not only rooms marked "gallery"; galleries are the shallowest rooms anyway.
- Alternative: an exit as a room site in `nest.rooms`. Rejected: rooms feed `room_cells`, `parents`, `ROOM_MAX`, `finished()`, warm and pupa rooms; an exit is none of these. Exits get their own list and reuse `nest.work` for digging.
- Risk: spoil or food falling into a new hole (keep columns per exit, set when planned); a storm with an exit left open (every open exit is plugged); foraging changes when ants leave by a nearer hole (live-save check); nav churn from more drop columns (2 columns a side, perf check).
- How we will know: unit tests per step; the live-save check (exit planned and opened, hunger, food in, nav ms); perf flat.

## Goal

From `EXIT_AT[k]` born workers (k the exits already planned), with the nest open, no room or exit being dug and no pantry due, the colony plans an extra entrance: a `EXIT_W` wide shaft from the top of a finished room up to the surface, slanted like the room tunnels, at most `EXIT_DEPTH` rows, its surface columns at least `EXIT_GAP` from every other entrance's keep. Diggers dig it bottom up through `nest.work` and drop its spoil on both sides of it (cones up to `EXIT_MOUND_H` above the old ground). Once all its cells are open it is an entrance: its keep columns are guarded like the founding keep, storms plug it and unplug it, and ants use it by the nav fields. At most `EXIT_MAX` extra entrances.

## Done when

- `Nest.exits` is a list of exit dicts (data model below); a new `Nest` and an old save have `[]`, and with no exits every old test passes unchanged.
- `Nest.in_keep(x)` is True for the founding keep and every exit's keep (planned or open); every keep test listed above uses it; `out_field`'s side split stays on the founding keep.
- `rooms.plan_exit(col)` returns a valid exit or None: shaft cells diggable, no stone, inside `ROOM_EDGE`, at most `EXIT_DEPTH` rows, bottom row touching an open cell of its room, no other open cell within `ROOM_GAP` of a new cell (cells of the parent room below the bottom row and air above the surface excepted), keep at least `EXIT_GAP` columns from the founding keep and every other exit's keep, no food item, refuse item or grain on the keep columns or 2 columns beside them.
- A colony with `EXIT_AT[0]` born workers and a finished shallow room plans one exit (after the pantry when both are due), digs it, and marks it `done` when no cell is left; an `exit` event fires at its top; with fewer workers nothing is planned; never more than `EXIT_MAX`.
- A digger cutting an exit cell carries the grain to `Colony.exit_drop_x(e)`: a column `EXIT_MOUND_DIST` beyond the exit's keep on a random side, walking outward while the cone there is `EXIT_MOUND_H` above `nest.ground`. Grains spawn on the side away from the nearest entrance.
- In a storm the pluggers fill the tops of the founding shaft and of every open exit; `everyone_in` counts every top; unplug opens all of them, its grains pushed out beside the entrance they came from.
- Stats `exits` (open extra entrances) and `exit_fails`; `exit_fails` saved with default 0; exits round-trip in the save (cells as tuples); `tests/test_migrate.py` passes.
- pyflakes clean; step test files pass; CI green after the push; tick ms within 10 percent on `tools/perf.py`; live-save check passes (below).

## Steps

One commit each. Checks per step: `python3 -m pyflakes modules/antfarm tests/<the step's test files>` and `timeout 300 python3 -m pytest -q <the step's test files>`. Wider batches run on CI after the push. A new stat key may break the key-set tests in `tests/test_colony.py` and `tests/test_modules.py`; update those sets in the same step and run those two files.

1. **Exits in the nest, one keep rule.** Files: `modules/antfarm/nest.py`, `colony.py`, `food.py`, `workers.py`, `state.py`, new `tests/test_exits.py`.
   - `Nest.exits = []`. Methods: `in_keep(x)` (founding keep or any exit's `keep`), `open_exits()` (exits with `done`), `near_entrance(x)` (the `(x0, x1)` of the founding shaft or the open exit whose columns are nearest x).
   - Replace every `nest.keep[0] <= x <= nest.keep[1]` test with `nest.in_keep(x)`: `Colony.settle` (the diagonal move), `Colony._free_fn`, `food.spawn`, `workers._run_forage` (task `out`), `_run_clean` (tasks `out` and `dump`). `food.drop`: a tap in any keep moves to the nearest column outside every keep (step outward both ways, the founding rule when only it applies). `out_field`: sources skip `in_keep` columns; the side split stays on the founding keep.
   - `Colony.spawn_grain`: side away from `near_entrance(x)` instead of the founding centre.
   - Save: `nest_to_dict` and `nest_from_dict` carry `exits` with `cells` and `plug` as lists of pairs and `keep` as a pair (tuples on load). `state.NOT_COORD["nest"]` gains `"exits"` (400x240 saves predate exits; comment it).
   - Tests: `in_keep` with a planned exit; settle never moves a grain into an exit keep; food spawn and drop avoid it; out field has no source in it; round trip of a nest with one planned and one open exit; an old nest dict without `exits` loads with `[]`.

2. **Planning an exit.** Files: `modules/antfarm/config.py`, `rooms.py`, tests in `tests/test_exits.py`.
   - Config: `EXIT_AT` (40, 55) born workers for the first and second exit, `EXIT_MAX` 2, `EXIT_W` 2, `EXIT_DEPTH` 30 rows, `EXIT_GAP` 30 columns, `EXIT_KEEP` 1, `EXIT_TRIES` 12, `EXIT_SLANT` = `ROOM_SLANT`.
   - `rooms.exit_shaft(world, bx, ytop, s, slant)`: cells from row `ytop - 1` upward, row r at columns `bx + s * (r // slant)` to `+ EXIT_W - 1`, stopping after the first row whose every cell is above `world.surface` there; cells above the surface left out. Returned bottom row first.
   - `rooms.plan_exit(col)`: tops of finished rooms (founding left out): open cells of each finished room's `cells` with solid above, sorted by depth `y - surface[x]` then x; the first `EXIT_TRIES` with depth at most `EXIT_DEPTH`, each with `s` and `slant` from the colony rng and `bx` so the top cell is one of the bottom row's columns; the first valid one (Done when) becomes `{"cells", "plug", "keep", "x0", "x1", "room", "done": False}`: `plug` the cells within `PLUG_ROWS` of the surface, `x0`/`x1` their columns, `keep` `(x0 - EXIT_KEEP, x1 + EXIT_KEEP)`, `room` the parent's index (0 never).
   - Tests (a fixture colony: open the nest, dig a finished room 14 rows deep 60 columns from the entrance, register it as done): `plan_exit` gives a shaft that reaches the surface, starts on the room top, has width `EXIT_W`, keep `EXIT_GAP` from the founding keep; None when the only room is deeper than `EXIT_DEPTH`, when the columns hold food, when stone blocks every try; deterministic for a seed.

3. **Digging it, with its cone.** Files: `modules/antfarm/config.py`, `colony.py`, `workers.py`, tests in `tests/test_exits.py`.
   - Config: `EXIT_MOUND_DIST` (1, 2) cells beyond the keep, `EXIT_MOUND_H` 3 rows; `CAM_EVENTS["exit"]` (6.0, 90.0, 2).
   - `Colony.exit_due()`: nest open, `len(nest.exits) < EXIT_MAX`, no exit with `done` False, born workers at least `EXIT_AT[len(nest.exits)]`. `Colony.exit_digging()`: the exit with `done` False, or None.
   - `room_check`: when the work list empties and an exit is being dug, mark it `done`, emit `exit` at its top cell, count it; then, after the pantry branch and before ordinary rooms, if `exit_due()`, plan with `rooms.plan_exit`: on success append to `nest.exits`, `nest.work` = its diggable cells bottom row first (all of them, no `work_cells` sort); on None `exit_fails += 1` and fall through to ordinary rooms. Never plan an exit while a room is being dug or grown.
   - `Colony.exit_drop_x(e)`: side from the colony rng, `d` from `EXIT_MOUND_DIST`, from the keep edge outward; walk outward while `nest.ground[x] - surface[x] >= EXIT_MOUND_H`; never into any keep; clamped like `drop_x`.
   - `workers._run_dig` (`cut` finished): when the cell is in `exit_digging()["cells"]`, `a.target = (col.exit_drop_x(e), -1)`, else `drop_x` as today.
   - Tests: due at `EXIT_AT[0]`, not below, not over `EXIT_MAX`, pantry first when both are due; a seeded run of the fixture colony with diggers opens the exit within a bounded number of sim s (cells all open, `done`, `exit` event, nav home field reaches a worker standing above the exit's top); grains from exit cells land within `EXIT_MOUND_DIST` plus a few columns of its keep on both sides over the run and none inside any keep; old room digging tests (`tests/test_rooms.py`) unchanged.

4. **Every entrance plugged in a storm.** Files: `modules/antfarm/nest.py` (`next_plug` takes the cells), `shelter.py`, `colony.py` (`push_out`), tests in `tests/test_exits.py` and `tests/test_shelter.py`.
   - `shelter.plug_tops(nest)`: the founding tops as today plus, for every open exit, the topmost plug cell of each of its columns.
   - `next_plug(world, nest, cells=None)`: `cells` defaults to `nest.plug` (founding behaviour unchanged); `run_unplug` passes the founding plug plus every open exit's plug.
   - `Colony.push_out(shade, x=None)`: with `x` in an open exit's columns, the grain goes just past that exit's keep (the side with the lower surface, right on a tie); else as today. `run_unplug` passes the dug cell's x.
   - `_plug_done` unchanged (the founding column open and no top solid now covers the exits).
   - Tests: a storm with one open exit fills its tops and the founding tops, `rain_plug` set only when all are solid; unplug opens both, grains beside each; with no exits `tests/test_shelter.py` passes unchanged.

5. **Stats.** Files: `modules/antfarm/colony.py`, `state.py`, `modules/antfarm/__init__.py` (if the stats row is copied there), tests in `tests/test_colony.py`, `tests/test_modules.py`, `tests/test_state.py`.
   - Stats `exits` (open extra entrances) and `exit_fails`; `exit_fails` saved in the colony dict with default 0 (like `room_fails`).
   - Round trip of a colony mid-dig of an exit: it finishes after load.

6. **Checks, docs.** No new code unless a check fails.
   - Live-save check (balance: foragers may leave and return by a nearer hole, so food flow can change): copy `/home/pi/farm-data/antfarm/save.json` into a scratch dir under the scratchpad, never writing to `/home/pi/farm-data`; run 2592 sim s at dt 0.1 headless on 64735d9 and on the new code (same seed). The copy had 40 born workers on 2026-12-23; if it has fewer than `EXIT_AT[0]` at the start, run the new code a second time with `EXIT_AT` lowered to the copy's count by a run-time override (not committed) and say so. If no exit opens within the run, run 5184 sim s; if still none, say why (`exit_fails`, depths of the room tops) and record it. Record in one decisions row: when the exit was planned and opened, its depth and distance from the founding shaft, grains on each side, mean hunger, hunger deaths, `dead_larvae`, store, `food_in_d`, finds, nav ms. Pass: no hunger deaths added, `food_in_d` and mean hunger no worse within noise, nav ms within 25 percent.
   - Perf: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain` before and after; record tick ms.
   - Screenshot at zoom 3 of the exit and its cone from the live-save copy after the run into `.screenshots/phase-10-block-4/` (`--persist --ticks 0 --camera Z,X,Y` on the scratch data dir), if the exit opened; compare with look E1.
   - Decisions rows (the provisional values, the check numbers), status, Next steps; push `dev`; note the CI push run id in status.

## Live-save check

Yes (step 6): foraging walks can change once ants use a second hole.

## Data model

- `Nest.exits`: list of `{"cells": [(x, y), ...] bottom row first, "plug": [(x, y), ...], "keep": (k0, k1), "x0": int, "x1": int, "room": int, "done": bool}`; saved under the nest as lists; default `[]`.
- Colony: `exit_fails` (int, saved, default 0).
- Stats (not saved): `exits`, `exit_fails`.
- Config: `EXIT_AT` (40, 55), `EXIT_MAX` 2, `EXIT_W` 2, `EXIT_DEPTH` 30, `EXIT_GAP` 30, `EXIT_KEEP` 1, `EXIT_TRIES` 12, `EXIT_SLANT`, `EXIT_MOUND_DIST` (1, 2), `EXIT_MOUND_H` 3, `CAM_EVENTS["exit"]`.

## Effects on other areas

- Navigation: no new field kinds; out and home fields pick up the new hole by themselves. Up to 4 more drop columns (`("drop", dx)` keys) while an exit is dug; watch `nav_ms` in the live-save check.
- Foraging: `entrance_x`, forage range, reach, scout distance and the forage side stay measured from the founding entrance (left out below).
- Weather: storms plug every open entrance; plugging takes longer with more tops.
- Render, director: no new art (spoil grains, open cells); one new camera event `exit`. Runner, autostart, other modules: none.
- Performance: `in_keep` is called per grain step and per out-field source column; with at most 3 ranges it stays cheap. `plan_exit` runs at most once per `ROOM_CHECK_S` while due.

## Skills and rules the builder must load and keep

- No topic skills exist; keep CLAUDE.md: no em dashes, plain commits with no attribution, light checks only, push `dev` at the end.
- Keep the food, nurse, lifecycle, pantry and warm-room rules of phase 9 and blocks 1 to 3 of phase 10 as they are.
- Deterministic by seed: every random draw goes through the colony rng.
- Old saves load unchanged: no exits means today's behaviour exactly.

## Out of scope

- Side galleries, dead ends, quiet passages, backfill (look F1), soil bands and stones bending tunnels, keen diggers, the three-worlds-to-60-workers check: block 5.
- Deploying to the live farm (after the review).

## Left out on purpose

- Forage range, reach and sides measured from the nearest entrance: the trip rules of phase 9 fixes 1 and 2 are tuned on the founding entrance; the nav fields already let ants use the nearer hole.
- A new HTML demo: look E1 is approved (`docs/design/phase-10.png`); exits are open cells and spoil grains, no new art.
- Exits closing again or being backfilled: block 5 (backfill never touches a path in use).
- A midden or refuse rules per entrance: cleaners dump within the forage range as today.

## Decisions

- Owner, 2026-12-22: up to 3 entrances, a new one where a gallery comes near the surface from about 40 workers, each with its own small spoil mound (look E1: cone on both sides).
- Planner, 2026-12-23, provisional (overnight, `docs/owner-review.md`): exits at 40 and 55 born workers, at most 2 extra; from any finished room's top (the live nest's rooms have no shape), shallowest first, at most 30 rows deep, 30 columns from other entrances; a 2-cell slanted shaft; cones 1 to 2 cells past a 1-column keep, up to 3 rows high; exits planned before ordinary rooms, after the pantry; every open exit plugged in storms; forage range and sides stay on the founding entrance.

## Next blocks

- Block 5: side galleries and dead ends, quiet passages, old tunnels slowly backfilled (look F1), soil bands and stones bending tunnels, keen diggers; the phase check: three seeded worlds grown to 60 workers.

## Next steps

```
/clear
```
```
/model opus
```
```
/review-block docs/plans/phase-10-block-4.md
```
```
pwsh scripts/run-block.ps1 -Phase "phase 10" -MaxBlocks 1 -OpusEffort medium
```
```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 10" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-10.log 2>&1 &
```
