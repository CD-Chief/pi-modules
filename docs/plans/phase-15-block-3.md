# Phase 15 block 3: queens that come back

## Why

- Goal (roadmap phase 15): after the flight most new queens fly away, a few come down near the entrance, pull off their wings and walk into the nest as extra queens. This block brings them in and lets the ants feed and tend them. They do not lay yet (block 4).
- Evidence, look: approved by the owner (2026-12-26), the last panel of `docs/design/phase-15-winged.gif`: gliding down, rubbing on the ground, wings left behind, walking in. A queen without wings is the founding queen's sprite. No new demo.
- Evidence, rooms (live save, 73 workers): 7 finished rooms, the queen lives in room 5, room 3 is the pantry. So 5 rooms are free, among them the halls 6 and 7. `tests/data/save-400x240.json.gz` has 2 rooms.
- Evidence, time: a flight needs summer day 40, so colony day 40, 405 or 770. The live farm's queen dies at day 717, after spring has raised winged ants and before their flight on day 770. A returned queen is then the only one, which makes block 4 (they lay and can take over) matter. This block already lets them come back when the founding queen is dead.
- Evidence, code: feeding, tending and the nurses' stimulus all read `col.queen`; one new ant field, which queen it works for, opens them to more queens.
- Alternative: come back and lay in one block. Rejected: laying changes the balance and needs the long checks; walking in, food and tenders can be judged without them.
- Risks: a change in random draws for colonies without extra queens (each step tests that nothing changes); an extra queen in a room the founding queen wants to move to (step 2).

## Goal

Up to two mated queens of a flight land near the entrance, shed their wings, walk into a free room each and live there, fed and tended, at most three extra queens at a time.

## Done when

- The first mated queens of a flight come down, shed, leave their wings on the ground and walk in, at most `RETURN_MAX` a flight and `EXTRA_QUEENS_MAX` living; the rest fly away.
- Each lives in a room of her own: finished, not the founding queen's, not the pantry. No free room: she flies away. The founding queen never moves into a room of an extra queen.
- Nurses feed the hungriest queen, up to two tenders stand by an extra queen, she rests and takes short walks, ages, and dies of age or hunger.
- Rain while she comes down or walks in: she still gets in, the storm plug waits.
- They survive a save and load; a save without them loads.
- With no extra queen nothing changes draw for draw: the existing seeded tests pass unchanged.
- pyflakes clean, tests of each step pass, CI push run green.

## Steps

One commit each. Each step: `python3 -m pyflakes modules/antfarm main.py tests/<file>` and `timeout 300 python3 -m pytest -q tests/<file>`.

