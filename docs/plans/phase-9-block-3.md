# Phase 9 block 3: prey to larvae, pupae in their own heaped chamber, the queen walking with tenders

## Why

- Goal: the three items the owner split off block 2 (roadmap phase 9, 2026-12-11 and 2026-12-22): prey goes to the larvae, brood kept by stage (eggs and larvae with the queen, pupae in a chamber of their own, heaped), and a queen who rests, takes a few slow steps every few minutes, and has 2 to 4 workers round her.
- Evidence in the code: a prey carrier today drops its load into the store like a seed (`workers.py`, the `home` branch of `_run_forage`) and the husk appears at the pile stand. Pupae already move to a finished room (`Colony.pupa_target`, `_take_pupa`), but a young nest has no finished room until `room_need` passes `ROOM_FILL`, so its pupae lie in the founding pile for the first weeks. The queen only rests and turns (`Queen._sealed`, `SEALED_REST_S`); nurses `tend` at the pile, never at her.
- Looks approved (owner, 2026-12-22, `docs/design/phase-9-block-3.png`): A, tenders in a ring close round the queen facing her, eggs by her head, larvae beside, a nurse holding a prey bit to a larva; D, cocoons heaped two or three high against the end wall of their own chamber. That sheet is the demo for this block; no new HTML demo.
- Alternative: a prey bit dropped at the pile for nurses to pick up and feed. Rejected for now: a second hand-over (pick-up task, a prey item on the floor, its save key) for the same picture; the carrier feeds the larvae itself, as Lasius foragers often place prey at the brood.
- Risk: prey now feeds larvae directly, so the food books change (balance): checked by a live-save check. Tenders take nurses off the pile: capped at 4 and only while the larvae are fed. The queen walking off the pile could delay laying: she walks only from rest and walks back for a lay visit as today.
- How we will know: tests per step; the live-save check (books balance, larval deaths and hunger no worse); screenshots at zoom 5 matched against A and D.

## Goal

Prey bits feed the larvae at the pile; pupae go to their own chamber, dug small for a young nest, and lie heaped against its end wall; the queen takes short slow walks round her chamber; 2 to 4 tenders stand round her facing her, grooming and feeding her.

## Done when

- A forager coming home with prey while any larva wants food walks to the pile, stands facing it with the prey bit, and the larvae are fed from the prey (`prey_fed` and `prey_food` stats rise); the rest of the bit goes to the store; a fully eaten bit leaves a husk at the pile. The books balance (food in equals store change plus food used, as in block 1).
- An open nest with pupae and no finished room plans a small chamber (`PUPA_ROOM_W`), so pupae leave the queen's pile; in a room the pupae are drawn heaped, at most three rows, against the end wall.
- The queen, resting in the colony phase, starts a walk every `QUEEN_WALK_EVERY_S`: a few cells at `QUEEN_WALK_SPEED`, then rests where she stops (`queen_walks` stat).
- While the nest is open and the queen is in her chamber, up to `court_cap(workers)` (2 to 4) nurses hold the slots round her, facing her, and follow her when she walks; one with food in its crop feeds her when she is hungry (the existing queen meal).
- pyflakes clean; the step test files pass; CI green after the push. The lifecycle run is not re-judged here (known failure from fix 4, owner rule 2026-12-22), but its result is recorded.

## Steps

One commit each. Checks per step: `python3 -m pyflakes modules/antfarm tests/<the step's test files>` and `timeout 300 python3 -m pytest -q <the step's test files>`. Wider batches run on CI after the push. A new stat key may break the key-set tests in `tests/test_colony.py` and `tests/test_modules.py`; update those sets in the same step (run only those two files when the step adds a key).

