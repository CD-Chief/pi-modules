# Status

Read first. Detail: decisions.md. Device checks: owner-todo.md.

Updated 2026-12-31 (faster simulation built on the PC).

## Where we are

`main` (3e53cba, 2026-12-31) has everything up to phase 18 block 1. Phase 18 block 2 and phase 19 block 1 (both reviewed) are on `dev`, not merged.

Live farm: on 3e53cba (2026-12-31, up to phase 18 block 1; world from 2026-12-25), see `docs/live-farm.md`.

## Next

Faster simulation (`docs/plans/faster-simulation.md`): built and reviewed 2026-12-31 on the PC, round 1, no blocking findings, the one minor fixed. Same seeded results; times in `docs/decisions.md`. Nothing new is saved. Not measured on the Pi yet. OPEN, do not merge before it is settled: lifecycle 53023571811 failed "levels off" (mean 27.6) and nests 53023591724 ended with 0, 3 and 0 workers (need 60). The same runs on 9cf3bb7, before this block, show whether it caused that: lifecycle 53026741495, nests 53026760674.

Phase 18 block 2 (earthworm): review round 2, no blocking findings. Phase 18 is done on `dev`; device check in `docs/owner-todo.md`, the merge of block 2 waits for the owner. CI on 44fcbae: push run 52992009185 and soak 52993144487 passed, lifecycle 52993139535 fails only "levels off" (mean 33.9; 29 minutes).

Phase 19 block 1 (crossing entrances): built 2026-12-31 (`docs/plans/phase-19-block-1.md`). On a copy of the farm's save 100 percent of the wandering arrivals crossed the founding mouth and 97 percent the exit; CI push run 53007317048 passed (soak and lifecycle not run); device check in `docs/owner-todo.md`. Review round 1: no blocking findings; one minor can wait (an ant found past the middle of a narrow mouth is sent back). Next: `/plan-next phase 19`. Blocks 2 (real food in the nest) and 3 (breaking food down) are not planned yet.

Phases 15, 16 and 17 are done and merged; device checks in `docs/owner-todo.md`.

Known CI fails, both owner decisions: lifecycle "levels off" (mean 32.4, run 52868103477) and nests world 2 under 60 workers (run 52875746210).

## Open owner decisions

All provisional, in `docs/owner-review.md`:

- Phase 18 block 2 fix (4 cells fall at once), build and plan.
- Phase 18 block 1 review (nests world 3 fail not blocking).
- Phase 18 block 1 plan (look A, hollows near the landing place, burrows and caves become rooms, seeds or a husk inside).
- Phase 17 block 2 build (`--flood` also in winter) and plan (look B, always the lowest room, 10 percent of the room cells, nobody dies).
- Phase 17 block 1 plan (look A, ants wade, only passing foragers drink).
- Phase 15 block 4 plan (one laying pace shared by all queens, brood in each queen's room, any number of takeovers, so a colony may never end).
- Phase 15 block 3 build (no tenders for an extra queen below 12 workers) and plan (two queens back per flight, three at most, a room each).
- Phase 15 block 2 build and plan.
- Phase 15 block 1 build and plan.
- Phase 16 blocks 1 to 4: plan, build, review and fix choices.
- Phase 14 fix 2 and blocks 1 to 3; phase 13 block 1; phases 12 and 11, all blocks; phase 10 block 7 fix 1.

Saved data: format 1, additive keys only (phase 18: world `hollows`, `worms`, cell value 9, spur `hollow`, task `explore`; older code cannot draw cell value 9), read with defaults; fields by block in `docs/decisions.md`; the `worms` keys (phase 18 block 2) and the ant key `over` (phase 19 block 1) are not on `main` yet. Older code cannot load a big-prey body.
