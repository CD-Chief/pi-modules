# Phase 3 block 3: hunger, death, bodies and the midden

## Goal

Workers get hungry, eat and die. Each born worker has its own hunger, which rises over time and drops when it eats in the chamber (from the colony's food, or from the queen's reserve while the nest is sealed). A worker dies of old age at the end of its own lifespan, or of hunger when it stays unfed. A dead worker leaves a body. Empty cocoon cases and prey husks are refuse too. Middle-aged workers take a new `clean` role: they find refuse in the nest, carry it out and drop it where they choose, more readily where refuse already lies, so a midden forms on its own. Refuse on the midden dries, fades and goes after some days, so it stays bounded.

## Done when

- Every born worker has a lifespan `life_d` drawn at hatch from `WORKER_LIFE_D` (nanitics half), and dies when its age passes it; test workers never age, starve or die.
- A born worker's `hunger` rises by `1 / STARVE_D` per colony day; it eats in the chamber once hunger reaches `EAT_AT`, from `colony.food` after opening or from the queen's reserve while sealed; at hunger 1 it dies. Food and the reserve never go below 0.
- A dead worker leaves a body item that falls to the floor below it (or the ground outside); what it carried is dropped (a spoil grain spawns, refuse becomes an item, a food load is lost).
- Each worker that comes out leaves an empty cocoon case at the pile; each prey bit brought home leaves a husk at the pile.
- After opening, refuse inside the nest is carried out by `clean` workers and dropped outside the nest, outside `nest.keep`, within `FORAGE_RANGE` of the entrance; with fixed seeds the dropped refuse clusters (most items within `MIDDEN_NEAR` cells of another). While sealed, refuse is carried to the shaft end of the chamber floor, away from the pile.
- Refuse dropped on the midden decays after its days, and the midden never holds more than `REFUSE_MAX` items.
- Bodies draw as option A (on the back, legs up) and change to the dried colours C after `DRY_D`; cases and husks draw as in the demo; a carried body is held ahead of the head.
- A save taken with hungry workers, bodies and a midden resumes; block 2, block 1 and phase 2 saves still load.
- Stats show `deaths_age`, `deaths_hunger`, `cleaners`, `refuse_in`, `midden`, `hunger` (mean of born workers).
- Screenshots: a body in the chamber, a cleaner carrying a body, the midden on the grass by day and at night. With `--test-workers 50`, headless draw time per frame stays within 1.2 times this block's start (measured, written in status).

## Design reference

`docs/design/phase-3-block-3.html`, rendered headless with pygame (memory 392 MB, swap full, no Chromium) to `.screenshots/phase-3-block-3/demo.png` and `demo-zoom.png`. The grids in the demo's JSON block (`bodyA`, `case`, `prey` as the husk) and its colours are the source for `sprites.py` and `palette.py`. Fresh bodies use the ant colours and are not dimmed (ants are not); dried bodies, cases and husks dim with the ground light like the brood.

## Numbers (planner values; block 5 tunes them)

Days are colony days (`LIFE_DAY_S`, 864 sim s at the real pace, 14.4 real minutes).

| What | Value | Constant |
| --- | --- | --- |
| Worker lifespan (nanitics half) | 90 to 150 days | `WORKER_LIFE_D` |
| Days from full to starved (hunger 0 to 1) | 8 | `STARVE_D` |
| Hunger at which a worker goes to eat | 0.3 | `EAT_AT` |
| Food (or reserve) per full meal (hunger 1 to 0) | 0.01 | `MEAL_FOOD` |
| Refuse inside that makes the clean stimulus 1 | 4 items | `CLEAN_N` |
| Drop chance per sim s while carrying refuse outside, alone | 0.03 | `DUMP_P` |
| Drop chance per sim s with refuse within `MIDDEN_NEAR` cells | 0.5 | `DUMP_NEAR_P` |
| Distance at which a carrier senses dropped refuse | 3 cells | `MIDDEN_NEAR` |
| Carry outside before dropping anyway | 120 sim s | `DUMP_MAX_S` |
| Body dries (drawn as C) after | 3 days | `DRY_D` |
| Dropped refuse goes after: bodies, cases and husks | 30, 10, 10 days | `DECAY_D` (dict by kind) |
| Dropped refuse on the midden at most (oldest goes first) | 60 | `REFUSE_MAX` |