1. **Prey to larvae.** Files: `modules/antfarm/workers.py`, `modules/antfarm/brood.py`, `modules/antfarm/ants.py`, `modules/antfarm/state.py`, `modules/antfarm/colony.py`, `modules/antfarm/config.py`, new `tests/test_prey_larvae.py`.
   - New ant slot `prey_left` (float, default 0.0): food left in a carried prey bit while it is fed to larvae. `ANT_DEFAULTS` and the ant list of `NOT_COORD` in `state.py`.
   - In the forage `home` branch: a carrier of `"prey"` checks `hungry_larvae(col)` once when it reaches the founding chamber's field (the store and pile 0 share that chamber). If any larva wants food: `a.prey_left = C.FOOD_LOAD`, `a.task = "prey"`, `a.timer = C.PREY_MAX_S` (60.0), walk to `col.pile_field(0)`. Otherwise unload into the store as today.
   - Task `"prey"` (forage role): walk to the pile field; on arrival `_face(a, col.pile_anchor()[0])` and stand still (frame 0) with the bit drawn (it is still `carrying == "prey"`; no drop, `share_food` False). Emit `col.events.emit("feed", ...)` once on arrival. Each tick `timer -= dt`. Done when `prey_left < SHARE_MIN`, the timer runs out, or no larva wants food:
     - eaten (`prey_left < SHARE_MIN`): the crumb left (`prey_left`) goes to the store like an unload (`food_in`, `food_over`), `col.finds += 1`, `col.add_husk()`, `carrying = None`, `prey_left = 0`, go rest (`go_home`).
     - else: carry the rest to the store: task `"home"` keeps `carrying == "prey"`; the unload uses `load = a.prey_left if a.prey_left > 0 else C.FOOD_LOAD`, then sets `prey_left = 0` and adds the husk as today.
   - `brood.feed_open`: feeders are also workers with `task == "prey"` and `prey_left > 0`; each feeds up to `NURSE_LARVAE` larvae from `feed_order` at `FEED_BOOST` like a nurse, cost taken from `prey_left`. Their cost adds to `colony.food_in` and `colony.food_used` (the bit never went through the store) and to new colony counters `prey_food` (float) and, once per carrier per bit, `prey_fed` (int). It counts in `_cover_given`, not in `nurse_food`.
   - Colony: `prey_fed = 0`, `prey_food = 0.0` in `__init__`, in `stats()` and saved in `state.py` (read with `.get` defaults).
   - Tests: a prey carrier home with a hungry larva goes to the pile (task `prey`), the larva's hunger drops and `prey_left` falls; with no hungry larva it unloads into the store (food rises by `FOOD_LOAD`, no `prey` task); an eaten bit leaves a husk and `carrying` None; a part-eaten bit at timeout adds only `prey_left` to the store; books: `food_in` minus `food_used` equals the store change over the run; a save round trip keeps `prey_left`.

2. **A small pupa chamber for a young nest.** Files: `modules/antfarm/colony.py` (`room_check`), `modules/antfarm/rooms.py` (`plan_room`, `candidates`, `candidate`: optional `w` range, default `C.ROOM_W`), `modules/antfarm/config.py` (`PUPA_ROOM_W = (14, 18)`), tests in `tests/test_brood_rooms.py`.
   - In `room_check`, after the done check: when the nest is open, no room is being dug (`not n.work`), `self.finished()` is empty, `len(n.rooms) < C.ROOM_MAX`, and any brood item is a pupa or a larva with `fed >= 1.0`, plan a room with width from `PUPA_ROOM_W` even if `room_need` is under `ROOM_FILL`. Failures count in `room_fails` as today. The usual need rule is unchanged otherwise.
   - Tests: an open nest with one pupa and no rooms plans a room within `PUPA_ROOM_W` on the next check; with no pupa and low need it plans none; with a finished room it plans none for pupae; once the room is done `pupa_target` returns it.

3. **Pupae heaped against the end wall (look D).** Files: `modules/antfarm/brood.py` (`_layout_one`, a new `_heap`), tests in `tests/test_brood.py`.
   - A pile `i > 0` holding only pupae is drawn as a heap: the bottom row starts at the anchor (end wall) and holds `base = min(5, max_w // PUPA_STEP)` cocoons (`PUPA_STEP = 7` px, a 9 px cocoon overlapping 2); each row above holds one fewer and shifts half a step away from the wall; at most three rows (12 pupae at base 5: 5, 4, 3); any left over go on a fourth row (never off the floor). Piles with larvae or eggs, and pile 0, keep `_fit` as today.
   - Tests: 12 pupae in a room 18 cells wide give rows of 5, 4, 3, the first cocoon touching the anchor's wall side; 2 pupae give one row; a mixed pile (a larva present) uses the old layout; mirrored rooms (`side < 0`) mirror the heap.

