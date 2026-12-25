# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md; review files in docs/plans/ win.

Updated 2026-12-25 (phase 11 block 9 review round 1).

## Where we are

`main` is at 8a6e9bf: phases 1 to 11 block 5 merged (2026-12-23, up to a302f22). Phase 11 blocks 6 to 8 (world traits, brood look) are reviewed on `dev`; their merge waits for the owner.

Live farm: on 4341064 (2026-12-23, phase 12), see `docs/live-farm.md`.

## Phase 11 (blocks 1 to 8 done, block 9 in review; merge waits for the owner)

Shrubs, aphids, creatures, wind, traits, brood look; perf and CI runs in decisions.md. Open minors: draw2 noise in block 1, beetle turns same-way ants. Device checks: `docs/owner-todo.md`.

## Next

0. Fix phase 11 block 9, natural exits: review round 1 has one blocking finding (`docs/plans/phase-11-block-9-review.md`). CI nests run 51799632417 failed: `mouth_n` 7.0 and 9.5 in worlds 2 and 3 (need 5 or less); world 2 also ended at 30 workers after a founding death (minor, not traced to the block). CI push runs green.
1. Phase 11 blocks 1 to 8 reviewed (last CI push run 51440146868 green). Open minor: a founding chamber with a full store leaves about 10 px for brood.
2. Owner: merge phases 10 and 11 to `main`, device checks in `docs/owner-todo.md`. Threats are now phase 13.
3. Phase 12 blocks 1 to 3: built and reviewed, no blocking findings (CI run 51461730507 green); a phase check on CI before the merge is optional. Minors: keen test passes on the timeout (pre-existing), the block 3 screenshot lacks the aphid cluster.

## Open owner decisions

- Phase 11 block 9 plan (provisional, owner away): 4-wide climbs, a dead end uses up its attempt and is never packed, length limit 48; see `docs/owner-review.md`. Build: loading levels only saves that need repair (decided by Claude for the owner).
- Phase 12 block 1 to 3 plans (provisional, overnight): pose rates and caps, callow hold and hatch cut, aphid and creature moves; see `docs/owner-review.md`.
- Phase 11 blocks 1 to 8 and phase 10 block 7 fix 1 (provisional, overnight): shrubs, aphids, creatures, sway, traits, brood heap, nests judge; see `docs/owner-review.md`.
- Settled 2026-12-23: wind load accepted, climbing kept at 16 percent, lifecycle levels rule loosened to 30 percent (block 7).

Older choices: `docs/owner-review.md`.

Saved data: phase 12 block 2 adds ant key `emerge` (float, default 0).

Saved data: phase 11 blocks 6 and 7 add colony key `traits` (block 7: four more keys inside it) and room site key `exp`; block 8 adds brood item keys `shape`, `flip`, `tone`, `spot`, `order`, `stray`, `stray_at`.

Saved data: block 9 adds spur keys `climb` and `why`; exit records above the old ground are rewritten once on load.

Saved data: format 1, additive keys only, read with defaults; fields by block in `docs/decisions.md`; phase 9 to 11 keys are not on `main` yet.
