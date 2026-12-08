# Review: phase 4 block 1

## Round 1, 2026-12-08, against main...HEAD (d41be84)

Checked: the touch probe, the gesture recognizer (tap, double tap, drag, pinch, release, cancel), the wake-press handling in `dispatch` for both event orders SDL may send (synthesized mouse before or after the finger event, fallback and pinch mode), the `touch.gestures` setting, the camera (view sizes, pan, zoom about a point, pinch steps, double tap cycle, idle return, ease back), zoomed drawing (reused `frame` and `zoomed` surfaces, nearest-neighbour scale, card and badge drawn after the zoom, view in the change check), the module wiring, stats keys and `--camera`. Every test the plan names exists. pyflakes is clean on the changed files; `pytest -q` on test_gestures, test_camera, test_touch_probe, test_touch_wiring, test_settings and test_render: 56 passed. Screenshots z1, z2 and z4 in `.screenshots/phase-4-block-1/` match demo option B (crisp square pixels, pill top right on z2 and z4, none on z1). No em dashes, no attribution in the block's commits. Full suite, soak and device checks not run (CI and owner).

Verdict: No blocking findings