4. **The queen walks.** Files: `modules/antfarm/colony.py` (`Queen._sealed`, new `walk` task), `modules/antfarm/state.py` (queen slot `walk_at` in `ANT_DEFAULTS` and the queen `NOT_COORD` list), `modules/antfarm/config.py`, new `tests/test_queen_walk.py`.
   - Config: `QUEEN_WALK_EVERY_S = (120.0, 300.0)` sim seconds, `QUEEN_WALK_CELLS = (3, 8)`, `QUEEN_WALK_SPEED = 1.5` (cells per sim s; half `QUEEN_SPEED`).
   - In the `rest` branch, colony phase only: when the rest timer ends, a lay check comes first as today; if she does not lay and `sealed_t >= walk_at`, pick a walkable cell of `nest.floor` that is `QUEEN_WALK_CELLS` columns from her (either side, whichever exist; none: skip), set `task = "walk"`, `target` to it, and `walk_at = sealed_t + uniform(QUEEN_WALK_EVERY_S)`; count `col.queen_walks += 1`. Task `walk`: `walk_to(dt, world, rng, tx, ty, QUEEN_WALK_SPEED)` until arrived or 30 sim s, then `_rest`. A walk never starts while sealed (the founding queen stays put).
   - A first `walk_at` of 0.0 (old saves, new queens) means "set it on the first rest": `walk_at = sealed_t + uniform(...)` without walking.
   - Colony counter `queen_walks` (int), in `stats()` and the save (`.get` default).
   - Tests: a colony-phase queen with `walk_at` passed and no lay due walks to a floor cell 3 to 8 columns away and rests there; a sealed queen never walks; a due lay wins over a walk; `walk_at` survives a save round trip.

5. **Tenders round the queen (look A).** Files: `modules/antfarm/workers.py` (nurse task `court`), `modules/antfarm/config.py`, `modules/antfarm/colony.py` (stat), new `tests/test_court.py`.
   - Config: `COURT_N = (2, 4)`, `COURT_PER = 12` (workers per tender above the minimum), `COURT_DX = (4, 8)` cells from the queen, `COURT_S = (60.0, 180.0)`, `GROOM_S = (2.0, 5.0)`.
   - `court_cap(workers) = min(4, max(2, workers // COURT_PER))` (with `COURT_N` bounds); 0 while the queen is not in the colony phase.
   - Slots (side view): 0 at her head side `COURT_DX[0]`, 1 behind her `COURT_DX[0]`, 2 head side `COURT_DX[1]`, 3 behind `COURT_DX[1]`, all on her row; a slot whose cell is not walkable takes the nearest walkable floor cell within 2 columns, or is skipped. A courtier's slot is its rank among workers in `court` (list order), recomputed each tick; no target is saved (task `court` keeps `target = None`, so `migrate` needs no change).
   - When a nurse's `tend` ends: move a pupa first (as today); else join the court if fewer than `court_cap` nurses are in it and no larva is in danger (`hunger >= LARVA_DANGER`); else go home. In court: walk to the slot (`walk_to`), then face the queen (`_face(a, q.x)`), still; every `GROOM_S` toggle frame 0 and 1 for one tick (a groom twitch); when the queen is hungry and the crop holds `SHARE_MIN` or more, switch to task `queen` (the existing meal, `FEED_MAX_S`), which returns to `tend` as today. Leave after `COURT_S`, or at once when any larva is in danger; leave by `go_home`.
   - Stat `court_n`: workers in task `court` now.
   - Tests: with 30 workers and a resting colony queen, idle nurses fill 2 slots (cap 2), at 48 workers 4; tenders face the queen and stand within `COURT_DX[1]` + 2 columns; when she walks they follow to the new slots; a larva in danger sends them away; a hungry queen is fed by a tender with crop; a sealed queen has no court.

