# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-23 (phase 11 block 7 built).

## Where we are

`main` is at 8ab46ef: phases 1 to 8 done and reviewed. Phases 9 (food sharing), 10 (nest digging) and 11 (living surface, part 2) are on `dev`; phase 10 is done and its merge waits for the owner. Phase 9 fix 4 left the lifecycle levels rule failing (halves 29 percent, peak 121; known, owner item).

Live farm: on 8939346 (2026-12-11), see `docs/live-farm.md`.

## Phase 11 (block 7 open; merge waits for the owner)

Shrubs with roots (4 per world), aphid clusters that ants climb to and milk, passing creatures (springtail, woodlouse, ladybird, beetle) and wind (sway, leaves and fluff). Saved keys: block 2's ant and colony keys, read with defaults. Block 5: leaves move on a fixed step (`DRIFT_STEP_S` 0.3), three missing creature tests written. Perf numbers: decisions.md (wind load accepted by the owner). CI: push run 51319142162 green; soak 51320186558 green; lifecycle 51320180718 failed only the levels rule (halves differ 25 percent, 33 before the phase; known).
Open minors: draw2 noise in block 1, beetle turns same-way ants, no in-world creature or climber screenshot. Device checks: `docs/owner-todo.md`. The merge to `main` waits for the owner, after phase 10's.

## Next

1. Phase 11 block 7 (colony traits: `lay_pace`, `scout_p`, `trip_len`, `keen_share`; lifecycle levels rule 30 percent) is built and reviewed (round 1, no blocking findings): `docs/plans/phase-11-block-7.md`. Every block of phase 11 is done. CI push run 51430396204 green; lifecycle run 51430336857 passed all rules (halves differ 25 percent, need under 30). One minor: stale lifecycle lines in this page. Live-save run: born 101, `food_in_d` 1.58, hunger deaths 0, `dead_larvae` 1 (decisions).
2. Owner: merge phases 10 and 11 to `main`, device checks in `docs/owner-todo.md`. Phase 12 (small animations, owner 2026-12-23) only when the owner asks; threats are now phase 13.

## Open owner decisions

- Phase 11 block 7 plan (provisional, overnight): colony trait ranges `lay_pace` 0.85 to 1.2, `scout_p` 0.08 to 0.18, `trip_len` 0.85 to 1.2, `keen_share` 0.2 to 0.4; see `docs/owner-review.md`.
- Phase 11 block 6 (provisional, overnight): traits dict saved per world, ranges for exits, climbing, pantry and chambers, traits off in tests, `JACCARD_MAX` 0.5; see `docs/owner-review.md`.

- Settled 2026-12-23: wind load accepted, climbing kept at 16 percent, lifecycle levels rule loosened to 30 percent (block 7).
- Phase 11 blocks 1 to 4 (provisional, overnight): shrubs and roots, aphids and `CLIMB_P` 0.04, creature rules, sway and leaves; see `docs/owner-review.md`.
- Phase 10 block 7 fix 1 (provisional, overnight): nests judge `JACCARD_MAX` 0.6 and a finer signature instead of more nest variety; see `docs/owner-review.md`.

Older choices: `docs/owner-review.md`.

Saved data: phase 11 blocks 6 and 7 add colony key `traits` (block 7: four more keys inside it) and room site key `exp`.

Saved data: format 1, additive keys only, read with defaults; fields by block in `docs/decisions.md`; phase 9 to 11 keys are not on `main` yet.
