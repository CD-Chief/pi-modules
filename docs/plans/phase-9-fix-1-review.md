# Phase 9 fix 1 review

## Round 1, 2026-12-11, against main...HEAD (283941b)
1. [blocking] modules/antfarm/workers.py:457, `_hungry_out` sends every hungry searcher or trail follower with an empty crop home even when the store is empty (`can_eat(col)` false). In a famine (store at 0, for example after a long shelter, workers past `EAT_AT` 0.3), each forager walks out, turns to `search` above ground, and on its next update goes home; at home it cannot eat (`update` only sets task `eat` when `can_eat`), so `done` restarts the forage role and the loop repeats. No forager searches, so no food comes in and the colony starves. Confirmed with a scratch run: a searcher on the surface with `hunger == EAT_AT`, `crop == 0`, `col.food == 0` goes to task `home` on its first step. The plan's reason for the rule is that far trips never starve an ant; going home only helps when there is food at home. Fix expected: end the trip only when the ant can eat at home (`can_eat(col)`), and add that case to `test_hungry_searcher_goes_home` (store empty: the searcher searches on).
2. [blocking] CI run 48681157954 on 283941b failed, 4 tests:
   - `tests/test_event_hooks.py::test_follow_emits_trail` (also fails on the Pi): the test ant has hunger 0.95 and crop 0, so the hungry rule sends it home before it checks the trail. Caused by finding 1's rule; with `can_eat` added it may still fail, since the test colony may have food. Fix the rule, then the test's setup (for example a small crop) with its intent kept: a hungry searcher on a strong trail follows it.
   - `tests/test_hunger.py::test_starve_without_food`: `deaths_hunger` 4, expected at least 6. Likely finding 1 (hungry searchers bounce home with nothing to eat). Recheck after the fix.
   - `tests/test_hunger.py::test_hungry_ants_pick_forage`: the last line expects `forage == 0.0` with a full store; with `FORAGE_BASE` it is `C.FORAGE_BASE`. Update the assert (the plan's rule).
   - `tests/test_rooms.py::test_food_lands_in_founding_chamber` (also fails on the Pi; passes at ec7ca0a): the test carrier of `"crop"` has `a.crop` 0, so it lands 0 food. It relied on a crop left over from the setup run, which this fix's changes shift. Set `a.crop = C.FOOD_LOAD` in the test.
3. [minor] docs/plans/phase-9-fix-1.md "Expected": trips do not reach the plan's numbers (median 99 cells against past 150, none past 300 against some past 500), because 254 of 276 trips end on a food find with about 50 items on the surface. The builder recorded this in decisions.md and in status as open for the owner, as the plan asks. Not a code defect; it waits for the owner's call (for example fewer surface items, or a share of trips that ignore food early).

Checked and fine: no reach limit, turn-back or backstop left in `search`; `new_trip` draws only the timer, scouts `SCOUT_TIME`, `reach` reset to 0 and kept as the trip's farthest point; `_lost` no longer sets reach; removed config names have no users left; `out_field` keyed `("out", side)` over the whole surface for foragers, dumpers keep a range-limited field (build choice 1, matches "Kept"); `NAV_MAX_DIST` 1560 with comment; `roles.decide` floor and shelter 0, with tests; `out_n` in colony stats, `stats()` and both stat-key tests; no new save keys, `test_state.py` reach line unchanged; decisions row with both `FORAGE_BASE` runs and perf; status notes the deploy. CI: run 48681157954, failed (finding 2).

Verdict: fix the findings above

### Fixes
1. Fixed (6fe21d7): `_hungry_out(a, col)` ends a trip only when `can_eat(col)`; `test_hungry_searcher_goes_home` checks that with the store empty the searcher searches on.
2. Fixed (6fe21d7): `test_follow_emits_trail` passes with the rule fixed (no setup change needed); `test_starve_without_food` now also empties each crop (two carriers kept 0.02 of honeydew and lived); `test_hungry_ants_pick_forage` expects `C.FORAGE_BASE`; `test_food_lands_in_founding_chamber` sets `a.crop = C.FOOD_LOAD`. The four pass on the Pi.
3. Skipped: not a code defect; trip length against the plan's numbers waits for the owner (decisions.md, status).

## Round 2, 2026-12-11, against main...HEAD (7fcec3d)
1. [minor] docs/plans/phase-9-fix-1.md "Expected": round 1 finding 3 stands (trips median 99 cells, none past 300, against the plan's past 150 and some past 500). Not a code defect; waits for the owner's call, recorded in decisions.md and status.

Checked and fine: round 1 finding 1 fixed in 6fe21d7, `_hungry_out(a, col)` adds `can_eat(col)` and both callers (`_run_trail`, `_run_forage`) pass `col`; `test_hungry_searcher_goes_home` checks the empty store (searches on) before the stocked one (goes home). Round 1 finding 2: `test_starve_without_food` empties each crop as well as carried loads (its intent kept, no food anywhere); `test_hungry_ants_pick_forage` expects `C.FORAGE_BASE`, the plan's floor; `test_food_lands_in_founding_chamber` sets `a.crop = C.FOOD_LOAD`; `test_follow_emits_trail` unchanged and green. Finding 3 skipped with a reason. CI: run 48684647013 on 7fcec3d (code as 6fe21d7), passed.

Verdict: No blocking findings
