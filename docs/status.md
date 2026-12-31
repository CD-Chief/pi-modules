# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md; review files in docs/plans/ win.

Updated 2026-12-31 (phase 16 block 1 built).

## Where we are

`main` is at 8a6e9bf: phases 1 to 11 block 5 merged (2026-12-23, up to a302f22). Phase 11 blocks 6 to 8 (world traits, brood look) are reviewed on `dev`; their merge waits for the owner.

Live farm: on 4bd470b (2026-12-26, phase 14; autumn of year 1, new world from 2026-12-25), see `docs/live-farm.md`.

## Next

Phase 16 block 1 (the spider's body and gait, harmless for now) is built, waiting for review: `docs/plans/phase-16-block-1.md` (perf: draw up 0.6 to 0.9 ms with a spider in view; screenshots in `.screenshots/phase-16-block-1/`). Then blocks 2 (hunting, alarm, defence), 3 (big prey), 4 (digging beetle), then winged ants (15).

Phase 14 fix 1 is reviewed (`docs/plans/phase-14-fix-1-review.md`). Its lifecycle run 52868103477 fails only "levels off" (mean 32.4), the open decision below.

Phase 14 fix 2 (entrances that open, old dead-end climbs packed, crumbled mouths) is reviewed (`docs/plans/phase-14-fix-2-review.md`). Minors: the old climbs may stay open for long (ant visits, winter), a climb sharing room cells never counts as idle, the mouth tests clear all stone. Nests run 52875746210 fails on world 2 (under 60 workers), and so does the commit before the block (52879322907): an owner decision.

Phase 14 blocks 1 to 3 are reviewed (block 1: one minor, a digger may carry one load out as winter starts; its lifecycle run 52005365424 fails only "levels off", mean 27.6 workers, an owner decision). Merge waits for the owner.

- Merge of phases 10, 11 (blocks 1 to 9) and 13 waits for the owner; device checks in `docs/owner-todo.md`. No soak yet on phase 11 block 9. Phase order: `docs/roadmap.md`.
- Open minors: a full store leaves about 10 px for brood in the founding chamber, draw2 noise, beetle turns same-way ants, a phase 12 keen test passes on the timeout, the phase 12 block 3 screenshot lacks the aphid cluster.

## Open owner decisions

All provisional (overnight or owner away), each in `docs/owner-review.md`:

- Phase 16 block 1 plan (which spider, harmless visitor first, from 40 workers) and build (the `--spider` demo ignores weather and season).
- Phase 14 fix 2 plan (mouth look B, loose edge cells, retry time, where early soil goes) and review (pack old climbs without the idle wait? the nests job's 60 workers with seasons).
- Phase 14 blocks 1 to 3 plans (seasons, season look, snow and leaves) and the block 1 review ("levels off" fails with seasons; constants unchanged).
- Phase 13 block 1 (follow camera), phase 12 blocks 1 to 3 (poses, creature moves).
- Phase 11 blocks 1 to 9 and phase 10 block 7 fix 1.

Saved data: format 1, additive keys only, read with defaults; fields by block in `docs/decisions.md`; phase 9 to 13 keys are not on `main` yet. Phase 14 block 1 saves nothing new; fix 1 adds the ant key `stand` (not on `main`). Fix 2 adds the colony key `exit_wait` (default 0) and the exit key `lip` (optional); spurs no longer get `climb` or `why` (not on `main`).
