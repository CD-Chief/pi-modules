# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md; review files in docs/plans/ win.

Updated 2026-12-31 (phase 16 block 2 reviewed).

## Where we are

`main` is at 8a6e9bf: phases 1 to 11 block 5 merged (2026-12-23, up to a302f22). Phase 11 blocks 6 to 8 are reviewed on `dev`; their merge waits for the owner.

Live farm: on 4bd470b (2026-12-26, phase 14; autumn of year 1, new world from 2026-12-25), see `docs/live-farm.md`.

## Next

Phase 16 block 2 (hunting, alarm, defence, bodies, drawing) is reviewed: no blocking findings; one minor, in the `--spider` demo (`docs/plans/phase-16-block-2-review.md`). Full lifecycle run 52895033444 fails only "levels off" (mean 32.2). The build's run 52892543573 lost its first colony early (weather from the real clock; see `docs/owner-review.md`). Next: plan block 3 (big prey), then 4 (digging beetle), then winged ants (15).

Phase 14 fixes 1 and 2 and blocks 1 to 3 are reviewed (review files in `docs/plans/`). Known CI fails, both owner decisions: the lifecycle "levels off" rule (mean 32.4, run 52868103477) and nests world 2 under 60 workers (run 52875746210, also before the block). Merge waits for the owner.

- Merge of phases 10, 11 and 13 waits for the owner; device checks in `docs/owner-todo.md`. No soak yet on phase 11 block 9.
- Open minors: see the review files.

## Open owner decisions

All provisional (overnight or owner away), each in `docs/owner-review.md`:

- Phase 16 block 2 plan (alarm look A, 2 dead a visit at most, no larger workers, the spider escapes, brood moves in block 4), build (a given up stalk leaves that ant alone; legs exchange footholds on a turn) and review (a second lifecycle run judged after the first failed).
- Phase 16 block 1 plan (which spider, harmless visitor first, from 40 workers) and build (the `--spider` demo ignores weather and season).
- Phase 14 fix 2 plan (mouth look B, loose edge cells, retry time, where early soil goes) and review (pack old climbs without the idle wait? the nests job's 60 workers with seasons).
- Phase 14 blocks 1 to 3 plans (seasons, season look, snow and leaves) and the block 1 review ("levels off" fails with seasons; constants unchanged).
- Phase 13 block 1 (follow camera), phase 12 blocks 1 to 3 (poses, creature moves).
- Phase 11 blocks 1 to 9 and phase 10 block 7 fix 1.

Saved data: format 1, additive keys only, read with defaults; fields by block in `docs/decisions.md`; phase 9 to 13 keys are not on `main` yet. Phase 16 block 2 adds the colony key `deaths_spider` (default 0), the item key `fallen` (optional), the summary key `deaths_spider`, and ant tasks `alarm` and `attack` (not on `main`). Phase 14 block 1 saves nothing new; fix 1 adds the ant key `stand` (not on `main`). Fix 2 adds the colony key `exit_wait` (default 0) and the exit key `lip` (optional); spurs no longer get `climb` or `why` (not on `main`).
