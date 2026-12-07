# Phase 3 block 1: the sealed queen raises her first brood

## Goal

After she seals herself in, the founding queen lays a first clutch of eggs beside her, eats a couple of them, feeds the larvae from her own body reserves, and the larvae pupate in cocoons. Small, pale first workers (nanitics) come out about 13 hours of real time after she lands (colony day 49 after sealing) and darken over a few colony days. They walk inside the sealed nest; opening it is block 2.

## Done when

- From a sealed queen, with the lifecycle sped up for the test, the colony goes egg, larva, pupa, nanitic in order: 8 eggs laid, 2 eaten, 6 nanitics, then a second batch of 4 eggs; the plug stays closed and every nanitic stays below it.
- At the real pace (`LIFE_DAY_S = 864`), the first nanitic appears 40,000 to 47,000 sim seconds after sealing (day 2 egg, 15 + 18 + 14 days) (computed from the constants in a test, not run).
- Brood is drawn as one pile at the far end of the chamber floor (eggs, three larva sizes, cocoons), matching the approved demo; nanitics use their own smaller sprites and are pale at first.
- A save taken mid-brood resumes with the same brood, reserves and nanitics; a phase 2 save (no brood fields) still loads.
- Stats show eggs, larvae, pupae, nanitics and the queen's reserve.
- The carried pellet sits at the drawn head (phase 2 block 5 review), and a night screenshot of a dug nest with brood shows ants and brood readable.
- With `--test-workers 50`, headless draw time per frame stays within 1.2 times this block's start (measured, written in status).

## Design reference

`docs/design/phase-3-block-1.html`, option A (one pile) and small nanitics, approved from the headless screenshots in `.screenshots/phase-3-block-1/` (`all-stages.png`, `sprites.png`). Port from it: the grids `EGG`, `LARVA` (three sizes), `COCOON`, `NANITIC` (two frames), the colours in `COL` (E, e, G, g, k, C, c, M) and `CALLOW`, and the pile packing in `STEP`, `pack`, `topAt` and `layoutBrood` (layout A). The demo's ants walk the floor only; in the farm they use the normal walking rules.

## Pace (colony days)

One colony day is `LIFE_DAY_S = 864.0` sim seconds: the 50x clock with real timings halved (owner). Stage lengths are the real ones in colony days, so ratios stay right.

| Event | Colony days | Constant |
| --- | --- | --- |
| Rest after sealing, then first egg | 2 | `LAY_START_D` |
| First clutch, one egg every 0.6 to 1.0 days | 8 eggs | `FIRST_CLUTCH`, `LAY_EVERY_D` |
| She eats eggs while at least 7 lie in the pile, days 9 to 15 | 2 | `EAT_EGGS`, `EAT_DAYS` |
| Egg | 15 | `EGG_D` |
| Larva, at least this long and until fed to 1.0 | 18 | `LARVA_D`, `LARVA_FEED_D = 12` (days of feeding to reach 1.0) |
| Pupa (cocoon) | 14 | `PUPA_D` |
| Second batch, from day 34 | 4 eggs | `SECOND_BATCH_D`, `SECOND_BATCH` |
| Callow (pale) after coming out | 3 | `CALLOW_D`, `CALLOW_LEVELS = 4` |

Larva sprite size: small under 6 days, medium under 12, large after (`LARVA_SIZE_D = (6, 12)`). Queen reserve starts at 1.0; an egg costs `EGG_COST = 0.02`, each larva being fed costs `FEED_COST_D = 0.02` per colony day, an eaten egg gives back `EGG_COST / 2`. She lays only while reserve is above `LAY_MIN_RESERVE = 0.3` and feeds only above `FEED_MIN_RESERVE = 0.05`.

## Steps

