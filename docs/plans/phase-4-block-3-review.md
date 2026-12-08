# Review: phase 4 block 3, rounded edges

## Round 1, 2026-12-08, against main...HEAD (4a115c0)

Checked: `modules/antfarm/edges.py` (blur, bilinear quarters, guard with the three-flip corner rule, neighbour material order, wall line, tile context of 3 cells and `REACH` 3), `render.py` (frame-size base, cached layer, tile redraw with `EDGE_FULL` fallback, `set_light` recolours only), stats `edge_ms` and `edge_tiles`, the rooms test fix, the tests for every "Done when" rule (incremental equals full includes x 0, x 399 and the bottom row), decisions rows with the Pi timing, owner to-do, and both screenshots (`1x.png`, `4x.png`: rounded shaft, chamber end and surface; wall line on the tunnel side only; ants and items drawn). Light checks: pyflakes clean; `tests/test_edges.py`, `test_render.py`, `test_rooms.py`, `test_modules.py`, `test_camera.py` pass (93 tests). Full suite and soak not run (CI on push).

No findings. The frame cost of a dug cell (about 9 ms against 2 ms) is over the plan's 1 ms margin; the plan allows it, it is in decisions, and the device check decides.

Verdict: No blocking findings
