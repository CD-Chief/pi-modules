# Phase 9 fix 1: foragers roam the whole surface, and some always go out

## Why

- Goal: the owner asked (2026-12-11) for ants that explore more widely. On the live farm they cluster around the entrance and the nest, and few move beyond that zone. Real foragers keep exploring when food is plentiful, and it makes the farm more interesting to watch.
- Evidence: the live farm on fix 5 (21a343f) at 50 workers, `stats.jsonl` from the last day:
  - The store is usually full: `food` 2.9 to 3.0 of `FOOD_MAX` 3.0. The forage stimulus in `roles.decide` is `1 - food / FOOD_MAX`, so it sits near 0, and old workers turn idle instead (34 idle against 11 foragers in the last line; foragers range from 6 to 34 over the day).
  - The range is 2 cells per worker (`FORAGE_PER_WORKER`), and it shrank from 140 to 100 as the colony fell from 70 to 50 ants. Each trip's reach is 0.5 to 1.2 times that range, so a normal searcher turns back 50 to 120 cells out on a 1200-cell surface. `forage_far` is 0 or 1 all day.
- Measured, the plain search walk (`Ant.update` on the surface of a test world, 150 trips of `SEARCH_S` 120 to 300 s) gets a median of 320 cells from the entrance: 1 trip in 10 stays within 170, 1 in 10 goes past 600, and the farthest went 840. So once the reach limit is gone, the walk spreads ants over the surface with no other change.
- Real ants: a trip's length is set by time and by what the ant meets, not by a fixed radius. Foragers of *Lasius niger* go out whether or not the store is full, at a lower rate (check at a source if this is ever tuned further).
- Alternative: keep the range and raise it (the owner was offered 4 per worker up to 400, or a floor of 150 up to 250). The owner chose the whole surface.
- Risk: more ants above ground and longer trips. The live-save check covers food (intake, hunger deaths), nav ms (the home field grows) and the draw.
- How we will know: tests for no turn-back, the base stimulus, a hungry searcher going home, and an ant at the far edge finding its way home. A headless run on a copy of the live save shows trips spread across the surface, 15 to 25 percent of workers above ground on average, and no hunger deaths.

## Goal

A searcher has no reach limit: its trip ends when its timer runs out, when it finds food, or when it is hungry with an empty crop. How far it gets is down to its walk, and scouts walk 2 to 3 times as long. Old workers forage at a base level even when the store is full, so there is steady traffic outside.

## Done when

- Trips:
  - `new_trip` keeps its side rule. It draws only the timer: `uniform(*SEARCH_S)`, and with chance `SCOUT_P` a scout's `uniform(*SEARCH_S) * uniform(*SCOUT_TIME)` (`SCOUT_TIME = (2.0, 3.0)`, replacing `SCOUT_REACH`). It counts `col.scouts` as today, and sets `a.reach = 0.0`.
  - `search` has no turn-back and no backstop. It runs `Ant.update` and keeps `a.reach = max(a.reach, abs(a.x - cx))`, the farthest point of this trip (for stats). The shaft rule, food touch, trail check and timer stay as they are.
  - `_lost` (off a trail) no longer sets the reach.
  - `REACH_F`, `TURN_BACK_P` and `REACH_SLACK` are removed from `config.py`.
