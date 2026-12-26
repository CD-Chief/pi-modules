# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md; review files in docs/plans/ win.

Updated 2026-12-26 (phase 14 block 3 built).

## Where we are

`main` is at 8a6e9bf: phases 1 to 11 block 5 merged (2026-12-23, up to a302f22). Phase 11 blocks 6 to 8 (world traits, brood look) are reviewed on `dev`; their merge waits for the owner.

Live farm: on fa21248 (2026-12-26, phase 13; new world from 2026-12-25), see `docs/live-farm.md`.

## Next

Review phase 14 block 3: `docs/plans/phase-14-block-3.md`, the last block of the phase.

Built: snow, frost, flakes, autumn leaves. Light tests passed, summer and spring screenshots unchanged byte for byte, winter and autumn match the demos. Winter perf within limits (draw1 3.587, draw2 4.576, CPU 13.01).

Block 1 reviewed: one minor (a digger may carry one load out as winter starts). Lifecycle run 52005365424 fails only "levels off" (mean 27.6 workers), an owner decision. Block 2 reviewed, CI 52010369062 green; spring draw1 4.98 ms against 4.2, judged noise.

Live-save winter run (2026-12-26, Pi): 19 workers in, 19 out, no laying, no starving, nobody outside. The farm still runs phase 13; updating it brings the season looks too.

- Merge of phases 10, 11 (blocks 1 to 9) and 13 waits for the owner; device checks in `docs/owner-todo.md`. No soak yet on phase 11 block 9. Phase order: `docs/roadmap.md`.
- Open minors: a full store leaves about 10 px for brood in the founding chamber, draw2 noise, beetle turns same-way ants, a phase 12 keen test passes on the timeout, the phase 12 block 3 screenshot lacks the aphid cluster.

## Open owner decisions

- Phase 14 block 3 plan (provisional, overnight): snow depth A, closed entrances, leaf size B, calm-weather leaves, what snow hides, flakes only in real rain; see `docs/owner-review.md`.
- Phase 14 block 2 plan (provisional, overnight): flower look C, colours, season change in one step, `--season` look only; see `docs/owner-review.md`.
- Phase 14 block 1 review (provisional, overnight): lifecycle "levels off" fails with seasons; limit and constants unchanged; see `docs/owner-review.md`.
- Phase 14 block 1 plan (provisional, overnight): year starts in summer, laying stops 30 days before winter, winter pace a tenth, nobody out in winter, behaviour before look; see `docs/owner-review.md`.
- Phase 13 block 1 plan (provisional, overnight): follow timing, zoom, when it ends, caption words; see `docs/owner-review.md`.
- Phase 11 block 9 plan (provisional, owner away): 4-wide climbs, a dead end uses up its attempt and is never packed, length limit 48; see `docs/owner-review.md`.
- Phase 12 block 1 to 3 plans (provisional, overnight): pose rates and caps, callow hold and hatch cut, aphid and creature moves; see `docs/owner-review.md`.
- Phase 11 blocks 1 to 8 and phase 10 block 7 fix 1 (provisional, overnight): shrubs, aphids, creatures, sway, traits, brood heap, nests judge; see `docs/owner-review.md`.
- Settled 2026-12-23: wind load accepted, climbing kept at 16 percent, lifecycle levels rule loosened to 30 percent (block 7).

Saved data: format 1, additive keys only, read with defaults; fields by block in `docs/decisions.md`; phase 9 to 13 keys are not on `main` yet. Phase 14 block 1 saves nothing new.
