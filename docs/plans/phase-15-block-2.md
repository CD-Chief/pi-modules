# Phase 15 block 2: winged brood

## Why

- Goal (roadmap phase 15): a grown colony raises its winged queens and males itself. In spring some larvae grow into them, they cost food, wait in the rooms, and the flight of block 1 takes these ants instead of made-up ones.
- Evidence, timing: spring has 82 colony days, the flight may start on summer day 40, so 122 days in all. A worker needs 47 from egg to ant. On the live farm the first eggs of spring come between day 12 and 24, so new larvae are there from about day 30.
- Evidence, food (live farm, summer and autumn of year 2, 53 to 91 workers): 0.39 to 2.4 food comes in a day, 0.34 to 0.62 is used, and most of the surplus is turned away at a full store (`food_over` 76 to 168 over the summer). 16 winged ants cost about 1.7 food as larvae and 0.1 a day while they wait.
- Evidence, size: the live farm had 18 to 29 workers in spring of year 2, too few, and 73 now (winter, year 2). So it raises its first winged ants next spring.
- Evidence, code: `Flight.queue` holds only "queen" and "male", and `_come_out` makes the ant. That is the one place to change.
- Alternative: winged ants as members of `col.workers` with their own role. Rejected: about 60 places loop over the workers (food need, laying rules, rooms, deaths, captions).
- Risks: fewer workers in summer because larvae are used up (step 1 limits it, the live-save check and the CI run judge it); the farm sees no flight in a year without winged brood.

## Goal

In spring a colony of 50 workers or more raises about one winged ant for every five workers, a third of them queens. They come out of their cocoons, wait in the rooms, are fed, and leave on the flight day.

## Done when

- Larvae become winged brood only in spring, with enough workers and food, one every 2 colony days, up to the year's number; each condition tested alone.
- A queen's larva eats three times as much, grows bigger and spins a bigger cocoon; every chosen larva is out of its cocoon before summer day 40 when it is fed.
- Winged ants wait in finished rooms, are fed mouth to mouth or from the store, survive a save and load, and die off in autumn if no flight came.
- The flight takes the waiting ants and only those. Rain in the middle: those still in the nest stay and fly on another day.
- No winged ants, no flight. `--flight` still shows one with made-up ants.
- With no winged brood nothing changes draw for draw: existing seeded tests pass unchanged (the fixtures run with seasons off, which is always summer).
- pyflakes clean, tests of each step pass, CI push run green, the lifecycle run started and its id in status.

## Look

`docs/design/phase-15-block-2.png` (drawn by `docs/design/phase-15-block-2-sheet.py`), option A: the queen's larva 11x6 and cocoon 14x6 px, the males' brood as the workers'. Provisional (overnight). The adults are the sprites of block 1.

## Steps

One commit each. Each step: `python3 -m pyflakes modules/antfarm main.py tests/<file>` and `timeout 300 python3 -m pytest -q tests/<file>`.

1. **Some larvae become winged brood.** New `modules/antfarm/winged.py`, `tests/test_winged.py`; `config.py`, `brood.py`, `workers.py`, `colony.py`, `state.py`.
   - A brood item gets the key `caste`, "queen" or "male", only when chosen. No key means a worker, as today.
   - `WG.init(col)` beside every `FL.init` (colony and state): `winged` [] (step 2), `winged_year` 0 (year of the last choice), `winged_set` 0 (chosen that year), `winged_t` 0.0 (`col.t` of the last choice), `winged_acc` 0.0 (not saved), `winged_out` 0 and `winged_lost` 0 (totals).
   - `WG.may_raise(col)`: `WINGED_ON`, nest there and open, queen phase "colony", season spring, born workers >= `WINGED_MIN_WORKERS`, `col.food` >= `WINGED_FOOD`, no larva at `LARVA_DANGER` or above.
   - `WG.quota(col)`: `min(WINGED_MAX, round(WINGED_SHARE * born workers))`.
   - `WG.choose(col)`, every `WINGED_CHECK_S`: in a new year `winged_set` starts at 0. If `may_raise`, `winged_set` < quota, and it is the first of the year or `WINGED_GAP_D` colony days after `winged_t`: the youngest larva without `caste` that is younger than `LARVA_SIZE_D[0]` days becomes one, "queen" when `winged_set % 3 == 0`, else "male". No random draw. It bumps `brood_rev`.
   - `brood.py`: `larva_d(b)` gives `WINGED_LARVA_D[caste]`, else `LARVA_D`, and `_sub` uses it. `appetite(b)` gives `WINGED_EATS[caste]`, else 1. `feed_one` returns its share times `appetite(b)`; `_cover_need` sums `appetite` over the larvae that want food. `larva_size(b)` gives 3 for a queen's larva from `LARVA_SIZE_D[1]` on. In `_sub` the size a step earlier must be worked out with the caste kept (`dict(b, age=...)`), or every step counts as a change.
   - `brood_ok`: the line with `BROOD_PER_WORKER` counts only items without `caste`, so the queen can lay for the workers that are missing. The nurse line, `COLONY_MAX` and the food gate count all.
   - Sizes: `SIZES[("larva", 3)]` = (11, 6); `sprite_size` gives (14, 6) for a pupa with caste "queen". `WK.heap` puts `caste` in its cache key.
   - Tests: each condition alone; one every 2 days, the third a queen, stops at the quota, again the next year; a queen's larva takes three times the food in the same time and is a pupa after 24 days; a chosen larva of 6 days on the last day of spring is out before summer day 40; size 3 is reported as a change once; `brood_ok` with and without winged brood; round trip; an old save without the keys.