1. **Down from the flight, wings off.** New `modules/antfarm/queens.py` (QN), `tests/test_queens.py`; `flight.py`, `shelter.py`, `colony.py`, `state.py`, `config.py`.
   - `QN.init(col)` beside every `WG.init` (colony and state): `extra_queens` [], `queens_back` 0 and `queens_lost` 0 (totals).
   - `QN.free_room(col)`: among `col.finished()` without `home()`, `pantry()`, `nest.home_to`, rooms of extra queens and rooms held by flyers in state "down" or "shed": not the warm room when there is another, then the largest floor, ties the lowest index; none: 0.
   - `QN.takes(col, f)`, asked in `_fly` where a pair parts: own queen, flight not over, fewer than `RETURN_MAX` so far this flight (`Flight` slot `back`), living extra queens plus those on their way under `EXTRA_QUEENS_MAX`, a free room. Then `f.room` is that room, `f.state` "down", `f.mate` None, `f.side_x` a column `RETURN_NEAR` cells past the keep on the side she is on (inside the world), `f.goal` the ground there (`_foot`). The male leaves as today. `mated` counts as today. Draws only from `flight_rng`.
   - `flight.step`: "down" moves with `_move` at her own speed; at the goal she stands on the cell above the ground, normal (0, -1), state "shed", `wait` from `QUEEN_SHED_S`, turning round every `QUEEN_GROOM_TURN_S`, `frame` flipping every 0.3 s (changed True). At the end `QN.join(col, f)` and out of `col.flyers`. `_call_off` leaves both states alone. The two tests for "a queen is still about" (`queens` in `step`) leave out "down" and "shed", so no more males come for her.
   - `Colony.lift` also moves a flyer in state "shed". `shelter.everyone_in` is False while a flyer is in state "down" or "shed", or an extra queen is above ground or in a mouth (she joins the loop over the queen and the born workers).
   - `QN.join`: a `Queen` (import inside the function, `colony.py` imports this module) built like `Queen.arrive` but made with `flight_rng`, at her cell, `winged` False, `phase` "enter", `room` = `f.room`, `reserve` `RETURN_RESERVE`, `sealed_t`, `age`, `walk_at` 0, `site` and `shed_at` None. She goes into `col.extra_queens`; the wings lie down as an item of kind "wings", as for the founding queen; `queens_back` + 1; event "return" with her as its ant.
   - Saved: `extra_queens` (`ant_to_dict`), `queens_back`, `queens_lost`, read with `d.get`. A flyer in state "down" or "shed" is not saved, like every flyer.
   - Tests: a hand-made nest with finished rooms (`tests/test_winged.py` has helpers): two return and the third flies away; none without a free room, none at the maximum; each gets another room; rain in each of the two states; `col.rng.getstate()` unchanged by `FL.step`; the wings lie where she shed; round trip and a save without the keys. `tests/test_flight.py` stays as it is (its nest has no rooms, so nobody returns).
2. **Into her room, and her life there.** `queens.py`, `colony.py`, `rooms.py`, `burrow.py`, `mouths.py`, `config.py`, `tests/test_queens.py`.
   - `QN.step(col, dt)` right after `WG.step` in `Colony.update`; returns True when `Queen._snap` of one changed. It returns at once without extra queens. It draws from `col.rng` (they are saved).
   - "enter": `seek` over `col.pile_field(q.room)` at her own `speed`; there: `phase` "colony", `_rest`.
   - "colony": `sealed_t` runs. Task "rest": when `timer` is over, `_start_walk`, else turn round and rest again. Task "walk": as in `Queen._sealed`. Never call `Queen.update` for her: its "rest" lays eggs. `Queen._start_walk` gets the argument `floor=None` (None: `col.room_floor()` as today), here `col.room_floor(q.room)`.
   - Age, upkeep and hunger: take the sums and the chance out of `Colony.queen_check` into one function that returns "", "age" or "starved", used for both, with the same draws in the same order. An extra queen that dies leaves a queen's body with the key `extra` True, `queens_lost` + 1. Cleaners leave it alone, as they do the founding queen's; `refuse_step` removes one with `extra` after `DECAY_D["body"]` days, since this colony goes on.
   - `Colony.home_check` leaves out rooms of extra queens and those on their way. `rooms.room_need` adds `ROOM_QUEEN` for each extra queen.
   - `Colony.bodies()`: the queen, workers, waiting winged ants and extra queens. Use it in `fill_check`, `fill_target`, `_free_fn`, `lift` (which adds the flyers on foot), `burrow._fall_cell` and `mouths.py` line 143. This also closes minor 1 of the block 2 review.
   - `Colony.ended` and `summary` do not change: extra queens that cannot lay do not keep a colony going (block 4 changes this). Say so in the comment.
   - Tests: she walks from the grass to her room; rests and walks inside it; dies of age, and starves, leaving a body that fades; `home_check` skips her room; a passage with her or a waiting ant in it is not packed; `queen_check` draws as before (same `rng` state after 500 steps as with the old sums written out in the test); a saved and a running colony stay the same for 600 steps.