1. **Lifecycle core.** New `modules/antfarm/brood.py` (no pygame): brood items are plain dicts (Data model), `step(colony, dt)` runs on an accumulator every `BROOD_STEP_S = 1.0` sim seconds: ages every item, egg to larva at `EGG_D`, larva to pupa when `age >= LARVA_D` and `fed >= 1`, pupa out at `PUPA_D` (returns the items that came out; step 2 turns them into ants). Feeding is continuous in colony time while the queen is sealed in with them: every larva with `fed < 1` gains `dt_days / LARVA_FEED_D` and costs `FEED_COST_D * dt_days` of reserve, while reserve is above `FEED_MIN_RESERVE` (her visits in step 2 show it; this keeps the rate the same whatever she happens to be doing). Pure helpers: `day(queen)` (colony days since sealing), `want_lay(queen, brood)`, `want_eat(queen, brood)`, `larva_size(item)`, `counts(brood)`, and `changed` reporting (a stage change, a larva size change, an item added or removed) so the colony bumps `version` only then. Constants in `config.py` (table above, plus `LIFE_DAY_S`). Tests in new `tests/test_brood.py`: each transition at its day; a hungry larva waits past `LARVA_D`; reserve falls by the expected amount and never below 0; no feeding under `FEED_MIN_RESERVE`; `want_lay` follows the clutch, the interval and the second batch; `want_eat` only in `EAT_DAYS` with at least 7 eggs; first nanitic at the real pace lands in 40,000 to 47,000 sim s (summed from constants). Check: pyflakes on the files, `python3 -m pytest -q tests/test_brood.py`.
2. **The queen's claustral routine and nanitics.** `modules/antfarm/colony.py`: the `sealed` phase gets tasks `home`, `rest`, `lay`, `tend`. The pile anchor is the floor cell of `nest.floor` farthest from the shaft (`max(x * nest.side)`); the queen's target field `("pile",)` is the floor cells `PILE_STAND = (3, 6)` cells in from it. After each rest (`SEALED_REST_S`): lay if `want_lay` (walk to the pile, face it, stand `LAY_S = (6, 10)`, then append an egg, take `EGG_COST`, set `next_lay`), else eat an egg if `want_eat` (same visit, `TEND_S`), else tend if any larva has `fed < 1` (stand `TEND_S = (8, 20)` facing the pile), else rest again. `sealed_t` counts sim seconds since sealing. A pupa that comes out becomes `Ant("worker", ...)` on a pile stand cell, heading away from the pile, with `small = True`, `age = 0`; it walks with the normal rules (inside the sealed nest). `Colony.update` calls `brood.step` and ages workers; `version` bumps on brood changes and when a nanitic crosses a callow colour level. `stats()` adds `eggs`, `larvae`, `pupae`, `nanitics`, `reserve` (2 decimals), `laid`, `eaten`; `AntFarm.stats` passes them through. `main.py`: `--brood-speed F` (checks and screenshots only, default 1) divides `LIFE_DAY_S` for that run through the module settings; it is not saved. Tests in new `tests/test_claustral.py` with `LIFE_DAY_S` patched to 20 (start from a sealed colony built as `tests/test_state.py` does): order egg, larva, pupa, nanitic; 8 laid, 2 eaten, 6 nanitics, then 4 more eggs; plug cells still solid and every nanitic below `nest.plug_below`; the queen stands within `PILE_STAND` of the anchor when an egg is added; founding seeds 1 to 8 still pass. Check: `python3 -m pytest -q tests/test_brood.py tests/test_claustral.py tests/test_founding.py tests/test_colony.py`.
3. **Save and resume.** `modules/antfarm/state.py`: `colony_to_dict` adds `brood` (list of dicts), `born`, `brood_acc`; `colony_from_dict` reads them with `.get` defaults (`[]`, 0, 0.0). `ANT_DEFAULTS` gains `age: 0.0`, `small: False`, and the queen's `reserve: 1.0`, `laid: 0`, `eaten: 0`, `next_lay: 0.0`, `sealed_t: 0.0`. `FORMAT` stays 1. Tests in `tests/test_state.py` and `tests/test_resume.py`: round trip mid-brood (brood, reserve, nanitics with `small` and `age` equal); a dict without the new keys (a phase 2 save, built by deleting them) loads and the queen starts her routine; the restored colony continues to the same counts as one that never stopped (same rng). Check: `python3 -m pytest -q tests/test_state.py tests/test_resume.py tests/test_savefile.py`.
4. **Sprites: brood, nanitics, callows, facing.** `modules/antfarm/palette.py`: `SPECIES["lasius_niger"]["brood"]` (egg, egg shade, larva, larva shade, gut, cocoon, cocoon shade, meconium) and `["worker"]["callow"]` (body, thorax, sheen, leg), from the demo. `modules/antfarm/sprites.py`: `EGG_FINE_TEXT`, `LARVA_FINE_TEXT` (3 sizes), `COCOON_FINE_TEXT`, `NANITIC_SIDE_FINE_TEXT` (2 frames, from the demo), and new top views `NANITIC_E_FINE_TEXT`, `NANITIC_NE_FINE_TEXT` (2 frames each), drafted from the worker's top view at about 10 pixels long (drafts, the owner refines them with the preview). `SpriteBank` builds brood sprites per light level (`LIGHT_LEVELS`, colours times the level, so a cream pile does not glow at night), nanitic top and side sets per callow level (`CALLOW_LEVELS`, colours mixed from callow to normal), and keeps the normal worker sets. `sprite_for(ant)` picks the nanitic set when `ant.small`, at level `min(CALLOW_LEVELS - 1, int(age / (CALLOW_D * LIFE_DAY_S) * CALLOW_LEVELS))`, last level the normal colours. New `SpriteBank.facing(ant)`: the direction the drawn sprite faces (E or W by `hface` on floors and ceilings, N or S by `vface` on walls, `dir` on the back wall). Tests in `tests/test_sprites.py`: all new keys for both frames and every level; nanitic side sprite shorter than the worker's; callow level 0 paler than the last; brood at full light equals the palette and at night is darker; `facing` per normal. Check: `python3 -m pytest -q tests/test_sprites.py tests/test_sprite_preview.py`.
5. **Draw the pile; pellet at the head; screenshots.** `brood.pile_layout(brood, nest)` (pure, screen pixels): items sorted pupae, larvae (oldest first), eggs; port the demo's `pack` and `layoutBrood` A (pile width `PILE_W = 20` px, steps from `STEP`, odd rows shifted 2 px, egg clump 6 px wide on top 3 px in from the far end), mirrored when `nest.side < 0`; the far edge is the far floor cell's outer screen column. `modules/antfarm/render.py`: brood blits after the wings item and before the ants (so the queen is drawn over the pile), using the bank's brood sprite for `self.light`; the pellet uses `pellet_pos(..., bank.facing(a))`. Tests: `tests/test_brood.py` (layout: every item inside the chamber's screen box, bottom row of the first row on the floor's bottom pixel row, mirrored for `side = -1`, eggs above or beside the pile, deterministic); `tests/test_render.py` (brood drawn under the queen; a pellet on a floor ant sits on the head side of its drawn facing; nothing drawn when nothing changed). Screenshots with `--brood-speed 50`, seed 42, `--new-world`, into `.screenshots/phase-3-block-1/`: eggs, larvae, cocoons, nanitics (pick `--ticks` from the stats), plus one at night with `--at` after sunset; compare with `all-stages.png`. Draw time with `--test-workers 50` before and after, in status. Check: `python3 -m pytest -q tests/test_brood.py tests/test_render.py tests/test_modules.py`.
6. **Docs.** `docs/decisions.md` rows (the two owner rows are already in; add the planner rows below and anything the build decides), `docs/status.md`, README (lifecycle and `--brood-speed`), `docs/owner-todo.md` (watch a brood at `--brood-speed 20` on the Pi screen; refine the nanitic grids; read the night look). Commit.

