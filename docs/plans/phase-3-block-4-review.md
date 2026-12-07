# Phase 3 block 4 review

## Round 1, 2026-12-07, against main...HEAD (75cceb0)
1. [blocking] modules/antfarm/workers.py:340, a forager coming home with food walks the field of its randomly picked rest room (`_go_rest` uses `room_field(col, a.room)`), not the founding chamber. Only the arrival check uses `chamber_field`, so the food is delivered only if the ant happens to step on a founding floor cell on the way. Failure: with one finished room, a forager given `crop`, `room = i` and started at the entrance rested in room i still carrying the food on 41 of 48 trials (seeds 1 to 8, 6 trials each); it then goes out again with the load and the find is lost or delayed. Deliveries drop as rooms are added, which goes against "food is still delivered to the founding chamber" and will starve the colony. `test_food_lands_in_founding_chamber` starts the ant on the founding floor, so it misses this. Fix expected: while `carrying` is food, seek `chamber_field` until delivery, then walk to the picked room; add a test that starts a loaded forager at the entrance with `room` set to a new chamber and checks `col.food` rises before the ant rests.
2. [blocking] tests/test_brood_rooms.py:89, `test_workers_come_out_in_the_room` fails at HEAD (it passed at 811ad33, where it was added). It calls `col.update(0.5)` once with `brood_acc` at 0.0 and `BROOD_STEP_S` 1.0, so no brood step runs and no worker comes out; whether it passes depends on the leftover `brood_acc` of `opened_colony`, which later commits shifted (more rng draws). Status says light runs of touched tests passed. Fix expected: make the test independent of `brood_acc` (set it to `C.BROOD_STEP_S` or update by a full step), then rerun the step 3 tests.
3. [minor] The Done when line "every finished chamber's floor is reachable in the nav fields from the entrance and from the founding chamber" with `ROOM_MAX` rooms has no test. Checked by hand here: on seeds 1 to 10 with 8 rooms carved, every floor cell of every room is reached by BFS (reach 160) from the entrance and from the founding floor. A test would keep it true when block 5 tunes sizes.
4. [minor] The founding pile (eggs and larvae stay there, uncapped) stacks above the chamber ceiling into the soil (`build-carry-zoom.png`, `build-pupae-zoom.png`); status names it as block 1 packing. Worth a block 5 item. The other screenshots are present and show two new chambers (`beside`, `branch`) and pupae in the new one.

Verdict: fix the findings above

### Fixes
1. Fixed: a forager carrying food seeks the founding chamber until delivery, then walks to its room; new test `test_loaded_forager_delivers_before_resting` starts at the entrance (fails without the fix). Commit "Foragers deliver food to the founding chamber before resting".
2. Fixed: the test sets `brood_acc` to `BROOD_STEP_S` before the update. Commit "Make the room hatch test independent of the brood step timer".
3. Fixed: `test_full_nest_rooms_reachable` carves `ROOM_MAX` rooms on seeds 1 to 3 and checks every floor cell is reached from the entrance and the founding floor. Commit "Test that all chambers are reachable from the entrance and the founding chamber".
4. Skipped for now: added to block 5 in the plan's later blocks list (founding pile packing).

## Round 2, 2026-12-07, against main...HEAD (059da30)
Round 1 fixes checked: 1. `_run_forage` now seeks `chamber_field` while carrying food and returns until delivery, then `_go_rest` walks to the picked room; `test_loaded_forager_delivers_before_resting` starts at the entrance with `room` set to a new chamber and fails on all 4 seeds with the fix reverted (checked in a scratch worktree). 2. `test_workers_come_out_in_the_room` sets `brood_acc` to `BROOD_STEP_S` before the update, so a brood step always runs. 3. `test_full_nest_rooms_reachable` carves `ROOM_MAX` rooms on seeds 1 to 3 and checks every walkable floor cell by BFS from the entrance and the founding floor. 4. Moved to block 5 in the plan's Next blocks. Pyflakes clean; `tests/test_rooms.py`, `test_brood_rooms.py`, `test_forage.py`, `test_hunger.py`, `test_midden.py`, `test_opening.py` pass (62).

No new findings.

Verdict: No blocking findings
