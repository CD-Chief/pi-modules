# Review: phase 5 block 6

## Round 1, 2026-12-09, against main...HEAD (33b4560)
1. [minor] docs/status.md, the page is 588 words against the 500 word limit (plan step 2 and the page's own header); it was 530 before this block. Trim when the next block rewrites it, for example by folding the phase 4 block 4 and phase 5 block 5 sections into one line each.
2. [minor] modules/antfarm/colony.py:407, a worker loaded from a save made before this block with a non-forage role and food in the crop now keeps that role for good: only the forage task unloads, and `pick_role` returns at once for it. No such ant is in the live save (checked /home/pi/farm-data/antfarm/save.json and save.prev.json), and the live farm's commit has no foraging, so no saved data is affected today. Nothing to do unless a dev-era save is carried over.

Checked: `pick_role` returns before touching role, task or timer for seed, prey and crop; a carrier's task can only be `home` (the forage home branch), so `done` is reached only after unloading; `shelter._recruit` already skips carriers and `recall` keeps them walking home; `test_repick_waits_for_unload` covers unload, food in the store up by `FOOD_LOAD` (0.0 to 0.02 when run) and the pick after; `test_room_digging_in_storm` keeps its intent (no spoil, no `carry`, food only with task `home`). Light checks: shelter, forage, roles, trails, 54 passed; pyflakes clean. Full suite on CI not yet run (no push).

Verdict: No blocking findings
