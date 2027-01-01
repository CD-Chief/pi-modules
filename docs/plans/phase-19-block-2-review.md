# Phase 19 block 2 review: real food in the nest

## Round 1, 2027-01-02, against main...HEAD (dd81e5d)
1. [blocking] modules/antfarm/colony.py:976, a failed site search for any room restarts the wait for the next food room: `self.full_s = min(self.full_s, C.ROOM_CHECK_S)` also runs when the search was for a living or pupa room. A crowded nest that finds no site for one fails every check, so `full_s` goes 30, 60, 30 and never reaches `PANTRY_FULL_S`, and no further food room is ever planned while the store stays full. Reproduced: store full and below the need for 6,000 sim s, living room searches failing (a food room site would be found): `full_s` never passed 30, no second food room. Without the failing searches it is planned after 600 s. Fix: restart the wait only when the failed search was for a food room (`if pantry:`), and add a test in `tests/test_pantry.py`.
2. [minor] modules/antfarm/hollows.py:269, a seed taken from a hollow sets `carrying = "seed"` without `load` (plan step 2: set wherever `carrying` becomes "seed"). The ant carries the old 3x2 seed pellet instead of the 4x2 seed it puts down, until a save and load gives it one. Fix: set `a.load` there.
3. [minor] tools/pantry.py:51, the tool prints what was found by kind and only totals for the rest; plan step 6 asks for found, carried, put down, eaten and lost by kind (the docstring says "put down, fed and eaten by kind").
4. [minor] docs/status.md, the plan's "peaks at least 50" is missed by the lifecycle run: peak 46, against 52 on 7d29571 (mean 28.0 against 27.6, nests peaks 56, 52 and 58; one run each). Already written in status; the owner weighs it before the merge.

Checked and fine: CI push run 53166712538 on e0d1bc9 passed. Long runs on aa4f0c7: lifecycle 53164949353 fails only "levels off", nests 53164952808 fails the known size checks; its world 3 stopped in `tools/nests.py` (fixed in e0d1bc9, not run again). `col.food` is kept and reset on every change, and no other code in `modules` writes it. Every choice of a room that left out the first food room leaves out all of them. A new world gets a new colony, so pieces never point into an old nest. Old saves: `food` becomes honeydew and pieces with the same total. A large food room (852 cells) on the test save takes 82 to 91 pieces; adding and eating hid none and put none above the limit. Food room sites were found for targets up to 6,000 cells. Draw time within the plan's 5 percent or the spread between runs (`docs/decisions.md`). Screenshots show the heap on the ragged floor; they are at zoom 2 and 4. No attribution or em dashes in the block's commits and added lines.

Verdict: fix the findings above

### Fixes
1. Fixed (e1f125b): only a failed search for a food room restarts the wait; test in `tests/test_pantry.py`.
2. Fixed (86ab7e1): the hollow's seed gets its `load`; test in `tests/test_hollows.py`.
3. Fixed (d6ab55f): `tools/pantry.py` prints found, carried, put down, fed, eaten and lost by kind; test in `tests/test_pantry_tool.py`.
4. Skipped: nothing to change in code, the missed peak is written in `docs/status.md` and the owner weighs it before the merge.

## Round 2, 2027-01-02, against main...HEAD (321412c)
No findings.

Checked and fine: CI push run 53217703893 on 321412c passed. Round 1 finding 1: only a failed search for a food room restarts the wait (`colony.py` `room_check`), and the new test covers both kinds of search. Finding 2: a seed from a hollow gets its `load`, with a test; every place that sets `carrying` to "seed" or "prey" now sets `load`. Finding 3: `tools/pantry.py` counts found, carried, put down, fed, eaten and lost by kind and puts the patched functions back. Finding 4: nothing to change in code; the missed lifecycle peak (46, the plan asked for at least 50) stays for the owner. `store.py` and the module diff read again: a founding nest with no open chamber cell draws and settles without an error. Lifecycle and nests were not run again after the fix, so their numbers are from aa4f0c7.

Verdict: No blocking findings
