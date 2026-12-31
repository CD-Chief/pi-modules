# Phase 15 block 4: the extra queens lay and one takes over

## Why

- Goal (roadmap phase 15): the queens that came back lay too, brood and tenders are split between them, and one takes over when the founding queen dies. This is the last block of the phase.
- Evidence, live farm (save of 2026-12-31): colony day 628, the queen dies at day 717, the next flight is on day 770 at the earliest. Without this block the colony is over when she dies, although queens come back 53 days later. Workers live 90 to 150 days, so enough are left on day 770.
- Evidence, balance: one queen lays at most 1.3 eggs a day, and the brood limit (`BROOD_PER_WORKER`, `BROOD_BASE`) and the food gate already hold her back. More queens at her pace would fill the limit in bursts. So the pace is shared: with n laying queens each waits n times as long, and the colony as a whole lays as before.
- Evidence, code: `Queen._sealed` does the laying but always at the home pile; nurses carry every egg and larva that is not on the home pile back to it; the statistics read `laid` from one queen; `tools/lifecycle.py` uses that queen's age as its time axis.
- Alternative: every queen lays at the full pace. Rejected: it changes growth, and the food would have to be tuned again.
- Risk: with new queens every summer a colony may never end (Decisions 3).
- How we will know: the check on a copy shows eggs in four rooms, a takeover and no hunger deaths.

## Goal

Every queen lays in her own room, her eggs and larvae stay there, and when the founding queen dies the longest-serving extra queen takes her place, so that the colony ends only with its last queen.

## Done when

- Extra queens lay in their rooms under the same rules as the founding queen; the colony's laying pace does not depend on the number of queens.
- Eggs and larvae stay in a queen's room; grown cocoons go to the other rooms as today; nurses work at every queen's pile.
- One colony day after the founding queen's death an extra queen is `col.queen`, her room is the home pile, the old body fades. A queen who returns after that death takes over once she is in her room.
- The colony ends only when no queen lives or is on her way in, and nothing else lives.
- `laid` in the stats and on the end card counts the eggs of all queens and never falls.
- Without extra queens nothing changes draw for draw: the existing seeded tests pass unchanged.
- pyflakes clean, tests of each step pass, CI push run green, lifecycle run started.

## Steps

One commit each. Each step: `python3 -m pyflakes modules/antfarm tools tests/<file>` and `timeout 300 python3 -m pytest -q tests/<file>`.

1. **They lay.** `queens.py`, `colony.py`, `state.py`, new `tests/test_queens_lay.py`; run `tests/test_queens.py` too.
   - `Colony.queen_pile(q)`: `home()` for `col.queen`, else `q.room`. `Queen._sealed` uses it for the pile field, the anchor and the new egg's pile, and `col.room_floor(col.queen_pile(self))` for the walk. The `home_to` branch is only for `col.queen`.
   - `QN._live` becomes a call of `q._sealed(dt, w, rng, col)`: rest, walk and turning round are the same there, with laying added. Update the module docstring and the "never Queen.update" note.
   - `QN.layers(col)`: living queens in phase "colony", at least 1. In phase "colony" the gap to the next egg is multiplied by it. No new draw.
   - `QN.join` sets `next_lay` to `LAY_START_D`, so she rests two days first. Saved extra queens of block 3 have 0 and may lay at once: fine.
   - `QN.step`: when `q.laid` grew, bump `brood_rev`, emit "lay" with her, return True.
   - New saved colony key `laid_gone` (0): eggs of queens who are gone. `_die` adds hers. `Colony.laid()` is `laid_gone` plus the `laid` of `col.queen` and the extra queens; `stats` and `summary` use it.
   - Close minor 1 of the block 3 review: `join` reads `f.room` into the queen and then sets `f.room = 0`; `coming` counts only flyers with a room.
   - Tests: an extra queen lays in her room and the egg's pile is her room; none under `hold`, over the brood limit or without food; the gap with three layers is three times that with one for the same `rng`; `laid` stays the same when she dies; round trip and a save without `laid_gone`; two joins in one update count once each; without extra queens the same `rng` state after 600 updates as with `extra_queens` deleted from the colony is already tested in `tests/test_queens.py`, keep it green. Change a block 3 test only where it says that they do not lay.
