# Phase 10 block 5: soil bands, stones that bend tunnels, dead-end side passages, keen diggers

## Why

- Goal: the parts of the phase 10 roadmap still open after blocks 1 to 4 that make each nest grow differently (`docs/roadmap.md`, phase 10: "side galleries and dead ends; soil layers, stones ... bend tunnels"; owner 2026-12-11: "passages that are not used much: extra galleries, side branches"). Backfill (look F1) and the three-worlds phase check follow as blocks 6 and 7.
- Evidence in the code: grown chambers pick wall cells by distance from the seed, dig marks and own neighbours only (`rooms.grow_weight`); the soil has no hardness, so every chamber is the same ellipse with lobes. Room tunnels are straight slants (`rooms.tunnel`); a stone on the line makes the candidate invalid (`rooms.valid`), so tunnels never bend. Every open passage leads to a room, so no passage is quiet. Every worker digs by the same thresholds (`roles.pick_role`, `THETA_PREF` / `THETA_OTHER`).
- Research (`docs/research-digging.md`, items 2, 5, 6; recheck at the source while building is not needed, the claims only set the shape of the rules): Toffin et al. 2009 and 2010 (cohesive soil, side galleries budding from a cavity), soil layers guiding Lasius tunnels, about 30 percent of workers doing about 70 percent of digging (fire ant preprint).
- Alternative: hardness as a new saved material or a 2D noise array. Rejected: a 1D band profile over rows with a 1D column wobble, both from the world seed, costs two list reads per cell and needs no save key.
- Risk: pinned-seed tests drift (new dig times, keen ants, bent tunnels change the walk; fix by pinning another seed, test only, as in earlier blocks); passages too many or digging too slow (hardness raises dig time; check `dug` in the live-save run); nav churn from spur digging (live-save check of nav ms).
- How we will know: unit tests per step, the live-save check (hunger, food in, larvae, nav ms, spurs dug, keen share), perf flat.

## Goal

The soil has seeded hard bands: grown chambers spread along soft layers and stop at hard ones, and a hard cell takes longer to dig. Room tunnels step sideways round stones instead of being dropped. Once the colony has room enough, now and then diggers cut a short dead-end side passage (a spur) out of a finished room: it leads nowhere and stays quiet. About 3 workers in 10 are keen diggers who take up digging far more readily than the rest.

## Done when

