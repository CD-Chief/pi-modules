# Phase 8 fix 5: foragers wander, scouts reach far food, rain washes trails

## Why

- Goal: the owner asked (2026-12-09) for a forage range that varies by chance instead of a hard wall ("ants wander sometimes"), after seeing the live farm on fix 3 (0c0c357).
- Evidence, live save 22:28 (74 workers, range 140, entrance x 442):
  - All 13 food items on the surface lie 194 to 745 cells from the entrance, so every one is past the range. Fix 3 spreads food over the whole 1200-cell surface, but the colony searches only 280 cells of it.
  - Of the 40 workers above ground, 15 stand between 116 and 141 cells out: they pile up against the wall at ±140.
  - 35 of those 40 are right of the entrance. A searcher's heading is set by the side where it leaves `nest.keep` (`workers.py`, task `out`), and the out field's nearest source is on the right, so nearly all ants go right.
  - 16 of the 56 searchers are back inside the entrance shaft, 0 to 42 rows down. `search` is a random walk that can step back down the hole, and it keeps "searching" there until its timer (120 to 300 s) runs out. Dumpers already walk out again in that case; searchers do not.
- Real ants: each foraging trip goes its own distance, most short and a few long. A few scouts range far and recruit nestmates with a trail. Individual foragers keep a favourite direction (site fidelity). Rain dissolves trails, so after a storm the colony has to find its food again.
- Alternative: raise `FORAGE_MAX` or the cells per worker. Rejected: it moves the wall but keeps it, and keeps the pile-up.
- Risk: longer trips mean fewer loads per forager per hour, and the colony starves if scouts find too little. Checked on a copy of the live save against fix 3's numbers. CPU: one more float per ant and a few comparisons; the out field keeps one size per range step.
- How we will know: tests for the reach draw, the soft turn-back, scouts past the range, a searcher in the shaft walking out, sides, and rain fading. A headless run on a copy of the live save shows foragers past the range, food taken past it, and intake at least fix 3's.

## Goal

Each foraging trip draws its own reach around the colony's range. Ants turn back softly past it, and about 1 in 20 trips is a scout reaching 2 to 3 times as far. Trail followers are no longer cut off at the colony range. Each ant favours one side of the entrance. Searchers that wander back down the shaft walk out again. Rain washes trails away faster.

## Done when

- `forage_range(col)` stays as built in fix 3 and is the colony's typical range. It still keys the out field and the stat.
- Reach per trip: when a searcher starts (task `out` reaches the surface outside `keep` with no trip running), it draws `a.reach`:
  - With chance `SCOUT_P` (0.05): `forage_range(col) * uniform(*SCOUT_REACH)`, `SCOUT_REACH = (2.0, 3.0)`.
  - Otherwise: `forage_range(col) * uniform(*REACH_F)`, `REACH_F = (0.5, 1.2)`.
  - The search timer is `uniform(*SEARCH_S) * max(1.0, a.reach / forage_range(col))`, so a scout has time to get there and back.
