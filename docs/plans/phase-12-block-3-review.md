# Review: phase 12 block 3 (surface)

## Round 1, 2026-12-23, against main...HEAD (68557f3)
1. [minor] docs/status.md (block 3 line): draw2 4.677 ms is +11 percent against the phase start (4.199), over the plan's 10 percent rule; the plan says to name a phase check in status Next in that case. Within 10 percent of block 2 (the Done-when check), and the rise is recorded as noise level, so not blocking. Expected: one line in status Next that a phase check (perf on CI and caps) before the merge is optional.
2. [minor] `.screenshots/phase-12-block-3/surface.png` shows the creatures only; the aphid cluster with a shifted aphid and a drop is missing (the build notes this). Tests cover the blits, shift and drop.
3. [minor] render.py `_creature_blit`: the ladybird's stem pad is `round(2 * width / 8)` (2.75 rounded to 3 px against 2.67 exact), a sub-pixel offset of the padded sprite; invisible.

Checked and fine: poses.creature_frame table matches the plan (springtail crouch by timer, hop base, woodlouse/beetle antenna plus leg phase, ladybird wait/open/fly, gone is None); aphid_shift keeps one entry per cluster, drops ended and out-of-span entries; aphid_drop uses the second half of the stroke and nearest height; aphids are out of the flora layer and sway frames, and the blit position matches the old painted spot (cx - 1, cy - 1 with body row, column and highlight) with the sway from `_stem_x(st, dy)`; `_on_stems` covers shown clusters; frame=None sprite and cache key unchanged, padded pose sizes agree (ladybird up sprite 11 x 16 against 8 x 16, offset by the pad); creature frame and aphid entries are in the pose sig only for things in span; no sim or colony rng use (`pose_rng` only). pyflakes clean; `tests/test_surface_poses.py` 12 passed on the Pi. CI: run 51461730507 on the last code commit b033265 passed (the later status-only commit's run was still going; docs only).

Verdict: No blocking findings