## Data model

Additive, save `FORMAT` stays 1.

- `colony.brood`: list of dicts `{"stage": "egg" | "larva" | "pupa", "age": float (sim s in this stage), "fed": float (0 to 1, larvae; 0 otherwise), "pile": 0}`. List order is laying order; the drawn order is computed. `pile` is for later blocks (more chambers); always 0 here.
- `colony.born` (int, nanitics raised), `colony.brood_acc` (float, the step accumulator).
- `Ant` slots `age` (float, sim s since coming out; 0 for test workers) and `small` (bool).
- `Queen` slots `reserve` (float 0 to 1), `laid`, `eaten` (int), `next_lay` (float, colony day), `sealed_t` (float, sim s since sealing).
- `state.ANT_DEFAULTS`: `{"age": 0.0, "small": False, "reserve": 1.0, "laid": 0, "eaten": 0, "next_lay": 0.0, "sealed_t": 0.0}`; `colony_from_dict` uses `.get` for `brood`, `born`, `brood_acc`.
- Config: `LIFE_DAY_S`, the table's constants, `BROOD_STEP_S`, `PILE_STAND`, `PILE_W`, `LAY_S`, `TEND_S`, `LARVA_SIZE_D`. Module setting `brood_speed` (not saved).

## Effects on other areas

