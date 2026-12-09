# Phase 5 block 4 review

## Round 1, 2026-12-09, against main...HEAD (f7dc0a8)
1. [blocking] modules/antfarm/brood.py:105 (`food_ok`) with modules/antfarm/workers.py:420-423, a full store closes the laying gate for good. `food_in` counts only what fits in the store (the rest goes to `food_over`), so over time `food_in_d - food_use_d` is just the store's growth rate, and the gate asks the store to grow by at least `brood * WORKER_DAY_COST + LAY_MARGIN_D` a day. Once the store is full (3.0) or steady, it cannot grow: checked with a stub, store 3.0, steady intake and use of 0.375 a day, no brood, `food_ok` is False. The forage drive (`1 - food / FOOD_MAX`, roles.py:56) also drops to 0 near full, so intake cannot rise above use there. A well-fed colony stops laying while its store sits full, and lays only while the store is filling. Fix expected: the gate must pass in a colony with a full or high store and steady use (for example count the gross finds brought home, `food_in + food_over`, in the intake trend, and treat a store near `FOOD_MAX` as surplus), with a test: a full store, steady intake equal to use, a small brood, and the queen lays.
2. [minor] .screenshots/phase-5-block-4/store.png shows the surface only, not the food store heap at `FOOD_MAX` 3.0 (plan step 3). `store_count` scales with `FOOD_MAX` and is tested, so the heap now shows a third of the pellets it used to at the same food. Take the screenshot with food in the store when the lifecycle run is read.

Verdict: fix the findings above

### Fixes
1. Fixed, 0284ec6: the intake trend now counts gross finds (`food_in + food_over`), and a store at `FOOD_SURPLUS` (0.9) of `FOOD_MAX` passes the gate. Test: a full store with intake equal to use passes.
2. Skipped: a screenshot, not code. Take it with food in the store when the lifecycle run is read.

## Round 2, 2026-12-09, against main...HEAD (04cbb99)
Round 1 finding 1 is fixed in 0284ec6: `_step_trend` counts gross finds (`food_in + food_over`, workers.py:421-422), and `food_ok` passes a store at `FOOD_SURPLUS` 0.9 of `FOOD_MAX`; the new test covers a full store with intake equal to use, and the decision is logged. Finding 2 (store screenshot with food) stays open for the lifecycle read, as noted. Lint and the block's tests pass (61).

Verdict: No blocking findings
