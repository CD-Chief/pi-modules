# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md; review files in docs/plans/ win.

Updated 2026-12-31 (phase 14 fix 2 built).

## Where we are

`main` is at 8a6e9bf: phases 1 to 11 block 5 merged (2026-12-23, up to a302f22). Phase 11 blocks 6 to 8 (world traits, brood look) are reviewed on `dev`; their merge waits for the owner.

Live farm: on 4bd470b (2026-12-26, phase 14; autumn of year 1, new world from 2026-12-25), see `docs/live-farm.md`.

## Next

Phase 14 fix 1 is reviewed: round 1, no blocking findings (`docs/plans/phase-14-fix-1-review.md`, four minors). CI push run green; lifecycle run 52868103477 fails only "levels off" (mean 32.4 workers), the open owner decision below.

Phase 14 fix 2 (entrances that open, old dead-end climbs packed, crumbled mouths) is built on `dev`: review it (`docs/plans/phase-14-fix-2.md`), then threats (16), winged ants (15). Live-save run: one exit planned at once and open after 210 sim s (ground width 12, lips 1 and 3), `mouth_n` median 0, no extra hunger deaths, longest `plan_climb` 18.5 ms. None of the 208 dead-end cells packed yet: ants still use those climbs, so none has been idle 5 colony days (check in review). `food_in_d` fell 1.95 to 1.18, `food_use_d` 0.52 to 0.33, no earlier run to compare. Screenshot `.screenshots/phase-14-fix-2/`.

Fix 1 live-save run: at most 2 ants on one cell, no extra dead larvae, `larva_hunger` 0, winter perf below block 3. Screenshots `.screenshots/phase-14-fix-1/`. Fewer nurses stand heads-down at the brood than in the prototype (review minor 1); `shares` has no before number. The live-save and perf runs predate the CI fix to how places are laid out.

Phase 14 blocks 1 to 3 are reviewed (block 1: one minor, a digger may carry one load out as winter starts; its lifecycle run 52005365424 fails only "levels off", mean 27.6 workers, an owner decision). Merge waits for the owner.

- Merge of phases 10, 11 (blocks 1 to 9) and 13 waits for the owner; device checks in `docs/owner-todo.md`. No soak yet on phase 11 block 9. Phase order: `docs/roadmap.md`.
- Open minors: a full store leaves about 10 px for brood in the founding chamber, draw2 noise, beetle turns same-way ants, a phase 12 keen test passes on the timeout, the phase 12 block 3 screenshot lacks the aphid cluster.

## Open owner decisions

All provisional (overnight or owner away), each in `docs/owner-review.md`:

- Phase 14 fix 2 plan (mouth look B, loose edge cells, retry time, where early soil goes).
- Phase 14 blocks 1 to 3 plans (seasons, season look, snow and leaves) and the block 1 review ("levels off" fails with seasons; constants unchanged).
- Phase 13 block 1 (follow camera), phase 12 blocks 1 to 3 (poses, creature moves).
- Phase 11 blocks 1 to 9 and phase 10 block 7 fix 1.
- Settled 2026-12-23: wind load accepted, climbing kept at 16 percent, lifecycle levels rule loosened to 30 percent (block 7).

Saved data: format 1, additive keys only, read with defaults; fields by block in `docs/decisions.md`; phase 9 to 13 keys are not on `main` yet. Phase 14 block 1 saves nothing new; fix 1 adds the ant key `stand` (not on `main`). Fix 2 adds the colony key `exit_wait` (default 0) and the exit key `lip` (optional); spurs no longer get `climb` or `why` (not on `main`).
