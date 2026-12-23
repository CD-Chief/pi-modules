# Review: phase 9 fix 4

## Round 1, 2026-12-23, against main...HEAD (3f8437f)
1. [minor] modules/antfarm/workers.py:319 and modules/antfarm/brood.py:146, `hungry_larvae` repeats the `wants_food` test and `brood.hungry` still tests only `fed < 1.0` (the queen's sealed-phase "tend" visit). The plan names three uses of `wants_food` and they are done, so nothing is wrong now; the two copies can drift. Can wait.
2. [minor] Lifecycle run 51198166590 (try 1) fails two judge lines: levels off (mean 62.1 passes; halves 51.5 and 72.8, differ 29 percent, need under 15) and the safety limit (workers plus brood 121, limit 120). Per the plan this is a recorded known failure after try 1, and the review may ask for try 2 only with `BROOD_PER_NURSE` 12 or `NURSE_LARVAE` 4 (already 4). Try 2 is not asked: the headless young-colony run with `BROOD_PER_NURSE` 12 gave no gain in workers, and the fault is now late overshoot (peak 93, steady growth through the window), which a higher brood cap only worsens. The safety line is the same overgrowth: the colony reaches the cap of 120 and the sample reads 1 over. Recorded as known in decisions and status; the next block is block 3. For the owner: the judge's halves rule and the ramp (`RAMP_MIN`, out of scope here) are the levers left.

Verdict: No blocking findings

Checked and fine: CI: push run 51198088199 on fcce08e (the code commit f1880a0 plus the decisions row) passed (lint and the full suite); the later commit 3f8437f is docs only (its run 51204488781 was still running at review time). Lifecycle run 51198166590 failed as in finding 2; its other lines passed (window 157.9 days, grows, no hunger spiral with 0 hunger deaths of 201 born and 0 dead larvae of 203 laid, queen dies of age, colony ends, new world starts). Plan items checked in the diff: `FEED_BOOST` 3.0 and `NURSE_LARVAE` 4 restored with comments; `wants_food(b)` in `brood.py` is used by `feed_order`, the `feed_open` cover need and `roles.decide`; the stimulus is `min(1.0, wanting / (NURSE_LARVAE * max(1, nurses)))` with the queen term unchanged; `roles` imports `brood` and `brood` imports only `config`, so no cycle; the two new test cases match the plan (grown larva with hunger 0.3 raises the stimulus, with hunger 0 does not); the judge and `RAMP_MIN` are untouched. Both tries of the young-colony check are recorded (14 / 21 / 29 workers at day 155 / 170 / 200, 0 dead larvae; `BROOD_PER_NURSE` 12 no gain, left at 8), plus the old-colony check (no added hunger deaths, `dead_larvae` 5 / 5, store 2.94) and perf (flat). Aim of 30 workers at day 200 missed by 1, recorded. No screens in this block.

## Next steps

No blocking findings. The lifecycle judge's two failing lines are recorded as known (owner rule 2026-12-22), so the next block is block 3 (prey to larvae, brood piles by stage, the queen walking with tenders).

```
/clear
```
```
/model opus
```
```
/plan-next
```
