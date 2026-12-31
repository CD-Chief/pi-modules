# Review: phase 12 block 1 (worker poses)

## Round 1, 2026-12-23, against main...HEAD (953917d)
1. [blocking] modules/antfarm/render.py:962-966 with modules/antfarm/sprites.py:1050, the groomer loses its facing on the base-sprite frames. `GROOMER` is `(gdown 0.27), (None 0.2)` four times; `poses.frame` returns None on the second half of each pair, the renderer then calls `sprite_for(a, None, e[FACE])`, and `sprite_for` only honours `face` when `pose` is set. The groomer shows the pose facing its partner for 0.27 s, then the ordinary sprite facing its own `hface` (any direction, about half the time the opposite one) for 0.2 s, so it flips back and forth four times, and again when the entry ends. The plan says the groomer faces the other ant and the groomed one faces back. Fix expected: honour `face` on a floor or ceiling when `pose` is None (base surface `side[ant.frame][((-nx, -ny), override)]`, only when `face` is not None, so `sprite_for(a)` stays unchanged), or have the renderer pass the face whenever an entry carries one. Add a test: a groomer with `hface` opposite to the partner direction shows the facing-partner surface on a None frame of `GROOMER`.
2. [minor] modules/antfarm/poses.py:49-52, entries hold a reference to the ant and are dropped only on move, ineligibility or `until`; an ant that died or was removed from `col.workers` keeps its entry (at most 30 s) and stays in `sig`. Harmless (bounded, not drawn); no change needed.
3. [minor] Perf was measured on a sample with 16 workers, so few poses were active; the plan's 10 percent check is met but says little about a busy farm. Device check in owner-todo covers it.

Checked and fine: caps and eligibility rules match the plan (`_still_ok`, `eligible`, groom pair 6 to `GROOM_CELLS` on one row, faces set towards each other, low ants may be groom partners with the counts adjusted); `sprite_for(ant)` unchanged for default args; queen, nanitics and back wall ignore the pose; pose grids copied into `sprites.py` as planned; renderer uses its own rng (`seed + 47`), not the colony's; `sig` ignores None frames so a still scene adds no redraws; no sim, rng or save change. Screenshot strip `.screenshots/phase-12-block-1/poses.png` and `perf.json` exist (tick 0.912, draw1 3.481, draw2 3.587 ms, better than block 8). CI: run 51446508261 on 953917d passed (5m41s).

Verdict: fix the findings above

### Fixes
1. fixed, 120e9de (sprite_for honours face on floor or ceiling when pose is None; test_face_kept_on_base_frame).
2. skipped, minor and bounded, no change needed.
3. skipped, minor; the device check in owner-todo covers a busy farm.

## Round 2, 2026-12-23, against main...HEAD (0b323ae)
No findings.

Checked and fine: round 1 finding 1 is fixed correctly. `sprite_for` now honours `face` on a floor or ceiling when `pose` is None (`sprites.py:1053-1054`), so the groomer keeps its facing on the `None` frames of `GROOMER` and when the renderer passes `e[poses.FACE]`; `sprite_for(a)` with default args is unchanged (`test_face_kept_on_base_frame` pins both, and the wall case). Findings 2 and 3 were minor and skipped with reasons; both stand. No other file changed in the fix. CI: run 51448059764 on 0b323ae passed (5m40s).

Verdict: No blocking findings