At the cap of 80 workers the colony eats about 80 / 8 * 0.01 = 0.1 food per day, against a supply of 0.4 a day, so food stays positive when foraging works. At `--brood-speed 50` food already runs short (block 2 note), so hunger deaths may show in fast runs; block 5 tunes.

## Steps

1. **Lifespan, death and bodies.** `ants.py` `Ant`: new slots `hunger` (0.0) and `life_d` (0.0) set in `__init__`. Config: the table's constants. `Colony.hatch`: `a.life_d = rng.uniform(*WORKER_LIFE_D)`, halved when `a.small`; `hunger = 0.0`. New `Colony.kill(a, cause)`: removes `a` from `workers`, adds `deaths_age` or `deaths_hunger` (new colony ints, 0), adds an item `{"kind": "body", "x", "y", "t": 0.0, "dumped": outside, "dir": 0 or 4 from the ant's facing, "small": a.small}`, where (x, y) is the ant's cell moved down while the cell below is open (new `fall(world, x, y)` in colony.py), and `outside` is `y < world.surface[x]`; drops what it carried: an int spawns a grain (`spawn_grain` if a nest exists, else nothing), a refuse kind becomes an item at the same cell (dumped if outside), `"prey"` and `"crop"` are lost. `Colony.update`: after the worker loop, every born worker (role not `test`) with `age / LIFE_DAY_S >= life_d` dies of age, with `hunger >= 1` dies of hunger (collect first, then kill; set `changed`). Items age: every item except wings gets `t += dt` (in the existing loop over items, or a new `refuse_step`). Tests in new `tests/test_death.py` (`LIFE_DAY_S` patched to 20): a worker past its life dies and leaves a body on the floor below a ceiling cell; a nanitic's life is half; test workers never die; a worker dying with a spoil shade leaves a grain; counts by cause. Check: pyflakes on the files, `python3 -m pytest -q tests/test_death.py tests/test_colony.py tests/test_ants.py tests/test_opening.py`.
2. **Hunger and eating.** `workers.update`: born workers' `hunger += dt / (STARVE_D * LIFE_DAY_S)` (capped at 1). Between tasks (`a.task == ""`), a worker with `hunger >= EAT_AT` that can eat (`colony.food > 0` once opened, or the queen's reserve above `FEED_MIN_RESERVE` while sealed) takes task `eat`, keeping its role: walk the chamber field; on arrival take `min(store, MEAL_FOOD * hunger)` from the store (food, or the queen's reserve while sealed), lower hunger in proportion, then `task = ""`. A forager arriving home also eats there if hungry. `Colony.pick_role`: once the nest is open, the forage stimulus this ant sees is `max(stim["forage"], a.hunger)` (research item 6: hungry ants go out). Tests in new `tests/test_hunger.py`: hunger rises at the set rate; eating takes food and lowers hunger; no eating at 0 food; sealed nanitics eat from the reserve and stop at `FEED_MIN_RESERVE`; with food 0 for `STARVE_D` days workers die of hunger; with supply on, a colony keeps all workers fed over 20 days (seeds 1 to 3); food and reserve never below 0; hungry ants pick `forage` more often (fixed rng, 2,000 draws). Check: `python3 -m pytest -q tests/test_hunger.py tests/test_death.py tests/test_nursing.py tests/test_forage.py tests/test_roles.py`.
3. **Cases and husks; decay and the cap.** `Colony.hatch`: each worker out leaves `{"kind": "case", "x", "y", "t": 0.0, "dumped": False}` at its pile stand cell. A forager delivering `"prey"` adds a `"husk"` at a random pile stand cell. Refuse step (from `Colony.update`, once per `BROOD_STEP_S` is enough): a dumped item with `t >= DECAY_D[kind] * LIFE_DAY_S` goes; while more than `REFUSE_MAX` dumped items exist, the oldest goes. Inside, undumped refuse never decays (it waits for the cleaners). `colony.refuse_rev` (int, not saved) bumps on every refuse change (for the nav field key and the renderer). Helper `refuse_inside(col)`: items with kind in `("body", "case", "husk")`, below the surface, and either not dumped or the nest open. Tests in new `tests/test_refuse.py`: cases at hatch, one per worker; a husk per prey delivery; decay times per kind; the cap removes the oldest; undumped refuse does not decay. Check: `python3 -m pytest -q tests/test_refuse.py tests/test_death.py tests/test_forage.py tests/test_claustral.py`.
4. **Cleaners and the midden the ants choose.** `roles.py`: `TASKS` gains `clean`; `decide` adds `clean = min(1, len(refuse_inside) / CLEAN_N)`; `prefs`: young `nurse, dig, clean, forage`; middle `dig, clean, nurse, forage`; old `forage, clean, dig, nurse` (middle-aged undertakers, research). Role `clean` in `workers.py`: task `fetch` walks the field `("refuse", col.refuse_rev)` (sources: the cells of `refuse_inside`, walkable or the walkable cell above); on arrival takes the item within 2 cells (Chebyshev), removes it from `items` and sets `carrying` to `"body"` (`"body_s"` for a nanitic's body), `"case"` or `"husk"`; none left: `done`. Then, when the nest is open: task `out` (the forage `out_field`), then task `dump`: random walk (`Ant.update`) above ground, turning back past `FORAGE_RANGE` as foragers do; each sim s outside `nest.keep` it drops with chance `DUMP_NEAR_P * dt` if a dumped refuse item lies within `MIDDEN_NEAR` cells, else `DUMP_P * dt`; after `DUMP_MAX_S` outside the keep it drops anyway. While sealed: walk the `("corner",)` field (the 4 floor cells farthest from `pile_anchor`) and drop there. Drop: a new item at `fall(world, a.x, a.y)`, `dumped` True, `t` 0 (a body dries from the drop), a body's `dir` from the carrier's facing and `small` from `"body_s"`. Then rest via `_go_rest` and `done`. `NAV_CACHE` from 10 to 12. Tests in new `tests/test_midden.py` (opened colony, refuse placed inside, all workers set to `clean`): all refuse inside ends outside; no drop inside `nest.keep` or beyond `FORAGE_RANGE` plus a few cells; over 40 drops with seeds 1 to 3 at least 70 percent lie within `MIDDEN_NEAR` of another (clustering); sealed: refuse ends at the corner cells and is not re-fetched until opening; the clean stimulus at 0, 2, 4 items; `pick_role` gives `clean` to middle-aged ants when only `clean` is 1. Check: `python3 -m pytest -q tests/test_midden.py tests/test_roles.py tests/test_refuse.py tests/test_nav.py`.
5. **Save, resume and stats.** `state.ANT_DEFAULTS` gains `hunger: 0.0`, `life_d: None`; after loading, a born worker (role not `test`) with `life_d` None gets the middle of `WORKER_LIFE_D` (half if small); test workers get 0.0. `colony_to_dict` adds `deaths_age`, `deaths_hunger` (read with `.get`, 0); items are already saved as dicts (old items have no `t` or `dumped`: read them with `.get`, 0.0 and False, everywhere items are used); `refuse_rev` starts at 0 on load. `Colony.stats` and `AntFarm.stats` add `deaths_age`, `deaths_hunger`, `cleaners`, `refuse_in`, `midden` (dumped items outside), `hunger` (mean over born workers, 2 decimals, 0 with none). `FORMAT` stays 1. Tests in `tests/test_state.py` and `tests/test_resume.py`: round trip with hunger, life, a cleaner carrying a body, refuse inside and on the midden; a block 2 save (built by deleting the new keys) loads with `life_d` set; phase 2 and block 1 saves still load; the restored colony continues to the same counts as one that never stopped. Check: `python3 -m pytest -q tests/test_state.py tests/test_resume.py tests/test_savefile.py tests/test_telemetry.py`.
6. **Draw bodies and refuse; screenshots; draw time.** `palette.py` species: `"dead"` (the demo's DRY colours: body `#4a3f37`, thorax `#544840`, sheen `#6e6258`, leg `#5e5249`), `"case"` (`#ece0c4`, `#cdb994`), `"husk"` (`#5e2a18`, `#7a3a24`). `sprites.py`: `BODY_FINE_TEXT` (the demo's `bodyA`), `NANITIC_BODY_FINE_TEXT` (the nanitic side frame 0 flipped vertically, the antenna-tip row dropped, as the demo does for the worker), `CASE_FINE_TEXT`, `HUSK_FINE_TEXT` (the demo's `prey`); `SpriteBank` builds fresh bodies (ant colours, E and W) once, and dried bodies, cases and husks per light level like the brood. `bank.refuse_sprite(item, light)`: a body with `t < DRY_D * LIFE_DAY_S` fresh, else dried. `render.py`: items by kind (wings as now; refuse at its cell with `place_fine(..., (0, -1))`); a carried `"body"`/`"body_s"` drawn ahead of the head and 4 pixels up as in the demo (new `carry_pos` in sprites.py, mirrored for W, along the facing on walls), `"case"` and `"husk"` at `pellet_pos`. Tests: `tests/test_sprites.py` (refuse sprites per level, full light equals the palette, fresh bodies equal the ant colours); `tests/test_render.py` (a body item draws fresh then dried after `DRY_D`; a carried body is drawn ahead of the head, mirrored for W; wings items unchanged). Screenshots with seed 42, `--new-world`, `--brood-speed 50` into `.screenshots/phase-3-block-3/` (pick `--ticks` from the stats: `deaths_*` above 0, `midden` above 0; patch a shorter life only for screenshots if none come in reach, and say so): `build-body.png`, `build-carry.png`, `build-midden-day.png`, `build-midden-night.png`, with 4x `-zoom` crops; compare with `demo.png`. Draw time with `--test-workers 50`, headless, before (this block's start) and after, in status. Check `free -m` first; no Chromium. Check: `python3 -m pytest -q tests/test_sprites.py tests/test_render.py tests/test_modules.py`.
7. **Docs.** `docs/decisions.md` (the owner and planner rows are in; add what the build decides), `docs/status.md`, README (hunger, death, cleaners, the midden, new stats), `docs/owner-todo.md` (watch a cleaner carry a body out and the midden grow at `--brood-speed 20` on the Pi screen; check bodies and the dried colour at arm's length, day and night). Commit.

## Data model

Additive, save `FORMAT` stays 1.

- `Ant` slots: `hunger` (float 0 to 1), `life_d` (float, colony days; 0.0 for test workers).
- `Ant.carrying` gains `"body"`, `"body_s"` (a nanitic's body), `"case"`, `"husk"`.
- `Ant.role` gains `"clean"`; tasks `eat` (any role), `fetch`, `out`, `dump`, `corner` (clean).
- Items (in `colony.items`, saved as dicts): refuse `{"kind": "body" | "case" | "husk", "x": int, "y": int, "t": float sim s, "dumped": bool}`, bodies also `"dir": 0 | 4`, `"small": bool`. Wings items unchanged; read `t`, `dumped`, `dir`, `small` with `.get`.
- Colony: `deaths_age`, `deaths_hunger` (int, saved, `.get` 0); `refuse_rev` (int, not saved).
- `state.ANT_DEFAULTS` adds `{"hunger": 0.0, "life_d": None}`; `life_d` filled after load.
- Config: the table's constants; `NAV_CACHE = 12`.
- Palette: species `dead`, `case`, `husk` colours.

## Effects on other areas

- Roles: one more task in `decide` and the prefs; block 2 role tests keep working when `clean` is 0 (check their expectations on `prefs` order and update them).
- Brood: nurses can die, so feeding drops with them; the sealed queen's reserve now also feeds hungry nanitics (small: 6 nanitics eat about 0.008 a day).
- Founding: cocoon cases appear at the pile while sealed and end up at the chamber corner until opening.
- Navigation: two more field keys (`refuse` per revision, `corner`); rebuilds throttled by `NAV_REBUILD_S`.
- Runner: new stats keys; `tools/soak.py` unchanged.
- Performance: per worker a few more comparisons per tick; refuse items at most `REFUSE_MAX` on the midden plus what waits inside, one blit each. Memory: a few dozen tiny surfaces built once.
- Soak: at the real pace the 1,000,000 tick soak (about 115 colony days) sees the first nanitics die of age (45 to 75 days after day 49) and their bodies carried out; growth stays under `MAX_WORKERS`. The test-runner should note deaths and the midden count.

## Skills and rules for the builder

- CLAUDE.md rules: `dev` only, `git status` first and commit only your files, one commit per step, plain messages with no attribution, no em dashes, light checks only.
- No Chromium. Screenshots with `main.py --screenshot`; check `free -m` first.
- No new dependencies. Plain lists for per-cell loops, numpy for whole grids (decisions.md). No per-frame surface creation.
- New save fields only through `ANT_DEFAULTS`, `.get` or Nest defaults, never a `FORMAT` change.
- Ants sense only what is next to them: a carrier drops refuse from what lies within `MIDDEN_NEAR` cells and its own draw; no midden position is planned or stored. Roles come from `decide()` stimuli and each ant's own draw.
- Roles change only through `decide()` and `pick_role` (block 2 review note); `eat` is a task, not a role.

## Out of scope

- The queen's death and the colony's end, a new world when the colony dies (block 5 with stability).
- A refuse chamber dug for the purpose (block 4 brings chamber digging; the ants may then choose it).
- Trophallaxis between workers, a crop per ant, real food items (phase 4).
- Larval waste (meconium) as refuse: it stays on the cocoon and leaves with the case.
- Tuning lifespans and hunger to a stable colony (block 5).

## Left out on purpose

- Smell of death (oleic acid delay before a body is noticed): bodies are refuse at once; a delay adds state with little to see.
- Cleaners picking up refuse outside the nest: dropped refuse outside stays where it falls, as on a real midden.
- Bodies dropping from carriers by accident: no visible gain.
- A planned midden site: the owner left the place to the ants, so it emerges from the drop rule.
- Bodies of foragers that die outside being carried home: they lie where they fall and count as midden.

## Decisions

Owner, 2026-12-07:

- Bodies: option A (on the back, legs up, ant colours), drying to C (dusty grey) after a few colony days; from `.screenshots/phase-3-block-3/demo.png` (memory 392 MB, no browser).
- Midden: "the ants can decide": no fixed site; carriers drop refuse outside where they choose, more readily near refuse already there, so the midden emerges. While sealed, refuse waits at the shaft end of the chamber floor.
- Lifespan: 90 to 150 colony days (about 22 to 36 real hours), nanitics half.
- Refuse: bodies, empty cocoon cases and prey husks.

Planner:

- Hunger per worker with a fixed meal cost; hungry ants lean to forage (research item 6); eating is a task within any role.
- `clean` is a fourth task, preferred second by middle-aged ants (undertakers in real colonies are middle-aged).
- Dropped refuse decays (30 days bodies, 10 cases and husks) and is capped at 60 items so the midden stays bounded over days of running.
- Queen death and colony end wait for block 5.

## Next blocks

- Block 4: workers dig new chambers when the colony needs room; brood piles per chamber, nurses carry brood; the dig stimulus returns (fix the block 2 review note in `_start_dig`).
- Block 5: fast-forward from a landed queen to a stable colony, tuning, queen death and colony end, tests for each lifecycle step.

## Next steps

Review round 2: no blocking findings. Next, plan phase 3 block 4:

```
/clear
```
```
/model opus
```
```
/plan-next phase 3
```