2. **They come out and wait in the rooms.** `winged.py`, `flight.py`, `share.py`, `workers.py`, `colony.py`, `state.py`, `config.py`, `tests/test_winged.py`.
   - `Flyer` gets the slot `raised` (False; True for these). `Colony.hatch`: an item with `caste` goes to `WG.emerge(col, b)`: a `Flyer(caste, ...)` on a pile stand cell, `raised` True, `state` "wait", `role` "winged", `age` 0, added to `col.winged`; `winged_out` + 1, an empty case as for a worker, the "hatch" event with the same `HATCH_CAM_S` limit. `born` does not change.
   - `WG.pick_room(col)`: among the finished rooms that are not home and not the pantry the one with the fewest winged ants (by `room`) for its floor cells, ties the lowest index; none: 0.
   - `WG.step(col, dt)` right after the brood step and hatching in `Colony.update`; True when something drawn changed (`WK._snap`). It calls `choose` and then for each waiting ant: `hunger_step(a, dt * col.pace)`; in a share (`share_t` > 0) it stands still as in `WK.update`; else `WK._go_rest(a, dt, col)`, which walks to `room`, picks a quiet cell and rests. When that rest is over: with chance `WINGED_ROAM_P` a new `pick_room` and task "home", else `timer` from `IDLE_S` again. Draws from `col.rng`: the waiting ants are saved, `flight_rng` is not.
   - `WK._places` also counts the waiting ants, with `getattr(col, "winged", ())` for stub colonies.
   - Food: `WG.fed(col)` is True in spring and summer while a born worker lives. `share.step`: while `fed`, waiting ants below ground join the contact pass; `transfer` never leaves food in the crop of a "winged" ant, so they never give any. At hunger `EAT_AT` with `fed` and `col.food` > `FOOD_SPARE` they take a meal where they are with `WK.eat`. Hunger 1: gone from `col.winged`, a "body" refuse item, `winged_lost` + 1.
   - `Colony.lift` also moves the waiting ants. `Colony.ended` also needs `col.winged` empty.
   - Saved: `winged`, a list from `flyer_to_dict` (every `Ant` slot as in `ant_to_dict`, plus `sex`): the waiting ants, and those of `col.flyers` with `raised` in state "out", written as waiting with task "home". Never write `mate` or any flight field. `flyer_from_dict` builds a `Flyer` with its own `random.Random(0)` and then sets the slots.
   - Tests: a pupa with caste gives a waiting ant and no worker; they spread over the rooms and leave out home and pantry; a nestmate feeds one, one eats from the store, none eats at a store of `FOOD_SPARE`; the food books balance; in autumn they starve and leave bodies; a saved and a running colony stay the same for 600 steps; a colony with only waiting ants has not ended and does end; the old save.
