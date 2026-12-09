# Phase 3 block 3 review

## Round 1, 2026-12-07, against main...HEAD (52cbc2e)
1. [blocking] modules/antfarm/workers.py:304, a cleaner in task `fetch` only ends the task on arrival (`arrived` on the refuse field), but once another cleaner takes the last item inside, `refuse_rev` bumps and the new `("refuse", rev)` field has no sources, so every cell is -1, `arrived` is never true and `seek` random-walks for good. The cleaner never calls `done`, so it never re-picks a role, and it never eats (the eat check runs only when `task == ""`), so it starves unless new refuse appears inside. Reproduced: `cleaners(monkeypatch, 1)` from tests/test_midden.py, `place(col, 1)`, 3,000 updates of 0.5 s with hunger reset: after the one item is carried out, 5 of the 6 cleaners are still in `fetch` at every check up to 1,500 s with `refuse_inside` empty. In a colony that stops hatching (the seed 42 starving run, later the queen's death) cleaners wander until they die of hunger. The plan says "none left: `done`". Fix expected: in `fetch`, when `refuse_inside(col)` is empty, call `done(a, col)` (before seeking); add a test in tests/test_midden.py that more cleaners than refuse all leave `fetch` once the refuse is gone.

Checked and fine: lifespans, death by age and hunger, bodies falling and carried loads dropped (`kill`); test workers skip hunger and death; eating from food or the reserve above `FEED_MIN_RESERVE`, never below 0; hungry ants lean to forage; cases per hatch and husks per prey; decay and the cap (above ground only, logged in decisions.md); clean stimulus and prefs; the drop rule outside the keep within range; the sealed corner; save fields through `ANT_DEFAULTS` and `.get`, old saves load, resume matches; stats keys; sprite grids and colours match the demo JSON; screenshots present (the small midden is explained in status.md); draw time 1.13 times, in status. Pyflakes clean; 92 tests of the block's files pass.

Verdict: fix the findings above

### Fixes
1. Fixed in 253d9b0: `fetch` calls `done` when `refuse_inside` is empty; test `test_cleaners_leave_fetch_when_refuse_gone` (fails before the fix).

## Round 2, 2026-12-07, against main...HEAD (761aa1b)

Round 1 finding 1: fixed in 253d9b0. `_run_clean` in task `fetch` now calls `done` before seeking when `refuse_inside(col)` is empty, so a cleaner whose target was taken by another leaves `fetch`, re-picks a role (clean stimulus 0) and can eat again. While sealed, refuse already at the corner is not in `refuse_inside`, so cleaners do not wait on it. The new test `test_cleaners_leave_fetch_when_refuse_gone` covers more cleaners than refuse. Pyflakes clean on modules/antfarm and the test; 43 tests in test_midden, test_roles, test_refuse, test_nav, test_death and test_hunger pass.

Verdict: No blocking findings