- Hungry searcher: a searcher or trail follower with `hunger >= EAT_AT` and `crop <= 0` that is not carrying ends its trip (`go_home`), so far trips never starve an ant. Test.
- Out field: `out_field(col, side)` takes its sources from the whole surface outside `nest.keep` on that side (all x on the side, not within the range). The key becomes `("out", side)`, so there are 3 fields, and they no longer change with the colony size.
- Home from anywhere: `NAV_MAX_DIST` is raised to `GRID_W + GRID_H` (1560), with the comment updated, so the home and chamber fields reach the far edges of the world from the deepest room. Test: on a test world, an ant set down 1 cell from the far edge of the surface (whichever edge is farther from the entrance) with task `home` reaches the chamber within a bounded time.
- Base stimulus: `roles.decide` gives `forage = max(FORAGE_BASE, 1 - food / FOOD_MAX)` while the nest is open, and 0 as today while sheltering. `FORAGE_BASE` starts at 0.25 (a config value with a comment). Tests in `tests/test_roles.py`: with `food == FOOD_MAX` the stimulus is `FORAGE_BASE`; with low food it is unchanged; while sheltering it is 0.
- Kept: `forage_range(col)` and its config stay for dumpers (the `dump` branch), the `forage_range` stat and `forage_far` (searchers above ground past it). Side per worker, scouts as a stat, trails, rain wash, shelter and the rain plug are unchanged.
- Stats: `out_n`, the workers above ground now, in the colony stats and passed through `stats()` in `modules/antfarm/__init__.py`, with an assert in `tests/test_modules.py` (and `tests/test_colony.py` if it lists stat keys). `reach_max` keeps its meaning (the farthest worker this minute).
- Save: no new keys. `reach` stays a saved ant field (now the farthest point of the trip); the load default stays. The `tests/test_state.py` line that expects a loaded searcher's reach to equal `forage_range` keeps passing, or is changed with its intent kept (a fix 5 save loads and runs).
- Headless check on a copy of the live save in the scratchpad. Copy `/home/pi/farm-data/antfarm/save.json` fresh; never write to `/home/pi/farm-data`. Run 2592 sim s (3 colony days) at dt 0.1 on ec7ca0a (phase 9 block 1, reviewed) and on the new code. Record in one decisions row:
  - workers, hunger deaths, mean hunger
  - `food_in_d`, `food_use_d`, `food_need_d`, `food_over`, food items on the surface (mean and at the end)
  - mean and peak share of workers above ground (sampled each sim minute)
  - the farthest point of each finished trip (`a.reach` when a trip ends): median, 90th percentile and maximum; and the share of trips past 300 cells
  - loads taken, scouts
  - nav ms and builds, tick mean and max