2. **Brood split.** `queens.py`, `colony.py`, `workers.py`, new `tests/test_brood_split.py`; run `tests/test_home.py` too.
   - `QN.piles(col)`: `[home()]` plus the rooms of extra queens in phase "colony" (list order). Read `extra_queens` with `getattr`, as `workers.py` does.
   - `_take_brood` (a): an egg or larva is only out of place when its pile is not in `QN.piles`. Its goal is the pile of that list with the fewest brood items, those being carried there counted, ties the first (home). Rules (b) and (c) stay.
   - `_take_pupa`: pupae of all `QN.piles`, oldest first. When the target is itself a queen's room, only those of the home pile, so that nothing goes back and forth.
   - `Colony.pupa_target`: queens' rooms only when no other room has space, decided before the warm room rule.
   - `feed_pile` without larvae to feed: `piles[int(a.liberty / C.PHER_LIBERTY_MAX * len(piles))]`, clamped to the list. `liberty` is fixed per ant, so a nurse does not turn round on the way. With one pile it is home.
   - `workers.pick_room`: `HOME_REST` also for the extra queens' rooms.
   - Tests: an egg in an extra queen's room stays, one in an abandoned pile goes to the emptiest queen's pile; larvae come down from the warm room to the emptiest pile; pupae leave an extra queen's room for a free one and do not move between queens' rooms; nurses with different `liberty` go to different piles; with no extra queen every function gives what it gave before.
3. **One takes over, the end.** `queens.py`, `colony.py`, `brood.py`, `state.py`, `config.py`, `tools/lifecycle.py`, new `tests/test_heir.py`; run `tests/test_lifecycle_tool.py` too.
   - `kill_queen` sets `alone_t` to 0. `QN.heir(col, dt)`, called at the start of `QN.step` before its early return: with `col.queen` dead, `col.queen.alone_t += dt`; after `HEIR_AFTER_D` colony days the first extra queen in phase "colony" takes over (none yet: wait on, it happens as soon as one is there).
   - Taking over: out of `extra_queens`, `laid_gone` += the old queen's `laid`, `col.queen` = her, `nest.home` = her room, `nest.home_to` = None, workers with `whom` equal to her room get 0, the old queen's body item (`queen` and not `extra`) gets `extra` True so that it fades, `heirs` + 1 (new saved colony key, 0), event "heir" with her. Draws nothing. Her age, life and reserve stay hers.
   - `Colony.update` keeps the old queen in its local `q` until the end of the update: only `shed_at` is read after `QN.step`, which is fine. Check that nothing else is added there.
   - The old home pile is no queen's pile now, so nurses carry its eggs and larvae over by the rule of step 2.
   - `Colony.ended`: also not while there are extra queens or `QN.coming(col)`. Rewrite its comment.
   - `brood.step`: `cared` also while an extra queen lives (`getattr`).
   - Stats: `heirs`. `summary`: `heirs`.
   - `tools/lifecycle.py`: `living(first)` gives the rows before the first one with `m_queen` "dead"; `window` and `season_checks` use it, so a new queen's age never enters. "the colony ends" and "a new world starts" pass when `m_heirs` is over 0 in a row of the first colony, detail "a new queen took over". Rows without `m_heirs` are judged as today.
   - Tests: the founding queen dies, nothing for a day, then the first extra queen is `col.queen` and lays at the new home; the heir may raise winged brood (`WG.may_raise`); a queen who returns after the death takes over on arrival; a queen still in phase "enter" waits; a move to a new hall that was under way is forgotten; `laid` never falls; `ended` with only an extra queen, with a flyer "down", and with nobody; the old body fades; round trip in the pause and after it; a feeding nurse on her way finds her. Tool: a run with an heir, and one without as before.
4. **Poses, camera, end card.** `poses.py`, `render.py`, `config.py`, `tests/test_queens_look.py`; run `tests/test_colony_end.py` too.
   - `queen_frame(q, now, state, rng, key="")`: `key` is added to the names "queen" and "qnext" in `state`. The renderer keeps `queen_pose_f` for `col.queen` and `extra_pose_f` {room: frame} for extra queens in view, with key `str(room)`; both are part of `sig`. Draws only from `pose_rng`, after the founding queen's.
   - Camera: `"heir": (9.0, 90.0, 3)`; "lay" of an extra queen works as it is.
   - End card: with `heirs` over 0 "The last queen" instead of "The queen" (`s.get("heirs", 0)`).
   - Tests: a laying extra queen shows her pulse while the founding queen rests; the founding queen's pose does not reach the others (exists, keep); the card with and without heirs, and with an old summary; the event reaches the director.
5. **Numbers, check, docs, push.** `__init__.py`, `tests/test_colony.py` (stats keys), README, `docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`, `docs/roadmap.md`.
   - `heirs` in the module's stats list.
   - README: the three passages that say they do not lay, that eggs stay with the queen, and how a colony ends.
   - The check below, started while the docs are written.
   - Screenshot into `.screenshots/phase-15-block-4/`: an extra queen with eggs, larvae and tenders in her room at zoom 3.
   - Push `dev`, wait once for the CI push run, then `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle` and write its run id in status. The review judges it. "levels off" (mean 32.4) fails since before this block and is an owner decision: compare with that number, do not tune.
   - Owner to-do (device check), on a copy only: `cp -a /home/pi/farm-data /tmp/laying && python3 main.py --persist --flight --data-dir /tmp/laying`.

