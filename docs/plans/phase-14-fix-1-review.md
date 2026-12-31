# Review phase 14 fix 1

Plan: `docs/plans/phase-14-fix-1.md`.

## Round 1, 2026-12-31, against main...HEAD (2b049c8)

1. [minor] modules/antfarm/workers.py:257, in the live farm's brood room the brood covers the whole chamber (columns 471 to 497 of 469 to 501), so `_off_heap` leaves nothing and resting ants take the air over the brood. On a copy of the farm's save over 3000 sim s, 213 of 292 place choices found no free place (73 of them only because of resting ants, about 3 sitting among the 11 places). Those nurses then feed from any cell of the room, not head down over a larva, so fewer stand at the brood than in the prototype. This follows the plan's rule and the prototype's; if wanted, keep resting ants off the rows of the places when no column is left.
2. [minor] modules/antfarm/workers.py:337, `_face_brood` turns a side view ant to the pile anchor, not to the brood. A nurse or prey carrier that stands between the heap and the anchor turns its back to the brood (57 of 545 side view samples in the same run). Face the middle of `_heap_span` instead.
3. [minor] modules/antfarm/workers.py:330, in a low room the floor cells are ranked by neighbours in the window before ants on the cell itself. With ten nurses in the founding chamber of seed 1, three stand on column 233 while columns 230 to 232 are empty (10 ants on 6 cells). "Done when" (at most 3) holds. Ranking the cell's own count first would spread them.
4. [minor] tests/test_nurse_feed.py:177, `test_ten_nurses_take_different_cells` only asserts at most 3 on one cell, not the plan's "different cells", and runs in a low room. No test reaches the back wall branch of `brood_spot` (own places over the brood, `dir` 2), which I checked by the screenshot and the run above only.

Checked and fine: CI push runs 52867438325 (c5df07b, the last code commit) and 52868161110 (2b049c8) passed. Lifecycle run 52868103477 (c5df07b) failed one check, "levels off": mean workers 32.4 (need 45 to 75), halves 31.3 and 33.6. This is the known seasons failure waiting for the owner (27.6 before this fix, run 52005365424); the other nine pass, with 1 dead larva of 113 laid (before: 4 of 100), 0 hunger deaths, 28 of 28 through winter and peak 54. Resting places, room weights, winter and pantry rules, the saved `stand` key with its migration shift and default, draw order (a sorted copy) and the two screenshots match the plan. All 11 nurse places on the save copy lie within 2 columns of drawn brood, so the looks dressed from the world seed do not show. The live-save and perf numbers in decisions.md predate the CI fix and were not rerun; the lifecycle run covers feeding.

Verdict: No blocking findings
