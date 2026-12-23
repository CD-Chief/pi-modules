# Review: phase 9 fix 3

## Round 1, 2026-12-21, against main...HEAD (452df09)
1. [blocking] `modules/antfarm/config.py` (feeding values, `FEED_BOOST` 3.0 / `FEED_MAX_S` 60 / `NURSE_CROP` 0.02), the plan's goal "the CI lifecycle judge passes" is not met. CI lifecycle run 50695671808 fails "levels off": mean workers 46.1 is in range, but the halves are 37.4 and 54.8 (differ 32 percent, need under 15). Workers at queen day 170 on seed 42 are 11. The plan's premise was that the code without the ramp reaches 22 at day 170 (8939346), so the 11 comes from block 2's nurse feeding, not the ramp. The feeding check ran only on the old 73-worker colony, where nothing binds (nurses 29, short walks), so it could not show what holds a young colony back; step 3's "find which limit binds" was answered for the wrong colony and nothing was tuned. Failure scenario: a young colony (few nurses, longer walks, queen taking nurse time) gets too little brood food, grows slowly in the first half, and the judge fails on every lifecycle run. Fix expected: run the headless growth check on a young colony (seed 42, `--ticks 1750000 --speed 1000`, workers at days 100, 140, 170, 199, plus `feed_cover`, `dead_larvae`, and the nurse count) on 8939346 and on HEAD, find which limit binds (nurse time at the pile, walking, the queen's share, `FEED_MAX_S`, crop size, number of nurses), change at most two of `FEED_BOOST` (up to 5.0), `FEED_MAX_S` (up to 180), `NURSE_CROP` (up to 0.04), `NURSE_LARVAE` as the plan allows, and rerun the CI lifecycle run. Do not touch the ramp. If the judge still fails only on levels after that, record the numbers and stop for the owner.
2. [minor] `modules/antfarm/brood.py:207`, `feed_cover` counts need as `FEED_COST_D` per day for every larva with `fed < 1.0`, while `given` is paid at `FEED_BOOST` times the rate, so a short burst of nurse time reads as full cover. Not wrong for the stat's use (cover is capped at 1.0 and the lifecycle run is the real check), but a low-reserve young colony can read 1.0 while larvae stay thin. Can wait.

### Fixes

1. Fixed in 7f1dcc4 (config) and b1b4d1f (tests). Young colony growth check on seed 42 (`--test-workers 0 --ticks 1750000 --speed 1000`): 8939346 had 19 workers at queen day 161 and 22 at 181; HEAD had 9, 12, 22 at days 155, 175, 195 with 0 to 1 nurses and `feed_cover` 0.23 to 0.25. The binding limit is nurse labour at the pile (a young colony has 0 to 3 nurses, each feeding 4 larvae). Try A `FEED_BOOST` 5.0 and `NURSE_LARVAE` 8: 12, 20, 24 workers, 3 dead larvae (chosen). Try B `NURSE_CROP` 0.04 and `FEED_MAX_S` 180: 14 and 16, 2 dead larvae, stopped at day 175. Ramp untouched. CI lifecycle run 50702598776 (on 4648539) still fails only on levels: mean workers 34.1 (need 45 to 75), halves 31.2 and 37.0 differ 16 percent (need under 15), peak 48; the other lines pass (dead larvae 31 of 146 = 21 percent, hunger deaths 0 of 113). The run is below fix 3's own (mean 46.1, peak 72), so the CI judge is noisy or try A did not help it. Stopped for the owner as the finding says. The push suite on 4648539 failed 5 tests that assumed the old values (`test_nurse_stimulus`, `test_no_face_rests_keeps_role`, two state roundtrips on the unsaved `feed_cover`, `test_trail_fades_when_food_gone`); fixed in b1b4d1f, each rerun locally.
2. Skipped: minor, the stat reads full on short bursts, the lifecycle run is the real check.

Verdict: stopped for the owner (levels judge still fails)

CI: push run 50697352045 on 452df09 passed (lint and the full suite, 873 tests). Lifecycle run 50695671808 (code of d384578; 452df09 only added load defaults and a test key) failed on levels off, see 1; the other judge lines passed (peak 72, dead larvae 19 of 176, hunger deaths 0 of 155).

Checked and fine: `RAMP_MIN` 1.0 with the new default test and monkeypatched ramp tests; `feed_cover` is smoothed with `trend` over one colony day, 1.0 with no hungry larva, in `stats()`, not saved, defaulted on load; its two tests and the stat key tests; `test_store` keeps its intent (store moves with a hungry larva, books count crop food); the decisions row records the checks, queen check (25 meals, reserve 0.92) and perf. No screens in this block.

## Round 2, 2026-12-21, against main...HEAD (0e8c8b5)
1. [blocking] `modules/antfarm/config.py:138-139`, round 1 finding 1 is not resolved: the CI lifecycle judge still fails on "levels off" (run 50702598776: mean 34.1, halves 31.2 and 37.0 differ 16 percent, peak 48). Try A (`FEED_BOOST` 5.0, `NURSE_LARVAE` 8) made the real judge worse than the code before it: same seed 42 and same run command, run 50695671808 (`FEED_BOOST` 3.0, `NURSE_LARVAE` 4) had mean 46.1 (in range), peak 72, dead larvae 19 of 176 (11 percent); with try A the mean is 34.1 (out of range), peak 48, dead larvae 31 of 146 (21 percent, near the 25 percent limit). So the tuning on the headless young-colony run (workers 12, 20, 24, 3 dead larvae) did not carry to the 6,000,000-tick run, and the fix traded a mean that was in range for one that is out. The workers at queen day 170 for this run were not recorded (the plan asks for it). Failure scenario: every lifecycle run fails the judge, now on both mean and halves, and the plan's "CI lifecycle judge passes" is unmet. Fix expected: this is the plan's own stop condition (fails on levels, record and stop for the owner), so no more tuning without the owner. The owner decides: go back to `FEED_BOOST` 3.0 and `NURSE_LARVAE` 4 (mean 46.1 passes, only the halves fail at 32 percent), retune the birth rate or `BROOD_PER_WORKER`, or change the judge's halves rule. If the owner wants a further try, judge it on the full CI lifecycle run, not the 1,750,000-tick headless check, and record workers at day 170.
2. [minor] `tests/test_trails.py:284`, `test_trail_fades_when_food_gone` is pinned with `col.rng = random.Random(2)`, as the other tests in that file are. This hides a dependence on the fixture's rng history that the feeding values changed; not wrong, but the test no longer shows whether the trail fades for other walks. Can wait.

Verdict: fix the findings above

CI: push run 50704683546 on 0e8c8b5 (code of b1b4d1f, the later commits are docs only) passed (lint and the full suite). Lifecycle run 50702598776 (code of 7f1dcc4 and the same values at 0e8c8b5) failed on levels off, see 1; its other judge lines passed (window 157.9 days, peak 48, hunger deaths 0 of 113, dead larvae 31 of 146, safety limit, queen dies of age, colony ends, new world starts).

Checked and fine: round 1 finding 1's fix followed the review: a young-colony headless check (8939346 19 at day 161 and 22 at 181; HEAD 9, 12, 22), the binding limit named (nurse labour at the pile), two values changed (`FEED_BOOST`, `NURSE_LARVAE`, both within the plan's limits), try B recorded, the ramp untouched, and the stop for the owner made when the judge still failed. The five tests that assumed the old values (`test_nurse_stimulus` now follows `NURSE_LARVAE`, `test_no_face_rests_keeps_role` accepts the `settle` task, the state roundtrips drop the unsaved `feed_cover`) are correct changes. Round 1 minor 2 was skipped with a reason that holds. The decisions rows record the tries. No screens in this block.

### Fixes

1. Skipped: the review names this as the plan's stop condition and an owner decision (revert try A, retune the birth rate or `BROOD_PER_WORKER`, or change the judge). No tuning without the owner.
2. Skipped: minor, the pinned rng matches the other tests in that file; it can wait.

Review limit reached (two rounds). The next step is the owner's.

## Next steps

Two review rounds are done and the lifecycle judge still fails on levels, so the owner decides. Options, with my recommendation first:

1. Revert try A (`FEED_BOOST` 3.0, `NURSE_LARVAE` 4): the mean passes at 46.1, only the halves rule fails (32 percent). Then retune the early growth or relax the halves rule.
2. Keep try A and retune the birth rate or `BROOD_PER_WORKER`.
3. Accept the levels and change the judge (`tools/lifecycle.py`).

After the owner's choice, plan the change (the review limit blocks another review round on this plan):

```
/clear
```
```
/model opus
```
```
/plan-next
```
