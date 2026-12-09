# Review: phase 7 block 1

## Round 1, 2026-12-09, against main...HEAD (ec81067)
1. [minor] modules/antfarm/render.py:286, when rain eases below one drop, `Rain.step` returns False and `draw` returns False if nothing else changed, so the last drawn drop stays frozen on screen until a cloud moves a cell or an ant moves (usually within seconds). Fix when convenient: treat the frame as changed once more on the step where the active count falls to 0.

Checked: weather model against plan step 1 (day plan, segment lookup, pre-rain ramp, easing, wet, fixed mode, stats); sky `_apply`, cache key with `cloud_count`, darker clouds, wind drift; `build_lut` wet, `set_tone`, `Rain` fixed list, drops before sprites, no scene rebuild for drops; `--weather` flag, weather from the world seed after the save is read (stable across restarts), stats keys. Screenshots `.screenshots/phase-7-block-1/` clear, cloudy, rain, wind match the demo method (same cloud model and colours); rain topsoil 63,42,26 to 44,29,18 (30 percent), dirt unchanged, sky greyer, drops visible. Reran weather, sky, render, modules tests (67 passed) and pyflakes on `main.py modules runner`: clean. Full suite, soak and the device check not run.

Verdict: No blocking findings
