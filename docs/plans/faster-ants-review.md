# Faster ants: review

## Round 1, 2027-01-02, against main...HEAD (e0d1bc9)
1. [minor] tests/test_faster_ants.py:84, `test_surface_normal_at_the_edges` cannot fail: `below` is False for all six listed cells, so `... or not below` is always true, whatever `surface_normal` returns. The new shortcut in `surface_normal` reads the same as the function it replaces, so nothing is wrong in the game. Fix: compare `surface_normal` with a cell below made solid, and drop the `or not below` form.

Checked and fine: the block's code (bde296b to 7d29571) gives the same answers as the code it replaces. Items on the ground: every change to the list or to an item's height either changes the list, its length or `world.version`, or calls `reindex`, which clears the kept look. Resting ant: every role's `rest` task only counts `timer` down, and the shortcut leaves out ants that drink, share or eat from their crop. Room cells: the kept answer depends on the cells (`world.version`) and the room's list, and no caller changes the returned list. Saves: the packed text is reused only when the raw bytes are equal. Open cells: nothing outside `World` writes the grid while the game runs. Walking, `arrived`, colour levels, `enough`, peak and the searcher's early checks match the old conditions and keep the order of random draws. The later phase 19 block 2 commits do not break these caches. CI on 7d29571: push run 53052626701 passed (1944 tests) and soak 53052668121 passed; lifecycle 53052664523 fails "levels off" (mean 27.6) and nests 53052660917 fails workers, irregular and grows, with the same numbers as on 3d17dbc before the block (runs 53023571811 and 53023591724), so they are not findings here.

Verdict: No blocking findings

### Fixes
1. Fixed 2027-01-02: the test now sets the cells round each edge and compares the exact normal, with and without ground below.
