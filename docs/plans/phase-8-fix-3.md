# Phase 8 fix 3: food across the whole surface, forage range grows with the colony

## Why

- Goal: the owner asked (2026-12-09, roadmap phase 8) for food along the whole surface at today's spacing, a forage range that grows with the colony, and a new check of the food rate.
- Evidence: in the live farm's stats (3ed613c, 68 workers), 57 of the 68 workers forage and no food is left on the surface (`m_food_items` 0). 168 items have spawned and 6 spoiled. Intake (`food_in_d`) is 0.389 a day and use is 0.400, against a need of 0.464. Spawning (one item per 200 sim s within `FOOD_RANGE` 80, about 4.7 loads of 0.02) supplies at most about 0.41 a day. The colony is capped by supply, not by the ants.
- Supply per surface cell today: about 0.0025 food a day. Need per worker, brood included: about 0.0068 a day. So each worker needs about 2.7 cells of surface, and a forage range of ±R feeds about 0.75 R workers.
- Owner (2026-12-09): grow to about 150 workers. The range grows from 90 up to at most ±200, so the colony settles where need meets the supply within ±200.
- Alternative: a higher spawn rate near the entrance. Rejected because the owner wants food everywhere at today's spacing, with the ants reaching farther as they grow.
- Risk: CPU. With about 59 items on the surface, the per-ant touch check costs more, the renderer has more food blits, and more workers cost more too. A per-column food index and culling to the view cover the first two; a short perf run at 150 workers checks the third.
- How we will know: tests for the spawn spread, the range steps and the touch index. A headless run on a copy of the live save shows intake above need and food left on the surface. Perf numbers are recorded before and after.

## Goal

Food spawns along the whole surface at today's density. The ants forage over a range that widens with the worker count, from 90 up to 200 cells each side of the entrance. The colony can then grow to about 150 workers.

## Done when

- `food.spawn` picks x over the whole surface (3 to `GRID_W - 4`, outside the keep). The cap and rate keep today's density: `FOOD_ITEMS_MAX` is 59 (8 per 161 cells) and `FOOD_EVERY_S` is 27.0 (200 sim s per 161 cells), both computed in config from `FOOD_REF_SPAN = 161` with comments. Dropped food (tap) is unchanged.
- `workers.forage_range(col)` returns `min(FORAGE_MAX, max(FORAGE_RANGE, FORAGE_PER_WORKER * len(col.workers)))`, rounded down to a multiple of `FORAGE_STEP`. The config values are `FORAGE_RANGE = 90` (the floor, unchanged), `FORAGE_PER_WORKER = 2.0`, `FORAGE_MAX = 200` and `FORAGE_STEP = 10`. Every use of `C.FORAGE_RANGE` in `workers.py` (out field, trail, search, dump) uses it instead.
- `out_field` is keyed `("out", r)`, so a change of range builds a new field. At most 12 keys exist (90 to 200 in steps of 10), and `NAV_CACHE` (24) evicts the old ones.
- `food.touching` looks up only the item lists of columns x-1 to x+1, from an index `{x: [items]}` on the colony. `spawn`, `drop`, `take`, spoiling in `step`, `lift` and loading a save keep the index in step with `col.foods`. The index is never saved. A test checks the index against a linear scan after a random run of spawns, takes, spoils and drops.
- The renderer builds food blits only for items inside the drawn view, plus a small margin. Check `_build_blits` first; if it already culls, leave it.
- Stat `forage_range` is added to the colony stats and passed through the module's `stats()` in `modules/antfarm/__init__.py` (it lists the keys it passes; fix 2's `rest_stack` was missed there), with an assert in `tests/test_modules.py`.
- Tests:
  - Over 2000 spawns with a fixed seed, items land on both sides of the entrance beyond ±300.
  - `forage_range` is 90 at 10 workers, 120 at 60 workers and 200 at 150 workers.
  - A searching forager at range 200 turns back past 200, not at 90.
  - The tests that use `C.FORAGE_RANGE` (`test_trails`, `test_forage`, `test_midden`, `test_shelter`) use `forage_range(col)`, or they set up a colony whose range is the floor. Keep their intent and say which in the commit.
- Headless check on a copy of the live save in the scratchpad (never write `/home/pi/farm-data`). Load it as in fix 1's check and run 3 colony days (2592 sim s) on today's code and on the new code. Record workers, `food_in_d`, `food_use_d`, `food_need_d`, food items on the surface, foragers and `forage_range` in a decisions row. Expected: intake above need, and food items above 0.
- Perf: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain`, before and after, numbers in the decisions row. Also run headless for a short time with `--test-workers 150` and record tick ms from its stats. If tick ms grows by more than 25 percent, say so in status and stop for the owner.
- Light checks pass.

## Steps

1. Food over the whole surface, and the touch index (`modules/antfarm/config.py`, `modules/antfarm/food.py`, `modules/antfarm/colony.py` and `modules/antfarm/state.py` where foods are set or loaded, `tests/test_food.py`).
   - Config: `FOOD_REF_SPAN = 161` (today's 2 x 80 + 1), `FOOD_SPAN = GRID_W - 7`, `FOOD_ITEMS_MAX = 8 * FOOD_SPAN // FOOD_REF_SPAN`, `FOOD_EVERY_S = 200.0 * FOOD_REF_SPAN / FOOD_SPAN`. Remove `FOOD_RANGE` if nothing else reads it; otherwise keep it with a comment.
   - `spawn`: lo 3, hi `GRID_W - 4`. The tries stay at `FOOD_TRIES`.
   - Index: `FD.reindex(col)` rebuilds `col.food_at`. Call it where `col.foods` is replaced (spoiling, load). `spawn`, `drop` and `take` add or remove one item, and `lift` reindexes when it moves an item. `touching` reads the index.
   - Tests: the spawn spread, the index against a linear scan, and the existing food tests updated for the new range.
   - Check: `python3 -m pytest -q tests/test_food.py tests/test_spoil.py tests/test_store.py tests/test_forage.py tests/test_state.py tests/test_migrate.py`, then pyflakes on `modules/antfarm tests/test_food.py`.

