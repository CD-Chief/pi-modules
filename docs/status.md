# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-08.

## Where we are

Phases 1 and 2 are on `main` (7fa788c). Phase 3 blocks 1 to 5 are on `dev`, reviewed with no blocking findings. Phase 3 block 6 (deaths from each individual's state, with chances) is built on `dev` (`docs/plans/phase-3-block-6.md`), reviewed in round 1 with no blocking findings (`docs/plans/phase-3-block-6-review.md`; minor ones for block 7: hungriest-first feeding shares nurses too thinly, the `test_nursing` pin). `dev` pushed and the lifecycle job run (below). Block 7 planned: `docs/plans/phase-3-block-7.md` (levelling off at about 60 workers through food and nurses, no hard caps; safety limit 120; feeding danger first then oldest; mound wears down; `tools/lifecycle.py` judges a whole-life run on CI). Next: `/build docs/plans/phase-3-block-7.md`.

What it does (plan's Done when, README): larval hunger and starvation, care for eggs and pupae, the queen's upkeep and starvation (the alone rule is gone), workers starving by chance, `ended()` when nothing is alive, "Brood lost" on the card, five new stats, and a manual `lifecycle` job on CI (`workflow_dispatch` inputs `job`, `ticks`).

Test changes: see decisions.md (test pace scales `QUEEN_UPKEEP_D`; four nursing and food tests adjusted).

Balance finding for block 7: hungriest-first feeding spreads a single nurse over up to 30 larvae; at the test pace no larva finished growing before the nanitics died, and the whole brood starved (seed 2).

Screenshot: `.screenshots/phase-3-block-6/build-end-card.png` (card with the new row and cause "starved"; layout B kept).

## Lifecycle run (seed 42, real pace)

Run 47932350426 on `dev` (4749d30), 2026-12-07: 1,300,000 ticks, day 150.4, not ended. Day 150 against the planning baseline (39 workers, food at its cap, no hunger deaths): 33 workers (peak 35 with the queen), food 1.0 (at its cap), 0 hunger deaths, 0 dead eggs, larvae or pupae, 9 deaths of age. Six workers fewer than the baseline, no starvation; block 7 weighs this with the feeding finding. Artifact `lifecycle-stats-5`.

## Next block

Block 7 planned, not built (`docs/plans/phase-3-block-7.md`). After its review and a passing lifecycle run, phase 3 is done and `dev` is merged into `main`. Later, parked by the owner: faster tests.

## Saved-data changes on dev, not on main

Save file format stays 1; all additive, read with `.get` or `state.ANT_DEFAULTS`:
- colony: `brood` items `{stage, age, fed, pile, small, hunger, neglect}`, `born`, `brood_acc`, `food`, `supply`, `finds`, `deaths_age`, `deaths_hunger`, `refuse_acc`, `room_fails`, `pupae_moved`, `room_acc`, `number`, `peak`, `start_t`, `t`, `dead_eggs`, `dead_larvae`, `dead_pupae`, `food_back`.
- items: refuse `{kind, x, y, t, dumped}`, bodies `dir`, `small`, `queen`.
- ants: `age`, `small`, `task`, `timer`, `target`, `carrying`, `role`, `role_t`, `hunger`, `life_d`, `held`, `room`; queen `reserve`, `laid`, `eaten`, `next_lay`, `sealed_t`, `alone_t`, `cause`.
- nest: `opened`, `rooms`, `work`. Top level `end_left`, `summary`. `colonies.jsonl` beside the save (lines gain `brood_lost`).
Phase 2 and phase 3 block 1 to 5 saves load.

## Open owner decisions

- `FEED_COST_D = 0.005` (provisional). Phase 2 block 3 save rules (provisional, `docs/owner-review.md`). Majors: species switch or larger worker class (phase 7).

## Not yet run (long checks, screens)

Full suite and soak not run on the Pi (CI runs them on push). Light checks of each step passed. Device checks in docs/owner-todo.md not run.
