# Phase 16 block 4: a ground beetle digs in, the brood goes deeper

## Why

- Goal (roadmap phase 16): the second attacker behaves differently from the spider. It comes through the ground, so the fight is inside the nest, and the nurses carry the brood deeper.
- Evidence, prototype on a copy of the live save (73 workers, 7 rooms) and on `tests/data/save-400x240.json.gz`: a burrow that may touch nothing but its target room fits nowhere in the live nest (0 of 1400 tries). A straight burrow that ends in the first room it meets, and may cut through old tunnels, works in 24 percent of 600 random tries on the live save and 8 percent on the test save, the ones looked at 13 to 79 cells long, about 5 ms a try on the Pi.
- Evidence, live save: all 25 larvae lie in the queen's room (floor 61 rows down); one deeper room (72 rows) is 44 steps away, so eight carriers can move them in about 1 to 2 minutes.
- Evidence, code: packing an old side passage (`fill_target`, `_run_pack`) already closes a tunnel cell by cell, and plants hide over a missing grass cell and return when it is grass again. Larvae and eggs off the home pile are already carried home (`_take_brood`), so the way back needs no new code.
- Alternative: the beetle comes in by the entrance and widens the shaft. Rejected: shaft, plug and keep are fixed records that the storm plug depends on.
- Risks: a hole that never closes (step 1 has a deadline that needs no ants); brood lost between piles (step 4 tests the count); a field search costs about 21 ms on the Pi and every dug cell makes the fields stale, so the beetle digs in bites, not cell by cell (step 6 measures it).

## Goal

A few times a year a large beetle walks up, digs a slanting burrow into a room, eats some brood and perhaps an ant, is bitten until it backs out the way it came, and the ants pack the burrow.

## Done when

- The visit runs walk, dig, in, flee and ends, tested; never into the queen's room, the store, the shaft or an exit; at most `BEETLE_KILLS_MAX` ants and `BEETLE_BROOD_MAX` brood a visit, all counted.
- A burrow is always closed in the end, by ants or by itself, also in winter, after a restart and with no ants left; its grass cells are grass again and no ant is shut in.
- While it digs or is inside, brood near it goes to a deeper room; no brood item is lost or doubled; afterwards eggs and larvae go home again.
- No ant keeps `rescue` or `attack` after it has gone, nor after a restart.
- Drawn as look A of `docs/design/phase-16-block-4.gif`, nose first in the burrow, both ways round, never upside down.
- `tools/digins.py` on a copy of the live save, 4 visits: at least 2 reach a room, at least one with ants biting and one with brood carried, the queen unharmed, every burrow closed within `BURROW_OPEN_S` plus 600 sim s.
- pyflakes clean, tests of each step pass, CI push run green, CI lifecycle run started.

## Steps

One commit each. Each step: `python3 -m pyflakes modules/antfarm main.py tests/<file>` (step 6 also `tools/digins.py`) and `timeout 300 python3 -m pytest -q tests/<file>`.

