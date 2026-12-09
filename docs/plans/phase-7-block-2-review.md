# Review: phase 7 block 2

## Round 1, 2026-12-09, against main...HEAD (69748b9)
1. [blocking] modules/antfarm/roles.py:44 and modules/antfarm/workers.py:220 (dig "carry"), with modules/antfarm/shelter.py:44 (`everyone_in`): room digging goes on while the rain plug is in (dig stimulus `DIG_ROOM_STIM`), but a digger that cuts a face then walks its spoil to `drop_field` above ground, which the plug has cut off. `everyone_in` only checks who is above ground, so the plug goes in while diggers are inside a room, and every digger then holds its grain under the plug for the whole shelter: its task never ends, so it never eats (`eat` starts only from an empty task) and never re-picks a role. `_recruit` skips carrying ants, so when every born worker is such a carrier (a small colony with a room planned) no one is left to unplug: `rain_plug` stays True, `_start_forage` stays blocked, and the colony starves. Reproduced: opened colony from `tests/test_shelter.py`, a room planned with `RM.plan_room`, storm, plugged after 17 sim s, workers on dig: all 9 stuck on `carry` with spoil for 1800 sim s; after the rain ended, still plugged 600 sim s later (`PLUG_HOLD_S` is 120). Fix expected: no spoil trips while the rain plug is in (room digging paused while `rain_plug`, `_start_dig` goes home; or a carrier drops its grain inside), and the plug placed only when no worker carries spoil out; a test with a room planned in a storm that checks the diggers are not left carrying and the plug reopens after the hold.
2. [minor] tests/test_shelter.py:259, `test_storm_preempts` only checks that `"storm"` is in `CAM_PREEMPT` and the five kinds are in `CAM_EVENTS`; the plan asked for a test that a storm preempts in the director (a current shot cut short by a `storm` event).

Verdict: fix the findings above

### Fixes
1. Fixed (e901074): dig stimulus 0 while the rain plug is in, `_start_dig` sends the ant home, a carrier drops its spoil where it is while plugged, and `everyone_in` waits for diggers carrying spoil; test `test_room_digging_in_storm` (room planned, storm, no one left carrying, plug reopens after the hold).
2. Fixed (e901074): `test_storm_preempts` now runs the director: a storm cuts a held dig shot short.

## Round 2, 2026-12-09, against main...HEAD (d45a5c0)
Round 1 fixes checked: finding 1 fixed in e901074 (dig stimulus 0 while `rain_plug`, `_start_dig` goes home, a carrier drops its spoil where it is while plugged, `everyone_in` waits for spoil carriers; `test_room_digging_in_storm` covers a room planned in a storm, no one left carrying, plug reopened after the hold). Finding 2 fixed (`test_storm_preempts` runs the director and a storm cuts a held dig shot short). Reran shelter, roles, director tests (41 passed), pyflakes clean.

Verdict: No blocking findings
