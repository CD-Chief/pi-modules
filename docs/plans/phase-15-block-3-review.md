# Review: phase 15 block 3

## Round 1, 2026-12-31, against main...HEAD (2e9096b)
1. [minor] modules/antfarm/queens.py:80, `takes` counts a queen twice for the rest of the update in which she joins: `flight.step` calls `QN.join` (she goes into `extra_queens`) but drops the flyer, still in state "shed", only after the loop. With one extra queen living and another joining, a pair that parts later in the same update sees 3 and its queen flies away, though only 2 are taken. Narrow (one update). Fix when the file is next touched: in `takes`, count only flyers not yet joined.

Checked and fine: CI run 52927054578 on 2e9096b passed (4 test jobs; soak and lifecycle are not run on push). Flyer states "down" and "shed" (call-off, males, rain plug, lift, drawing), room choice and `home_check`, the walk in, life and death of an extra queen, `queen_toll` draw order, `Colony.bodies()`, feeding, tenders, `whom`, nurse stimulus, captions, save and load with and without the new keys, camera event, stats, `--flight` help, docs. The tests the plan lists are there. Screenshots in `.screenshots/phase-15-block-3/` match the approved sheet. The check on a copy of the farm is recorded in `docs/decisions.md` and is as expected. No AI mention in the block's commits.

Verdict: No blocking findings