1. **The burrow.** New `modules/antfarm/burrow.py`, `tests/test_burrow.py`; `nest.py`, `colony.py`, `roles.py`, `workers.py`, `config.py`.
   - `trace(col, x0, angle, d)`: a disc of radius `BURROW_R` moves in steps of one cell from the surface of column `x0`, `d`-ward and down. Returns None or `{"points", "cells", "room"}`. None when: a keep column or spoil above `nest.ground` within 8 columns of `x0`; the disc touches stone, the shaft, an exit, the plug, a growing room, the home room (or `nest.home_to`) or the pantry; the world's edge or the clay row; longer than `BURROW_LEN`. It ends at the first finished room (0 is the founding chamber) with at least 18 open columns; a narrower one gives None. Side passages and room tunnels may be cut.
   - `points` goes on inside the room: from the break-in straight on to 3 rows above the floor, then along the floor to 4 columns before the far end (at most one row up or down a column). `cells` are the solid cells the disc covers over the whole line, in order from the surface, at or below the surface row only.
   - `find(col, rng)`: one random try (`x0` within `BURROW_NEAR` of the entrance, `angle` from `BURROW_ANGLE`, either way).
   - The record goes into `nest.spurs`: `{"cells": room end first, "room", "done": True, "fill": False, "beetle": True, "keep": (first, last mouth column, one spare each side), "t": 0.0}`. `Nest.burrow()` returns it or None; `Nest.in_keep` counts its `keep`. `spur_due` does not count it; `exit_due` is False while it is there.
   - Closing: `fill_target` takes a burrow with `fill` before any other passage, leaves out the keep and protected-cell checks for it (its cells are only what the beetle dug) and keeps the rule for ants and items. `_start_dig` offers it before `faces`; `decide` gives `BURROW_STIM` while it is filling; after a packed cell `fill_wait` is `BURROW_GAP_S`. A cell on the row `nest.ground[x]` is packed as GRASS, all others as SPOIL.
   - `burrow.step(col, dt)`, called beside the other steps: once `fill` is on, `t` counts. After `BURROW_OPEN_S` one cell falls in every 0.5 s by itself, whatever the season or rain, items ignored (`col.lift` moves them up); after another 300 s ants are ignored too.
   - Tests: a hand made nest with a valid line; each reason for None; the room it ends in; keep columns; closing by ants, by time in winter, with no workers, with an item and with an ant in it (the ant ends on the surface); grass is back and `burrow()` is None; other side passages fill as before.
2. **The visit.** New `modules/antfarm/intruder.py`, `tests/test_intruder.py`; `config.py`, `colony.py`, `state.py`, `__init__.py`, `main.py`, `spider.py`, `bigprey.py`, `tests/test_colony.py` (stats keys).
   - `IN.init(col)` beside every `BP.init`: `intruder` None, `beetle_rng` (`random.Random(seed ^ BEETLE_MIX)`), `beetle_wait` from `BEETLE_FIRST_S`, `beetle_demo` False, counts `beetles`, `beetle_ate`, `rescued`. Not saved. In `colony_from_dict` a burrow in the save gets `fill` True, since its beetle is gone.
   - `Intruder` (slots): `s, x, y, dir, state, timer, track, room, foes, nerve, strike, kills, ate, meal_t, tried, told, dug, params`. `s` is where its head is on one line: negative on the grass (column `x0 + d * s`), then `points`. `point(s)` as `Track` in the demo script; `pose()` gives middle and angle from `point(s)` and `point(s - BEETLE_LEN)`; `x, y` is the middle's cell.
   - `IN.step(col, dt)` after `BP.step`. It comes when `BEETLE_ON`, the nest is open, `BEETLE_MIN_WORKERS` workers (without "test"), not `indoors`, no `rain_plug`, no spider, no quarry, no burrow, `beetle_wait` run out. Then one `find` a sim second, at most `BEETLE_TRIES`, else wait `BEETLE_RETRY_S`. `SP.allowed` and `BP.allowed` need `col.intruder is None` (not in their demos).
   - walk: from past the world's edge on the side away from `d`, at `BEETLE_SPEED`; `CR.avoid` as for the spider. At the digging place it calls `trace` again with the same numbers; None: flee.
   - dig: every `BEETLE_BITE_S` the head moves `BEETLE_BITE_S * BEETLE_DIG` cells (divided by `world.dig_mult` there) and the cells up to it are dug; the first `BURROW_HEAP` of them come out as grains beside the keep (`spawn_grain`), the rest is pressed into the walls. If a cell can no longer be dug or belongs to something `trace` forbids: flee.
   - in: to and fro along the floor part of the line at `BEETLE_CRAWL`; ends after `BEETLE_STAY_S`.
   - flee: `dir` turns, back along the same line at `BEETLE_FLEE_SPEED`, out over the grass to the edge. `indoors` or `rain_plug` in dig or in also starts it. When the tail is out of the ground (`s` below 0) the burrow gets `fill` True. Gone: `beetle_wait` from `BEETLE_GAP_S`.
   - `--beetle` in `main.py`, `settings["beetle"]`, `IN.demo(col)`: comes at once, again and again, needing only a living colony, an open nest and no burrow.
   - Camera: `"beetle"` when it starts to dig, `"breakin"` when it reaches the room, both with the intruder as their ant (`_direct`: `a is col.intruder` is alive).
   - Stats: `beetles`, `beetle` (0 or 1), `burrow` (0 or 1), `beetle_ate`, `rescued`, also in the module's list.
   - Tests: each condition alone stops it; the states with small and large `dt`; the line in, back and out both ways; a changed nest makes it give up; `col.rng` is not drawn by the visit itself; a save in the middle restores with the burrow filling.