- Expected: the mean share of workers above ground is 15 to 25 percent, the median trip is past 150 cells, some trips pass 500, there are no hunger deaths, and intake is at least ec7ca0a's (or the store stays at or above 2.5).
- If the share above ground is outside 15 to 25 percent, change `FORAGE_BASE` once (0.15 or 0.35) and record both runs. If it is still off, or hunger deaths appear, say so in status and stop for the owner.
- Perf: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain`, before and after, with the numbers in the decisions row.
- Light checks pass on each step's test files, and the full suite passes on CI after the push.

## Steps

1. Trips with no reach limit (`modules/antfarm/config.py`, `modules/antfarm/workers.py`, `tests/test_forage.py`).
   - Config: remove `REACH_F`, `TURN_BACK_P` and `REACH_SLACK`, and rename `SCOUT_REACH` to `SCOUT_TIME`. Set `NAV_MAX_DIST` as in Done when.
   - `new_trip`, `search`, `_lost`, the hungry rule (in `search` and `_run_trail`) and `out_field` as in Done when.
   - Tests:
     - `test_reach_draws` becomes `test_trip_draws`: timers within `SEARCH_S`, scouts within `SEARCH_S * SCOUT_TIME`, and a scout share of 3 to 8 percent over 2000 draws.
     - `test_search_turns_back_at_wide_range` and `test_turn_back_spread` are replaced by `test_search_no_turn_back`: a searcher 400 cells out keeps walking, and its heading is never forced toward the entrance over 60 sim s.
     - The `run` bound in `test_forage.py` (line 33) becomes the world width.
     - New tests: `test_hungry_searcher_goes_home`, and the far-edge `test_home_from_far_edge`.
     - `test_forage_range_steps` stays.
   - Check: `timeout 300 python3 -m pytest -q tests/test_forage.py tests/test_trails.py`, then pyflakes on `modules/antfarm tests/test_forage.py`.

2. Base forage stimulus (`modules/antfarm/config.py`, `modules/antfarm/roles.py`, `tests/test_roles.py`).
   - `FORAGE_BASE` and the rule as in Done when.
   - Tests as in Done when.
   - Check: `timeout 300 python3 -m pytest -q tests/test_roles.py tests/test_shelter.py`, then pyflakes on `modules/antfarm`.

3. Stat and save (`modules/antfarm/colony.py`, `modules/antfarm/__init__.py`, `modules/antfarm/state.py` only if needed, `tests/test_modules.py`, `tests/test_state.py`).
   - `out_n` as in Done when. Check the load path for `reach` (`state.py` around line 240).
   - Check: `timeout 300 python3 -m pytest -q tests/test_modules.py tests/test_state.py`, then pyflakes on `modules/antfarm`.

4. Live-save check, perf, docs (`docs/decisions.md`, `docs/status.md`).
   - Run the headless check and perf as in Done when, and write one decisions row with the numbers.
   - Status: the fix and its numbers. Note that the live farm needs phase 9 block 1 and this fix deployed after review (`docs/live-farm.md`, "Update it").
   - Check: pyflakes on `modules/antfarm`. Then push `dev`. CI runs the full suite (`test_midden`, `test_shelter`, `test_trails`, `test_hunger` and `test_rest_spread` included).

## Data model

No new save keys. The ant field `reach` changes meaning, from the drawn limit to the farthest point this trip; it is still a float with default 0.0 and stays in `NOT_COORD["ant"]`. Save format stays 1.

New config: `FORAGE_BASE` and `SCOUT_TIME`. Removed: `REACH_F`, `TURN_BACK_P`, `REACH_SLACK` and `SCOUT_REACH`. Changed: `NAV_MAX_DIST`. New stat: `out_n`.

## Effects on other areas

- Runner, autostart, other modules: none.
- CPU:
  - The out fields drop from 2 per range step to 3 in all, so fewer rebuilds.
  - Home and chamber fields reach further (`NAV_MAX_DIST`). The BFS visits only walkable cells, so the cost grows with the surface walked, not with the whole grid.
  - More ants above ground means more ants to draw when the view is on the surface.
  - The live-save check records nav ms, and perf records draw time.
- Food: the base stimulus sends ants out when the store is full. Loads past the cap count as `food_over`, as today. Food items on the surface may thin out, and the check records them.
- Camera: ants far from the nest may get close-ups; the director is unchanged.
- Phase 9 block 1 (crops, sharing): a far forager carries its crop home and shares on the way, as today.

## Skills and rules the builder must load and keep

- `CLAUDE.md`: work on the dev branch, light checks only, plain commits with no attribution, no em dashes.
- Ground rules in `docs/roadmap.md`: ants sense only what is near them (nothing steers an ant toward food it cannot touch), and CPU stays low.
- Waiting for a test run: never `until ! pgrep -f "<pattern>"`. Run tests in the foreground with `timeout`, or wait on a PID.

## Out of scope

- A bigger nest, more passages and less crowding (phase 10).
- Brood sorted by stage, and the queen walking (phase 9 block 2).
- Food spawning, `FOOD_MAX` and the dumpers' range.
- A day and night rhythm for foraging.

## Left out on purpose

- A wider range by worker count: the owner chose the whole surface.
- Extra pull in one direction for searchers: the plain walk already spreads trips to a median of 320 cells.
- Removing the `reach` save key: it is reused for the trip's farthest point, so no save change is needed.

## Decisions

- Foragers can roam the whole surface. There is no colony range for searchers, and a trip ends by its timer (owner, 2026-12-11, chosen over a wider range or a modest one).
- Steady traffic: old workers forage at a base level even with a full store, aiming at 15 to 25 percent of workers above ground (owner, 2026-12-11).
- A hungry searcher with an empty crop goes home (planner, so long trips cannot starve ants).
- Named `phase-9-fix-1`, before phase 9 block 2 (owner, 2026-12-11).

## Next steps

No blocking findings (round 2). Trip length short of the plan waits for the owner. Next: plan phase 9 block 2.

```
/clear
```
```
/model opus
```
```
/plan-next phase 9
```
```
pwsh scripts/run-block.ps1 -Phase "phase 9" -MaxBlocks 1 -OpusEffort medium
```
```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 9" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-9.log 2>&1 &
```
