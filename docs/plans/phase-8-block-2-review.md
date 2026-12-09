# Review: phase 8 block 2 (true-scale grass and small plants)

Plan: `docs/plans/phase-8-block-2.md`.

## Round 1, 2026-12-09, against main...HEAD (d0c785b)
1. [blocking] .screenshots/phase-8-block-2/, plan step 3 screenshots incomplete: `mound.png` was not taken, `zoom3.png` shows only blade tips against the sky (no blade base, no soil, no ant near the base), and `noon.png` has no nest (plan: "wide shot of seed 42 with a nest"). So the plan's visual checks "the mound and entrance are bare", "blades stand on the surface (no gaps or floating)" at zoom and "ants draw in front" were never looked at. The builder's reason (a `--test-workers` world has no nest) does not hold: `main.py` reads `<data dir>/antfarm/save.json` with `--persist`, so a scratch data dir holding the gunzipped `tests/data/save-400x240.json.gz` (as `tools/perf.py` does) gives the migrated nest with mound and entrance. Fix expected: take `noon.png` and `mound.png` from that save (wide shot on the entrance, clumps either side of a bare mound), retake `zoom3.png` with `--camera 3,...` on a clump base with an ant near it, read each, and correct the decisions row that says they were not taken.
2. [minor] tests/test_render.py:752, `test_view_moving_out_of_the_painted_part_repaints` asserts `r.flora_builds >= builds`, which is always true, so it does not prove a repaint happened when the view left the span (only the span assertion checks anything). Fix expected: assert `== builds + 1` from a start view whose span does not cover x 0..800.
3. [minor] docs/decisions.md, rows "Phase 8 block 2 against the baseline" and "Plant repaint costs about 42 ms": draw1 in rain reads +16 to +38 percent (budget 10) and a repaint is about 42 ms (plan: a few ms). The named remedy was applied once and the result written down, as the plan asks; the numbers are noisy with the farm running. Left for the device check in `docs/owner-todo.md` (dusk stall, CPU).

Verdict: fix the findings above

### Fixes
1. Fixed: `noon.png`, `mound.png`, `zoom3.png` retaken from the fixture save and read (nest, bare mound between clumps, blade bases on soil, ants in front); decisions row corrected. Commit: see the docs commit after the test commit.
2. Fixed: the test now paints for a narrow view, moves out of the span and asserts `== builds + 1` (commit "Repaint test asserts exactly one repaint after the view leaves the painted span").
3. Skipped: draw and repaint numbers are noisy with the farm running and are already on the device check in `docs/owner-todo.md` (dusk stall, CPU); no code change without a device reading.


## Round 2, 2026-12-09, against main...HEAD (fc4b324)
Round 1 fixes checked: finding 1 fixed (`noon.png` shows the nest and entrance, `mound.png` clumps either side with bare ground near the entrance, `zoom3.png` blade bases on the soil with ants walking in front; decisions row corrected and the fixture-save method written down). Finding 2 fixed (`tests/test_render.py` paints for a narrow view, leaves the span and asserts `== builds + 1`; passes, pyflakes clean). Finding 3 skipped with a reason that holds (noisy numbers, on the device check in `docs/owner-todo.md`).

1. [minor] docs/decisions.md, rain draw1 over budget and a 42 ms plant repaint stay open until the device check (carried from round 1, finding 3).

Verdict: No blocking findings
