# Phase 10 block 3: pantry chamber

## Why

- Goal: the owner's pantry rule of phase 10 (`docs/roadmap.md`, owner 2026-12-10 and 22): a food store chamber dug as the colony grows; the store heap moves there from the founding chamber and shows as one heap mid-floor of seeds, prey bits and honeydew drops whose size follows the store (look P1, `docs/design/phase-10.png`, approved 2026-12-22).
- Evidence in the code: the store is one number (`col.food`) tied to the founding chamber: foragers unload at `chamber_field(col)` (`workers.py` about 871), nurses fill their crops there (`_fill`, about 340), and `food.store_layout(nest, n)` draws up to `STORE_PELLETS` (12) pellets in rows from the founding floor's near end (`pile_floor(nest, 0)`, `chamber_top(nest, 0)`). Nothing plans a room for food; `room_check` plans by crowding only.
- Source check (2026-12-23, recorded in the roadmap): Lasius niger keeps food mostly in crops and has no pantry; seed stores belong to harvester ants. The owner chose the pantry knowing this.
- Split: the old block 3 (pantry plus up to 3 entrances) is too large for one session: extra entrances touch the shelter plug, forage sides and reach (`entrance_x`), spoil drops, food spawn keep columns and the trail mask. Block 3 is the pantry; entrances become block 4.
- Alternative: mark an existing finished room as the pantry, digging nothing. Rejected: the owner asked for a chamber dug as the colony grows; a planned grown room reuses block 1's digging with one new shape.
- Risk: the store a longer walk from the nurses and the larvae (hunger, larval deaths); a pantry that is never finished (store stays in the founding chamber, no harm); the live nest at `ROOM_MAX`. Guarded by: the pantry planned near the entrance (shortest path), one room over `ROOM_MAX` allowed for it, and the live-save check.
- How we will know: unit tests per step; the live-save check (hunger, larval deaths, store, where it lies); perf flat.

## Goal

From `PANTRY_N` born workers, the next room planned is the pantry: a small flat grown room (`shape` "pantry") on the valid candidate with the shortest path. Once it is finished, the store lives there: foragers unload on its floor and nurses fill their crops there, and the heap is drawn as one pyramid mid-floor (look P1) of up to `PANTRY_PELLETS` pellets in seed, drop and prey colours. Before the pantry is finished everything stays as today.

## Done when

- `col.pantry()` returns the index of the first finished room with `shape == "pantry"`, else 0; with no pantry every old test passes unchanged.
- A colony with `PANTRY_N` born workers, an open nest, no room being dug and no pantry plans a pantry site (even under `ROOM_FILL`, and even with `ROOM_MAX` rooms; at most one pantry per nest); with fewer workers it does not.
- The pantry site: tunnel and seed blob as any grown room, `half` `PANTRY_HALF`, `target` `int(0.9 * pi * hw * hh)`, the valid candidate with the smallest `path` (ties by the rng order).
- The pantry is never home, never the warm room, never a pupa room (`pupa_target`), never picked to rest in (`pick_room`); it counts in `room_cells` like any dug room.
- With a finished pantry, a forager's food unload and a nurse's `_fill` happen at the pantry floor (`store_field(col)`); `col.food` books are unchanged (same amounts, only the place).
- `food.store_layout(nest, n, i)` with `i` the pantry gives a heap centred on the pantry floor's middle, bottom row widest, each row 2 px higher and one pellet narrower, kinds from `PANTRY_PATTERN` (S seed, H drop, P prey bit), never above the chamber top nor past the floor's run; `i` 0 gives today's layout (old tests unchanged). `store_count` scales to `PANTRY_PELLETS` when the pantry is finished.
- The renderer redraws the heap when the store count or the pantry index changes.
- Saves load: a room with `shape` "pantry" round-trips (shape is already saved); an old save has no pantry.
- pyflakes clean; step test files pass; CI green after the push; tick ms within 10 percent on `tools/perf.py`; live-save check passes (below).

## Steps

One commit each. Checks per step: `python3 -m pyflakes modules/antfarm tests/<the step's test files>` and `timeout 300 python3 -m pytest -q <the step's test files>`. Wider batches run on CI after the push. A new stat key may break the key-set tests in `tests/test_colony.py` and `tests/test_modules.py`; update those sets in the same step and run those two files.

