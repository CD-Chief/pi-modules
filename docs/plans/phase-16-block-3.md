# Phase 16 block 3: big prey, swarmed and carried home

## Why

- Goal (owner, 2026-12-30): bigger prey that fights back is swarmed, dies, and is taken apart and carried home piece by piece; also the more varied food.
- Evidence, live farm (74 to 92 workers, autumn of year 2): 2.1 to 2.4 food a colony day comes in, 0.5 to 0.64 is eaten, the store is full and the rest is lost (`food_over` 280). A prey of 16 loads is 0.32 food, about every 9 colony days: 0.035 a day, under 2 percent of the intake. The food balance hardly moves; what counts is what you see.
- Evidence, code: food items already give trails, carrying, feeding larvae, spoiling and saving. So a dead prey becomes a food item, and only the living prey is new. The world is one strip of ground, so searchers near the nest pass it by themselves.
- Behaviour: *Lasius niger* fetches nestmates with a scent trail when food is too much for one ant (general knowledge, not looked up). A finder that is alone therefore goes home laying trail and comes back.
- Alternative: use the spider's `attack` task and alarm puffs. Rejected: the alarm makes most ants run away in panic, and slots, nerve and flight belong to the spider.
- Risk: a prey nobody kills (the check in step 5 measures it); ants stuck in a new task (step 3 tests each way out); drawing cost of a moving body (only in view, 8 pictures a second, few segments).

## Goal

Now and then a caterpillar, a beetle grub or, after rain, an earthworm crosses the ground near the nest. Ants grab it, it throws some off, they fetch help, it dies, and it gets shorter as they carry it home.

## Done when

- A living prey comes, crawls, holds still while bitten, recovers when left alone, and digs itself in after its time, tested.
- Bitten by enough ants it dies and becomes one food item of its kind; every load reaches the store or is counted as spoiled; the food books balance.
- After the prey is dead or gone, no ant keeps the task `grip` or `report`; the same after a restart.
- Drawn as in the demo (`docs/design/phase-16-block-3.gif`, taking apart A), on bumpy ground too, both ways round, ants in front.
- `tools/hunts.py` on a copy of the live save, 2 hunts of each kind: at least 4 of 6 killed, at least 4 biters at once in one of them, at least 80 percent of a killed prey's loads taken within 900 sim s of its death, no worker lost to it.
- pyflakes clean, tests of each step pass, CI push run green, CI lifecycle run started.

## Steps

One commit each. Each step: `python3 -m pyflakes modules/antfarm main.py tests/<file>` (step 5 also `tools/hunts.py`) and `timeout 300 python3 -m pytest -q tests/<file>`.

1. **Food items with a length.** `config.py`, `food.py`, `state.py`, `tests/test_food.py` (`tests/test_migrate.py` for the field list).
   - `C.BIG_PREY` (table under Data model) stays apart from `FOOD_KINDS`, so `_kind`, spawns and taps never pick one and `col.rng` draws as before.
   - `FD.loads(kind)` reads either table; `take` returns "prey" for a big one.
   - `FD.span(it)` gives the first and last column: `(x, x)` for a normal item; for a big one what is left of the body, from the tail (`x - dir * half`) towards the head, `max(1, round((2 * half + 1) * left / loads))` columns, clipped to the world.
   - `reindex` and `_index_add` put an item under every column of its full length. `touching`: a big item counts when `x` is within `FOOD_TOUCH` of `span(it)` and `y` within `FOOD_TOUCH` of the row above the ground in column `x`. `take` calls `reindex` when a big item is used up. `drop` and `spawn` keep `FOOD_GAP` from the span.
   - `FD.lay_prey(col, kind, x, direction)`: a full item with `dir` and `t` 0, into the index; returns it.
   - The spawn cap in `step` leaves out big items.
   - Tests: a normal item behaves as before (existing tests untouched); touched at both ends and in the middle, on a slope; not where the body is already gone; emptied load by load, with nothing left in `food_at`; a save round trip with `dir`; the same `col.rng` state after spawns as without the new table.