3. **Fed and tended.** `ants.py`, `workers.py`, `roles.py`, `captions.py`, `poses.py`, `state.py`, `config.py`, `tests/test_queens.py`, `tests/test_queen_poses.py` (its stand-in for `court_slot` takes the new argument).
   - New `Ant` slot `whom` (0: the founding queen, else the room of the extra queen it works for), in `ANT_DEFAULTS` and `NOT_COORD["ant"]`.
   - `WK.queen_of(col, i)`: the queen, or None. `WK.hungry_queen(col)`: of the queens in phase "colony" with `reserve` under `QUEEN_FEED_AT` the one with the least, ties the founding queen first; None. `queen_hungry(col)` is whether there is one. Stub colonies have no `extra_queens`: read it with `getattr`.
   - Where a nurse takes the task "queen" (`_after_feed`, `_run_nurse`) one helper sets task, timer and `whom` from `hungry_queen`. `_run_queen` works on `queen_of(col, a.whom)` and gives up when she is gone or no longer hungry. A tender with food feeds the queen it stands by.
   - `court_cap(col)` stays for the founding queen; an extra queen in phase "colony" may have `COURT_EXTRA` tenders under the same `COURT_PER` rule. When a nurse goes to court: the founding queen's places first, then the extra queens in the order of the list; it sets `whom`. The rank in `_run_court` and in `poses.tend_pick` counts only tenders of the same queen; `court_slot(col, k, q=None)` (None: `col.queen`).
   - `roles.decide`: the nurse stimulus uses the lowest `reserve` of all queens in phase "colony". Captions: "feeding the queen" is said near the queen it feeds.
   - Tests: a nurse carries food to the hungriest queen and back to the founding one; a queen that dies on the way; tenders 2 by an extra queen and the founding queen's first; the food books balance; without extra queens the same `rng` state after 600 updates as with `extra_queens` deleted from the colony (the `getattr` path).
4. **Drawing and camera.** `render.py`, `__init__.py`, `config.py`, new `tests/test_queens_look.py`.
   - `_build_blits`: flyers in state "shed" join the ants' loop (winged sprite, two frames); extra queens are drawn after the ants and before the founding queen, with the plain queen sprite. `queen_pose_f` only for `col.queen`.
   - `_flight_step`: also state "down"; the wobble shrinks over the last 20 px above her goal, so that she does not jump on landing.
   - Camera: event "return" `(10.5, 90.0, 3)`; `_direct` counts an ant in `col.extra_queens` as alive. The first queen that pairs is the first to come back, so the "pair" shot can follow her down.
   - Tests: drawn in each state, wings on in "shed" and off after; the founding queen's pose does not reach the others; the event reaches the director and she is followed.
5. **Numbers, check, docs, push.** `colony.py`, `__init__.py`, `tests/test_colony.py` (stats keys), README, `docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`, `docs/roadmap.md`.
   - Stats, also in the module's list: `queens` (living ones, the founding queen counted), `queens_back`, `queens_lost`.
   - `--flight` needs no change: its made-up queens come back too, up to the maximum. Add that to its help text in `main.py`, with "on a copy only".
   - The check below, started while the docs are written.
   - Screenshots into `.screenshots/phase-15-block-3/`: a queen shedding on the grass, an extra queen with tenders in her room at zoom 3. Compare with the approved sheet.
   - Push `dev`, wait once for the CI push run. No lifecycle run: that colony raised no winged ants in the last one, so it would show nothing.
   - Owner to-do (device check), after the first spring days: `cp -a /home/pi/farm-data /tmp/queens && python3 main.py --persist --flight --data-dir /tmp/queens`.

## Check on a copy of the farm

The block's one headless run on the Pi, about 5 minutes:

1. Copy `/home/pi/farm-data/antfarm/save.json` to `<scratch>/antfarm/save.json`. Never write to `/home/pi/farm-data`.
2. In the copy set `colony.t` to `410 * 864` (summer day 45) and `colony.start_t` to `sim_time - colony.t`.
3. `SDL_VIDEODRIVER=dummy timeout 900 python3 main.py --persist --flight --weather clear --ticks 40000 --speed 1000 --data-dir <scratch>` (about 4.5 colony days).
4. Write in decisions: `queens`, `queens_back`, their rooms and reserves, `queen_feeds`, food (lowest and last), hunger deaths, dead larvae. Expected: 3 extra queens in three rooms, their reserves rising from `RETURN_RESERVE`, no new hunger deaths. A miss is recorded for the review, not tuned.

