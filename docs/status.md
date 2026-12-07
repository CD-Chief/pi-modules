# Status

Read first; rewritten after every build or fix (500 words at most). Detail: decisions.md. Review files in docs/plans/ win over this page.

Updated 2026-12-07.

## Where we are

Phases 1 and 2 are on `main` (7fa788c). Phase 3 block 1 (claustral brood) is on `dev`, reviewed with no blocking findings. Phase 3 block 2 (the nest opens, workers take roles) is built on `dev` (`docs/plans/phase-3-block-2.md`), reviewed round 1 with no blocking findings (one minor, can wait for block 4; `docs/plans/phase-3-block-2-review.md`):

- New `roles.py` (`decide()` stimuli, threshold `pick_role` by age) and `workers.py` (tasks by role); test workers keep their walk.
- Nanitics open the plug from below once the first is 1 colony day old; grains are pushed out past `nest.keep` on the mound side; the queen's phase becomes `colony` and she lays again (cap 30 brood items); brood laid after opening becomes full-size workers (at most 80).
- Nurses feed larvae and the queen from `colony.food`; foragers find food by chance on the surface within 40 cells of the entrance (supply 20 finds a colony day), 1 in 4 with a rust prey bit.
- Stats: `nurses`, `diggers`, `foragers`, `idle`, `food`, `finds`, `opened`.

Seed 42 at `--brood-speed 50`: the nest opens at tick 36,885 (3,689 sim s); by 6,000 sim s 109 finds, 11 foragers, 8 nurses, but food 0.00 with 26 larvae (supply is short at this pace; block 5 tunes).

Draw time, `--test-workers 50`, headless, seed 42, `--brood-speed 50`, ms per frame: at 4,000 sim s 1.29 to 1.31 at the block start (00f366b), 1.32 to 1.34 now; at 6,000 sim s 1.39 to 1.42 before, 1.36 to 1.38 now. At most 1.03 times.

Screenshots: `.screenshots/phase-3-block-2/build-{opened,foragers,nurses}.png` plus 4x `-zoom` crops; the prey bit matches `prey-bit.png`. Nurses at the pile hide most of the brood.

## Next block

Phase 3 block 3 (hunger, death, bodies and the midden) is planned: `docs/plans/phase-3-block-3.md`, demo `docs/design/phase-3-block-3.html` (rendered headless with pygame, `.screenshots/phase-3-block-3/demo.png`). Owner chose bodies A drying to C, a midden the ants place themselves, lifespan 90 to 150 colony days, refuse of bodies, cocoon cases and prey husks. Build it next. Then blocks 4 (chambers), 5 (stability).

## Saved-data changes on dev, not on main

Save file format stays 1; all additive:
- colony: `brood` (list of `{stage, age, fed, pile, small}`; `small` read with `.get`, True), `born`, `brood_acc`, `food`, `supply`, `finds` (read with `.get`).
- ants: `age`, `small`, `task`, `timer`, `target`, `carrying`, `role`, `role_t`; queen: `reserve`, `laid`, `eaten`, `next_lay`, `sealed_t` (all in `state.ANT_DEFAULTS`). A loaded worker with no role gets `idle` if small, else `test`.
- nest: `opened` (missing nest fields keep their defaults).
Phase 2 and phase 3 block 1 saves load.

## Open owner decisions

- `FEED_COST_D = 0.005` instead of the planned 0.02 (provisional, see decisions.md).
- Phase 2 block 3 save rules, provisional (`docs/owner-review.md`).
- Majors: species switch or larger worker class (phase 7).

## Not yet run (long checks, screens)

Not run: the full test suite and the 1,000,000 tick soak (test-runner, 15 to 25 minutes, when the owner names the time). The soak now opens the nest and grows workers toward `MAX_WORKERS`; note growth in the second half. Light runs of touched tests passed. Device checks in docs/owner-todo.md not run.

The owner's `settings.local.json` (location) is on the Pi, git-ignored.
