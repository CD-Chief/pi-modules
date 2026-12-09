# Phase 7 block 3 review

## Round 1, 2026-12-09, against main...HEAD (44ae20a)
1. [blocking] .screenshots/phase-7-block-3/after.png, plan mismatch: "Done when" asks for screenshots that show a lower, wider mound after rain. The after run moved 13 grains (0 slid) and then the colony ended of age and stopped updating, so after.png is covered by the "Colony 2 has ended" overlay and the mound (columns 0 to 15) is about one row lower and no wider; measured top rows at x 0 to 20 px go from 127 to 135, nothing else changes. The screenshot does not show the wash working. Fix expected: redo the pair with the rain applied to a colony that keeps running for the whole wet part (start the rain before the colony nears its end, or pick a tick count and seed where it lives through about 3000 sim s of rain 0.8, which is about 160 grains), so after.png has no end overlay and the mound is clearly lower; if this mound cannot widen because it is walled by the grid edge and the keep, say so in status.md and add a second pair (or a headless frame from the test mound at x 350) that shows a slide.
2. [minor] tests/test_wash.py:76, the flat-layer half of test_tall_pile_slides_flat_layer_washes sits under an `if`, so it passes without asserting anything when the ground at columns 340 to 344 is not flat; build the layer on a column pair that is known flat (or assert the condition) so the wash path is always checked.

Verdict: fix the findings above

### Fixes
1. Fixed: screenshots redone (seed 42, `--brood-speed 200`, 16000 ticks clear for `before.png`, before the queen dies at about 17000; then normal ageing and rain 0.8 for 30000 ticks, 3000 sim s, for `after.png`). The colony keeps running, no end overlay; 160 grains washed, spoil 141 to 31, the mound right of the entrance is gone to a low rise. It is no wider: 0 slid, since this mound has no step of 2 rows or more; the slide is covered by `tests/test_wash.py`. Status says so. Screenshots are git-ignored, so no commit.
2. Fixed: the flat layer is now built on the first run of five flat, bare columns right of the keep, and always asserts washed 1, slid 0 (commit "Flat-layer wash test always asserts on a known flat run").

## Round 2, 2026-12-09, against main...HEAD (3949818)
Round 1 fixes checked. 1: `before.png` and `after.png` retaken; the colony runs through the rain (no end overlay), and the mound right of the entrance is washed down to a low rise (160 washed, spoil 141 to 31). It is no wider because this mound has no 2 row step; status.md says so, and `tests/test_wash.py` covers the slide. 2: the flat layer is built on the first five flat, bare columns right of the keep and always asserts washed 1, slid 0 (2c63250). `tests/test_wash.py`: 10 passed; pyflakes clean.

Verdict: No blocking findings