3. **Defence and losses.** `intruder.py`, `alarm.py`, `colony.py`, `state.py`, `render.py` (end card), `captions.py`, `__init__.py`, `tests/test_intruder.py`.
   - Reaching the room puffs at its head with strength 1.0, and again every 10 s while inside. In `alarm.py` the opponent is `col.spider`, else `col.intruder` in state in or flee; with a beetle inside, `ALARM_DEPTH` does not count.
   - `attack` against a beetle (`timer` `BEETLE_FIGHT_S`): not yet in its room: `seek` over `room_field(col, room)`; there: `walk_to` its slot (`ATTACK_SLOTS`) on the floor of that column (the nearest floor column when there is none), face it, bite: `nerve -= BEETLE_BITE_NERVE * dt`. No nav field on the beetle itself, it moves. `nerve` 0: flee. Attackers go home as soon as it is out of the room.
   - It strikes every `BEETLE_STRIKE_S` with chance `BEETLE_STRIKE_P` at a biting ant: `col.kill(a, "beetle")`, counted in `deaths_beetle` (saved, `d.get(..., 0)`; in `stats`, `summary` and the module's list; end card line "Killed by a beetle" after the spider's, only above 0).
   - Every `BEETLE_EAT_S` inside it eats one brood item whose pile is that room: it leaves `col.brood`, counts in `dead_eggs`, `dead_larvae` or `dead_pupae` and in `beetle_ate`; `brood_rev` + 1.
   - Captions: "attacking the beetle" or "attacking the spider", by the opponent.
   - Tests: ants two rooms away come, bite and drive it out; caps on kills and brood; the queen and carried brood are never taken; every way out of `attack`; the spider's tests unchanged; a round trip of `deaths_beetle` and a save without it.
4. **Brood deeper.** `intruder.py`, `workers.py`, `shelter.py`, `share.py`, `captions.py`, `tests/test_intruder.py`.
   - `IN.danger(col)`: a beetle in dig or in. `IN.refuge(col)`: the deepest finished room, not the pantry and not the beetle's room, whose floor lies at least 6 rows below the floor of the beetle's room; None: nobody carries. The brood limit per pile (`PILE_CAP`) does not count here.
   - Threatened: brood whose pile is not the refuge, is less deep than it, and has its floor at most `BEETLE_FEAR` rows below the floor of the beetle's room (above it always counts). The beetle's room goes first, then the others by depth, the shallowest first.
   - Every second in danger, up to `BEETLE_CARRIERS` ants in all get the task `rescue` (`target` = (pile, refuge)): role nurse or idle, not `emerge`, `share_t`, `held`, `carrying`, `climb`, nor in alarm, attack, plug or unplug; the nearest to the pile first.
   - `IN.run_rescue`, called from `workers.update` beside grip: walk to `pile_field(pile)`, take one item there (nothing left or no danger: `go_home`), then `held`, `carrying` "brood", role "nurse", `target` (refuge, -1), task "move": from there the existing code sets it down. `rescued` + 1 when taken.
   - While in danger `_take_brood` and `_take_pupa` return False, so nobody carries brood back. Later eggs and larvae go home by the existing rule; pupae stay where they are.
   - `share.step` leaves `rescue` out; `recall` sends it home. Caption "carrying the brood deeper" also while an ant moves brood in danger.
   - Tests: the refuge and the order; no refuge in a nest with one room; the sum of brood on piles, held and eaten stays the same through a whole visit; a carrier that dies puts its item back (existing `kill`); a restart with both tasks; eggs and larvae are home again later.
