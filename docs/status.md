# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-23 (phase 11 block 7 planned).

## Where we are

`main` is at 8ab46ef: phases 1 to 8 done and reviewed. Phases 9 (food sharing), 10 (nest digging) and 11 (living surface, part 2) are on `dev`; phase 10 is done and its merge waits for the owner. Phase 9 fix 4 left the lifecycle levels rule failing (halves 29 percent, peak 121; known, owner item). Older detail: `docs/decisions.md`, git log.

Live farm: on 8939346 (2026-12-11), see `docs/live-farm.md`.

## Phase 11 (done, merge waits for the owner)

Shrubs with roots (4 per world), aphid clusters that ants climb to and milk, passing creatures (springtail, woodlouse, ladybird, beetle) and wind (sway, leaves and fluff). Saved keys: block 2's ant and colony keys, read with defaults. Block 5: leaves move on a fixed step (`DRIFT_STEP_S` 0.3), three missing creature tests written. Perf against fa8c6ba (rain / wind): draw1 -2.6 / +7.9 percent, draw2 +10.1 / +15.1 (0.2 s step: +27.7), CPU +2.6 / +12.3 (0.2: +10.0); wind is still over the 10 percent rule, numbers in decisions.md. CI: push run 51319142162 green; soak 51320186558 green; lifecycle 51320180718 failed only the levels rule (halves differ 25 percent, 33 before the phase; known).
Open minors: draw2 noise in block 1, climbs 16 percent of trips (limit 10), beetle turns same-way ants, wind perf over the rule, no in-world creature or climber screenshot. Device checks: `docs/owner-todo.md`. The merge to `main` waits for the owner, after phase 10's.

## Next

1. Phase 11 block 6 (traits for exits, climbing, pantry, chambers) is built and reviewed (round 1, no blocking findings; CI 51421764395 and nests run 51421272846 passed with `JACCARD_MAX` 0.5). Feature run on a copy of the live save: traits rolled on load and kept, 2 exits already open (decisions.md). Block 7 (colony traits: laying pace, scout share, trip length, keen share; lifecycle levels rule 30 percent) planned: `docs/plans/phase-11-block-7.md`, next `/build`. It is the last block of phase 11.
2. Owner: merge phases 10 and 11 to `main`, device checks in `docs/owner-todo.md`. Phase 12 only when the owner asks.

## Open owner decisions

- Phase 11 block 7 plan (provisional, overnight): colony trait ranges `lay_pace` 0.85 to 1.2, `scout_p` 0.08 to 0.18, `trip_len` 0.85 to 1.2, `keen_share` 0.2 to 0.4; see `docs/owner-review.md`.
- Phase 11 block 6 (provisional, overnight): traits dict saved per world, ranges for exits, climbing, pantry and chambers, traits off in tests, `JACCARD_MAX` 0.5; see `docs/owner-review.md`.

- Settled 2026-12-23: wind load accepted, climbing kept at 16 percent, lifecycle levels rule loosened to 30 percent (block 7).
- Phase 11 blocks 1 to 4 (provisional, overnight): shrubs and roots, aphids and `CLIMB_P` 0.04, creature rules, sway and leaves; see `docs/owner-review.md`.
- Phase 10 block 7 fix 1 (provisional, overnight): nests judge `JACCARD_MAX` 0.6 and a finer signature instead of more nest variety; see `docs/owner-review.md`.

All in `docs/owner-review.md` (older phase 9 and 10 choices too).

Saved data this block: colony key `traits` (additive), room site key `exp`, not on `main` yet.

Saved data: format 1, additive keys only, read with defaults; fields by block in `docs/decisions.md`; phase 9 to 11 keys are not on `main` yet.