1. **Pantry planned and dug.** Files: `modules/antfarm/config.py`, `modules/antfarm/rooms.py`, `modules/antfarm/colony.py`, `modules/antfarm/workers.py` (`pick_room`), new `tests/test_pantry.py`.
   - Config: `PANTRY_N` 15 (born workers), `PANTRY_HALF` (12, 3.0).
   - `rooms._grown(..., small, pantry=False)`: with `pantry`, `half` `PANTRY_HALF`, `target` `int(0.9 * pi * hw * hh)` (about 101), `shape` "pantry" (not "gallery" or "hall"). `candidate(..., pantry=False)` and `candidates(...)` pass it through. `plan_room(world, nest, rng, small=False, pantry=False)`: with `pantry`, return the valid candidate with the smallest `path` (first in candidate order on a tie), else as today.
   - `Colony.pantry()`: the first finished room index with `shape == "pantry"`, else 0. `Colony.pantry_due()`: nest open, no pantry room in `nest.rooms` at all (finished or not), born workers (`role != "test"`) at least `PANTRY_N`.
   - `room_check`: after the finish logic and the "work or growing" return, if `pantry_due()`, plan with `pantry=True` and skip the `ROOM_MAX` and `ROOM_FILL` tests for it (a failed plan counts `room_fails` and is tried at the next check); otherwise as today (`ROOM_MAX` counts the pantry too).
   - Exclusions: `pupa_target` leaves out the pantry; `warm_room` and `home_check` already need "gallery" or "hall" (check, add a test); `pick_room` picks from `[0] + finished` minus the pantry.
   - Tests: below `PANTRY_N` no pantry planned; at `PANTRY_N` a site with shape "pantry" and the smallest path of the valid candidates; planned under `ROOM_FILL` and at `ROOM_MAX`; only one per nest; after its cells are dug and `grow_finish` runs, `pantry()` names it; not returned by `pupa_target`, `warm_room`, `pick_room` (seeded loop), never a home target.

2. **The store follows the pantry.** Files: `modules/antfarm/workers.py`, tests in `tests/test_pantry.py` and `tests/test_store.py`.
   - `store_field(col)`: `room_field(col, col.pantry())` (that is `chamber_field` when the pantry is 0). Use it in the forager unload branch (`task == "home"` with food, about line 871, including the prey-to-larvae decision made on arrival) and in `_fill`. Leave `chamber_field` for the founding chamber as a place (sealed-nest refuse corner and the rest).
   - The comment "Food goes to the founding chamber first" becomes "to the store".
   - Eating stays where the ant rests (`_run_eat`, abstract store); prey carriers still feed at the larva's pile; husks stay at home.
   - Tests: with a finished pantry, a forager carrying a crop unloads only on the pantry floor (`col.food` rises there, not on the founding floor) and the amounts match the old path; a nurse fills at the pantry floor; with no pantry both happen in the founding chamber (existing tests in `tests/test_forage.py` and `tests/test_store.py` pass unchanged).

3. **The heap in the pantry (look P1).** Files: `modules/antfarm/config.py`, `modules/antfarm/food.py`, `modules/antfarm/sprites.py` (`store_sprite`), `modules/antfarm/render.py`, tests in `tests/test_food.py` and `tests/test_render.py`.
   - Config: `PANTRY_PELLETS` 28, `PANTRY_ROWS` (7, 6, 5, 4, 3, 2, 1), `PANTRY_PATTERN` (28 letters of S, H and P, about half seeds, a quarter drops, a quarter prey bits, mixed so neighbours differ, for example "SHSPSSHPSHSSPHSPSHSSPHSSHPSS").
   - `store_count(food, cap=C.STORE_PELLETS)`: same rule with `cap`. `store_layout(nest, n, i=0)`: `i` 0 the old code, untouched. `i` a room: the floor run is the floor cells of the room whose row equals the row of the floor cell nearest the floor's mean x and that join it without a gap; the centre is that run's middle; row `r` holds `PANTRY_ROWS[r]` pellets at `STORE_STEP` px apart centred on the centre, bottom at `2 * y + 2`, each row `STORE_H` px higher; a pellet past the run's ends is dropped, a row above `2 * chamber_top(nest, i)` stops the heap; bottom row first, kinds from `PANTRY_PATTERN`.
   - `STORE_W["P"]`: the prey sprite's width in px; `store_sprite("P")` returns the prey bit sprite (`prey_sprite`), so no new art.
   - Render: the store key is `(store_count(col.food, cap), col.pantry(), self.light)` with `cap` `PANTRY_PELLETS` when the pantry is non-zero; `drawn_store` keeps the same pair so the heap redraws when the pantry is finished. A helper `food.store_view(col)` returning `(n, i)` keeps render and tests on one rule.
   - Tests: `store_layout(nest, n, i)` for a fixture pantry: every pellet inside the room's box and above no solid cell of the floor run, the bottom row centred within 2 px of the run's middle, row widths non-increasing, count `min(n, fits)`, `n` 0 gives nothing; P pellets present at 28; the founding layout unchanged (existing tests); render redraws the heap when a pantry is finished with the same food (key changes).

4. **Stats.** Files: `modules/antfarm/colony.py`, `modules/antfarm/__init__.py` (if the stats row is copied there), tests in `tests/test_colony.py`, `tests/test_modules.py`, `tests/test_state.py`.
   - Stats `pantry` (index, 0 none) and `pantry_cells` (open chamber cells of the pantry, 0 none).
   - No new save keys: `shape` is already saved (`NOT_COORD["room"]`); add a round-trip test of a nest with a finished pantry and one with a pantry being grown (it finishes after load).

