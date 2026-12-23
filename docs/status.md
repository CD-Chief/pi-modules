# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-23 (phase 11 block 8 reviewed).

## Where we are

`main` is at 8a6e9bf: phases 1 to 11 merged (phases 9 to 11 on 2026-12-23). Phases 9 (food sharing), 10 (nest digging) and 11 (living surface, part 2) are on `dev`; phase 10 is done and its merge waits for the owner.

Live farm: on ca4570d (2026-12-23), see `docs/live-farm.md`.

## Phase 11 (all blocks done; merge waits for the owner)

Shrubs with roots (4 per world), aphid clusters that ants climb to and milk, passing creatures (springtail, woodlouse, ladybird, beetle) and wind (sway, leaves and fluff). Saved keys: block 2's ant and colony keys, read with defaults. Block 5: leaves move on a fixed step (`DRIFT_STEP_S` 0.3), three missing creature tests written. Perf numbers: decisions.md (wind load accepted by the owner). CI: push run 51319142162 green; soak 51320186558 green; lifecycle now passes with the levels rule at 30 percent (block 7, run 51430336857).
Open minors: draw2 noise in block 1, beetle turns same-way ants, no in-world creature or climber screenshot. Device checks: `docs/owner-todo.md`. The merge to `main` waits for the owner, after phase 10's.

## Next

1. Phase 11 blocks 1 to 7 are built and reviewed; block 7 (colony traits) round 1 had no blocking findings, CI push run 51430396204 green, lifecycle run 51430336857 passed all rules.
2. Phase 11 block 8 (brood look) is built: `docs/plans/phase-11-block-8.md`. Light checks pass; perf within 10 percent (draw1 +9 percent vs block 5). Review round 1: no blocking findings, CI push run 51440146868 green. Open minor: founding chamber with a full store leaves about 10 px for brood (items stack on one spot).
3. Owner: merge phases 10 and 11 to `main`, device checks in `docs/owner-todo.md`. Phase 12 (small animations, owner 2026-12-23) only when the owner asks; threats are now phase 13.

## Open owner decisions

- Phase 11 block 8 plan (provisional, overnight): brood heap within 14 cells of the pile anchor (nurses unchanged), eggs wall side; wriggle frames and rates drawn by the builder; see `docs/owner-review.md`.
- Phase 11 block 7 plan (provisional, overnight): colony trait ranges `lay_pace` 0.85 to 1.2, `scout_p` 0.08 to 0.18, `trip_len` 0.85 to 1.2, `keen_share` 0.2 to 0.4; see `docs/owner-review.md`.
- Phase 11 block 6 (provisional, overnight): traits dict saved per world, ranges for exits, climbing, pantry and chambers, traits off in tests, `JACCARD_MAX` 0.5; see `docs/owner-review.md`.

- Settled 2026-12-23: wind load accepted, climbing kept at 16 percent, lifecycle levels rule loosened to 30 percent (block 7).
- Phase 11 blocks 1 to 4 (provisional, overnight): shrubs and roots, aphids and `CLIMB_P` 0.04, creature rules, sway and leaves; see `docs/owner-review.md`.
- Phase 10 block 7 fix 1 (provisional, overnight): nests judge `JACCARD_MAX` 0.6 and a finer signature instead of more nest variety; see `docs/owner-review.md`.

Older choices: `docs/owner-review.md`.

Saved data: phase 11 blocks 6 and 7 add colony key `traits` (block 7: four more keys inside it) and room site key `exp`; block 8 adds brood item keys `shape`, `flip`, `tone`, `spot`, `order`, `stray`, `stray_at`.

Saved data: format 1, additive keys only, read with defaults; fields by block in `docs/decisions.md`; phase 9 to 11 keys are not on `main` yet.
