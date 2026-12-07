# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-07.

## Where we are

Phases 1 and 2 are on `main` (7fa788c). Phase 3 blocks 1 to 5 are on `dev`, reviewed with no blocking findings. Phase 3 block 6 (deaths from each individual's state, with chances) is built on `dev` (`docs/plans/phase-3-block-6.md`), not yet reviewed. Next: `/review-block docs/plans/phase-3-block-6.md`.

- `brood.chance(rng, rate_d, days)`; every chance uses `colony.rng`.
- Larvae: `hunger` rises over `LARVA_STARVE_D` (6) days, feeding lowers it; nurses and the sealed queen feed hungriest first, then oldest (a grown larva pays only for the hunger it loses). Death chance `LARVA_DIE_D * h^2` past half hunger; a starved larva gives `LARVA_FOOD_BACK` to `colony.food` (open, a born worker alive) or the queen's reserve.
- Eggs and pupae: `neglect` over `BROOD_NEGLECT_D` (4) days with no carer (living queen or any born worker); rot chance `BROOD_ROT_D * n^2`; a dead pupa leaves a `case` at its pile stand; a due pupa waits for a carer.
- Queen: upkeep `QUEEN_UPKEEP_D` a day after landing; below `QUEEN_LOW` she starves by chance (cause `starved`). The alone rule and `QUEEN_ALONE_D` are gone (`alone_t` kept, unused).
- Workers above `WORKER_HUNGRY` (0.7) starve by chance, at hunger 1 for certain.
- `ended()`: queen dead, no born worker, no brood, no carried pupa. Summary and card: `brood_lost` ("Brood lost", eighth row).
- Stats: `dead_eggs`, `dead_larvae`, `dead_pupae`, `food_back`, `larva_hunger`.
- CI: manual `workflow_dispatch` input `job` (`soak` default, or `lifecycle`) and `ticks` (1300000); the `lifecycle` job runs seed 42 at the real pace and keeps the stats.

Test changes: the test pace helpers (`test_opening.fast`, `test_claustral`, `test_state._mid_brood`) scale `QUEEN_UPKEEP_D` by 20/864 like `STARVE_D` (digging takes about 180 colony days at 20 s days; unscaled, the queen starved before her first nanitics). `test_nursing` keeps its nanitics nursing and alive (seed 2 raised no full-size pupa otherwise); `test_hunger::test_starve_without_food` sets `LARVA_FOOD_BACK` 0; `test_forage` allows for food back; `test_brood::test_nurse_cap_oldest_first` checks one step (feeding now rotates).

Balance finding for block 7: hungriest-first feeding spreads a single nurse over up to 30 larvae; at the test pace no larva finished growing before the nanitics died, and the whole brood starved (seed 2).

Screenshot: `.screenshots/phase-3-block-6/build-end-card.png` (card with the new row and cause "starved"; layout B kept).

## Waiting for a push

The 150-day real-pace run of seed 42 has not run (the builder does not push). After pushing `dev`: `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle`, then compare day 150 with the planning baseline (39 workers, food at its cap, no hunger deaths) and write it here. The workflow was checked by eye only (no YAML tool on the Pi).

## Next block

Review block 6, then block 7 (levelling off without hard caps, lifecycle judge on CI, phase 3 done). Later, parked by the owner: faster tests.

## Saved-data changes on dev, not on main

Save file format stays 1; all additive:
- colony: `brood` (list of `{stage, age, fed, pile, small, hunger, neglect}`; `small`, `hunger`, `neglect` read with `.get`), `born`, `brood_acc`, `food`, `supply`, `finds`, `deaths_age`, `deaths_hunger`, `refuse_acc`, `room_fails`, `pupae_moved`, `room_acc`, `number`, `peak`, `start_t`, `t`, `dead_eggs`, `dead_larvae`, `dead_pupae`, `food_back` (read with `.get`).
- items: refuse `{kind, x, y, t, dumped}`, bodies `dir`, `small`, `queen`.
- ants: `age`, `small`, `task`, `timer`, `target`, `carrying`, `role`, `role_t`, `hunger`, `life_d`, `held`, `room`; queen `reserve`, `laid`, `eaten`, `next_lay`, `sealed_t`, `alone_t`, `cause` (all in `state.ANT_DEFAULTS`).
- nest: `opened`, `rooms`, `work`. Save top level `end_left`, `summary`. New file `colonies.jsonl` beside the save (lines gain `brood_lost`).
Phase 2 and phase 3 block 1 to 5 saves load.

## Open owner decisions

- `FEED_COST_D = 0.005` (provisional). Phase 2 block 3 save rules (provisional, `docs/owner-review.md`). Majors: species switch or larger worker class (phase 7).

## Not yet run (long checks, screens)

Full suite and soak not run on the Pi (CI runs them on push). Light checks of each step passed. Device checks in docs/owner-todo.md not run.