3. **The flight takes them.** `flight.py`, `config.py`, `tests/test_flight.py`.
   - `allowed`, not in the demo: the conditions on workers and on `flight_year` go. New: `col.winged` is not empty, and either no brood item (also in a carrier's jaws) has a `caste` or it is summer day `FLIGHT_LATE_D` or later. `FLIGHT_MIN_WORKERS` goes. `flight_year` is still set at the start and saved, so that older code does not fly again.
   - `start`, not in the demo: `queue` is the waiting ants themselves, shuffled with `flight_rng`. In the demo it stays the list of "queen" and "male", and the waiting ants stay at home.
   - `_come_out`: a word makes an ant as today. A waiting ant leaves `col.winged` for `col.flyers` from where it stands: `state` "out", `air_t`, `share_t`, `timer` 0, `task` "", then `_target`. One no longer in `col.winged` is skipped.
   - The test for "a queen is still to come" must read both kinds of queue.
   - Called off: the queue empties, those not yet out just stay in `col.winged`. A `raised` ant still inside after `FLIGHT_LOST_S`, or in state "out" when it is called off, goes back to `col.winged` (state "wait", task "home"); a made-up one behaves as today. Later flights in the same summer follow by themselves after `FLIGHT_WAIT_S`.
   - Tests: `make()` gets waiting ants (6 queens, 10 males). No waiting ants, no flight; brood with a caste holds it back until `FLIGHT_LATE_D`; every ant that comes out was waiting, none is made; rain in the middle keeps the rest at home and they fly later the same summer; lost ones return; the demo leaves waiting ants alone. Change "once a year" to: no second flight once nobody waits.
4. **Drawing.** `sprites.py`, `render.py`, `__init__.py`, new `tests/test_winged_look.py`.
   - `LARVA_FINE_TEXT` and `LARVA_UP_FINE_TEXT` get a fourth entry (the sheet's `QUEEN_LARVA`, and it with the left end one px higher, same bottom row); the loop over 3 sizes in `SpriteBank` takes the length of the list. `QUEEN_COCOON_FINE_TEXT` = the sheet's `QUEEN_COCOON`, built per light level, side and tone under ("pupa_queen", flip, tone); `brood_key` gives that for a pupa with caste "queen". A male's pupa uses the workers' cocoons. A carried item follows by itself through `brood_sprite`.
   - `_build_blits`: the waiting ants join the ants' loop. `draw_rank`: a winged ant in state "wait" ranks as a worker does (resting 0, in a share 2, else 1), flyers stay 3.
   - `_direct`: an ant in `col.winged` is alive for the camera.
   - Tests: sizes equal `sprite_size` for every caste, stage and size; both sides, all tones and light levels exist; the workers' brood sprites are the same as before; a waiting ant is drawn, behind a working ant; no key error for an item with a caste in every stage, also carried.
5. **Switch, numbers, docs, push.** `main.py`, `__init__.py`, `colony.py`, `winged.py`, `tests/test_colony.py` (stats keys), README, `docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`, `docs/roadmap.md`.
   - `--winged` in `main.py`, `settings["winged"]`, `WG.demo(col)` in both places beside `FL.demo`: with an open nest, every second larva and pupa gets a caste (queen, male, male in turn) and `WINGED_DEMO` ants wait in the rooms. Help text: on a copy only.
   - Stats, also in the module's list: `winged` (waiting now), `winged_brood`, `winged_out`, `winged_lost`.
   - The live-save check below, started while the docs are written.
   - Screenshots into `.screenshots/phase-15-block-2/`: a room with winged brood and waiting ants at zoom 3 (`--winged` on the copy). Compare with the sheet.
   - Push `dev`, wait once for the CI push run, then start the lifecycle run and write its id in status: `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle`. The review judges it against run 52909128062 ("levels off" already fails there, 32.1).
   - Owner to-do (device check): `cp -a /home/pi/farm-data /tmp/winged && python3 main.py --persist --winged --data-dir /tmp/winged`.

## Live-save check

The block's one headless run on the Pi. A whole spring does not fit in 15 minutes (4 to 5 ms a tick with 73 workers), so it tests the dearest stretch, winged larvae and waiting ants together:

1. Copy `/home/pi/farm-data/antfarm/save.json` to `<scratch>/antfarm/save.json`. Never write to `/home/pi/farm-data`.
2. In the copy set `colony.t` to `693 * 864` (spring day 45 of year 3) and `colony.start_t` to `sim_time - colony.t`.
3. `SDL_VIDEODRIVER=dummy timeout 900 python3 main.py --persist --winged --ticks 150000 --speed 1000 --data-dir <scratch>` (about 17 colony days).
4. Write in decisions: workers, food (lowest and last), `food_in_d`, `food_use_d`, `laid`, hunger deaths, dead larvae, `winged`, `winged_out`, `winged_lost`. Expected: no new hunger deaths, at most 2 more dead larvae, `winged_lost` 0, store never under 0.5. If the time limit cuts it short, judge what is there. A miss is recorded for the review, not tuned.

## Time budget

One headless run, stopped at 15 minutes. No `tools/perf.py`: at most 24 more ants through code that already draws 100. No grow runs, no extra seeds. The CI lifecycle run is started, not waited for.

## Data model

Save format 1, additive, read with defaults:

- Brood item: `caste` ("queen" or "male"), absent for workers. Older code turns such a pupa into a worker.
- Colony: `winged` (list, []), `winged_year` (0), `winged_set` (0), `winged_t` (0.0), `winged_out` (0), `winged_lost` (0). `flight_year` stays.

All numbers provisional (overnight):

| Group | Values |
| --- | --- |
| Raising | `WINGED_ON` True, `WINGED_MIN_WORKERS` 50, `WINGED_FOOD` 1.5, `WINGED_SHARE` 0.22, `WINGED_MAX` 24, `WINGED_GAP_D` 2.0, `WINGED_CHECK_S` 60 |
| Brood | `WINGED_LARVA_D` queen 24, male 18; `WINGED_EATS` queen 3, male 1; pupa `PUPA_D` for both |
| Waiting | `WINGED_ROAM_P` 0.05 |
| Flight | `FLIGHT_LATE_D` 70 |
| Demo | `WINGED_DEMO` (3 queens, 5 males) |

With 73 workers: 16 winged ants, 6 queens and 10 males, chosen over 30 days.

## Effects on other areas

- Balance: up to 24 larvae a year do not become workers, and the winged ants eat. Seen in the live-save check and the CI run.
- Nurses carry winged pupae to the pupa rooms and the beetle may eat them, like any brood.
- Live farm: no flight in a year without winged brood. If it is updated after spring, the first flight comes a colony year later (up to 3.7 real days).
- Runner and autostart: none, but `main.py` gets `--winged`.
- Performance: small, in spring and summer only.

## Skills and rules

CLAUDE.md Workflow and Checks. Pygame 2.1.2 only, no new dependencies. `winged.py` may import `flight`, never the other way round. Choosing larvae draws no random number. Never remove from `col.winged` or `col.flyers` while looping over it. The farm's data never goes to GitHub, and `--winged` never runs on `/home/pi/farm-data`. No attribution in commits, no em dashes, push `dev` at the end, never `main`. A failing seeded test is fixed at its cause, not by another seed.

## Out of scope

- Queens that come back (block 3), several laying queens (block 4).

## Left out on purpose

- Workers crowding round the entrance on the flight day: a new task for many ants at once, better as its own small block if the owner wants it.
- A pale, soft look for a fresh winged ant and its climb out of the cocoon: needs new sprites, seen a few times a year.
- Extra rooms for them: they stay for about 50 days, the nest would stay too big.
- The pair shot that starts too late (review of block 1, minor): not touched here, waits for a camera block.
- A check for winged ants in `tools/lifecycle.py`: that colony may never have 50 workers in spring; the review reads `m_winged_out`.
- A queen-sized body for a starved winged queen: rare.

## Decisions

Owner (2026-12-25, 2026-12-26): a grown colony raises winged queens and males; one flight on a warm summer day; the look of the adults.

Provisional (overnight), in `docs/owner-review.md`:

- Brood look A: queens' larvae and cocoons clearly bigger, males' as the workers'.
- From 50 workers, about one winged ant for five workers, one in three a queen, chosen in spring only.
- No winged ants, no flight; made-up ones only with `--flight`.
- Those kept in by rain fly on another day of the same summer; those left in autumn are no longer fed and die.
- The queen may lay extra eggs to make up for the larvae used.
- Build: a pile may use the floor under the food store when its widest item no longer fits beside it.

## Next blocks

- Block 3: a few mated queens glide down, pull off their wings and walk into the nest as extra queens; saved, fed and tended, not laying yet.
- Block 4: the extra queens lay, brood and tenders split between them, and the colony ends with its last queen. Live-save check and CI lifecycle run.

## Next steps

No blocking findings. Next is block 3 (queens that come back).

```
/clear
```
```
/model opus
```
```
/plan-next 15
```

Unattended, in a terminal:

```
pwsh scripts/run-block.ps1 -Phase 15 -MaxBlocks 1 -OpusEffort medium
```

Detached, no questions:

```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase 15 -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-15.log 2>&1 &
```