## Time budget

One headless run, stopped at 15 minutes. No `tools/perf.py` (at most three more ants drawn), no grow runs, no extra seeds, no lifecycle run.

## Data model

Save format 1, additive, read with defaults:

- Colony: `extra_queens` (list of queens as `queen`, []), `queens_back` (0), `queens_lost` (0). Older code drops the extra queens.
- Ant: `whom` (0). An extra queen's `room` is her room, her `phase` "enter" or "colony".
- Refuse item: `extra` (True) on an extra queen's body.

All numbers provisional (overnight):

| Name | Value | Meaning |
| --- | --- | --- |
| `RETURN_MAX` | 2 | queens that come back per flight |
| `EXTRA_QUEENS_MAX` | 3 | extra queens living at once |
| `RETURN_NEAR` | (8, 20) | columns past the keep where she lands |
| `RETURN_RESERVE` | 0.7 | her reserve on arrival, so nurses come soon |
| `COURT_EXTRA` | 2 | tenders by an extra queen |

Her life is drawn from `QUEEN_LIFE_D`, like the founding queen's.

## Effects on other areas

- Food: up to 0.2 for each returned queen in her first days (0.02 a meal), then 0.002 a day.
- Up to 6 more nurses tend when there is nothing else for them to do.
- The nest grows a little: 20 cells of room for each extra queen.
- Spider and beetle only hurt workers and brood, so extra queens are safe from them.
- Runner and autostart: none. Performance: none worth measuring.

## Skills and rules

CLAUDE.md Workflow and Checks. Pygame 2.1.2 only, no new dependencies. The flight draws from `flight_rng`, life in the nest from `col.rng`. Never remove from `col.flyers` or `col.extra_queens` while looping over it. The farm's data never goes to GitHub, and `--flight` never runs on `/home/pi/farm-data`. No attribution in commits, no em dashes, push `dev` at the end, never `main`. A failing seeded test is fixed at its cause, not by another seed.

## Out of scope

- Laying, brood in the extra queens' rooms, taking over from a dead founding queen, the colony's end (block 4).

## Left out on purpose

- Fights between queens, or workers that kill the extra ones (as happens in life): the owner wants several queens.
- A special pose for pulling the wings off: the approved sheet only shakes her.
- Cleaning and laying poses for extra queens: they come with laying.
- Queens from elsewhere that come in: the owner wants the colony's own.
- A longer life for the founding queen: owner's number, see the note in `docs/owner-review.md`.

## Decisions

Owner (2026-12-25, 2026-12-26): most new queens fly away, a few drop, shed their wings and are taken in as extra queens; the look of the approved sheet.

Provisional (overnight), in `docs/owner-review.md`:

- At most two come back per flight and three live in the nest; the first that mate are the ones that return.
- Each has a room of her own; without a free room she flies away.
- They come back also when the founding queen is dead.
- They arrive a little hungry (reserve 0.7) and get two tenders each.
- The founding queen's life stays as it is; a returned queen takes over in block 4.

## Next blocks

- Block 4: the extra queens lay in their rooms, brood and tenders split between them, one takes over when the founding queen dies, and the colony ends with its last queen. Live-save check and CI lifecycle run.

## Next steps

Review round 1: no blocking findings (1 minor can wait). Next is block 4.

```
/clear
```
```
/model opus
```
```
/plan-next phase 15
```

Or in the terminal (plan, build, review and fixes):

```
pwsh scripts/run-block.ps1 -Phase "phase 15" -MaxBlocks 1 -OpusEffort medium
```

Detached (no questions):

```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 15" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-15-block-4.log 2>&1 &
```
