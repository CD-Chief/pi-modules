# Phase 9 fix 2: scouts roam far before they take food

## Why

- Goal: the owner wants foragers to explore visibly further. Fix 1 removed the reach limit, but trips still end close to the nest (owner's call on review minor 3, 2026-12-11).
- Evidence, fix 1's live-save check (`docs/decisions.md`, 2026-12-11, `FORAGE_BASE` 0.15):
  - The farthest point of a trip had a median of 99 cells, p90 198 and max 217. None got past 300 cells.
  - 254 of 276 trips ended on a food find. With about 50 items on the surface, food near the nest ends almost every trip.
  - The walk itself can go far (a median of 320 cells in a plain search), so time is not the limit.
- Real ants: a few workers explore far from known food and recruit nestmates with a trail when they find something; most foragers work close to the nest. Ignoring food on the way out is a simplification of "explorers do not exploit nearby food" (check at a source if tuned further).
- Alternative: fewer surface items, or food near the nest running out. Rejected for now: it changes the food balance that phases 5 to 9 tuned, and it makes every forager walk further, not a visible few.
- Risk: fewer loads near the nest (1 in 8 trips no longer takes the nearest food), and a weak trail home from far food. The live-save check covers intake and hunger, and counts trail follows to far food.
- How we will know: tests for a scout passing food before its distance and taking it after, and for the drawn distance against the world edge. The live-save check shows trips past 300 cells, loads from past 300, and intake that keeps the store at or above 2.5.

## Goal

1 trip in 8 is a scout. A scout draws a distance and passes food and trails by until it has gone that far from the entrance. After that it searches as usual: it takes the first food it touches and lays a trail home, which nestmates can follow.

## Done when

- `SCOUT_P` goes from 0.05 to 0.125 (owner, 1 in 8). `SCOUT_TIME` stays at (2.0, 3.0).
- New config value `SCOUT_FAR = (300, 700)`, in cells, with a comment.
- New ant field `a.far` (float, cells; 0.0 means not a scout). In `new_trip`:
  - A scout draws `far = uniform(*SCOUT_FAR)` and caps it at its side's room: `min(far, edge - 20)`, where `edge` is `GRID_W - 1 - cx` for side +1 and `cx` for side -1.
  - If that cap is below `SCOUT_FAR[0] / 2`, the room on that side is too small, and the trip is not a scout trip (`far` stays 0).
  - A trip that is not a scout trip sets `far = 0.0`.
- In `search`, while `a.far > 0 and a.reach < a.far`:
  - The scout does not take food it touches, and does not check trails.
  - The hungry rule (`_hungry_out`), the shaft rule and the timer still apply.
  - Once `a.reach >= a.far`, `a.far` is set to 0, and the rest of the trip is a normal search (it can take food and follow trails).
- Trail strength: a load taken past `SCOUT_FAR[0]` lays its trail home with half-life `PHER_FAR_HALF_S` (new config value, 180 s) instead of `PHER_LAY_HALF_S` (60 s). This keeps a trail from far food strong enough near the entrance for nestmates to sense it. `_lay_trail` picks the half-life from the trip's `a.reach` (at least `SCOUT_FAR[0]`), so no new field is needed.
- Test: a scout carrying from 500 cells away leaves trail at or above `PHER_SENSE` on the surface 20 cells from the entrance when it gets home.
- Stats: `far_loads` (cumulative), the loads taken past `SCOUT_FAR[0]` cells from the entrance by any ant (scouts and followers). It is in the colony stats, passed through `stats()` in `modules/antfarm/__init__.py`, saved (colony, default 0), with asserts in `tests/test_modules.py` and the stat key lists (`tests/test_colony.py`, `tests/test_stats.py` if they list keys).
- Save: `far` joins `ANT_DEFAULTS` (0.0) and `NOT_COORD["ant"]` in `state.py`; `far_loads` joins the colony save (default 0). Both are additive, and save format stays 1. A test loads a fix 1 save (no `far`) and runs.
- Tests in `tests/test_forage.py`:
  - `test_scout_passes_food_until_far`: a scout with `far` 300 placed 50 cells out, food set 10 cells ahead on its path, walks past it, and later takes food past 300.
  - `test_scout_far_capped_by_edge`: with the entrance 100 cells from the left edge, a scout on side -1 is no scout trip, and on side +1 its `far` is within `SCOUT_FAR`.
  - `test_trip_draws`: the scout share is 9 to 16 percent over 2000 draws.
- Headless check on a copy of the live save in the scratchpad: `/home/pi/farm-data.backup-2026-12-11-fix1/antfarm/save.json`; never write to `/home/pi/farm-data`. Run 2592 sim s at dt 0.1 on f058b03 (fix 1, reviewed) and on the new code. Record in one decisions row:
  - workers, hunger deaths, mean hunger
  - store, `food_in_d`, `food_use_d`, `food_over`, surface items (mean and at the end)
  - share above ground (mean and peak)
  - trip farthest point: median, p90, max, and the share past 300
  - scouts, `far_loads`, trail follows, loads home
  - nav ms and builds, tick mean and max
- Expected: some trips past 300 (at least 5 percent), `far_loads` above 0, the store at or above 2.5, no hunger deaths, and nav ms no more than 20 percent above fix 1's on the same run.
- If the store falls below 2.5 or hunger deaths appear, try `SCOUT_P` 0.08 once and record both. If it is still off, say so in status and stop for the owner.
- Perf: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain`, before and after, with the numbers in the decisions row.
- Light checks pass on each step's test files, and the full suite passes on CI after the push.

## Steps

1. Scouts go far first (`modules/antfarm/config.py`, `modules/antfarm/ants.py` slots, `modules/antfarm/workers.py`, `modules/antfarm/state.py`, `tests/test_forage.py`, `tests/test_state.py`).
   - Config: `SCOUT_P`, `SCOUT_FAR`.
   - The slot `far`, its save default and `NOT_COORD`.
   - `new_trip` and `search` as in Done when.
   - Tests as in Done when, plus the fix 1 save load.
   - Check: `timeout 300 python3 -m pytest -q tests/test_forage.py tests/test_state.py`, then pyflakes on `modules/antfarm tests/test_forage.py`.

2. A stronger trail from far food (`modules/antfarm/config.py`, `modules/antfarm/workers.py`, `tests/test_trails.py`).
   - `PHER_FAR_HALF_S` and the choice in `_lay_trail`.
   - The trail test as in Done when.
   - Check: `timeout 300 python3 -m pytest -q tests/test_trails.py`, then pyflakes on `modules/antfarm`.

3. Stat (`modules/antfarm/colony.py`, `modules/antfarm/workers.py`, `modules/antfarm/state.py`, `modules/antfarm/__init__.py`, `tests/test_modules.py`).
   - `far_loads` counted where a load is taken (search and trail), saved, and passed through.
   - Check: `timeout 300 python3 -m pytest -q tests/test_modules.py tests/test_state.py`, then pyflakes on `modules/antfarm`.

4. Live-save check, perf, docs (`docs/decisions.md`, `docs/status.md`).
   - Run the headless check and perf as in Done when, and write one decisions row with the numbers.
   - Status: the fix and its numbers. The live farm runs f058b03 (fix 1, deployed 2026-12-11), and this fix is deployed after review.
   - Check: pyflakes on `modules/antfarm`. Then push `dev`. CI runs the full suite.

## Data model

- Per worker, saved and additive: `far` (float, cells, default 0.0, in `NOT_COORD["ant"]`).
- Colony, saved and additive: `far_loads` (int, default 0).
- Save format stays 1.
- New config: `SCOUT_FAR`, `PHER_FAR_HALF_S`. Changed: `SCOUT_P` 0.125.
- New stat: `far_loads`.

## Effects on other areas

- Runner, autostart, other modules: none.
- CPU: one comparison per searcher per tick. No new nav fields; home fields already reach the edges (fix 1). The trail grid gets longer trails, which costs the same numpy step.
- Food: fewer near loads per scout trip, and far loads with a trail. The check decides whether intake holds.
- Camera: far scouts may get close-ups, and far trails show.
- Shelter: unchanged. Scouts are sent home like other foragers.

## Skills and rules the builder must load and keep

- `CLAUDE.md`: work on the dev branch, light checks only, plain commits with no attribution, no em dashes.
- Ground rules in `docs/roadmap.md`: ants sense only what is near them. A scout finds far food only by touching it, and nothing steers it toward an item.
- Waiting for a test run: never `until ! pgrep -f "<pattern>"`. Run tests in the foreground with `timeout`, or wait on a PID.

## Out of scope

- Food spawning, surface item counts, food running out near the nest.
- Scouts leading nestmates in person (tandem running is not a *Lasius* trait).
- Phase 9 block 2 (nurses, larvae, the queen, brood piles, the growth ramp).

## Left out on purpose

- A scout heading held straight: the plain walk already reaches a median of 320 cells.
- Scouts that skip food for the whole trip: after its distance, a scout should bring food back and recruit.
- A separate `scout` flag: `far > 0` marks the outward part of a scout trip.

## Decisions

- Scouts roam on: a scout ignores food until it is far out, then takes food and lays a trail home (owner, 2026-12-11, picked over fewer surface items).
- 1 trip in 8 is a scout (owner, 2026-12-11, chosen over 1 in 20 and 1 in 4).
- Scout distance 300 to 700 cells, capped by the room on its side, and a slower trail fade for far loads (planner).
- Fix 1 deployed to the live farm as f058b03 (owner, 2026-12-11).

## Next steps

No blocking findings (round 2, CI run 48750643985 green). Fix 2 goes to the live farm after this review (`docs/live-farm.md`). Next: plan phase 9 block 2.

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
