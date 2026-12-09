# Review: phase 5 block 1 (food on the surface, found by touch)

## Round 1, 2026-12-08, against main...HEAD (66eb121)
1. [minor] modules/antfarm/food.py:86, `lift` lets an item fall into any open cell dug under it, so an item can drop into a tunnel below the surface, where foragers never look (`touching` is checked only above ground); it then just spoils after `FOOD_LIFE_D`. This is what the plan asked ("a dug cell below makes them fall"); no fix needed in this block, worth keeping in mind for block 3 (tap to drop food).

Checked: food spawn rules, cap, expiry, the sim clock and saves (old saves with `supply` load) against the plan; touch-only finds with no steering; `col.version` bumped on spawn, take, expiry and lift; carried `seed` handled in delivery (food, no husk), death drop and the carried pellet; option B grids match `docs/design/phase-5-block-1.html`; stats keys in colony and headless stats; decisions rows for the baseline, the tuning run (peak 6 vs 6, hunger deaths 0 vs 0, nav_ms 1526 vs 1280, spoiled share 0.88) and the spawn-after-nest choice. Screenshots `.screenshots/phase-5-block-1/1x.png` and `4x.png` show items on the ground. Light checks rerun: pyflakes clean; `pytest -q tests/test_food.py tests/test_forage.py tests/test_state.py tests/test_sprites.py tests/test_render.py tests/test_hunger.py`: 97 passed. Full suite and soak not run (CI).

Verdict: No blocking findings
