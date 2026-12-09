# Phase 8 fix 2 review

## Round 1, 2026-12-09, against main...HEAD (298b42b)
1. [minor] docs/decisions.md (phase 8 fix 2 row), the live-save check reads "ants on at least half the floor of rooms 1, 2 and 6" as floor cells rested on over the 1200 sim s run, not at one moment (only 2 or 3 ants rest per room at a time). The row says so and the stack drops 5 to 1, so the doorway pile is gone; nothing to fix unless the owner wants the stricter reading.

Checked: settle reaches `_go_rest` in every role (idle, dig, nurse, forage, clean) through their `elif` chains; the forager food drop (`home` with a load) and eating are unchanged; shelter recall and `everyone_in` do not depend on `rest`; `walk_to` copies seek's bout and pause logic and gives up when no move gets closer; `rest_spot` uses the same room fallback as `room_field`; `settle` is in `state.CELL_TASKS`. Light checks: 97 passed (`tests/test_rest_spread.py tests/test_brood_rooms.py tests/test_rooms.py tests/test_roles.py tests/test_migrate.py tests/test_state.py tests/test_modules.py`), pyflakes clean.

Verdict: No blocking findings
