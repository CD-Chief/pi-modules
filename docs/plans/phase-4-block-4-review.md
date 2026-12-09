# Review: phase 4 block 4

## Round 1, 2026-12-09, against main...HEAD (db8ad03)
1. [blocking] .screenshots/phase-4-block-4/nest-4x.png, the "nest at 4x" screenshot shows only sky, a cloud and the grass line, and `full-noon.png`, `night.png` and `wet.png` are a fresh world with no tunnel dug at all. So none of the screenshots show a tunnel wall, a chamber, the soil rim (`BLEND_RIM`) or how merged soil meets the open mask, which are half of what this block draws and what the plan asks to compare with `docs/design/phase-4-block-4-b.png` (that mockup has a nest). `deep-4x.png` has one stone at the bottom edge, so the stone outline and lit top are barely visible. Fix: take the screenshots on a world with a dug nest (the live farm's world, as the mockup did, or `--seed 42` after enough ticks), with the 4x nest shot centred on the tunnels and the deep shot on stones, plus night and wet of that same world; then compare by eye with look B and note the result in decisions.
2. [minor] modules/antfarm/blend.py:8, `BLEND_WARP` is not used by the code: the offset size comes from the hard-coded `AMP` amplitudes (2.2 + 0.8 px = 1.5 cells), so changing the constant changes nothing but the test bound. Fix when convenient: scale `AMP` from `C.BLEND_WARP`.
3. [minor] modules/antfarm/render.py:233, `recolour` (run on each light or wet step) now costs about 43 ms on the Pi instead of about 25 ms, because of the uint16 factor multiply on the full layer. Not in the plan's numbers and not recorded in decisions; record it with the timings.

Checked and fine: open pixels never move (test and code: the swap needs both own and sampled pixel solid); the swap reach (at most 2 cells) plus the 1 px outline fits `REACH` 3 and `EDGE_PAD` 3, and the incremental-equals-full test with digs at grid edges passes; outline on the harder side, rim skips grass, stone highlight; light and wet stay in the LUT and the factor applies after it; fields from `default_rng(seed)`, not saved. Pi dig timing over the 2 ms margin at the upper quartile is reported with numbers in decisions, as the plan allows. Light checks: 55 passed (blend, edges, render), pyflakes clean.

Verdict: fix the findings above

### Fixes
1. Fixed. Screenshots retaken in `.screenshots/phase-4-block-4/` on a seed 42 world run 60000 ticks with 20 test workers (190 tunnel cells): nest at 4x on the tunnels, deep at 4x on a stone field, plus full noon, night and wet of the same world. By eye against look B: soil merges with a wobbling line, the tunnel wall and chamber have the soil rim, stones have an outline and lit top. No change needed. No commit (screenshots are git-ignored).
2. Fixed, see the commit "Scale blend offset amplitudes from BLEND_WARP" (`AMP` now shares of a total of 2 * `BLEND_WARP` px; same values at 1.5).
3. Fixed: recorded in `docs/decisions.md` (recolour about 43 ms, was about 25 ms).


## Round 2, 2026-12-09, against main...HEAD (e0e60ce)
No findings.

Round 1 checked: (1) screenshots retaken on a dug seed 42 world: nest at 4x shows the tunnel, chamber, rim and the wobbling grass, topsoil and dirt lines; deep at 4x shows a stone field with outlines and lit tops; full noon, night and wet are of the same world; they match the intent of `docs/design/phase-4-block-4-b.png`. (2) `blend.AMP` now holds shares scaled by `2 * BLEND_WARP` px, giving the same 2.2 and 0.8 px at 1.5, and the test bound follows the constant. (3) recolour 43 ms recorded in decisions. Light checks: 55 passed (blend, edges, render), pyflakes clean.

Verdict: No blocking findings
