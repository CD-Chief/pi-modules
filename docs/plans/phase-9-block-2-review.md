# Review: phase 9 block 2

## Round 1, 2026-12-11, against main...HEAD (46c6288)
1. [blocking] CI run 48885332475 (the block's last commit) failed: 15 tests. `tests/test_wellbeing.py` (13 tests: `test_food_and_reserve_stay_in_bounds`, `test_food_back_open_goes_to_food`, `test_hungriest_first_keeps_the_oldest_alive`, `test_one_nurse_raises_a_brood_at_the_colony_limit[1-5]`, `test_one_nurse_with_30_larvae_still_raises_some[1-5]`) die with `AttributeError: 'types.SimpleNamespace' object has no attribute 'task'` at `modules/antfarm/brood.py:207`. The `colony()` helper (line 22 to 25) builds workers as `SimpleNamespace(role="nurse")`, and `feed_open` now reads `a.task` and `a.crop`. The builder ran only the step's test files, so the file was never run. Besides the missing fields, these tests rely on nurses feeding from `colony.food` (a nurse count), which is gone: give the nurses `task="feed"`, a `crop`, and the colony `food_used`, `nurse_food`, then check the larvae are fed from the crops. Fix the helper and the tests; keep each test's intent and say in the commit which changed.
2. [blocking] `modules/antfarm/workers.py:434` (`_run_feed`) and `workers.py:402` (`_run_queen`): the 60 s limit (`FEED_MAX_S`) does not run in real time. `update()` returns early while `share_t > 0` (workers.py:58), so `a.timer -= dt` runs only on the one tick between holds: 0.5 s per 3.5 s hold, so the limit lasts about 400 s. A run of `tests/test_brood_rooms.py::test_pupae_move_eggs_and_larvae_stay[1]` shows all 6 nurses in task `feed` at t = 40, 80, 120, 160 and 200 s, while the only larva is fed to 1.0 by t = 120 (it stays "hungry" while `b["hunger"] > 0`), so no nurse reaches `tend` and `_take_pupa`; `pupae_moved` stays 0. CI fails `test_pupae_move_eggs_and_larvae_stay[1]` and `[2]` (`assert ("pupa", 1) in {('egg', 0), ('larva', 0), ('pupa', 0)}`, tests/test_brood_rooms.py:61). In the colony: nurses sit at the pile for minutes, pupae are not moved to the other chambers, and a nurse waits at a busy queen about 7 times as long as planned (the live-save check showed nurses mean 12.9 to 29.0). Fix expected: count the time of a hold in the timer (take `a.timer -= C.SHARE_S` in `_hold_feed`, or store the end time) so a nurse leaves `feed` and `queen` after `FEED_MAX_S` real seconds; add a test that a nurse in `feed` with a hungry larva and a full crop reaches `tend` within `FEED_MAX_S` + one hold; then re-run `tests/test_brood_rooms.py` and fix its expectations only if the new flow changes them for a good reason.
3. [minor] The growth target of the plan is not met and the notes misread the runs. `docs/status.md` and the decisions row say the ramp "moves day 170 by under 2 workers" (that holds only for 0.5 against 0.65). The decisions row's own numbers show the ramp took seed 42 from 22 workers at day 170 (8939346) to 9, and day 199 from 26 to 16 to 19; the target was 20 to 30 at day 170. So the ramp now undershoots rather than "does nothing". Not blocking (the plan allowed one retune and an owner decision). The owner decides `RAMP_MIN` or a different shape; the lifecycle run 48885299457 was still running when this round was written, its result decides whether the later levels hold. Note that finding 2 also slows growth (nurses are held at the pile), so re-run the growth check after it is fixed before the owner decides.
4. [minor] The live-save check never gave the queen a meal (`queen_feeds` 0; reserve min 0.954, never under `QUEEN_FEED_AT`), so the queen path is covered only by the unit tests. Worth one look in the next live-save check with a lowered reserve.

### Fixes
1. Fixed, 2a8d0ba: the `colony()` helper gives nurses `task="feed"` and a crop, the colony `food_used` and `nurse_food`; `test_hungriest_first_keeps_the_oldest_alive` and `_raise` refill the crops each step (intent kept: the colony food is no longer what feeds). 80 tests of the three files pass.
2. Fixed, e71f12f: `_hold_feed` takes `SHARE_S` off `a.timer`, so `FEED_MAX_S` is real seconds; new test `test_feed_limit_counts_the_holds`. `tests/test_brood_rooms.py` passes unchanged.
3. Skipped: the owner decides `RAMP_MIN` or the shape; the growth check is to be re-run on the fixed code before that (not run on the Pi in this step).
4. Skipped: a live-save check with a lowered reserve belongs to the next live-save check.

Verdict: fix the findings above

CI: run 48885332475 failed (15 tests, see 1 and 2); lint passed. Lifecycle run 48885299457 in progress at the time of writing.

Checked and fine: the books (`fill` moves food from the store to the crop, feeding counts `food_used` and `nurse_food` once, a dead worker's crop is counted as used, `eat_crop` and the forager pickup at workers.py:589 stay consistent); the new stats are passed through `stats()`, saved and loaded with defaults; `QUEEN_FEED_D` has no readers left; the brood cap formula and `ramp()` match the plan; the stimulus change matches the plan; the camera event dedupes per ant.

## Round 2, 2026-12-11, against main...HEAD (11ea08b)
1. [blocking] Lifecycle judge (CI run 48887623566, started on the fixed code, dev at 11ea08b) fails: "levels off: mean workers 27.9 (need 45 to 75), halves 23.6 and 32.3, differ 27% (need under 15%)"; peak 42 (need 40, passes barely); dead larvae 16 of 110 laid (0 of 137 in the earlier run 48885299457, which had the unfixed hold timer and reached peak 70, mean 38.3, halves differ 33%). The plan says the level from day 250 should be unchanged and the judge must pass; "retune the ramp" is excluded, but this is not the ramp alone: the fixed hold timer cut the mean by 10 workers and brought back larval deaths, so the feeding flow (crop fill, walking store to pile, `FEED_BOOST`, `FEED_MAX_S`, the queen's share of nurse time) now delivers too little food to the brood, and the colony stays small (54 workers plus brood at most against 86). Fix expected: find the limit with a headless run (nurse time in `fill`, `feed`, `queen`, `tend`; larva hunger; `dead_larvae`), then raise `FEED_BOOST` to 3.0 as the plan allows once, or fix the flow, and re-run the lifecycle job until it passes. If the judge still fails only on the ramp's lower levels after feeding is no longer the limit, stop and put the question to the owner (ramp shape or judge range) in status. Record the before and after numbers in decisions.md.
2. [minor] Round 1 findings 3 and 4 stand as the plan allowed: the growth target (20 to 30 workers at day 170) is still unmet and waits for the owner; the queen meal is covered only by unit tests. Both depend on finding 1, so re-run the growth check on the fixed feeding.

### Round 1 fixes, checked
1. Wellbeing tests: the helper gives nurses `task`, `crop`, and the colony `food_used`, `nurse_food`; the two long tests refill crops each step. Intent kept. Fine.
2. `_hold_feed` takes `SHARE_S` off `a.timer`, which covers both `feed` and `queen`; the new test `test_feed_limit_counts_the_holds` fails without it and passes now. Fine.
3, 4. Skipped with reasons; accepted above.

Verdict: fix the findings above

CI: push run 48887555224 passed (lint, full suite). Lifecycle run 48887623566 failed on the levels (see 1).

Checked and fine: the timer fix in workers.py (`_run_feed`, `_run_queen`, `_hold_feed`) reads as intended; no other file changed in the fix round except tests and docs.

### Fixes

1. Carried into `docs/plans/phase-9-fix-3.md` (feeding to the brood, lifecycle levels); the owner decided its outcome on 2026-12-22 (revert try A, fix 4 retunes early growth, `docs/roadmap.md` phase 9).
2. Minor (growth target, queen meal): carried into fix 3 and fix 4.

Closed: findings handled by later fix plans, no round 3.

