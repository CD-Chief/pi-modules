# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-23 (phase 12 block 1 built).

## Where we are

`main` is at 8a6e9bf: phases 1 to 11 block 5 merged (2026-12-23, up to a302f22). Phase 11 blocks 6 to 8 (world traits, brood look) are reviewed on `dev`; their merge waits for the owner.

Live farm: on ca4570d (2026-12-23), see `docs/live-farm.md`.

## Phase 11 (all blocks done; merge waits for the owner)

Shrubs with roots, aphids with climbing, passing creatures, wind, world and colony traits, brood look. Perf numbers: decisions.md (wind load accepted by the owner). CI: push run 51319142162 green; soak 51320186558 green; lifecycle now passes with the levels rule at 30 percent (block 7, run 51430336857).
Open minors: draw2 noise in block 1, beetle turns same-way ants, no in-world creature or climber screenshot. Device checks: `docs/owner-todo.md`. The merge to `main` waits for the owner, after phase 10's.

## Next

1. Phase 11 blocks 1 to 8 are built and reviewed (no blocking findings; last CI push run 51440146868 green). Open minor: a founding chamber with a full store leaves about 10 px for brood.
2. Owner: merge phases 10 and 11 to `main`, device checks in `docs/owner-todo.md`. Threats are now phase 13.
3. Phase 12 (small animations) block 1, worker poses (draw only): built on `dev`, `docs/plans/phase-12-block-1.md`. Perf: tick 0.912, draw1 3.481, draw2 3.587 ms (better than block 8; only 16 workers in the sample). Zoom 4 strip `.screenshots/phase-12-block-1/poses.png` is cramped (ants bunched at the pile); a device check is in owner-todo. Review round 1: one blocking finding (groomer facing), fixed; round 2: no blocking findings, block done. Blocks 2 (queen and brood) and 3 (surface) follow.

## Open owner decisions

- Phase 12 block 1 plan (provisional, overnight): pose rates and caps (4 animated, 6 low at once), born workers only; see `docs/owner-review.md`.
- Phase 11 block 8 plan (provisional, overnight): brood heap within 14 cells of the pile anchor (nurses unchanged), eggs wall side; wriggle frames and rates drawn by the builder; see `docs/owner-review.md`.
- Phase 11 block 7 plan (provisional, overnight): colony trait ranges `lay_pace` 0.85 to 1.2, `scout_p` 0.08 to 0.18, `trip_len` 0.85 to 1.2, `keen_share` 0.2 to 0.4; see `docs/owner-review.md`.
- Phase 11 block 6 (provisional, overnight): traits dict saved per world, ranges for exits, climbing, pantry and chambers, traits off in tests, `JACCARD_MAX` 0.5; see `docs/owner-review.md`.

- Settled 2026-12-23: wind load accepted, climbing kept at 16 percent, lifecycle levels rule loosened to 30 percent (block 7).
- Phase 11 blocks 1 to 4 (provisional, overnight): shrubs and roots, aphids and `CLIMB_P` 0.04, creature rules, sway and leaves; see `docs/owner-review.md`.
- Phase 10 block 7 fix 1 (provisional, overnight): nests judge `JACCARD_MAX` 0.6 and a finer signature instead of more nest variety; see `docs/owner-review.md`.

Older choices: `docs/owner-review.md`.

Saved data: phase 11 blocks 6 and 7 add colony key `traits` (block 7: four more keys inside it) and room site key `exp`; block 8 adds brood item keys `shape`, `flip`, `tone`, `spot`, `order`, `stray`, `stray_at`.

Saved data: format 1, additive keys only, read with defaults; fields by block in `docs/decisions.md`; phase 9 to 11 keys are not on `main` yet.
