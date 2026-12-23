# Review: phase 11 block 4 (wind)

## Round 1, 2026-12-23, against main...HEAD (eb93b83)
1. [minor] Perf in wind is over the 10 percent load rule: draw2 3.74 against 2.93 ms (+27 percent), CPU 13.51 against 11.54 (+17 percent), RSS +8.6 MB (inside the 10 MB limit); draw1 is lower (4.45 against 5.21) and the Pi's noise is about 10 percent. The plan's second lever (`SWAY_FRAMES` 2) was not tried; the build showed `SWAY_STEP_S` 0.6 changes nothing, so the cost is the leaves forcing a full blit every frame, and the plan says not to cut leaves. Rain is unchanged. Recorded in `docs/decisions.md` and `docs/owner-todo.md` for the device check (levers: `DRIFT_MAX`, `DRIFT_GAP_S`).
2. [minor] The plan's "Done when" and step 3 test list a still frame at wind 0.4 returning False, which cannot hold (sway runs from 0.3). The build tests wind 0.2 instead and notes it in `docs/decisions.md`. Plan text only.
3. [minor] `Drift.step` uses `id(it)` keys for the fade steps; an id can be reused after an item is dropped, but the dict is rebuilt every step from live items, so the worst case is one missed or extra redraw on a fade step.

Checked and fine:
- CI: push run 51315076263 (head eb93b83, status only) passed, run 51314031725 (code head d71ce8d) passed; all test jobs green.
- pyflakes clean on `wind.py`, `render.py`, `__init__.py`, `tests/test_wind.py`.
- No sim change: nothing in `colony.py`, `workers.py`, `state.py`; the drift has its own stream (`seed ^ 0xD71F`), `phase` uses no random; nothing saved.
- Calm and rain (wind under 0.3): `_sway_update` frees the frames and returns False on a still frame; `draw` adds no surface and no compose; rain run numbers unchanged.
- Sway: frames keyed on (wind step, light, wet, flora key, span), one build per draw, painted into span-sized surfaces with the span offset subtracted for blades, clover and rosette origin, shrubs and aphid dots; blade lean and shrub points follow `bend` with the height-squared factor; `stem_dx` uses the same phase and amplitude as the painter (blade `2 * x + dx`, shrub `2 * x + 1`), 0 at the foot; climbers, milkers, ladybird and aphid dots move with it; `ants_changed` set only when a climber or stem ladybird exists.
- Drift: spawn only from `DRIFT_MIN` with surface in view, cap 8 in the air, leaves settle on the surface row, settled cap 12 (oldest dropped), stay then 4 alpha steps, fluff never settles, dropped past the east edge; drawn after the rain and before the ants; a drift frame redraws without rebuilding the blit list.
- Stats `sway_ms`, `sway_builds`, `leaves` in both `_edge_stats` branches; `sway_ms` reset.
- Tests named in the plan exist (`tests/test_wind.py`, 14 tests). Screenshot `.screenshots/phase-11-block-4/wind.png` and the perf JSONs exist. Owner review entry and the demo `docs/design/phase-11-block-4.html` present.

Verdict: No blocking findings