- Founding (phase 2): unchanged up to `sealed`; `_sealed` grows the new tasks. Founding tests must still pass.
- Navigation: one more cached field (`("pile",)`); `NAV_CACHE = 6` is enough while sealed.
- Runner: `main.py` gains `--brood-speed`; stats records gain keys (JSON Lines tolerates them; `tools/soak.py` unchanged).
- Performance: brood steps once per sim second; at most about 20 extra small blits. Memory: brood sprites per light level and nanitic sets per callow level, a few dozen tiny surfaces built once.
- Soak: the 1,000,000 tick soak (100,000 sim s) now covers the whole first brood at the real pace; object counts grow by the brood and nanitics, then level. `tools/soak.py` compares the second half, so it should still pass; the test-runner checks it.

## Skills and rules for the builder

- CLAUDE.md rules: `dev` only, `git status` first and commit only your files, one commit per step, plain messages with no attribution, no em dashes, light checks only.
- No Chromium. Screenshots with `main.py --screenshot`; check `free -m` first.
- No new dependencies. Plain lists for per-cell loops, numpy for whole grids (decisions.md). No per-frame surface creation.
- New save fields only through `ANT_DEFAULTS` or `.get`, never a `FORMAT` change.

## Out of scope

- Opening the nest, worker roles, `decide()`, nurses (block 2).
- Food store and foraging (block 2 decides a stopgap; phase 4 builds it).
- Death, bodies, cocoon cases and the midden (block 3); the empty cocoon simply disappears here.
- New chambers and moving brood between them (block 4).
- Temperature (degree-days) and moving brood by time of day.

## Left out on purpose

- Brood carried by the queen: she lays and tends at the pile; carrying brood comes with nurses in block 2.
- Per-visit feeding: feeding runs on colony time so fast test speeds and the queen's walking cannot starve larvae by accident.
- Separate egg, larva and pupa positions in the save: the pile layout is computed, so nothing can drift out of the chamber.
- Showing the queen's reserve on screen: it is in stats; touch does nothing in the farm.

## Decisions

Owner, 2026-12-07, from the demo screenshots:

- Pace: real stage lengths halved on top of the 50x clock: `LIFE_DAY_S = 864`, first nanitics about 13 hours after landing (the roadmap's "halved", over the earlier "about a day" row).
- Brood lies in one pile at the far end of the chamber (A); the queen rests beside and over it.
- Nanitics get their own smaller sprite (10 px side view against the worker's 14), pale at first.
- The demo was judged from headless screenshots (Pi memory under 800 MB); no browser opened.

Planner, from research (`docs/research.md` item 8) and the demo:

- First clutch 8 eggs, 2 eaten, 6 nanitics; a second batch of 4 eggs from colony day 34.
- Pupae in cocoons (Lasius niger normally spins them), with a dark meconium end.
- Callows darken over 3 colony days in 4 colour steps.
- Brood colours dim with the ground light; ants do not (they are dark already).

## Next blocks

- Block 2: nanitics open the plug; worker age and roles through `decide()` (nurse, digger, forager); nurses take over feeding and carry brood; the food stopgap until phase 4.
- Block 3: death from age and hunger; bodies, cocoon cases and waste carried to a midden.
- Block 4: workers dig new chambers when the colony needs room; brood piles per chamber.
- Block 5: fast-forward from a landed queen to a stable colony, tuning, tests for each lifecycle step.

## Next steps

Review round 1: no blocking findings. Next, plan phase 3 block 2.

```
/clear
```
```
/model opus
```
```
/plan-next phase 3
```
