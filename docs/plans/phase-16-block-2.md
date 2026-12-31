# Phase 16 block 2: the spider hunts, alarm and defence

## Why

- Goal: rare raids with a visible story: the spider stalks an ant, leaps and eats it; the alarm spreads and fades; some ants run wildly, others rush at the spider until it flees; the dead are carried to the midden (roadmap phase 16).
- Evidence, live farm: 74 workers, 40 or more since summer day 35 of its first full year; about 85 deaths of old age in that year. With block 1's gap (1 to 2.5 sim h, about 43 visits a year outside winter) one loss a visit would add half as many deaths again. So the gap goes up to 5 to 10 sim h, about 10 visits a year, and a visit costs at most 2 ants.
- Evidence, literature (two searches, 2026-12-31): *Lasius niger* answers its alarm scent (undecane) with aggression; in the related *L. alienus* workers scatter and run erratically. In one arena test wolf spiders almost never attacked *L. niger*. Hunting ants is therefore a liberty for the display, and catches stay rare. No source was found for older workers being braver: an assumption.
- Alternative for the alarm: a second scent grid like `Trails`. Rejected: that grid is bound to the ground above the surface and to the trail constants; a short list of growing, fading puffs costs almost nothing.
- Risk: too many losses (caps, step 6 measures them); a leg stretched by the leap or the turn (prototype `docs/design/phase-16-block-2-sheet.py`: at most 1.03 times its length); ants left in a raid task after a restart (step 2 handles it).

## Goal

A spider visit can become a raid: at most 3 leaps and 2 dead ants, an alarm that calms down within a minute after the spider has gone, and a spider that is driven off when enough ants bite it. It never dies in this block (a spider as food belongs to block 3).

## Done when

- The states run, stop, stalk, leap, eat and flee work as in step 1 and 3, tested; never more than `SPIDER_KILLS_MAX` deaths a visit, all counted in `deaths_spider`.
- An alarm puff makes ants near it react once each; without new puffs the list is empty within 90 sim s; no ant keeps the task `alarm` or `attack` after that, nor after a restart.
- A body left by the spider near the nest is carried off by a cleaner and dropped again.
- The drawn leap and turn keep every leg within 1.15 times thigh plus shin.
- `tools/raids.py` on a copy of the live save, 8 raids: at most 2 dead each, 0.3 to 1.5 on average, at least one raid with defenders biting, the alarm over within 60 sim s after the spider left.
- pyflakes clean, tests of each step pass, CI push run green, CI lifecycle run started.

## Steps

One commit each. Each step: `python3 -m pyflakes modules/antfarm tools/raids.py tests/<file>` (leave out what does not exist yet) and `timeout 300 python3 -m pytest -q tests/<file>`.

