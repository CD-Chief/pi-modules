# Phase 9 fix 2 review

## Round 1, 2026-12-11, against main...HEAD (a53b4bb)
1. [blocking] modules/antfarm/workers.py:427 and :478 (`_lay_trail`, `_run_trail`), a trail follower that takes a load past `SCOUT_FAR[0]` lays its trail home at `PHER_LAY_HALF_S` (60 s), not `PHER_FAR_HALF_S`. `_lay_trail` picks the half-life from `a.reach`, but `_run_trail` never updates `a.reach`, so a follower keeps the reach of its search near the nest. Checked: a follower with reach 60 following a trail to an insect 499 cells out takes the load, `far_loads` goes to 1, and `a.reach` stays 60, so the half-life used is 60 s. The plan says a load taken past `SCOUT_FAR[0]` lays at 180 s, so nestmates can follow the trail; with only the scout laying a strong trail, recruits do not keep a far trail alive near the entrance (it fades at the grid's 200 s half-life after the scout's single trip). Fix expected: update `a.reach` in `_run_trail` after the step (the same line as in `search`), and a test in `tests/test_trails.py` that a follower taking food 500 cells out lays at the far half-life.

Checked and fine: CI run 48748854696 on a53b4bb passed (lint and full suite). `SCOUT_P` 0.125, `SCOUT_FAR` (300, 700) and `PHER_FAR_HALF_S` 180 with comments; `new_trip` resets `far`, caps it at the side's room less 20 and drops it under 150; a scout on its way out skips food and trails while the shaft rule, the hungry rule and the timer still apply, and `far` goes to 0 once reached; `far` in the slots, `ANT_DEFAULTS` and `NOT_COORD["ant"]`; `far_loads` counted in `search` and `_run_trail`, saved with a default, passed through `stats()`, and in the key lists of `tests/test_colony.py` and `tests/test_modules.py`; the fix 1 save load test; the three forage tests and the far trail test as planned; the live-save check and perf in one decisions row, all expectations met. No screens in this plan.

Verdict: fix the findings above

### Fixes
1. Fixed in 9051a21: `_run_trail` updates `a.reach` after the step, as `search` does; `test_follower_far_load_lays_far_half_life` in `tests/test_trails.py` (fails without the fix).

## Round 2, 2026-12-11, against main...HEAD (30af0b5)

Checked and fine: CI run 48750643985 on 30af0b5 passed (lint and full suite). Round 1 finding 1 is fixed in 9051a21: `_run_trail` sets `a.reach` from the entrance distance after each step, the same line as in `search`, so a follower that takes a load past `SCOUT_FAR[0]` lays its trail at `PHER_FAR_HALF_S`. `reach` is read only by `_lay_trail` and the save, so the change has no other effect. `test_follower_far_load_lays_far_half_life` in `tests/test_trails.py` puts a follower with reach 60 on a trail to prey about 500 cells out, checks the take, `far_loads` and `reach`, and checks the amount `_lay_trail` lays against the far half-life. The decisions row and status lines match the fix. Loads are taken only in `search` and `_run_trail`, and both now set `reach` before the take.

Verdict: No blocking findings
