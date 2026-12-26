# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md; review files in docs/plans/ win.

Updated 2026-12-26 (phase 14 block 1 built, not reviewed).

## Where we are

`main` is at 8a6e9bf: phases 1 to 11 block 5 merged (2026-12-23, up to a302f22). Phase 11 blocks 6 to 8 (world traits, brood look) are reviewed on `dev`; their merge waits for the owner.

Live farm: on fa21248 (2026-12-26, phase 13; new world from 2026-12-25), see `docs/live-farm.md`.

## Phase 11 (blocks 1 to 9 done and reviewed; merge waits for the owner)

Open minors: draw2 noise in block 1, beetle turns same-way ants. Device checks: `docs/owner-todo.md`.

## Next

Review phase 14 block 1 (season clock, winter behaviour, caption fix): `docs/plans/phase-14-block-1.md`. CI: see below. Then block 2 (season palettes) and block 3 (snow, frost, leaves), not planned yet.

Live-save winter run (2026-12-26, Pi): 19 workers in, 19 out, no laying, no starving, nobody outside; laying and foraging back in spring. The farm still runs phase 13; updating it brings winter without the winter look. Screenshots: none, nothing drawn changed.

0. Phase 13 reviewed (round 1): no blocking findings, CI 51879983285 green. Minors in its review file. Left: device check, merge. Phase 11 block 9 reviewed, no blocking findings (CI green; no soak yet on its code).
1. Phase 11 blocks 1 to 8 reviewed. Open minor: a founding chamber with a full store leaves about 10 px for brood.
2. Owner: merge phases 10 and 11 to `main`, device checks in `docs/owner-todo.md`. Phase order: `docs/roadmap.md`.
3. Phase 12 blocks 1 to 3: built and reviewed, no blocking findings. Minors: keen test passes on the timeout (pre-existing), the block 3 screenshot lacks the aphid cluster.

## Open owner decisions

- Phase 14 block 1 plan (provisional, overnight): year starts in summer, laying stops 30 days before winter, winter pace a tenth, nobody out in winter, behaviour before look; see `docs/owner-review.md`.
- Phase 13 block 1 plan (provisional, overnight): follow timing, zoom, when it ends, caption words; see `docs/owner-review.md`.
- Phase 11 block 9 plan (provisional, owner away): 4-wide climbs, a dead end uses up its attempt and is never packed, length limit 48; see `docs/owner-review.md`. Build: loading levels only saves that need repair (decided by Claude for the owner).
- Phase 12 block 1 to 3 plans (provisional, overnight): pose rates and caps, callow hold and hatch cut, aphid and creature moves; see `docs/owner-review.md`.
- Phase 11 blocks 1 to 8 and phase 10 block 7 fix 1 (provisional, overnight): shrubs, aphids, creatures, sway, traits, brood heap, nests judge; see `docs/owner-review.md`.
- Settled 2026-12-23: wind load accepted, climbing kept at 16 percent, lifecycle levels rule loosened to 30 percent (block 7).

Older choices: `docs/owner-review.md`.

Saved data: phase 12 block 2 adds ant key `emerge` (float, default 0).

Saved data: phase 11 blocks 6 and 7 add colony key `traits` (block 7: four more keys inside it) and room site key `exp`; block 8 adds brood item keys `shape`, `flip`, `tone`, `spot`, `order`, `stray`, `stray_at`.

Saved data: block 9 adds spur keys `climb` and `why`; exit records above the old ground are rewritten once on load.

Saved data: format 1, additive keys only, read with defaults; fields by block in `docs/decisions.md`; phase 9 to 11 keys are not on `main` yet.
