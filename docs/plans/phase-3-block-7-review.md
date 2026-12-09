# Phase 3 block 7 review

Plan: `docs/plans/phase-3-block-7.md`. Block commits a3226a0 to b2bd786 (a734a6c after them is a roadmap note from another session, not part of this block).

## Round 1, 2026-12-08, against main...HEAD (a734a6c)
1. [minor] tests/test_state.py, the Done when line "a save made with brood over the old cap loads, and nothing is thrown away" has no test. The code is right (`state.colony_from_dict` never trimmed brood, and `BROOD_MAX` is gone everywhere), so nothing fails today; a later load-time trim would go unnoticed. Fix expected, when convenient: one round trip of a colony with more than 30 brood items that checks every item comes back.

Checked and found right: `feed_order` (danger first by hunger, then oldest, used by the sealed queen and the nurses); worker hunger and the queen's upkeep on `LIFE_DAY_BASE`, with the test helpers' scaling recorded in decisions; `feed_open` refills the queen only above `FOOD_SPARE` and never takes food below it; `want_lay_open` with `brood_ok` (8 per nurse, at least one nurse counted, workers plus brood under 120); `hatch` without the cap; `wear_step` (top cell `SPOIL` above `nest.ground`, outside the keep, no ant or item in the column, no falling grains, highest column first with ties by `colony.rng`, `surface[x]` to the next solid cell, at most one grain per step, nothing before the nest); `worn` and `wear_acc` saved and read with `.get`; the four stats in `Colony.stats` and `AntFarm.stats`; `tools/lifecycle.py` checks, thresholds and rotated parts (about 16 MB of rows against the writer's 20 MB kept); the CI step and `if: always()` upload. The `test_nursing` pin is gone and the test passes. No screens changed, so no screenshots are needed. No em dashes, no attribution in commits.

Light checks run in this review: pyflakes on `modules/antfarm`, `tools` and the new tests, clean; `pytest -q` on test_level, test_wear, test_lifecycle_tool, test_brood, test_hunger, test_state (95 passed) and test_wellbeing, test_nursing, test_queen_death, test_claustral, test_opening, test_forage, test_lifecycle_tool (114 passed). The full suite and the lifecycle run are left to CI.

Verdict: No blocking findings
