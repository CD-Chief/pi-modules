# Review: phase 15 block 4

## Round 1, 2026-12-31, against main...HEAD (aa9a196)
1. [blocking] main.py:87 (`Recorder`, `StatsWriter` with `keep=3` in runner/telemetry.py:8), the block's CI lifecycle run 52932002556 fails two season checks that passed before: "survives winter" and "yearly waves", both "no complete winter" (the window reads only 61.3 days, 346.6 to 407.9). Cause: a headless run writes about 10000 stats rows of 3 KB, and rotation keeps only 15 to 20 MB of them. The rows grew with the queen keys of block 3 and `heirs` of this block, the run now ends just after a rotation, and only the last 5009 rows are left, so the first winter is gone. The simulation is not the cause: all 5009 rows match run 52920335183 in colony, age, workers, brood, laid, born, season and deaths, and that run cut to the same length fails the same two checks. Fix: a bounded headless run (`--ticks`) keeps all its stats rows (the device keeps `keep=3`), with a test, then start the lifecycle run again and check that both season checks pass. "levels off" (mean 34.9) stays the known owner decision; do not tune it.
2. [minor] tests/test_queens_lay.py:94, `test_a_new_queen_rests_first_and_two_joins_count_once` looks at the count only after `flight.step` has dropped the joined flyers, so it passes without `f.room = 0` too. The code is right; call `QN.join` directly and check `QN.coming` before the flyer is dropped.

Checked and fine: CI push runs 52931204602 (c1a75d1, the last code commit) and 52932076206 (aa9a196) passed. Lifecycle run 52932002556 (aa9a196) failed: finding 1; its other seven checks but "levels off" pass. In the code: laying through `Queen._sealed` at the shared pace, `queen_pile`, the relocate branch, `laid` with `laid_gone`, brood split in `_take_brood`, `_take_pupa`, `pupa_target`, `feed_pile` and `pick_room`, the takeover (pause, a late queen, `nest.home`, `whom`, the old body, event), `Colony.ended`, `brood.step` `cared`, the lifecycle tool's heir rules, extra queens' poses, camera entry, end card, the new saved keys and old saves, stats, README, owner to-do. The step tests the plan lists are there (but finding 2). Screenshot in `.screenshots/phase-15-block-4/` shows queens, eggs and tenders in their rooms; no demo for this block. The check on a copy of the farm is recorded in `docs/decisions.md` and is as expected. No AI mention in the block's commits.

Verdict: fix the findings above

### Fixes

1. Fixed, f245bbc: a `--ticks` run never rotates its stats (the running display keeps 3 older files), with a test. CI push run 52936298154 (11e00a3) passed. Lifecycle run 52937119981 is started, not waited on: the next review checks that "survives winter" and "yearly waves" pass.
2. Fixed, 11e00a3: new test calls `QN.join` directly and checks `QN.coming` while the flyer is still in the list.

## Round 2, 2026-12-31, against main...HEAD (0e95e43)

No findings.

Checked and fine: round 1 finding 1 is fixed (f245bbc): only a `--ticks` run keeps all stats rows, the running display still rotates, and `tests/test_recorder.py` covers both. Lifecycle run 52937119981 (11e00a3, the last code commit) judged the whole run: "survives winter" (28 of 28, 0 starved) and "yearly waves" (28 then 38) pass, as do the other checks but "levels off" (mean 32.1), the known owner decision, so the run itself is marked failed. Finding 2 is fixed (11e00a3): the new test calls `QN.join` while the flyer is still in the list. CI push runs 52936298154 (11e00a3) and 52937227308 (0e95e43) passed. No AI mention in the block's commits.

Verdict: No blocking findings
