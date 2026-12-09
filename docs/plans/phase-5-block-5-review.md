# Review: phase 5 block 5

## Round 1, 2026-12-09, against main...HEAD (4853077)
1. [minor] tests/test_level.py:97, the brood cap edge test sits in `test_level.py` only; the plan named `tests/test_brood.py` as well. The edge is covered, so nothing to do.

Checked: `food_ok` no longer passes on a near full store alone; intake gets `FULL_HEADROOM` at or above `FOOD_SURPLUS * FOOD_MAX`, and the gate stays `intake >= food_need_d(...)`. `brood_ok` adds `len(brood) <= BROOD_PER_WORKER * workers + BROOD_BASE`; it feeds both `want_lay_open` and the `laying_ok` stat. Sealed laying (`want_lay`) is untouched. The four required tests are present (below need, above need, stall case at headroom, cap edge). `test_refusal_waits`: the fixture forager carries a recheck wait from setup, fixed in the test, recorded in decisions. Pinned tests changed are named in decisions. Pyflakes clean; trails, level, brood and food trend tests pass (79).

Verdict: No blocking findings