2. Forage range grows with the colony (`modules/antfarm/config.py`, `modules/antfarm/workers.py`, `modules/antfarm/colony.py` for the stat, tests listed above, `tests/test_forage.py`).
   - Add `forage_range(col)` and the config values above. Key the out field by range. Replace every `C.FORAGE_RANGE` read in `workers.py`.
   - Tests: the range steps, the turn back at the wider range, and the updated tests.
   - Check: `python3 -m pytest -q tests/test_forage.py tests/test_trails.py tests/test_midden.py tests/test_shelter.py tests/test_food.py tests/test_nav.py tests/test_modules.py`, then pyflakes on `modules/antfarm tests`.

3. Draw only the food in view (`modules/antfarm/render.py`, `tests/test_render_view.py`).
   - Cull the food blits to the view. If `_build_blits` already culls, skip this step and say so in the next commit.
   - Check: `python3 -m pytest -q tests/test_render_view.py tests/test_render.py`, then pyflakes on `modules/antfarm`.

4. Live-save check, perf, docs (`docs/decisions.md`, `docs/status.md`).
   - Run the headless check and perf as in Done when, and write one decisions row with the numbers and the cause (supply capped at about 0.41 a day).
   - Status: the fix, the numbers, and that the live farm needs it deployed after review (`docs/live-farm.md`, "Update it").
   - Check: `python3 -m pytest -q tests/test_modules.py tests/test_food.py tests/test_forage.py`, then pyflakes on `modules/antfarm`.

## Data model

Nothing new is saved and the save format stays 1. `col.foods` keeps its item dicts. `col.food_at` is a runtime index only. A migrated 400x240 save shifts food x as today. New stat: `forage_range`. New config: `FOOD_REF_SPAN`, `FOOD_SPAN`, `FORAGE_PER_WORKER`, `FORAGE_MAX`, `FORAGE_STEP`. `FOOD_ITEMS_MAX` and `FOOD_EVERY_S` are now computed.

## Effects on other areas

- Runner, autostart, other modules: none.
- CPU: food spawns about 7 times as often (still rare), and spoiling runs over up to 59 items per tick. The touch check drops to a few dict lookups. Out field rebuilds happen only when the range steps (at most 11 times as the colony grows) or when tunnels change, as today.
- Lifecycle: more food, so the colony grows toward about 150 workers. Nests dig rooms by `ROOM_ANT` as today. Brood and laying gates are unchanged.
- Camera: more food and prey shots may come up across the surface. The director is unchanged.
- Memory: up to 12 out fields in the cache (bounded by `NAV_CACHE`), and the index.

## Skills and rules the builder must load and keep

- `CLAUDE.md`: work on the dev branch, light checks only, plain commits with no attribution, no em dashes.
- Ground rules in `docs/roadmap.md`: ants sense only what is near them (they still find food only by touch and have no knowledge of far items), and CPU stays low.

## Out of scope

- Food sharing mouth to mouth (phase 9).
- Hunger sending ants out: no cap (owner, 2026-12-09).
- Room size by crowding (phase 10).
- The mound-bump turn (fix 4, planned separately; do not touch `docs/plans/phase-8-fix-4.md`).

## Left out on purpose

- Spawning more food near the entrance: the owner wants the same spacing everywhere.
- A range above ±200: the owner capped the colony near 150 until the phase 8 device checks are done. Raising it later is one config value.
- A smooth range: steps of 10 cells keep the out field cache small.

## Decisions

- Grow to about 150 workers: the forage range goes from 90 up to at most ±200 (owner, 2026-12-09, option a of 4).
- 2.0 cells of range per worker, so supply in range runs ahead of need while the colony grows. At the cap, supply in range (about 1.0 a day) meets need near 150 workers (planner).

## Next steps

Review round 1: no blocking findings. Next, build phase 8 fix 4.

```
/clear
```
```
/model sonnet
```
```
/build docs/plans/phase-8-fix-4.md
```
```
pwsh scripts/run-block.ps1 docs/plans/phase-8-fix-4.md -OpusEffort medium
```
```
setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-8-fix-4.md -NoQuestions -OpusEffort medium > .run-block/phase-8-fix-4.log 2>&1 &
```
