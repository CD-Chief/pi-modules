# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-07.

## Where we are

Phases 1 and 2 are on `main` (7fa788c). Phase 3 blocks 1 to 5 are on `dev`, reviewed with no blocking findings. Phase 3 block 6 (deaths from each individual's state, with chances) is built on `dev` (`docs/plans/phase-3-block-6.md`), reviewed in round 1 with no blocking findings (`docs/plans/phase-3-block-6-review.md`; three minor ones for block 7: hungriest-first feeding shares nurses too thinly, the `test_nursing` pin, the lifecycle run still to come). Next: push `dev`, run the lifecycle job, then `/plan-next` for block 7.

What it does is in the plan's Done when and README: larval hunger and starvation, care for eggs and pupae, the queen's upkeep and starvation (the alone rule is gone), workers starving by chance, `ended()` when nothing is alive, "Brood lost" on the card, five new stats, and a manual `lifecycle` job on CI (`workflow_dispatch` inputs `job`, `ticks`).

Test changes (details in decisions.md): the test pace helpers scale `QUEEN_UPKEEP_D` by 20/864 like `STARVE_D` (digging takes about 180 colony days at 20 s days); `test_nursing`, `test_hunger`, `test_forage` and `test_brood` adjusted for feeding rotation and food back.

Balance finding for block 7: hungriest-first feeding spreads a single nurse over up to 30 larvae; at the test pace no larva finished growing before the nanitics died, and the whole brood starved (seed 2).

Screenshot: `.screenshots/phase-3-block-6/build-end-card.png` (card with the new row and cause "starved"; layout B kept).

## Waiting for a push

The 150-day real-pace run of seed 42 has not run (the builder does not push). After pushing `dev`: `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle`, then compare day 150 with the planning baseline (39 workers, food at its cap, no hunger deaths) and write it here. The workflow was checked by eye only (no YAML tool on the Pi).

## Next block

Block 6 reviewed (round 1, no blocking findings). Block 7 (levelling off without hard caps, lifecycle judge on CI, phase 3 done). Later, parked by the owner: faster tests.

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
