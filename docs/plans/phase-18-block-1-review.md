# Review: phase 18 block 1 (old hollows)

## Round 1, 2026-12-31, against main...HEAD (9888fc6)
1. [blocking] modules/antfarm/hollows.py:310, `_site` counts the columns of all chamber cells, not the floor columns the plan asks for (`HOLLOW_ROOM_COLS`, 14). A cell is floor only when the cell below is solid, so a hollow cut along its floor (a spur, or a room being grown, running through it) still becomes a room. Reproduced on the hand made burrow of `tests/test_hollows.py` with a cut two rows high: adopted with 12, 6 and 1 floor columns. With 1 or 2 floor columns `B.pile_layout` raises `TypeError: cannot unpack non-iterable NoneType object` for pupae (and for larvae in the 1 column case), and `pupa_target` may send pupae there, so the farm would crash. The cut was made by hand; neither hollow room in the CI saves is affected (33 and 35 floor columns). Fix expected: count the columns of the piece's chamber cells whose cell below is not open; a test with a hollow cut along its floor (left alone), and lay brood in the adopted room in `test_an_extra_queen_in_it_has_her_heap_on_its_floor` (the plan's step 5 asks for the heap with brood; the test lays none).
2. [minor] modules/antfarm/hollows.py:298, a burrow's room takes its direction from the stump, not from where it was broken into: `grow_finish` compares the chamber's middle with `cells[tunnel - 1]`, and the tube cells are sorted by (x, y), so `side`, `near` and `far` come out the same whatever side `by` is on. The brood pile can lie at the entrance.
3. [minor] modules/antfarm/intruder.py:300, from reading, not reproduced: `--hollow` may lay its burrow over a line the beetle has not dug yet; `dig` then returns None and `spoil_shade(None)` raises `TypeError`. Only with the check flag (new worlds are safe, `burrow._cover` refuses the line).
4. [minor] modules/antfarm/rooms.py:369, with the gap lifted a later room may dig right under an adopted hollow room, whose floor is not worked out again. In the CI save of world 2, 6 floor cells of the hollow room are over air; a brood heap would be drawn there.
5. [minor] nests run 52967192151 failed: "workers [60, 60, 29], need 60" and "grows: world 3 missing a step". This is more than the plan allows (world 2), but it is not from this block. World 3's first two colonies starved at founding (6 nanitics, no finds), and the third had 29 workers at the tick limit. Seed 3 run on the Pi with hollows off, with the CI run's start time and default settings, matches the CI stats in every simulation value over 833 rows (49,980 sim s). The same founding starvation is in run 52879322907 (world 2), before this block. The nests runs are not repeatable across start times (the sky follows the clock), so which world fails can change. Not blocking; the owner decides (`docs/owner-review.md`).

Checked and fine: push CI run 52966263521 on a7458bf (last build commit) passed, and 52967290759 on 9888fc6. Lifecycle run 52967195909 fails only "levels off" (mean 32.1), as the plan allows. Break-ins: lifecycle none (seed 42: one hollow, sealed; its second world has none); nests world 1 none (2 hollows); world 2 one in its second colony, a cave, room adopted, seeds gone; world 3 one in its third colony, a cave, room adopted, seeds gone; world 3's first two colonies none. No traceback seen, all three nests jobs finished. Shapes, placing from its own stream, the save and old saves, the break-in in `World.dig` and its callers, the beetle's line, the gap rule, drawing and the redraw, explorers (who is called, interrupts, the seed trip), adoption timing and `ROOM_MAX`, the flag, stats, tool, README, decisions and device check. The farm copy check's worst tick (263 ms, not traced) is probably the `--hollow` place search: the same step took 89 ms on the test save, against 13 ms for an explorer's and 3 ms for adoption, so a farm without the flag does not run it. The screenshots match look A of the demo.

Verdict: fix the findings above

### Fixes
1. Fixed (fee4884): the columns counted are those of chamber cells with no open cell below; test with a hollow cut along its floor, and brood laid in the extra queen test.
2. Fixed (fee4884): a hollow room's direction is away from where it was broken into.
3. Fixed (fee4884): the beetle flees at a hollow cell on its line.
4. Fixed (fee4884): no chamber cell is dug within `ROOM_GAP` rows under a cell of an opened hollow; beside it stays free.
5. Skipped: not from this block and not blocking; the choice is the owner's and is in `docs/owner-review.md`.

## Round 2, 2026-12-31, against main...HEAD (2dbea7c)

No findings.

Checked and fine: push CI run 52978542484 on 2dbea7c (holds fee4884) passed. Round 1 fix 1: the floor columns `_site` counts are all floor cells of `grow_finish` too, 14 columns (28 px) are wider than any brood sprite, the test cuts a hollow along its floor and the extra queen test lays brood. Fix 2: a hollow room's side now comes from where it was broken into, tested from both ends. Fix 3: the beetle stops before a hollow cell, so `dig` cannot return None on its line. Fix 4: `grow_ok` refuses cells within `ROOM_GAP` rows under an opened hollow only, sealed ones change no plan. Fix 5: skipped with a reason, the owner's choice. The nests and lifecycle runs were made before fee4884 and were not repeated; the fixes act only after a break-in.

Verdict: No blocking findings
