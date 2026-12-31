# Review: phase 17 block 2 (controlled flooding)

## Round 1, 2026-12-31, against main...HEAD (6e8616e)
1. [blocking] modules/antfarm/brood.py:463, the brood heap layout crashes the farm with a `KeyError` when the floor of a pile's room skips a column. Not from this block, noted in status.md for this review. Nightly soak 52951889052 on `dev` at 38793ae died with `KeyError: -22` (`rest_spot`, `heap`, `pile_layout`, `_drop`, `_mid_rest`). `_layout_one` fills `surf` and `fl` only for columns that have a floor cell (lines 520 to 527), while `_mid_rest` and `_drop` read every column from `lo` to `hi`. Reproduced: a room floor of columns 100 to 123 without 112 and four larvae raises `KeyError: -23`. A likely source of such a floor is `rooms.grow_finish` (rooms.py:457), which leaves out chamber cells with open air below. The live farm's commit 4bd470b has the same layout code. Fix expected: lay the heap out on a floor with no missing column (fill a gap from its neighbours, or use one unbroken stretch), so that rooms already saved with a gap load and draw; a test with a gapped floor.

Checked and fine: CI run 52956777956 on 6e8616e passed (lint and the four test parts). Lifecycle run 52956639304 with `--flood`: two floods, 13 brood carried, no hunger death, the colony ends of age and a new one starts; only "levels off" fails (mean 32.7), as the plan allows. The start rules, soak counter, share and cut-off search, the course and its giving up, save and load with old saves, the closed room in `finished()`, the queen's move (also to the founding chamber, target 0), carriers out and on the way in, winged ants, refuse on wet cells, no new digging sites, captions, drawing and its redraw key, `--flood`, stats, `tools/floods.py`, the lifecycle input, README, decisions and device check. Step 1 closes both minor findings of block 1. The screenshot in `.screenshots/phase-17-block-2/` matches look B of the demo.

Verdict: fix the findings above

### Fixes
1. Fixed, 5cb59d7: a column the floor skips is bridged at the height of its higher neighbour, so saved rooms with a gap load and draw; `test_heap_on_a_floor_with_a_gap` (raised `KeyError` before).

## Round 2, 2026-12-31, against main...HEAD (2c227e9)
No findings.

Checked and fine: round 1's finding is fixed (5cb59d7): the heap layout bridges a skipped floor column, so every column from end to end has a height, with a test for both sides. CI run 52961622896 on 2c227e9 passed (lint and the four test parts; run 52960619661 on bdbeff0 passed too). Read again for ways back into the flooded room: the room choices of resting and winged ants, the queen's move, pupae and brood moves, the beetle's refuge and burrow, refuse, digging plans, the level and share recompute, a loaded save and the end of a flood.

Verdict: No blocking findings