6. **Checks, screenshots, docs.** No new code unless a check fails.
   - Live-save check (balance: prey changes larval feeding): copy `/home/pi/farm-data/antfarm/save.json` (the live colony, `docs/live-farm.md`) into a scratch dir under the scratchpad, never writing to `/home/pi/farm-data`; run 2592 sim s at dt 0.1 headless on b8cb99f and on the new code (same seed). Record in one decisions row: `prey_fed`, `prey_food`, `dead_larvae`, mean larval hunger, store, `nurse_food`, `queen_walks`, `court_n` mean, `pupae_moved`, rooms planned, and that the books balance. Pass: larval deaths and hunger no worse than b8cb99f (within noise), no hunger deaths added.
   - Screenshots into `.screenshots/phase-9-block-3/` at zoom 5 (scratch script setting the camera on the queen and on a pupa room): the queen with tenders, a prey carrier at the pile, a pupa heap. Compare with A and D; list differences.
   - Perf: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain` before and after; record tick ms.
   - Decisions rows, status, Next steps; push `dev`; note the CI push run and the nightly lifecycle run id in status.

## Live-save check

Yes (step 6): prey now feeds larvae directly, a balance change.

## Data model

All additive, read with defaults; save format stays 1.
- Ant: `prey_left` float, default 0.0.
- Queen: `walk_at` float (sim s on `sealed_t`), default 0.0.
- Colony: `prey_fed` int 0, `prey_food` float 0.0, `queen_walks` int 0.
- Stats (not saved): `court_n`.
- Rooms: no new keys (a pupa room is an ordinary room).
- `state.py` NOT_COORD gains `prey_left` (ant) and `walk_at` (queen); `tests/test_migrate.py` checks this.

## Effects on other areas

- Food books: prey cost goes to `food_in` and `food_used` at once; `finds` still counts each bit once (at the store unload or, for an eaten bit, at the end of the `prey` task: count `finds += 1` there too).
- Director: `feed` events now also come from prey carriers; the queen's walk emits nothing.
- Nurses: up to 4 fewer at the pile while the larvae are safe; `NURSE_LARVAE` and `FEED_BOOST` unchanged.
- Rooms: one early small chamber in a young nest (digging starts earlier).
- Performance: court slots are computed only for courtiers (at most 4) per tick; no new per-ant scans beyond the existing `hungry_larvae` call on arrival. Runner, other modules, autostart: none.

## Skills and rules the builder must load and keep

- No topic skills exist; keep CLAUDE.md: no em dashes, plain commits with no attribution, light checks only, push `dev` at the end.
- Keep the phase 5 food rules (store, food gate, brood cap) and the fix 4 nurse stimulus as they are.
- New save fields go in `ANT_DEFAULTS` or `.get` defaults and the `state.py` coord tables.

## Out of scope

- The lifecycle judge and the growth ramp (fix 4's known failure stays recorded).
- Phase 10 digging (pantry chamber, brood moved with temperature, quieter passages).
- A prey item on the floor handed to nurses; prey to the queen.
- New sprites: the prey bit, workers and cocoons use today's sprites.
- Deploying to the live farm (after the review).

## Left out on purpose

- Moving eggs and larvae: they stay with the queen (owner, 2026-12-22).
- Tenders licking eggs or carrying eggs from her: not asked; grooming is the twitch only.
- A queen walk outside her chamber: the owner said around her chamber.
- A new HTML demo: the approved sheet `docs/design/phase-9-block-3.png` is the demo.

## Decisions

- Owner, 2026-12-22: eggs and larvae stay with the queen; pupae go to a separate chamber (dig a small one if the young nest has none); queen rests, a few slow steps every few minutes; 2 to 4 workers around her, facing her, grooming and feeding. Looks A and D approved.
- Planner, 2026-12-23, provisional (overnight, `docs/owner-review.md`): the prey carrier feeds the larvae itself (no hand-over to a nurse); tender count 2 at under 24 workers, 3 from 36, 4 from 48 (`COURT_PER` 12); queen walk every 2 to 5 sim minutes, 3 to 8 cells, half speed; pupa room 14 to 18 cells wide planned as soon as a pupa or a grown larva exists and no room is finished; heap rows 5, 4, 3.

## Next blocks

Phase 9 is done after this block's review. Then phase 10 block 1 (nest digging, `docs/roadmap.md`).

## Next steps

```
/clear
```
```
/model sonnet
```
```
/build docs/plans/phase-9-block-3.md
```

Unattended, in the terminal:

```
pwsh scripts/run-block.ps1 docs/plans/phase-9-block-3.md -OpusEffort medium
```

Detached, no questions:

```
setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-9-block-3.md -NoQuestions -OpusEffort medium > .run-block/phase-9-block-3.log 2>&1 &
```
