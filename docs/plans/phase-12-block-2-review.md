# Review: phase 12 block 2, queen and brood

## Round 1, 2026-12-23, against main...HEAD (7b61a9c)
1. [blocking] tests/test_trails.py:428 and tests/test_keen.py:52, two seeded tests were moved to the new rng sequence instead of fixed at the cause: `SEED_FAR` 2 to 3 (seed pinned to one that happens to lay a trail) and `SPUR_MAX` 4 to 3 with the wait for the fourth spur dropped to the third ("the layout now fits 3"). The plan rule (Skills and rules, Risk 1) says a failing seeded test is fixed at its cause, never by pinning another seed; the cause is the 6 s hatch hold shifting the colony rng in fixtures that are not about the hold. Failure scenario: any later rng change breaks `test_far_trail` again and the keen-dig test now checks a weaker premise (3 spurs, not 4), so a keen-digging regression that only shows at the fourth spur passes. Fix expected: in the fixtures of these two tests (and only where the test is not about the hold) set `monkeypatch.setattr(C, "EMERGE_S", 0.0)` before the colony hatches (or set `a.emerge = 0` right after each hatch), restore `SEED_FAR = 2` and `SPUR_MAX = 4` with the fourth-spur wait, run `tests/test_trails.py -k far` and `tests/test_keen.py`; if the old values still fail with the hold off, find why before changing any value.
2. [minor] .screenshots/phase-12-block-2/queen.png, the strip is 1440 x 100 and shows dark floor and crowded ants only; no queen pose, tender, nurse or callow stage can be told apart, so it does not prove the look. The build notes say the save's queen is dead and poses were forced; the owner device check in owner-todo covers the look. Re-make with the queen's chamber cropped larger if time allows.
3. [minor] docs/decisions.md perf row, draw2 +28 percent and draw1 +13 percent against block 1 on one run (16 workers, no queen pose in the run). The plan allows a recorded rise; the code added per draw is a list comprehension over workers, one set in `_build_blits` and a gated `tend_pick`, which does not explain +28 percent, so noise is likely. Re-measure at the next perf run (block 3 or the phase check) before deciding on any change.

Checked and fine: queen poses, callow grids and `sprite_for` keep queen and worker pose names apart; `emerge_frame` matches the sheet (k, out, kicking, tearing); `_emerge_blits` geometry matches the sheet (cocoon and case 9 px wide at `left - 9`, front px part blitted at the callow's edge, subsurface cached, case item hidden only while emerging); `workers.update` returns first while `emerge > 0` and share and shelter recruit skip emerging ants; no other path tasks an arbitrary worker; `hatch` event cooldown and `CAM_PREEMPT` as planned, `emerge` saved additively and classified in `NOT_COORD`; tend rank matches `_run_court`; tend and tear entries stay out of `POSE_MAX`; renderer uses `pose_rng`, not the colony rng; `sig` carries queen, tend, tear and emergence frames. Tests named in the plan are present. CI: run 51455294488 on ea8620c (the last code commit) passed, all four test jobs (5m26s); the later commit 7b61a9c is docs only.

Verdict: fix the findings above

### Fixes
1. fixed (99cf2b8): `one_forager` and the keen test set `EMERGE_S` to 0, `SEED_FAR = 2` and `SPUR_MAX = 4` with the fourth-spur wait restored; `tests/test_trails.py -k far` and `tests/test_keen.py` pass. The keen test also read its ant share after the colony had died off (zero workers, a ZeroDivisionError); the share is now taken before the loop. Note: the loop times out at 4000 s with 3 spurs even before block 2 (checked at 72019c8), so the fourth spur was never reached there; the test passes on the timeout. Left as is.
2. skipped: minor; the owner device check in owner-todo covers the look.
3. skipped: minor; re-measure at the next perf run.

## Round 2, 2026-12-23, against main...HEAD (99fc596)
1. [minor] tests/test_keen.py:57, the fourth-spur wait never completes (the loop ends at 4000 s with 3 spurs, as the fix note says, also before block 2), so the test passes on the timeout and `SPUR_MAX = 4` is not exercised. Pre-existing; not caused by this block. Look at it when the keen code is next touched.

Checked and fine: finding 1 of round 1 is fixed at the cause: `one_forager` (used by `_far_trail`) and the keen test set `EMERGE_S` to 0 before the colony hatches, `SEED_FAR = 2` and `SPUR_MAX = 4` with the fourth-spur wait are back as before the block; no other seed or spur value was moved (`git show 99cf2b8`). The keen share is read before the colony dies off, so the ZeroDivisionError is gone and the assertion is unchanged. Other tests that hatch (`test_forage`) free the ant with `a.emerge = 0.0`, which the plan allows. Minor 2 and 3 of round 1 stay skipped for the owner device check and the next perf run. CI: run 51457471869 on 99fc596 (includes fix 99cf2b8) passed.

Verdict: No blocking findings

## Next steps

```
/clear
```
```
/model opus
```
```
/review-block docs/plans/phase-12-block-2.md
```
