# Review: phase 10 block 4 (extra entrances)

## Round 1, 2026-12-23, against main...HEAD (0031132)
1. [minor] `modules/antfarm/rooms.py` (`plan_exit`, `EXIT_DEPTH` 30, `EXIT_GAP` 30): on the live nest the planned limits give no exit (`exit_fails` 1, recorded in decisions.md and owner-review.md; with run-time 46 / 22 an exit opened in 270 s). This is the plan's numbers and an open owner decision, not a defect; one config line each if the owner changes them. No fix needed now.
2. [minor] `.screenshots/phase-10-block-4/exit.png`: the exit and its two spoil mounds match look E1 in shape (narrow slanted shaft, mound each side), but the mounds are low and wide (about 1 to 3 rows) rather than a clear cone. Within the plan's `EXIT_MOUND_H` 3; tuning only.
3. [minor] `modules/antfarm/state.py:181`: the `colony_to_dict` line grew past the file's line width (`room_fails ... exit_fails ... room_acc` on one line). Style only.

Checked and fine:
- CI: run 51260562180 (commit 0031132, the block's last) passed, as did 51260536459 (code commit 0f768ce). The later commit dbd25d5 only touches workflow files and skills.
- One keep rule: every `nest.keep[0] <= x <= nest.keep[1]` test of the plan is `nest.in_keep` (settle, `_free_fn`, food spawn and drop, out field sources, forage and clean `out` and `dump`); `out_field` side split stays on the founding keep; `food.drop` steps out of every keep.
- `plan_exit` rules match the plan (depth, `ROOM_EDGE`, stone, clay, gap to every keep, items and grains on keep columns, parent room excepted); the pre-test in `plan_exit` is conservative (never drops a top that could work).
- `room_check`: exit marked done when its work list empties, event `exit`, planned only after the pantry and with no room being dug or grown; `exit_fails` counted on None.
- Spoil of exit cells goes to `exit_drop_x` (never inside a keep); grains spawn away from the nearest open entrance.
- Storm: `plug_tops` and unplug cover every open exit, `push_out(shade, x)` places the grain past that exit's keep; with no exits the founding path is unchanged.
- Save: exits round trip with tuples, `exit_fails` default 0, `NOT_COORD["nest"]` gains `exits`; stats `exits` and `exit_fails` added in `colony.py` and `__init__.py`.
- Tests in `tests/test_exits.py` cover each step (keep rules, plan, due rules, diggers open the exit, drop rules, storm and unplug, push out, mid-dig round trip). Perf and live-save numbers are in decisions.md: no hunger deaths, nav ms +3 percent, tick ms flat.

Verdict: No blocking findings