5. **Drawing.** `sprites.py`, `palette.py`, `render.py`, `config.py`, new `tests/test_intruder_look.py`.
   - `BEETLE_TEXT` from look A of `docs/design/phase-16-block-4-sheet.py`, colours in `palette.INTRUDER`, the legs in two frames as `beetle()` there. `SpriteBank.intruder(light, left, step, tilt)`, tilt in steps of 15 degrees, cached for the current light only.
   - `_intruder_step(rect)` beside `_quarry_step`: outside the view plus a margin nothing is worked out; the leg frame changes with the way walked, slower while it bites or eats; True when the picture's key changed. It moves on smoothly in real time between two bites while digging. Drawn before `blit_list`, so the ants stand in front. It must not trigger `_build_blits` or `_compose_big`; the dug cells redraw as any dug cell.
   - Going out it is mirrored, so it walks nose first with its legs down.
   - Tests: size and mirror; the tilt in a burrow each way, in and out; no blits out of view; the key changes when it moves; no `_build_blits` for a moving beetle.
6. **Check, docs, push.** New `tools/digins.py`; `docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`, `docs/roadmap.md`, README (the tool and `--beetle`).
   - `python3 tools/digins.py SAVE [--visits 2] [--seed N] [--json PATH]`: `restore` from `tools/raids.py`, `beetle_rng` from the seed, spiders and prey held off, 60 sim s to warm up, then per visit `beetle_wait` 0 and step until the beetle is gone and the burrow closed. One line each: reached a room or gave up, length, most biters, ants lost, brood eaten, brood carried, queen's reserve and phase, sim s until closed and by whom, mean and worst tick ms while digging and otherwise.
   - Copy `/home/pi/farm-data/antfarm/save.json` into the scratch folder; two processes at once, `--seed 1` and `--seed 2`, 2 visits each, after `free -m` (under 500 MB available: one after the other). Expected 3 to 5 minutes. Never write to `/home/pi/farm-data`.
   - Outside "Done when": change only `BEETLE_BITE_NERVE`, `BEETLE_STAY_S` or `BURROW_GAP_S`, once, run again, record both.
   - Screenshots into `.screenshots/phase-16-block-4/`: digging, the fight in the room, packing.
   - Push `dev`, wait once for the CI push run, then `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle` and write its run id in status.md. Do not wait. The review judges it: only "levels off" may fail (open owner decision).
   - Owner to-do (device check): `cp -a /home/pi/farm-data /tmp/dig && python3 main.py --persist --beetle --data-dir /tmp/dig`, after the first spring days, since all ants are indoors in winter.

## Time budget

One check on the Pi, `tools/digins.py` as two short processes at once, a second time only if a number changes, under 15 minutes in all. No `tools/perf.py`: the body is drawn only in view and the tool prints the tick cost. No grow runs or extra seeds.

## Data model

Save format 1, additive: `nest["spurs"]` may hold a burrow (keys `beetle`, `fill`, `keep`, `t` beside `cells`, `room`, `done`), `deaths_beetle` in the colony, ant task `rescue`. The beetle, its counts and timers are not saved. Older code reads a burrow as a side passage and packs it, at its own slow pace and without grass.

All numbers provisional (overnight):