- Soft turn-back: while searching and `abs(a.x - cx) > a.reach`, each tick turns the ant toward the entrance with chance `TURN_BACK_P * dt` (`TURN_BACK_P` 0.5 per sim s; at about 4 cells per s an ant overshoots by a few cells on average, not a fixed cell). A turned ant random-walks as usual. Past `a.reach + REACH_SLACK` (20 cells) the fix 3 rule applies as a backstop: flip the heading and seek the out field. A test checks that over many trips the turn-back points spread over more than 10 distinct cells.
- Scouts: a scout past `forage_range(col)` that touches food takes it and walks home, laying trail as today, so nestmates can follow it out.
- Trail followers: `_run_trail` no longer calls `_lost` at `forage_range(col)`. They follow the trail as far as it goes, and still drift off by `liberty` and give up when their timer ends. A follower's `a.reach` becomes its distance from the entrance when it leaves the trail, so it does not snap back once it is searching again.
- Dumpers keep the colony range (`dump` branch unchanged).
- Side: each worker has `a.side`, +1 or -1. A new worker gets it from `self.born` like `liberty` (alternating, so the colony splits evenly). On each new trip it keeps its side with chance `SIDE_KEEP` (0.8), else switches. When the search starts, the heading is set from `a.side`, not from where it left `keep`; an ant that came out on the other side walks back over the mound. A test: 200 trips split between 35 and 65 percent per side.
- Shaft: a searcher that is not above ground (and not carrying) goes back to task `out`, keeping its timer and reach. Task `out` draws a new reach and timer only when no trip is running (`a.timer <= 0`); `_start_forage` sets `a.timer = 0` before `out`. A test: a searcher placed 10 rows down the shaft reaches the surface without its timer being reset.
- Rain: `Trails.step(dt, rain=0.0)` fades with half-life `PHER_HALF_S / (1 + PHER_RAIN_WASH * rain)`, `PHER_RAIN_WASH = 4.0` (5 times as fast at full rain). `colony.py` passes `self.wx["rain"]` (eased, 0 to 1; 0 if no weather). The empty-grid early return stays. A test: after 600 sim s, a trail under rain 1.0 holds less than half of the same trail with no rain.
- Save: `reach` (float, default 0.0) and `side` (int, default 0) join `ANT_DEFAULTS` and `NOT_COORD["ant"]` in `state.py`. A loaded ant with `side` 0 gets one from its index (as for new workers). A loaded searcher with `reach` 0 gets `forage_range(col)`. Save format stays 1. A test loads a fix 3 save (no `reach`, no `side`) and runs.
- Stats: `scouts` (scout trips started, cumulative), `reach_max` (largest distance from the entrance of any worker above ground this minute) and `forage_far` (searchers above ground past `forage_range(col)` now), in the colony stats and passed through `stats()` in `modules/antfarm/__init__.py`, with asserts in `tests/test_modules.py`.
- Headless check on a copy of the live save in the scratchpad (never write `/home/pi/farm-data`; use `/home/pi/farm-data.backup-2026-12-09-fix3` or a fresh copy of `save.json`). 3 colony days (2592 sim s) on 0c0c357 (fix 3) and on the new code. Record workers, `food_in_d`, `food_use_d`, `food_need_d`, food items on the surface, foragers, `forage_range`, `scouts`, `forage_far`, food taken past the range, searchers underground at the end, and the left and right split of foragers above ground, in a decisions row. Expected: intake at least fix 3's, food taken past the range above 0, the split within 35 to 65 percent, and searchers underground well under fix 3's.
- If intake drops below fix 3's, try `REACH_F = (0.6, 1.1)` once and record both; if it is still lower, say so in status and stop for the owner.
- Perf: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain`, before and after, numbers in the decisions row.
- Fix 4's two review minors are fixed (step 5).
- Light checks pass on each step's test files; the full suite passes on CI after the push.

## Steps

1. Reach, soft turn-back and side (`modules/antfarm/config.py`, `modules/antfarm/ants.py` slots, `modules/antfarm/workers.py`, `modules/antfarm/colony.py` where workers hatch, `modules/antfarm/state.py`, `tests/test_forage.py`).
   - Config: `SCOUT_P`, `SCOUT_REACH`, `REACH_F`, `TURN_BACK_P`, `REACH_SLACK`, `SIDE_KEEP`, with comments.
   - Slots `reach` and `side` on `Ant`, defaults and `NOT_COORD` in `state.py`, `side` set at hatch and on load.
   - `out`: draw the trip only when `a.timer <= 0`; `_start_forage` sets `a.timer = 0`. The search heading comes from `a.side`.
   - `search`: soft turn-back by `a.reach`, backstop at `a.reach + REACH_SLACK`.
   - Tests: reach draw ranges and scout share over 2000 draws with a fixed seed; spread of turn-back points; side split; the fix 3 test `test_search_turns_back_at_wide_range` changed to the backstop (an ant past `reach + REACH_SLACK` turns back), keeping its intent.
   - Check: `timeout 300 python3 -m pytest -q tests/test_forage.py tests/test_state.py`, then pyflakes on `modules/antfarm tests/test_forage.py`.

2. Searchers walk out of the shaft, trails are not cut off (`modules/antfarm/workers.py`, `tests/test_forage.py`, `tests/test_trails.py`).
   - Shaft rule in `search` as in Done when.
   - Remove the range cut-off in `_run_trail`; set `a.reach` when a follower is lost.
   - Tests: the shaft searcher; a follower on a trail running past `forage_range(col)` stays on it to the end; `test_trails` cases that relied on the cut-off keep their intent (say which in the commit).
   - Check: `timeout 300 python3 -m pytest -q tests/test_forage.py tests/test_trails.py`, then pyflakes on `modules/antfarm tests`.

3. Rain washes trails (`modules/antfarm/config.py`, `modules/antfarm/trails.py`, `modules/antfarm/colony.py`, `tests/test_trails.py`).
   - `PHER_RAIN_WASH`, the `rain` argument, the call from `colony.py`.
   - Test as in Done when. `fade_s()` stays the dry fade.
   - Check: `timeout 300 python3 -m pytest -q tests/test_trails.py`, then pyflakes on `modules/antfarm`.

4. Stats (`modules/antfarm/colony.py`, `modules/antfarm/workers.py`, `modules/antfarm/__init__.py`, `tests/test_modules.py`).
   - `scouts`, `reach_max`, `forage_far` as in Done when.
   - Check: `timeout 300 python3 -m pytest -q tests/test_modules.py`, then pyflakes on `modules/antfarm`.

5. Fix 4's review minors: the mound relax pass (`modules/antfarm/colony.py`, `tests/test_spoil.py`). See `docs/plans/phase-8-fix-4-review.md`, round 1.
   - Finding 1: `relax` puts back every busy column and runs every tick while `relax_acc` stays at `RELAX_MAX` (about 78 columns stay marked on the live save; tick median 2.13 to 2.40 ms). Check busy columns again at most once per sim second (keep them in their own set with a timer), and skip the pass while every marked column is busy.
   - Finding 2: `relax_all` marks all 1200 columns, and the first pass after a load scans each one (222 ms in one tick on the Pi). Mark only the columns with spoil above `nest.ground` (or, if that cannot be known cheaply, spread the first pass over ticks at most `RELAX_COLS` columns a tick, a new config value).
   - Tests: with every marked column busy, `relax` does no column scan for a second (count the calls); after `relax_all` on a world with a small mound, only mound columns are marked. The fix 4 relax tests still pass.
   - Record before and after tick ms from a short headless run on the live-save copy in the decisions row of step 6.
   - Check: `timeout 300 python3 -m pytest -q tests/test_spoil.py`, then pyflakes on `modules/antfarm`.

6. Live-save check, perf, docs (`docs/decisions.md`, `docs/status.md`).
   - Run the headless check and perf as in Done when; one decisions row with the numbers.
   - Status: the fix, the numbers, and that the live farm needs it deployed after review (`docs/live-farm.md`, "Update it"). Also correct the "Live farm" line in status to 0c0c357 (fix 3, deployed 2026-12-09 22:23, see `docs/live-farm.md`).
   - Check: pyflakes on `modules/antfarm`. Then push `dev`; CI runs the full suite (test_midden, test_shelter, test_wash, test_weather, test_migrate and test_ants included).

## Data model

Per worker, saved and additive: `reach` (float, cells, default 0.0) and `side` (int, +1 or -1, default 0, filled on load). Both are listed in `NOT_COORD["ant"]` (not shifted by the 400x240 migration). Save format stays 1. New stats: `scouts`, `reach_max`, `forage_far`. New config: `SCOUT_P`, `SCOUT_REACH`, `REACH_F`, `TURN_BACK_P`, `REACH_SLACK`, `SIDE_KEEP`, `PHER_RAIN_WASH`. `Trails.step` gains `rain`.

## Effects on other areas

- Runner, autostart, other modules: none.
- CPU: a few comparisons per searcher per tick and one draw per trip. No new nav fields: the out field is keyed by the colony range as in fix 3. Trail fading is the same numpy step with another factor.
- Lifecycle: trips are longer on average, but food past the range is now reached; the live-save check decides whether intake holds.
- Shelter and plug: unchanged. `shelter.py` sends `out`, `search` and `trail` foragers home as today; the shaft rule does not run while sheltering or plugged (those send searchers home first).
- Camera: scouts far from the nest may get close-ups; the director is unchanged.
- Fix 4 (pose and mound) touches `ants.py` and `colony.py` as well: build on top of it and keep its changes.

## Skills and rules the builder must load and keep

- `CLAUDE.md`: work on the dev branch, light checks only, plain commits with no attribution, no em dashes.
- Ground rules in `docs/roadmap.md`: ants sense only what is near them (scouts find food only by touch; nothing steers an ant toward a far item), and CPU stays low.
- Waiting for a test run: never `until ! pgrep -f "<pattern>"`, since pgrep matches the waiting shell's own command line and the loop never ends (happened in the fix 3 build). Run tests in the foreground with `timeout`, or wait on a PID.

## Out of scope

- Food sharing mouth to mouth (phase 9).
- More digging and mound repair after rain (phase 10, nest digging).
- Changing food spawning: food stays over the whole surface at today's spacing (owner, fix 3).
- Dumpers' range.

## Left out on purpose

- Ants steering toward food they cannot sense: against the ground rule; scouts find it by chance and recruit with trails.
- A reach per worker for life: a draw per trip with a kept side gives fidelity without ants that never go far.
- Raising `FORAGE_MAX`: scouts reach past it; the colony range stays the owner's cap.

## Decisions

- Phase 8 gets fix 5, after fix 4 and before the merge (owner, 2026-12-09).
- Reach per trip 0.5 to 1.2 times the range, 1 in 20 trips a scout at 2 to 3 times (owner, 2026-12-09, option a of 3).
- Rain washes trails, in this fix (owner, 2026-12-09).
- Searchers in the shaft walk out, and a side per worker (planner, from the live save).
- Fix 4's two review minors (relax runs every tick, one 222 ms pass after a load) go into this fix as step 5 (owner, 2026-12-09).
- No hotfix for fix 3: hunger fell from 0.36 to 0.26 between 22:28 and 22:32 as the first far loads arrived; starving takes 8 colony days (owner asked, 2026-12-09).

## Next steps

Review round 2: no blocking findings (CI 48434226919 green). One minor to watch: nav ms on the live farm. Phase 8 is done. Deploy fixes 4 and 5 to the live farm (`docs/live-farm.md`, "Update it", commit 07272fe or later), then merge phase 8 into `main` with the owner:

```
git checkout main
```
```
git merge --no-ff dev -m "Merge dev into main"
```
```
git push origin main
```
```
git checkout dev
```

Then the next phase (phase 9, food sharing):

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
