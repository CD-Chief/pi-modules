# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-08.

## Where we are

Phases 1 and 2 are on `main` (7fa788c). Phase 3 blocks 1 to 6 are on `dev`, reviewed with no blocking findings. Block 7 (`docs/plans/phase-3-block-7.md`) is built on `dev`, not pushed, with one open owner question (below). Next, after the answer: `/review-block docs/plans/phase-3-block-7.md`.

What block 7 changed: the hard caps are gone (`BROOD_MAX`, the `MAX_WORKERS` pupa drop). The colony levels off through food and nurses: a meal costs 0.05 food, nurses refill the queen only above 0.2 food, she lays only under 8 brood per nurse, and a safety limit of 120 workers plus brood stops laying without throwing anything away. Larvae in danger (hunger 0.5 and up) are fed first, then the oldest. Worker hunger and the queen's upkeep count base days. The spoil mound wears down, one grain every 120 sim s. New stats `workers`, `born`, `worn`, `laying_ok`. `tools/lifecycle.py` judges a whole-life run; the CI lifecycle job runs 6,000,000 ticks and fails if the judge fails.

## Open owner question (block 7, step 1)

The plan's check "30 fresh larvae, 1 nurse: at least 4 pupate and fewer than 12 starve" is not met by the planned order (seeds 1 to 5: pupated 4, 4, 1, 3, 3; starved 12, 11, 8, 10, 12). One nurse feeds 4 larvae at a time, too few for 30. At the colony's own limit (8 larvae per nurse) all 8 pupate and none starve on every seed. That test is not committed; the question is in the build's reply.

## Lifecycle run

Not yet run for block 7. After the push: `git push origin dev`, then `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle` (about 3 hours). Block 6 run (day 150): 33 workers, food at its cap, no hunger deaths.

## Next block

After block 7's review and a passing lifecycle run, phase 3 is done and `dev` is merged into `main`. Later, parked by the owner: faster tests.

## Saved-data changes on dev, not on main

Save file format stays 1; all additive, read with `.get` or `state.ANT_DEFAULTS`:
- colony: `brood` items `{stage, age, fed, pile, small, hunger, neglect}`, `born`, `brood_acc`, `food`, `supply`, `finds`, `deaths_age`, `deaths_hunger`, `refuse_acc`, `room_fails`, `pupae_moved`, `room_acc`, `number`, `peak`, `start_t`, `t`, `dead_eggs`, `dead_larvae`, `dead_pupae`, `food_back`.
- items: refuse `{kind, x, y, t, dumped}`, bodies `dir`, `small`, `queen`.
- ants: `age`, `small`, `task`, `timer`, `target`, `carrying`, `role`, `role_t`, `hunger`, `life_d`, `held`, `room`; queen `reserve`, `laid`, `eaten`, `next_lay`, `sealed_t`, `alone_t`, `cause`.
- colony (block 7): `worn`, `wear_acc`.
- nest: `opened`, `rooms`, `work`. Top level `end_left`, `summary`. `colonies.jsonl` beside the save (lines gain `brood_lost`).
Phase 2 and phase 3 block 1 to 6 saves load; a save with brood over the old cap loads whole.

## Open owner decisions

- `FEED_COST_D = 0.005` (provisional). Phase 2 block 3 save rules (provisional, `docs/owner-review.md`). Majors: species switch or larger worker class (phase 7).

## Not yet run (long checks, screens)

Full suite and soak not run on the Pi (CI runs them on push). Light checks of each step passed. No screens changed (nothing new is drawn), so no screenshots. Device checks in docs/owner-todo.md not run.