| Group | Values |
| --- | --- |
| Burrow | `BURROW_R` 3, `BURROW_LEN` (12, 80), `BURROW_NEAR` (12, 110), `BURROW_ANGLE` (35, 70) degrees, `BURROW_HEAP` 14, `BURROW_GAP_S` 6, `BURROW_STIM` 0.6, `BURROW_OPEN_S` 3600 |
| Coming | `BEETLE_ON` True, `BEETLE_MIN_WORKERS` 50, `BEETLE_FIRST_S` (10800, 25200), `BEETLE_GAP_S` (43200, 86400), `BEETLE_TRIES` 40, `BEETLE_RETRY_S` 1800, `BEETLE_MIX` 0xBEE7 |
| Moving | `BEETLE_LEN` 15 cells, `BEETLE_SPEED` 9, `BEETLE_DIG` 1.0, `BEETLE_BITE_S` 1.5, `BEETLE_CRAWL` 3, `BEETLE_FLEE_SPEED` 12 |
| Inside | `BEETLE_STAY_S` 90, `BEETLE_KILLS_MAX` 1, `BEETLE_BROOD_MAX` 3, `BEETLE_EAT_S` 15, `BEETLE_STRIKE_S` 8, `BEETLE_STRIKE_P` 0.25, `BEETLE_BITE_NERVE` 0.01 per ant and s, `BEETLE_FIGHT_S` 60 |
| Brood | `BEETLE_FEAR` 40 rows, `BEETLE_CARRIERS` 8 |
| Camera | `CAM_EVENTS["beetle"]` (9.0, 90.0, 3), `CAM_EVENTS["breakin"]` (12.0, 60.0, 3), which also cuts in (`CAM_PREEMPT`) |

## Effects on other areas

- Balance: about 3 to 5 visits a colony year outside winter, each at most 1 ant and 3 brood. The spider takes 10 to 20 ants a year.
- Digging: packing the burrow comes before new rooms for some minutes. New exits wait while a burrow is open.
- Surface: a small heap of soil stays and washes away like any spoil. Plants over the hole hide and come back.
- Rain: the storm plug does not close a burrow. Ants stay in anyway, and it closes by its deadline.
- Runner and autostart: none, but `main.py` gets `--beetle`.

## Skills and rules

CLAUDE.md Workflow and Checks. Pygame 2.1.2 only, no new dependencies. The beetle's decisions draw from `col.beetle_rng`, never from `col.rng` (ants use `col.rng` as always; alarm reactions stay on `spider_rng`). Never remove from `col.workers`, `col.brood` or `nest.spurs` while looping over it. World cells change only through `dig` and `set_cell`. No attribution in commits, no em dashes, push `dev` at the end, never `main`. A failing seeded test is fixed at its cause, not by another seed.

## Out of scope

- Water in the burrow or the nest (phase 17). A burrower that is no threat and tunnels the ants take over (phase 18).

## Left out on purpose

- Killing and eating the beetle: like the spider it is driven off; a dead one needs its own body and balance.
- The beetle in the queen's room: losing her ends the colony, too much for chance.
- The beetle walking on through the ants' tunnels: they are 4 cells wide, it is 7 high; it would tear up the nest.
- Ants using the burrow as a new entrance: exits have their own rules for mouth, plug and spoil.
- The queen moving away: she stays; the beetle never enters her room.
- Larger workers for defence: decided in block 2 (none).

## Decisions

Owner (2026-12-25, 2026-12-30): a ground beetle that digs in; threats only from a certain size; nurses carry brood deeper.

Provisional (overnight), in `docs/owner-review.md`:

- Look A, a stout ground beetle with a violet edge (demo `docs/design/phase-16-block-4.gif`).
- It digs its own burrow into the first room it meets, never the queen's room or the store.
- One visit every 12 to 24 sim hours, from 50 workers, none in winter; at most 1 ant and 3 brood.
- It is driven off, not killed.
- The burrow is packed by the ants and closes by itself after an hour at the latest.

Build (2026-12-31), provisional (overnight): an ant within 2 columns of its place beside the beetle bites (`SLOT_SLACK`).

## Next blocks

None in phase 16. Then phase 15 (winged ants).

## Next steps

No blocking findings. Phase 16 is done; next is phase 15 (winged ants).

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
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 15" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-15.log 2>&1 &
```

Merging `dev` into `main` is for the owner (it takes phases 10 to 14 and 16 along):

```
git checkout main && git pull && git merge --no-ff dev -m "Merge dev into main" && git push origin main && git checkout dev
```
