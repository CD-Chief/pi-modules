# Review: phase 2 block 1

## Round 1, 2026-12-07, against main...HEAD (0bc3125)
1. [minor] tests/test_ants.py:70, the plan asks that the 6000-tick worker run shows "x changed", but the assertion is `a.x != x0 or len(set(path)) > 1`, which also passes for an ant that only moves up and down a wall. Today the run does move in x, so nothing fails; tighten it to `any(p[0] != x0 for p in path)` when the file is next touched.

Checked and fine: sprite grids match shape A and the queen in `docs/design/phase-2-block-1.html` exactly; `eight()`, `winged()`, `place()` and `SpriteBank.sprite_for` follow step 1; walking, diagonal corner rule, dead ends and the drawn direction follow step 2; the queen's phases follow step 3 (extra run over seeds 1 to 150: anchor never in a solid cell in flight, always walkable while searching, `chosen` reached by tick 1397, every site passed `good_site`); the scene cache and blit list follow step 4 (`scene_builds` unchanged on ant-only changes); `--test-workers` and the `m_` stats keys follow step 5. Screenshots flying, shedding, searching, workers and night are in `.screenshots/phase-2-block-1/`, 800x480, shape A. Headless rerun (`--seed 42 --ticks 36000 --speed 1000 --test-workers 50`): tick_ms_avg 0.68 to 0.72, rss_mb flat at 102.99 over 60 records. Sim code imports no pygame; pyflakes clean; the block's tests pass (41); no em dashes, no attribution in commits.

Verdict: No blocking findings
