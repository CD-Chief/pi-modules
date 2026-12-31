# Review phase 16 block 1

Plan: `docs/plans/phase-16-block-1.md`.

## Round 1, 2026-12-31, against main...HEAD (52c8cb0)

1. [blocking] modules/antfarm/gait.py:93, a leg stretches far past its length when the spider walks over a wide mouth. `spot` returns None when the landing place is more than 8 px from firm ground, so `lift` skips that leg; it stays planted behind while the body moves on, until its group's next turn. Mouths are up to `MOUTH_W_MAX` 12 cells (24 px) at the old ground, and the phase 14 fix 2 live-save run dug one of 12. With a 20 or 24 px hole and 25 px/s, the longest hip to foot distance reaches 42.9 px against thigh plus shin 29 and stays over 115 percent for up to 9 frames (0.6 s); rendered, one leg trails flat across the hole. The camera cuts to the spider near the entrance, so this is where it is watched. The tests and the prototype only use an 8 px hole. A spider that stops there does settle. Fix: a leg whose landing place is over a hole lands on firm ground it can reach (for example the nearer rim) and is not skipped. Test in `tests/test_gait.py` with a 24 px hole, both directions: no foot farther from its hip than 1.15 times thigh plus shin at any step, no planted foot over the hole, and a standing spider still comes to rest.
2. [minor] docs/roadmap.md, step 4 of the plan lists it, but phase 16 was not updated: it does not say that block 1 is built and still reads "open until planning" and "A moving demo comes first".

Checked and fine: CI push runs 52885756481 (3fd75f4, the last code commit) and 52886389737 (52c8cb0, HEAD) passed; the test change in `tests/test_seasons.py` fixes the cause (a load held over in the shared colony). Gait copied from the prototype with the named constants; walked across the whole saved test world both ways it keeps 4 feet planted and comes to rest at every spot tried. `surface_ground`, the `allowed` conditions, the wait, the crossing, the own random stream, the shared `avoid` helper (beetle count unchanged), one event per visit, the director's `alive` test, the stats keys, nothing saved, drawing after the blit list without rebuilding blits, the light-keyed body cache and `--spider` on both the new and the restored colony match the plan. The perf tool restores through the module, so the perf run had the spider on; draw up 0.6 to 0.9 ms, within the 1 ms allowed. The screenshots match demo look A. The wider `--spider` demo is recorded in `docs/owner-review.md`. No attribution in commits, no em dashes in the diff.

Verdict: fix the findings above

### Fixes

1. Fixed, 59129e7. A foot lands on the firm ground nearest its place that the leg can reach (the rim of a mouth), and the step check uses the same place. `GAIT_REACH` 0.85 (was 0.9) and `GAIT_SWING_S` 0.22 (was 0.3): without them a swinging leg still reached 1.37 at 31 px/s. In a script over holes of 8 to 24 px and 20 to 32 px/s the worst is 1.11 times thigh plus shin. Tests with a 24 px hole in `tests/test_gait.py`.
2. Fixed, this docs commit. Roadmap phase 16 says block 1 is built and the demo note is updated.

CI push run 52887683346 (code and docs of the fix) passed.

## Round 2, 2026-12-31, against main...HEAD (7ffd419)

No findings.

Checked and fine: both round 1 findings are fixed. Finding 1: in a script comparing the old and new gait over mouths of 8 to 24 px with raised lips, and over two mouths close together, at 20 to 32 px/s, the new gait's longest leg is 1.11 times thigh plus shin (old 2.52), with at least 4 feet planted; across the saved world both ways it is 1.16, as before. A standing spider comes to rest at every stop tried (1602 on the saved world, 2050 at mouths with lips). `spot` now skips a step when no firm ground is in reach; that took a cliff of 20 px or a long 45 degree ramp in synthetic ground, steeper than new worlds (at most 10 rows over 20 columns, 60 seeds) and the saved world give. Finding 2: roadmap phase 16 says block 1 is built. The new constants are recorded in `docs/decisions.md`, the new tests cover the 24 px hole both ways, and the fix commits carry no attribution. CI push runs 52887683346 (75d7177, with the fix code) and 52888303516 (7ffd419, HEAD) passed.

Verdict: No blocking findings
