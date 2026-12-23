# Review of phase 11 block 5

## Round 1, 2026-12-23, against main...HEAD (ed7eaa2)
1. [minor] docs/status.md: the page is 511 words, over the 500 limit; trim at the next status edit.
2. [minor] modules/antfarm/config.py:539, wind stays over the 10 percent load rule after the leaf step (0.3 s: draw2 +15.1 percent, CPU +12.3; rain draw2 +10.1, CPU +2.6). Recorded in decisions.md and owner-review.md as the plan allows (one retry with 0.3 done, no further cuts); the owner decides to accept or cut leaves or sway. Not a defect of the build.
3. [minor] docs/plans/phase-11-block-5.md: the plan said the move step caps dt at 0.2 s; the build raised the cap to 0.4 and scales the wobble by min(dt, 0.2) / 0.2, which is needed for the 0.3 s step to lose no distance. Correct, and noted in decisions.md.

Checked and fine:
- `Drift.step` (wind.py): between moves, air items are kept untouched, the fade check and the spawn timer still run, False is returned unless a fade step changed; `self.last` is set only on a move. The renderer (render.py:640) needs no change.
- Tests: `tests/test_wind.py` has the 5-of-30 and the distance-per-second tests (step 0.2 against 0); `tests/test_creatures.py` has the three planned tests (prey unload counts `food_in` once, director drops a gone creature, climbing worker chases a ladybird). All three match the plan.
- Perf numbers against fa8c6ba and the 0.3 s try are in decisions.md; the owner-review entry, owner-todo list and roadmap line are in place.
- CI: push run 51320310451 on ed7eaa2 passed (the code commit bdaa6f4 run 51319142162 passed too). Soak run 51320186558 passed.
- Lifecycle run 51320180718: failed only the levels rule (mean workers 56.5, halves 48.6 and 64.4, differ 25 percent, need under 15); the known open owner item from phase 9 fix 4 (33 percent before the phase), so not a new finding and better than before. All other lifecycle rules passed (peak 90, hunger deaths 0, safety limit 114 of 120, queen dies of age, new world starts).

Verdict: No blocking findings