- `world.hard(x, y)` returns 0.0 to 1.0, the same for the same seed and origin, built from `HARD_BANDS` bands; open cells and air may return anything (callers ask only for soil).
- `rooms.grow_weight` divides by `1 + HARD_GROW * hard`; a grown room in a world with one hard band across its seed's flank comes out with fewer cells in the band than the same room in a world with no bands (test with a monkeypatched `hard`).
- Digging a cell takes `uniform(*DIG_CELL_S) * (1 + HARD_DIG * hard)` sim s (room, exit, spur and plug faces; spoil cells count as soft).
- `rooms.tunnel(x, y, s, rows, slant, world=None)`: with a world, a row whose `TUNNEL_W` cells or the row below touch stone shifts by one column (first the slant's way, then the other) up to `BEND_MAX` columns in all from the straight line; with no world or no stone the cells are as today (every old test passes). A candidate whose straight tunnel hits a stone is now valid when the bent one clears it.
- `Nest.spurs` is a list of spur dicts (data model); a new nest and an old save have `[]`.
- `rooms.plan_spur(col)` returns a valid spur or None: it starts on an open side wall or floor end of a finished room (founding included), runs `SPUR_LEN` columns away from the room, 2 cells high, its floor stepping at most one row per column (down weighted by `SPUR_DOWN`, never up past its start row), choosing the softer step by `hard`; every new cell diggable, no stone, inside `ROOM_EDGE`, at least `ROOM_TOP` below the surface, above `clay_row()`; no other open cell within `ROOM_GAP` of a new cell except the parent room's cells near the start; at least `SPUR_LEN[0]` columns long or None.
- `Colony.spur_due()` is True with the nest open, no room, exit or spur being dug, born workers at least `SPUR_AT`, `len(nest.spurs) < SPUR_MAX`, and the colony needs no room now (crowd at most `ROOM_FILL`, or `ROOM_MAX` reached); `room_check` then plans one with chance `SPUR_P` per check (one colony rng draw only when due), digs it through `nest.work`, marks it `done` when no cell is left, never plans one while the pupa room, pantry, an exit or a room is due.
- Spur cells are not room cells: `room_cells`, `parents`, rest spots, warm and pupa rooms never use them.
- `Ant.keen` (bool): set at hatch from `(born * KEEN_STEP + 0.5) % 1 < KEEN_SHARE` (no rng draw); in `roles.pick_role` the dig threshold is `THETA_KEEN` for keen ants and the usual threshold times `KEEN_SLACK` for the rest. Saved; an old save fills it by the ant's index with the same rule.
- Stats `spurs` (dug spurs), `keen_dig` (share of cells dug by keen ants since start, 0 when none); counters `dug_keen`, `dug_by` not saved.
- pyflakes clean; step test files pass; CI green after the push; tick ms within 10 percent on `tools/perf.py`; live-save check passes (below).

## Steps

One commit each. Checks per step: `python3 -m pyflakes modules/antfarm tests/<the step's test files>` and `timeout 300 python3 -m pytest -q <the step's test files>`. Wider batches run on CI after the push. A new stat key may break the key-set tests in `tests/test_colony.py` and `tests/test_modules.py`; update those sets in the same step and run those two files. A pinned-seed test that drifts because the walk changed gets another seed (test only), noted in the commit.

1. **Soil hardness.** Files: `modules/antfarm/config.py`, `world.py`, `rooms.py`, `workers.py`, `shelter.py`, `colony.py` (the dig timer at line 188, if it is a dig), new `tests/test_soil.py`.
   - Config: `HARD_BANDS` (3, 5) bands per world, `HARD_BAND_H` (2, 5) rows thick, `HARD_LEVEL` (0.5, 1.0), `HARD_WAVE` 3.0 rows of column wobble, `HARD_GROW` 4.0, `HARD_DIG` 1.0.
   - `World._make_hard()` from `random.Random(seed * 7919 + 17)` (its own stream: the world's terrain draws stay as they are, so saves and old worlds keep their cells): `hard_rows` a list of `GRID_H` floats (bands placed between the topsoil and `clay_row()`, edges eased over 1 row), `hard_wob` a list of `GRID_W` ints (smooth wobble, the same curve style as `_wave`, from `origin`). `hard(x, y)` is `hard_rows[y + hard_wob[x]]` clamped to the grid; called in `__init__` and `from_state`, never saved.
   - `grow_weight` divides by `1 + HARD_GROW * world.hard(x, y)` (it gains a `world` argument; `grow_faces` passes it).
   - Dig time: `workers._dig_at`, `shelter` plug and unplug digs: the timer is multiplied by `1 + HARD_DIG * hard` of the target; SPOIL cells are soft (0).
   - Tests: deterministic per seed, different for two seeds, values in 0 to 1, a world loaded from its state has the same `hard`; grow weight lower in a band (monkeypatched); a grown room over a seeded run with a band through it has fewer cells in the band than without; dig of a hard cell takes longer (mean over draws).

2. **Stones bend room tunnels.** Files: `modules/antfarm/config.py`, `rooms.py`, tests in `tests/test_soil.py`.
   - Config: `BEND_MAX` 4 columns.
   - `tunnel(x, y, s, rows, slant, world=None)`: with a world, keep a running shift; for each row, if any of its cells or the cells right below is STONE, try shift plus one column the slant's way, then minus one, within `BEND_MAX` of the straight line, first clear wins; none clear: keep the line (valid rejects it as today). `candidate` passes its real world (not `_FLAT`) to `tunnel` for chain and branch; the beside tunnel stays level.
   - Tests: no world or no stone gives today's cells exactly; a stone placed on the line of a seeded chain candidate: the bent tunnel has no stone cell, stays `TUNNEL_W` wide and connected (each row shares a column with the one above), and `valid` passes where the straight one failed; deterministic.

3. **Spurs: planning.** Files: `modules/antfarm/config.py`, `nest.py`, `state.py`, `rooms.py`, new `tests/test_spurs.py`.
   - Config: `SPUR_AT` 20 born workers, `SPUR_MAX` 6, `SPUR_P` 0.15 per room check, `SPUR_LEN` (8, 18) columns, `SPUR_DOWN` 0.3, `SPUR_TRIES` 8.
   - `Nest.spurs = []`; save in `nest_to_dict` / `nest_from_dict` with `cells` as pairs (tuples on load), default `[]`; `state.NOT_COORD["nest"]` gains `"spurs"` (400x240 saves predate spurs; comment it, as for exits).
   - `rooms.spur_starts(world, nest)`: for each finished room (founding first, index 0), its open cells with a solid cell beside them (left or right) and open below or a floor cell, taking per room the two outermost columns of its floor (near and far ends), as `(x, y, d, room)` with `d` the outward direction.
   - `rooms.plan_spur(col)`: up to `SPUR_TRIES` starts drawn by the colony rng, each with a length from `SPUR_LEN`; walk column by column outward: the floor row stays, goes down one (chance `SPUR_DOWN`, or always when the level cell is harder by more than 0.3 than the one below) or up one (only back to the start row), never into stone; each column adds `(x, floor)` and `(x, floor - 1)`. Valid as in Done when (gap test like `_exit_ok`: open cells of the parent room within `ROOM_GAP + 1` columns of the start excepted). Result `{"cells": [...] from the start outward, "room": index, "done": False}` or None.
   - Tests (fixture: an open nest with one finished room dug in clear soil): a spur starts on the room's wall, runs outward, 2 high, floor steps of at most 1, length within `SPUR_LEN`; None when stone walls both ends, when the room is in the clay band; deterministic per seed; round trip of a nest with spurs; an old nest dict without `spurs` loads `[]`.

4. **Spurs: digging.** Files: `modules/antfarm/colony.py`, `roles.py` (only if `has_work` needs it), tests in `tests/test_spurs.py`.
   - `Colony.spur_due()` and `spur_digging()` as for exits (Done when). In `room_check`: when the work list empties and a spur is being dug, mark it `done` (no event); planning order: exit (after the pantry), then rooms; a spur only on the branches that return without planning a room (crowd at most `ROOM_FILL` with no pupa room needed, or `ROOM_MAX` reached), and only when `spur_due()` and `rng.random() < SPUR_P`. `nest.work` = the spur's diggable cells in order. Spoil goes to `drop_x` as today.
   - Stat `spurs` (done spurs). `spur_fails` not kept (a failed draw tries again next check).
   - Tests: not due below `SPUR_AT`, not while a room, exit or the pantry is due or being dug, not over `SPUR_MAX`; a seeded fixture colony with diggers and `SPUR_P` 1.0 opens a spur within a bounded number of sim s (cells open, `done`); rest spots and `room_cells` unchanged by a dug spur; old room tests (`tests/test_rooms.py`) pass.

5. **Keen diggers.** Files: `modules/antfarm/config.py`, `ants.py`, `colony.py`, `roles.py`, `state.py`, `workers.py` (count digs), tests in new `tests/test_keen.py`, `tests/test_state.py`, `tests/test_colony.py`, `tests/test_modules.py`.
   - Config: `KEEN_SHARE` 0.3, `KEEN_STEP` 0.381966, `THETA_KEEN` 0.1, `KEEN_SLACK` 1.6.
   - `Ant.keen` slot (False by default); `Colony.hatch` sets it by the rule; saved in the ant dict; on load a missing `keen` is filled by the ant's index with the same rule (as `side`).
   - `roles.pick_role`: for task `"dig"`, `theta = C.THETA_KEEN if ant.keen else theta * C.KEEN_SLACK`; no other task changes.
   - Counters `dug_keen`, `dug_by` (cells dug by born workers, keen or not) in `workers._run_dig` when a room, exit or spur cell is cut; stat `keen_dig` = `dug_keen / dug_by` (0.0 when none).
   - Tests: 3 in 10 of the first 100 hatched are keen (29 to 31); the rule fills old saves; over a seeded colony run with room work the keen share of digging is above 0.5; `pick_role` with stim dig 0.6 picks dig more often for a keen ant (draw count over a fixed rng).

6. **Checks, docs.** No new code unless a check fails.
   - Live-save check (roles change: keen diggers take digging off other ants, hardness slows digging): copy `/home/pi/farm-data/antfarm/save.json` into a scratch dir under the scratchpad, never writing to `/home/pi/farm-data`; run 1296 sim s at dt 0.1 headless on acf8133 (a worktree in the scratchpad) and on the new code, same seed, both in one script under 15 minutes. If the copy has under `SPUR_AT` born workers or no spur is planned in the run, run the new code with `SPUR_P` 1.0 by a run-time override (not committed) and say so. Record in one decisions row: spurs planned and dug (length, depth), `keen_dig`, cells dug, mean hunger, hunger deaths, `dead_larvae`, store, `food_in_d`, nav ms. Pass: no hunger deaths added, `food_in_d` and mean hunger no worse within noise, nav ms within 25 percent.
   - Perf: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain` before and after; record tick ms.
   - Screenshot at zoom 3 of a spur from the live-save copy after the run into `.screenshots/phase-10-block-5/` (`--persist --ticks 0 --camera Z,X,Y` on the scratch data dir), if one was dug.
   - Not on the Pi: new-world grow runs (the band and bend effects on whole nests are judged in block 7's three-world check).
   - Decisions rows (the provisional values, the check numbers), status, owner review, Next steps; push `dev`; note the CI push run id in status.

## Live-save check

Yes (step 6): keen diggers change who digs and so who forages and nurses; hardness slows digging.

## Data model

- `World`: `hard_rows` (list of `GRID_H` floats), `hard_wob` (list of `GRID_W` ints), method `hard(x, y)`; derived from the seed, not saved.
- `Nest.spurs`: list of `{"cells": [(x, y), ...] from the start outward, "room": int (0 founding, i rooms[i - 1]), "done": bool}`; saved under the nest as lists; default `[]`.
- `Ant.keen`: bool, saved, default by index rule on load.
- Colony counters (not saved): `dug_keen`, `dug_by`. Stats: `spurs`, `keen_dig`.
- Config: `HARD_BANDS`, `HARD_BAND_H`, `HARD_LEVEL`, `HARD_WAVE`, `HARD_GROW`, `HARD_DIG`, `BEND_MAX`, `SPUR_AT`, `SPUR_MAX`, `SPUR_P`, `SPUR_LEN`, `SPUR_DOWN`, `SPUR_TRIES`, `KEEN_SHARE`, `KEEN_STEP`, `THETA_KEEN`, `KEEN_SLACK`.

## Effects on other areas

- Navigation: spurs are open cells; fields rebuild per dig as today. Nothing targets a spur, so foragers and nurses pass it by (quiet by design).
- Roles: keen ants dig more, others less; forage and nurse thresholds unchanged.
- Saves: additive (`spurs`, `keen`); the live nest gets no hardness change to cells already dug.
- Render, director: no new art, no new camera event. Runner, autostart, other modules: none.
- Performance: `hard` is two list reads; `grow_weight` per wall cell per pick gains one call; `plan_spur` runs at most once per `ROOM_CHECK_S` when due.

## Skills and rules the builder must load and keep

- No topic skills exist; keep CLAUDE.md: no em dashes, plain commits with no attribution, light checks only, push `dev` at the end.
- Keep the food, nurse, lifecycle, pantry, warm-room and exit rules of phase 9 and blocks 1 to 4 of phase 10 as they are.
- Deterministic by seed: colony draws go through the colony rng; the hardness stream is its own `random.Random` from the world seed.
- Old saves load: no spurs, keen filled by index, hardness derived.

## Out of scope

- Backfill of long unused passages and spurs (look F1), never a path in use or the queen's or brood chambers: block 6.
- The phase check (three seeded worlds grown to 60 workers, different nests, dug area following the colony): block 7, on CI.
- Deploying to the live farm (after the review).

## Left out on purpose

- Drawing the hard bands: terrain look B is approved and no band look was shown; hardness shows through the shapes. Provisional, in owner review.
- Roots bending tunnels: roots come in phase 11 (shrubs); `hard` can read them then.
- Bending exit shafts and spurs round stones: a spur already stops or steps at stone; exits keep their straight E1 shaft.
- A spur ending in a small chamber: side galleries stay dead-end passages; a chamber there would feed `room_cells` and crowding.
- A seeded rng draw for keen at hatch: it would shift every pinned seed; the index rule (like `liberty`) costs no draw.

## Decisions

- Owner, 2026-12-11 and 2026-12-22 (roadmap): quiet passages, side branches and dead ends; soil layers and stones bend tunnels; galleries near the top, halls deeper (blocks 1 to 4).
- Planner, 2026-12-23, provisional (overnight, `docs/owner-review.md`): bands hidden (hardness only); 3 to 5 bands of 2 to 5 rows, weight divided by up to 5 and dig time up to doubled in a band; tunnels bend up to 4 columns; spurs from 20 born workers, at most 6, 8 to 18 columns, 2 high, 15 percent chance per 30 s room check when no room is needed; 3 keen diggers in 10 with threshold 0.1, the rest at 1.6 times their threshold; the old block 5 split into 5 (this), 6 (backfill) and 7 (phase check).

## Next blocks

- Block 6: old passages and spurs unused for a long time slowly backfilled (look F1: packed spoil a shade off the soil), never a path the colony uses, never the queen's, brood or pantry chambers, never an entrance.
- Block 7: the phase check on CI: three seeded worlds grown to 60 workers, screenshots and dug area per worker as artifacts; lifecycle and soak.

## Next steps

```
/clear
```
```
/model sonnet
```
```
/build docs/plans/phase-10-block-5.md
```
```
pwsh scripts/run-block.ps1 docs/plans/phase-10-block-5.md -OpusEffort medium
```
```
setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-10-block-5.md -NoQuestions -OpusEffort medium > .run-block/phase-10-block-5.log 2>&1 &
```
