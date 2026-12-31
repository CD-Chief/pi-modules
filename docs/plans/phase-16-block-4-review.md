# Review: phase 16 block 4 (a ground beetle digs in, the brood goes deeper)

## Round 1, 2026-12-31, against main...HEAD (3dd78c8)
1. [minor] modules/antfarm/workers.py:425, the ants cannot finish packing a burrow before its deadline. On a copy of the live save (seed 1) 238 of 247 cells were open when the beetle left and 149 still open 1500 sim s later, about one cell in 16 s although `BURROW_GAP_S` is 6: a digger takes the job only if it happens to look while no gap is running, and several take the same cell. So the last part falls in by itself after an hour, which "Done when" allows. Already listed under "To judge" in `docs/owner-review.md`.
2. [minor] modules/antfarm/intruder.py:297, while the beetle digs, a tick costs 16 to 58 ms on average on the Pi against 6 to 7 ms otherwise (worst 354 against 319 ms, `tools/digins.py`, `docs/decisions.md`): every bite makes the nav fields stale. It lasts about as long as the dig and comes once in 12 to 24 hours; watch for stutter at the device check.

Checked and fine: CI push run 52908416646 on ebf99a2, the last code commit, passed. CI lifecycle run 52909128062 failed only "levels off" (mean 32.1, need 45 to 75), the open owner decision, as the plan allows; its other nine checks passed. The diff against the plan's six steps: conditions for coming, states and caps, alarm and attack with every way out, rescue and the brood rules, the record in `nest.spurs` with save and restart, drawing. A visit on a copy of the live save (seed 3): burrow closed, its grass cells grass again, no ant in a solid cell, no `attack` or `rescue` left. Screenshots are there and show look A in the burrow and the fight; the dark body is mostly hidden behind the ants there, which the owner's device check already asks about.

Verdict: No blocking findings
