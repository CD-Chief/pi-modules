# Review: phase 2 block 4

## Round 1, 2026-12-07, against main...HEAD (d8c1278)
1. [minor] .screenshots/phase-2-block-4/night.png, plan step 2 asks to confirm at night that dark ants still stand out from the pale tunnels; the night shot is a fresh world with no tunnels, so only ants against the sky were checked (status says so). Nothing in the code is wrong; take one night shot of a world with a dug nest (for example `--at` after sunset with enough `--ticks` to finish founding) when convenient, or as part of block 5's screenshots.

Checked and fine: cloud style B rectangles and underside colour match the plan and demo `cloudB`, sprites rebuild only when colour or underside changes (test); `NIGHT_GROUND_DIM = 0.45` with tests using the constant (full night rounds to 0.5 with 8 light levels, recorded in decisions); `_layout` slant matches `SHAPES.B` and demo `planNest` (chamber at `back + ((SHAFT_DEPTH - 1) // SHAFT_SLANT) * side`, plug limited to `x0..x1`, `_columns` includes shifted shaft cells); `SHAFT_SLANT = 0` gives the old straight plan (test); an old straight save loads and finishes (test); no save format change; founding seeds 1 to 8 pass; no shaft or chamber cell next to open air below the base in 300 seeds; docs rows, owner answers, roadmap entry and status edits as planned. Screenshots: day and sunset clouds show style B; nest mid-dig and sealed match demo panel B (shaft slants toward the chamber, plug at the top, queen in the chamber). Light checks: pyflakes clean, 86 tests pass in sky, render, nest, founding, spoil, resume, nav.

Verdict: No blocking findings