2. **The living prey.** New `modules/antfarm/bigprey.py`, `tests/test_bigprey.py`; `config.py`, `colony.py`, `__init__.py`, `main.py`, `spider.py`, `tests/test_colony.py` (stats keys).
   - `BP.init(col)` beside every `SP.init` call: `quarry` None, `big_rng` (`random.Random(seed ^ BIG_MIX)`), `big_wait` from `BIG_FIRST_S`, `big_wet` 0.0, `big_demo` None, counts `big_n`, `big_kills`, `big_away`. Nothing is saved.
   - `Quarry` (slots): `kind, fx, x, y, dir, state, timer, life, foes, tried, sent, still, thrash, out, told`. `out` is 0 to 1: how much of the body is above ground.
   - `BP.step(col, dt)` right after `SP.step`. `big_wet` is `BIG_WET_S` while `col.wx["rain"] > 0` and counts down after. It comes when the nest is open, at least `BIG_MIN_WORKERS` workers (without "test"), not `indoors`, no `rain_plug`, no spider out, and `big_wait` has run out. Kind by weight; the worm counts only while `big_wet > 0`.
   - Place: `BIG_NEAR` cells from the entrance and inside `WK.forage_range`, the whole length outside every keep and inside the world, on walkable ground; 12 tries, else wait 60 s.
   - States: "rise" (`out` 0 to 1 over `BIG_DIG_S`), "crawl" (at its speed; turns round before a keep, the world's edge or the forage range), "fight" (stands), "leave" (`out` back to 0, then gone, `big_away` + 1, `big_wait` from `BIG_GAP_S`).
   - "leave" starts after `BIG_STAY_S` in all unless ants bite it, and at once when `indoors` or `rain_plug`.
   - `--hunt KIND` (caterpillar, grub or worm) in `main.py`, `settings["hunt"]`, `BP.demo(col, kind)` beside `SP.demo`: that kind comes at once, again and again, 5 s apart, needing only a living colony and a nest.
   - The review's open minor of block 2: in the `--spider` demo `_gone` may only end a visit in "run", "stop" or "flee".
   - Stats: `big_n`, `big_kills`, `big_away`, `biters` (now), also in the module's list.
   - Tests: each condition alone stops it; the worm only when wet; rise, crawl, turn and leave with large and small `dt`; it never enters a keep; `col.rng` is not drawn; the spider demo with prey past its end.
3. **The swarm.** `bigprey.py`, `workers.py`, `shelter.py`, `share.py`, `captions.py`, `__init__.py` (`_direct`: `a is col.quarry` is alive), `config.py`, `tests/test_bigprey.py`, `tests/test_shelter.py` only if recall needs it.
   - `BP.touch(a, col)`: called in `_run_forage` "search" and in `_run_trail` just before `FD.touching`, above ground, `carrying` None. True when the ant grabs on: state crawl or fight, `x` within the body plus 1 cell, fewer than `BIG_FOES` biters, and, unless it came by trail or has reported, one roll of `BIG_GRIP_P` per ant (`tried`). Then task "grip", `timer` `BIG_GRIP_S`, into `foes`, state "fight". Scouts on their way out pass by, as with food.
   - `BP.run_grip`, called from `workers.update` beside alarm: its place is `x + slot`, slots spread over the body from the ends inwards (`BIG_SLOTS`, shares of `half`). `walk_to` it at normal speed (None and not there: one `Ant.update`). There it faces the middle, bites (`life -= BIG_BITE * dt`) and flips its frame like a spider biter. It stops with `go_home` when its timer ends, it is hungry and can eat at home (`_hungry_out`), or the prey is gone or leaving.
   - The prey: `life` grows by `BIG_HEAL * dt` up to 1; `BIG_HOLD_S` after the last bite it crawls on. Every `BIG_THRASH_S`, with chance `BIG_THRASH_P`, it throws one biter off: that ant lands 4 to 9 cells outside the body on its side (on walkable ground outside the keep, else it stays) and pauses 1 s, then walks back.
   - Fetching help: a thrown ant, or one that has bitten for `BIG_ALONE_S` with fewer than `BIG_ENOUGH` biters, leaves as task "report" if it has not yet done so for this prey (`sent`) and none left in the last `BIG_REPORT_S`. `BP.run_report`: walk home over `chamber_field`, `trail_t` 0 at the start, `_lay_trail` on cells above ground; once below ground: `side` towards the prey, `far` 0, `timer` `SEARCH_S[1]`, task "out". From there the normal trail code brings it and others back.
   - Death at `life <= 0`: `FD.lay_prey` at its place, `big_kills` + 1, `quarry` None, `big_wait` from `BIG_GAP_S`. Its biters get task "search" with `timer` at least 60 and take a load by the normal touch. `col.version` + 1.
   - Camera: event "hunt" at the third biter (once), with the quarry as its ant; "felled" at its death, on the cell.
   - `shelter.recall`: grip and report go home. `share.step` leaves both out. The alarm may take a biter; `foes` keeps only living ants with task "grip".
   - Captions: "biting a caterpillar", "biting a beetle grub", "biting an earthworm" (from the quarry), "fetching help".
   - Tests: two ants alone do not kill it within 60 s, eight do; it recovers and moves on; thrown ants land outside the keep and come back; one report per ant and the pace between reports; the trail is there after a report; every way out of grip and report, including a spider's alarm, recall, death of the ant and of the prey; a colony saved with both tasks and restored has them going home or out; after a kill all loads reach the store with the books balanced (`food_in`, `food_over`).
4. **Drawing.** New `modules/antfarm/bigprey_look.py` (no pygame), `sprites.py`, `palette.py`, `render.py`, `config.py`, new `tests/test_bigprey_look.py`.
   - `parts` and `segment` from `docs/design/phase-16-block-3-sheet.py`, colours into `palette.BIG_PREY`. `parts(kind, t, state, left)` returns `(dx, lift, i)`, tail to head; `left` below 1 leaves out the head end. A living body uses `out` as `left`, so it digs in head first.
   - `SpriteBank.prey_part(kind, i, dead, light)`, cached for the current light level only (as `spider_body`). Facing west mirrors `dx`; the segments are the same both ways.
   - Each segment stands on the ground of its own column: `2 * surface[column]`, less the snow in winter for a dead one.
   - Dead: in `_build_blits`, in the food loop (so under the ants), in the view plus `FOOD_MARGIN`.
   - Living: `_quarry_step(rect)` beside `_spider_step`: outside the view plus a margin nothing is worked out; `t` in steps of 1/8 s real time; True when the picture's key changed. Drawn before `blit_list`, so the ants stand in front. It must not trigger `_build_blits` or `_compose_big`.
   - The world's dirty cells stay untouched: it is a sprite, not cells.
   - Tests: part counts for each `left`, from full to one load (at least one segment while a load is left); a mirrored body; feet on bumpy ground (no segment under it in crawl or dead); the picture changes while alive in view and not out of view; no `_build_blits` for a moving prey; a dead one gets shorter; draw in winter.
5. **Hunt check, docs, push.** New `tools/hunts.py`; `docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`, `docs/roadmap.md`, README (the tool and `--hunt`).
   - `python3 tools/hunts.py SAVE --kind KIND [--hunts 2] [--json PATH]`: restore as `tools/raids.py` does (seasons off, dry, the save never written; share `restore`), step 300 sim s so foragers are out, then per hunt set the kind and `big_wait` 0 with spiders held off (`spider_wait` large). Step until it is gone, or dead and used up, or 900 sim s after its death. One line each: killed or got away, sim s to the kill, most biters, thrown, reports, loads taken, mean and worst tick ms.
   - Copy `/home/pi/farm-data/antfarm/save.json` into the scratch folder, then run the three kinds as three processes at once in one call, after `free -m` (under 500 MB available: one after the other). Expected 2 to 4 minutes. Never write to `/home/pi/farm-data`.
   - Outside "Done when": change only `BIG_BITE`, `BIG_HEAL` or `BIG_THRASH_P`, once, run again, record both.
   - Screenshots into `.screenshots/phase-16-block-3/`: a crawl, a swarm, a half carried off body.
   - Push `dev`, wait once for the CI push run, then `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle` and write its run id in status.md. Do not wait. The review judges it: only "levels off" may fail, as before this block (open owner decision).
   - Owner to-do (device check): `cp -a /home/pi/farm-data /tmp/hunt && python3 main.py --persist --hunt caterpillar --data-dir /tmp/hunt`, after the first spring days, since all ants are indoors in winter.

## Time budget

One headless check on the Pi, `tools/hunts.py`, a second time only if a number changes, under 15 minutes in all. No `tools/perf.py`: the body is drawn only in view, and the tool prints the tick cost. No grow runs or extra seeds.

## Data model

Save format 1, additive: food kinds "caterpillar", "grub", "worm" in `foods`, with the key `dir` (1 or -1). Ant tasks `grip` and `report` can be in a save; without a prey, grip goes home and report walks on home and out. The living prey, its counts and its timers are not saved. Going back to older code while such a body lies outside would fail on the unknown kind: go back with a save that has none (it is gone after 3 colony days, about 43 minutes).

`BIG_PREY` (all numbers provisional; `half` in cells, speed in cells per sim s):

| Kind | loads | half | speed | weight |
| --- | --- | --- | --- | --- |
| caterpillar | 16 | 8 | 1.0 | 0.6 |
| grub | 12 | 5 | 0.4 | 0.4 |
| worm | 20 | 11 | 0.6 | 1.0, only when wet |

| Group | Values |
| --- | --- |
| Coming | `BIG_ON` True, `BIG_MIN_WORKERS` 25, `BIG_FIRST_S` (1800, 5400), `BIG_GAP_S` (5400, 10800), `BIG_NEAR` 30, `BIG_STAY_S` 1200, `BIG_DIG_S` 6, `BIG_WET_S` 3600, `BIG_MIX` 0xB169 |
| Fight | `BIG_FOES` 10, `BIG_GRIP_P` 0.7, `BIG_GRIP_S` 180, `BIG_BITE` 0.006 per ant and s, `BIG_HEAL` 0.012 per s, `BIG_HOLD_S` 45, `BIG_THRASH_S` 4, `BIG_THRASH_P` 0.5, `BIG_SLOTS` (1, -1, 0.6, -0.6, 0.2, -0.2, 0.8, -0.8, 0.4, -0.4) |
| Help | `BIG_ALONE_S` 3, `BIG_ENOUGH` 6, `BIG_REPORT_S` 6 |
| Camera | `CAM_EVENTS["hunt"]` (9.0, 90.0, 3), `CAM_EVENTS["felled"]` (7.0, 60.0, 3); neither cuts in |

## Effects on other areas

- Balance: about 2 percent more food coming in, and foragers busy with one prey for some minutes. Laying, growth and hunger rules do not change.
- Cleaners: each load leaves a husk inside, as an insect's does.
- Digging and mouths: they already keep clear of the middle column of a food item; soil may slide under the ends, and the body is drawn on top.
- Rain shelter: biters go home like foragers.
- Runner and autostart: none, but `main.py` gets `--hunt`.

## Skills and rules

CLAUDE.md Workflow and Checks. Pygame 2.1.2 only, no new dependencies. Prey decisions draw from `col.big_rng`, never from `col.rng` (walking ants use `col.rng` as always). Never remove from `col.workers` or `col.foods` while looping over it. No attribution in commits, no em dashes, push `dev` at the end, never `main`. A failing seeded test is fixed at its cause, not by another seed.

## Out of scope

- The ground beetle digging in, and brood carried deeper (block 4). Water and flooding (phase 17).

## Left out on purpose

- Ants killed by prey: it throws them off; the spider already costs lives.
- Killing and eating the spider: it is driven off, and a dead one would need its own body and balance. Open for the owner.
- Several ants dragging one piece: pieces are ant sized, as the owner asked.
- Different food values (protein, sugar): the store is one number.
- Tapping to drop a big prey: a tap keeps to seeds, insects and honeydew.
- A line on the end card: the loads already count in "Food brought in".

## Decisions

Owner (2026-12-30): bigger prey that fights back, swarmed, killed, taken apart and carried home piece by piece.

Provisional (overnight), in `docs/owner-review.md`:

- All three animals; the worm only after rain.
- Taking apart A: the body gets shorter from the head end (demo `docs/design/phase-16-block-3.gif`).
- One prey every 1.5 to 3 hours, from 25 workers, none in winter.
- It throws ants off and never kills one.
- The spider still cannot be killed.
- Build: `BIG_NEAR` is the closest a new prey comes to the entrance.
- Fix 1: no prey behind an open mouth; with mouths close on both sides it comes closer than `BIG_NEAR`.
- Build: the hunt check's 80 percent loads rule fails in 3 of 6 (all 6 killed); constants unchanged.

## Next blocks

4 the ground beetle digging in, with brood carried deeper.

## Next steps

Block done (review round 2: no blocking findings). Next: plan phase 16 block 4, the ground beetle digging in.

```
/clear
```
```
/model opus
```
```
/plan-next phase 16
```

Or in the terminal:

```
pwsh scripts/run-block.ps1 -Phase "phase 16" -MaxBlocks 1 -OpusEffort medium
```

Detached (no questions):

```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 16" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-16-block-4.log 2>&1 &
```