5. **Checks, docs.** No new code unless a check fails.
   - Live-save check (balance: the store walk changes feeding): copy `/home/pi/farm-data/antfarm/save.json` into a scratch dir under the scratchpad, never writing to `/home/pi/farm-data`; run 2592 sim s at dt 0.1 headless on db851f3 and on the new code (same seed). If the copy has fewer than `PANTRY_N` born workers or the pantry does not finish within the run, say so and run 5184 sim s; if it still does not finish, add a fixture run (a test colony with a finished pantry) instead. Record in one decisions row: when the pantry was planned and finished, its cells and path, nurses mean, mean hunger, larval deaths (`dead_larvae`), hunger deaths, store, `food_in_d`, finds. Pass: no hunger deaths added, `dead_larvae` no worse than db851f3 within noise, mean hunger no worse within noise.
   - Perf: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain` before and after; record tick ms.
   - Screenshot at zoom 2 or 3 of the pantry heap from the live-save copy after the run into `.screenshots/phase-10-block-3/` (`--persist --ticks 0 --camera Z,X,Y` on the scratch data dir), if the pantry finished; compare with look P1.
   - Decisions rows (the provisional values, the check numbers), status, Next steps; push `dev`; note the CI push run id in status.

## Live-save check

Yes (step 5): the store moves, so nurse fills and forager unloads walk elsewhere; feeding and hunger may change.

## Data model

None saved new. A room dict may carry `shape` "pantry" (the key exists since block 1; a new value). Stats (not saved): `pantry`, `pantry_cells`. Config: `PANTRY_N` 15, `PANTRY_HALF` (12, 3.0), `PANTRY_PELLETS` 28, `PANTRY_ROWS`, `PANTRY_PATTERN`.

## Effects on other areas

- Navigation: one more room field in use (the pantry's floor), cached by key as today; the founding chamber field stays.
- Render: the heap draws from the pantry when finished; up to 28 small blits, cached by key as today.
- Director, runner, autostart, other modules: none.
- Performance: `pantry()` scans the rooms (at most 11) when called; call it once per unload or fill, not per tick per ant if avoidable (cache on the rooms count and done flags if a profile shows it).

## Skills and rules the builder must load and keep

- No topic skills exist; keep CLAUDE.md: no em dashes, plain commits with no attribution, light checks only, push `dev` at the end.
- Keep the food, nurse and lifecycle rules of phase 9 and blocks 1 and 2 of phase 10 as they are; keep phase 9 block 3's pupa room rule.
- Deterministic by seed: every random draw goes through the colony rng.
- Old saves load unchanged: no pantry means today's behaviour exactly.

## Out of scope

- More entrances with spoil cones (look E1): block 4.
- Side galleries, dead ends, quiet passages, backfill (look F1), soil bands and stones bending tunnels, keen diggers, the three-worlds-to-60-workers check: block 5.
- Deploying to the live farm (after the review).

## Left out on purpose

- Carrying the old heap from the founding chamber to the pantry: the store is one number, so the heap simply appears in the pantry when it is finished; carrying pellets would need a store split for no change in the books.
- Food items as real objects on the pantry floor: the heap is drawn from `col.food`, as the founding heap is today.
- Eating at the pantry: ants eat where they rest (the store is abstract today); sending every meal to one small room would crowd it.
- A new HTML demo: look P1 is approved (`docs/design/phase-10.png`); the heap reuses the seed, drop and prey sprites.
- Pantry depth or position rules beyond the shortest path: the shortest walk from the entrance is what foragers need; position varies by world through the candidates.

## Decisions

- Owner, 2026-12-10 and 2026-12-22: a pantry chamber dug as the colony grows, the store heap moves there, one heap mid-floor whose size follows the store (look P1), knowing Lasius niger has no pantry.
- Planner, 2026-12-23: the old block 3 split; the pantry is block 3, entrances block 4, the rest block 5.
- Planner, 2026-12-23, provisional (overnight, `docs/owner-review.md`): the pantry at 15 born workers, half size 12 by 3 cells (about 100 cells), on the valid site with the shortest path, allowed one over `ROOM_MAX`; no resting in it; a heap of up to 28 pellets in 7 rows, half seeds, a quarter drops, a quarter prey bits.

## Next blocks

- Block 4: up to 3 entrances where a gallery nears the surface from about 40 workers, each with a small spoil cone on both sides (look E1); the shelter plug, forage sides, spoil drops and food spawn keep columns handle every entrance.
- Block 5: side galleries and dead ends, quiet passages, old tunnels slowly backfilled (look F1), soil bands and stones bending tunnels, keen diggers; the phase check: three seeded worlds grown to 60 workers.

## Next steps

No blocking findings (round 1, `docs/plans/phase-10-block-3-review.md`). Next block:

```
/clear
```
```
/model opus
```
```
/plan-next phase 10
```
```
pwsh scripts/run-block.ps1 -Phase "phase 10" -MaxBlocks 1 -OpusEffort medium
```
```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 10" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-10.log 2>&1 &
```