## Check on a copy of the farm

The block's one headless run on the Pi, about 8 minutes:

1. Copy `/home/pi/farm-data/antfarm/save.json` to `<scratch>/antfarm/save.json`. Never write to `/home/pi/farm-data`.
2. In the copy set `colony.t` to `410 * 864` (summer day 45), `colony.start_t` to `sim_time - colony.t`, and `colony.queen.life_d` to `colony.queen.age / 864 + 3`.
3. `SDL_VIDEODRIVER=dummy timeout 900 python3 main.py --persist --flight --weather clear --ticks 60000 --speed 1000 --data-dir <scratch>` (about 7 colony days).
4. Write in decisions: `queens`, `heirs`, `laid` (first and last), brood by pile, reserves, food (lowest and last), hunger deaths, dead larvae, workers. Expected: queens return, the founding queen dies on about day 3, `heirs` is 1 a day later, eggs lie in more than one room, `laid` never falls, no new hunger deaths. A miss is recorded for the review, not tuned.

## Time budget

One headless run, stopped at 15 minutes. No `tools/perf.py` (nothing drawn that was not drawn before but a few eggs in other rooms), no grow runs, no extra seeds. The CI lifecycle run is started, not waited on.

## Data model

Save format 1, additive, read with defaults:

- Colony: `laid_gone` (0), `heirs` (0). `queen` may now be a former extra queen.
- Brood: no new key; `pile` may be an extra queen's room for eggs and larvae.
- `colonies.jsonl` lines: `heirs`.
- Older code reads such a save; it carries all eggs home and ends the colony with `queen`.

| Name | Value | Meaning (provisional, overnight) |
| --- | --- | --- |
| `HEIR_AFTER_D` | 1.0 | colony days between the queen's death and the takeover |

## Effects on other areas

- Growth and food: the same laying pace as one queen. Extra cost: egg cost and upkeep of up to three more queens from their reserves, about 0.02 food an egg as before.
- Winged brood: raised only while `col.queen` lives, as today; the heir raises it too.
- The beetle may break into an extra queen's room, and her brood is rescued like any other. It still spares the home room.
- Runner and autostart: none. Performance: none worth measuring.

## Skills and rules

CLAUDE.md Workflow and Checks. Pygame 2.1.2 only, no new dependencies. Life in the nest draws from `col.rng`, the flight from `flight_rng`, poses from `pose_rng`. Never remove from `col.extra_queens` while looping over it. The farm's data never goes to GitHub, and `--flight` never runs on `/home/pi/farm-data`. No attribution in commits, no em dashes, push `dev` at the end, never `main`. A failing seeded test is fixed at its cause, not by another seed.

## Out of scope

- The "levels off" result of the lifecycle run and the merge into `main` (both wait for the owner).

## Left out on purpose

- Whose egg is whose: an egg belongs to the pile it lies in, no mother is saved.
- Fights between queens: the owner wants several.
- A longer life for the founding queen: the owner's number.
- A limit on takeovers, so that a colony does end: see Decisions 3.
- `eaten` for the heir: only a founding queen eats eggs, so the number starts at 0 again.

## Decisions

Owner (2026-12-25): several queens, each laying, brood and tenders split between them.

Provisional (overnight), in `docs/owner-review.md`:

1. The queens share one laying pace; the colony does not grow faster.
2. Eggs and larvae stay in the room of the queen who laid them, until a warm spell or a move mixes them.
3. The extra queen who has been there longest takes over after one colony day, as often as needed; so a colony with a flight each summer may go on for years.
4. No new demo: the poses are the approved ones of the founding queen; the end card changes one word.

## Next blocks

None in phase 15. After the review: the merge waits for the owner.

## Next steps

Review round 2: no blocking findings. Phase 15 is done. The merge into `main` is the owner's step; it also brings phases 10, 11 and 13, whose device checks are in `docs/owner-todo.md`.

First a soak of `dev` with this block in it, then wait for it to pass:

```
gh workflow run checks.yml --ref dev -f ref=dev -f job=soak
```
```
gh run list --workflow checks.yml --limit 3
```

Then merge:

```
git checkout main && git merge --no-ff dev -m "Merge dev into main"
```
```
git push origin main && git checkout dev
```

After the merge, to plan the next phase:

```
/clear
```
```
/model opus
```
```
/plan-next phase 17
```

Or in the terminal (plan, build, review and fixes):

```
pwsh scripts/run-block.ps1 -Phase "phase 17" -MaxBlocks 1 -OpusEffort medium
```

Detached (no questions):

```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 17" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-17.log 2>&1 &
```