1. **Hunting.** `spider.py`, `config.py`, `colony.py`, `state.py`, `__init__.py`, `tests/test_spider.py` (and the stats key list in `tests/test_colony.py`, the field list in `tests/test_migrate.py` if it asks for it).
   - `Spider` gets slots `way` (the way it leaves; `dir` is now only where it faces), `prey`, `leaps`, `kills`, `look` (sim s until it looks for prey again), `start`, `to`, `frac` (leap), `meal` (None or `{"small": bool}`), `nerve` 1.0, `foes` (list of ants, step 3). `_gone` uses `way`; the demo also ends `DEMO_AHEAD` cells left of the entrance when `way` is -1.
   - run and stop: as today, moving along `way`. When `look` has run out, every `SPIDER_LOOK_S`: the nearest ant it may take within `SPIDER_SEE` cells on either side becomes `prey`, state "stalk". May be taken: role not "test", above ground, `climb` 0, `emerge` 0, row within 6 of the spider's, not in `tried_prey`. Not after `SPIDER_LEAPS_MAX` leaps or `SPIDER_KILLS_MAX` kills, nor while indoors (`seasons.indoors`) or `rain_plug`, except in the demo.
   - stalk: faces the prey and moves `SPIDER_STALK_SPEED`. Gives up after `SPIDER_STALK_S`, or when the prey is dead (`not in col.workers`), below ground or climbing. Within `SPIDER_LEAP` cells: state "leap", `start` = `fx`, `to` = the prey's column minus 5 cells on its own side.
   - leap: `frac` grows by `dt / SPIDER_LEAP_S`, `fx` between `start` and `to`; it ends exactly at `to` whatever the size of `dt`. On landing, if the prey still lives above ground within 8 cells and `spider_rng.random() < SPIDER_CATCH_P`: `col.kill(prey, "spider", body=False)`, `meal` set, state "eat" for `SPIDER_EAT_S`. Otherwise a miss: the prey goes into the visit's `tried_prey` set, state "stop", `look` from `SPIDER_REST_S`.
   - eat: stands. At the end it drops the body in front of it (`drop_meal(col, s)`, `add_refuse("body", ..., True, dir, small)`), state "run", `look` from `SPIDER_REST_S`.
   - `CR.avoid` only in run and stop, and never for `prey`.
   - `Colony.kill(a, cause, body=True)`: cause "spider" counts `deaths_spider`; `body=False` leaves out only the last line (the ant's own body). `deaths_spider` in `stats()`, `summary()`, the save (`d.get("deaths_spider", 0)`) and the module's stats list.
   - Tests: each state change with a placed ant (set `fx`, `dir`, `look`); a catch and a miss with a stubbed `spider_rng`; the prey dying during the stalk; the caps; one large `dt` lands at `to`; a visit with nobody outside is block 1's crossing; food books balance when a honeydew carrier is taken; a round trip of `deaths_spider` and a save without it.
2. **Alarm.** New `modules/antfarm/alarm.py`, `tests/test_alarm.py`; `colony.py`, `workers.py`, `shelter.py`, `share.py`, `captions.py`, `spider.py`, `state.py`.
   - `init(col)` beside both `SP.init` calls: `col.alarms = []` (puffs `[x, y, age, strength]`), `col.alarmed = set()` (ids that have reacted), `col.alarm_acc = 0.0`, `col.alarms_n = 0`.
   - `puff(col, x, y, strength)`: skipped when a puff younger than 5 s lies within `ALARM_APART` cells; at most `ALARM_MAX`, the weakest goes. `level(col, x, y)` is the highest over the puffs of `strength * 0.5 ** (age / ALARM_HALF_S) * max(0, 1 - d / r)` with `r = min(ALARM_R, ALARM_R0 + ALARM_GROW * age)`.
   - `step(col, dt)` right after `SP.step`: age the puffs, drop those under `ALARM_FLOOR`; with none left clear `alarmed` and return. Every `ALARM_CHECK_S`, each worker that can react and is not in `alarmed` reacts when `level >= ALARM_SENSE`. Can react: role not "test", `emerge` 0, `share_t` 0, `held` None, `carrying` None, `climb` 0, task not plug, unplug, alarm or attack, above ground or at most `ALARM_DEPTH` rows under the surface, not `indoors(col)`, no `rain_plug`. Draws come from `col.spider_rng`.
   - Reacting: into `alarmed`, `target` and `stand` None, `pause` 0, a puff at `ALARM_RELAY` times the level it sensed (always weaker, so it dies out), task "alarm", `timer` from `ALARM_RUN_S`.
   - `run(a, dt, col)`, called from `workers.update` beside plug and unplug: task "alarm" is `Ant.update(a, dt * ALARM_PACE, ...)` with a new heading (1 to 3 eighths left or right) with chance `dt / ALARM_TURN_S`; at the end of the timer `go_home`.
   - The spider puffs 1.0 at a catch and 0.6 at a miss.
   - Food carriers do not react: they are on their way in already.
   - `shelter.recall`: ants of any role above ground in "alarm" or "attack" go home. `share.step` leaves both tasks out. Captions: "running in alarm", "attacking the spider".
   - Tests: level against distance and age; a puff ends; relays end within 90 s with 30 ants in one place; each condition alone stops a reaction; each ant reacts once; it ends in `go_home`; a colony saved with an ant in "alarm" or "attack" and restored has it going home within its timer; no draw when there are no puffs.
3. **Defence.** `alarm.py`, `spider.py`, `config.py`, `tests/test_alarm.py`, `tests/test_spider.py`.
   - While a spider is out and not in "flee", an ant that reacts attacks instead with chance `ATTACK_P_OLD` (age in days at least `DIG_AGE_D`) or `ATTACK_P`, at most `ATTACK_MAX` in `s.foes`; task "attack", `timer` `ATTACK_S`.
   - Its place is `s.x + ATTACK_SLOTS[index in s.foes]`. Below ground or in the keep's shaft it leaves by `WK.out_field(col)`; above ground `walk_to` its place at `speed * ALARM_PACE` (None and not there yet: one `Ant.update`). At its place it faces the spider; within `BITE_REACH` columns and 4 rows it bites: `nerve` falls by `BITE_NERVE * dt`, and `frame` flips every 0.3 s or so. The outer four slots are out of reach: those ants wait.
   - It stops (out of `foes`, `go_home`) at the end of its timer, without a spider, when the spider flees and is more than 20 cells away, and when it dies.
   - `nerve <= 0`, in any state but leap: `drop_meal`, `way` away from the entrance (the demo too), state "flee": `SPIDER_TURN_S` standing with the new `dir`, then `SPIDER_FLEE_SPEED` until gone. No hunting while fleeing. `nerve` does not recover.
   - Striking back: every `SPIDER_STRIKE_S` with a biter in reach, chance `SPIDER_STRIKE_P`, only under `SPIDER_KILLS_MAX`: `col.kill(foe, "spider")`, its body lies there.
   - Stats: `raids` (visits with a leap), `routs` (spiders driven off), `defenders` (now), `alarms_n`.
   - Tests: enough biters make it flee and drop the meal; one alone does not within 20 s; the slots spread them; the cap on foes and on kills holds together with catches; no ant stays in `foes` after its task changed (recall) or it died; a fleeing spider leaves on the side away from the nest.
4. **Bodies to the midden.** `roles.py`, `workers.py`, `shelter.py`, `spider.py`, `colony.py`, `tests/test_refuse.py`.
   - A body from the spider within `forage_range` of the entrance and outside every keep is marked `"fallen": True` (with `dumped` True, so it fades as today if nobody comes).
   - `refuse_inside` also returns fallen items while nobody has to stay in (not `indoors`, no `rain_plug`). `refuse_field`'s key gets that condition too, since `refuse_rev` does not change with the weather.
   - The cleaner's `out` task turns into `dump` at once outside; the item it drops has no mark, so it is carried once. `_drop_refuse` needs `DUMP_NEAR_P` not to count the spot it came from: for a body picked up above ground start `dump` with `timer` -10 and let nothing drop while `timer` is under 0.
   - `recall`: a cleaner in "fetch" above ground goes home.
   - Tests: fetched and dropped at another place without the mark; not fetched in winter, shelter or plug; a body far out stays and decays; refuse inside works as before.
5. **Drawing.** `gait.py`, `render.py`, `sprites.py` only if needed, `config.py`, `__init__.py`, `tests/test_gait.py`.
   - `Gait.leap(x, direction, frac)` from the prototype (`Leaper.leap`): the feet go with the body in an arc of `GAIT_LEAP_PX`; at `frac` 1 every foot is on firm ground.
   - `_spider_step`: in state "leap" use `2 * fx` itself and `s.frac`; at the first call after it `leap(x, dir, 1.0)` once, so no foot stays in the air. The change key also holds whether there is a meal.
   - `_draw_spider`: with a meal, the fresh body sprite (`bank.body_fresh`) in its jaws, between body and near legs, facing as the spider.
   - End card: a row "Killed by a spider" when `deaths_spider` is over 0 (old summaries have no such key).
   - Camera: `CAM_EVENTS["raid"] = (11.0, 60.0, 3)`, also in `CAM_PREEMPT`, sent once per visit at the first leap with the spider as its ant.
   - Tests: a leap over flat ground, a mound and a 24 px hole, and a turn followed by a flight at `SPIDER_FLEE_SPEED`: legs within 1.15, all feet on firm ground after landing; the leap skipped by a fast clock still lands; a meal changes the picture and draws without `_build_blits`.
6. **Raid check, docs, push.** New `tools/raids.py`; `docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`, `docs/roadmap.md`, README where it lists the tools.
   - `python3 tools/raids.py SAVE [--raids 8] [--json PATH]`: restores the save as `tools/perf.py` does, without writing to it. It sets `C.SEASONS_ON = False` and dry weather (the live farm is in winter, when no spider comes), and for each raid sets `spider_wait` to 0 and steps the module until the spider is gone and the alarm is over, at most 600 sim s. Per raid one line: leaps, kills, foes at most, fled or crossed, sim s of alarm after it left, mean and worst tick ms. Seeds: the save's own stream goes on, so the raids differ.
   - Copy `/home/pi/farm-data/antfarm/save.json` into the scratch folder and run it once there. Expected 1 to 3 minutes. Never write to `/home/pi/farm-data`.
   - Out of the range in "Done when": change only `SPIDER_CATCH_P`, `BITE_NERVE` or `ATTACK_P*`, once, run again, record both.
   - Screenshots into `.screenshots/phase-16-block-2/`: leap, meal with defenders, flight.
   - Push `dev`, wait once for the CI push run, then `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle` and write its run id in status.md. Do not wait. The review judges it: only "levels off" may fail, as before this block (open owner decision).
   - Owner to-do: `python3 main.py --new-world` has too few ants, so the device check is a copy: `cp -a /home/pi/farm-data /tmp/raid && python3 main.py --persist --spider --data-dir /tmp/raid`. In winter all ants are indoors, so do it after the first spring days. Warn there: `--spider` now costs ants, never use it with `/home/pi/farm-data`.

## Time budget

One headless check on the Pi, `tools/raids.py` (a second time only if a number is changed), under 15 minutes in all. No `tools/perf.py`: drawing gains one small sprite, and the tick cost of a raid is printed by the raid tool. No grow runs.

## Data model

Save format 1, additive: colony key `deaths_spider` (default 0), item key `fallen` (optional, True), summary key `deaths_spider`. Ant tasks `alarm` and `attack` can be in a save; without a spider they end in going home. The spider, the puffs and the counts `raids`, `routs`, `alarms_n` are not saved.

Constants, all provisional. Changed: `SPIDER_GAP_S` (18000, 36000), `SPIDER_FIRST_S` (3600, 10800). New:

| Group | Values |
| --- | --- |
| Hunt | `SPIDER_SEE` 40 cells, `SPIDER_LOOK_S` 0.5, `SPIDER_STALK_SPEED` 5.0 cells/s, `SPIDER_STALK_S` 8, `SPIDER_LEAP` 13 cells, `SPIDER_LEAP_S` 0.33, `SPIDER_CATCH_P` 0.4, `SPIDER_LEAPS_MAX` 3, `SPIDER_KILLS_MAX` 2, `SPIDER_EAT_S` (12, 25), `SPIDER_REST_S` (8, 20) |
| Alarm | `ALARM_R0` 8 cells, `ALARM_GROW` 3 cells/s, `ALARM_R` 30, `ALARM_HALF_S` 12, `ALARM_FLOOR` 0.05, `ALARM_SENSE` 0.15, `ALARM_RELAY` 0.6, `ALARM_APART` 8, `ALARM_MAX` 12, `ALARM_CHECK_S` 0.5, `ALARM_DEPTH` 12 rows, `ALARM_RUN_S` (6, 15), `ALARM_PACE` 1.8, `ALARM_TURN_S` 0.6 |
| Defence | `ATTACK_P_OLD` 0.6, `ATTACK_P` 0.25, `ATTACK_MAX` 10, `ATTACK_S` 25, `ATTACK_SLOTS` (6, -6, 9, -9, 3, -3, 12, -12, 15, -15), `BITE_REACH` 10, `BITE_NERVE` 0.03 per ant and s, `SPIDER_TURN_S` 0.6, `SPIDER_FLEE_SPEED` 16 cells/s, `SPIDER_STRIKE_S` 5, `SPIDER_STRIKE_P` 0.25 |
| Look | `GAIT_LEAP_PX` 7.0 |

## Effects on other areas

- Balance: up to about 20 worker deaths a colony year, about 10 expected, only from 40 workers. Laying, food and growth rules do not change.
- Rain shelter: ants in a raid go home like foragers, or the plug would wait for them.
- Cleaners also go outside for fallen bodies.
- Director: a new event that cuts in. Runner and autostart: none.
- `--spider` was harmless and now kills ants.

## Skills and rules

CLAUDE.md Workflow and Checks. Pygame 2.1.2 only, no new dependencies. Spider and alarm decisions draw from `col.spider_rng`, never from `col.rng` (walking ants use `col.rng` as always). Never remove from `col.workers` while looping over it. No attribution in commits, no em dashes, push `dev` at the end, never `main`. A failing seeded test is fixed at its cause, not by another seed.

## Out of scope

- Big prey, killing and eating the spider (block 3); the ground beetle digging in (block 4).

## Left out on purpose

- Nurses carrying brood deeper: a spider on the surface does not threaten the brood; it belongs to block 4, where the attacker comes inside.
- Larger workers: *Lasius niger* has none; older workers defend more often instead.
- Haze or acid drops for the alarm (demo B and C): the scent is invisible in life, and the running ants show it.
- Saving a raid: it lasts minutes.

## Decisions

Owner (2026-12-30): the spider first; threats only from a certain colony size; bigger prey is block 3.

Provisional (overnight), in `docs/owner-review.md`:

- Alarm look A, only the ants show it (demo `docs/design/phase-16-block-2.gif`).
- At most 2 dead a visit, a visit every 5 to 10 hours.
- No larger workers; older ones are braver.
- The spider is driven off, never killed, in this block.
- Brood carried deeper moves to block 4.
- Build: a given up stalk leaves that ant alone for the visit; front and rear legs exchange footholds on a turn (provisional, overnight).
- Review: the build's lifecycle run failed on an early lost colony; a second full run (52895033444, only "levels off") is judged instead (provisional, overnight).

## Next blocks

3 big prey with the food balance check; 4 the ground beetle digging in, with brood carried deeper.

## Next steps

Review done, no blocking findings. Plan the next block (3, big prey):

```
/clear
```
```
/model opus
```
```
/plan-next phase 16
```

Or plan, build, review and fix the next block in one run, in the terminal:

```
pwsh scripts/run-block.ps1 -Phase "phase 16" -MaxBlocks 1 -OpusEffort medium
```

Detached (no questions):

```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 16" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-16-block-3.log 2>&1 &
```
