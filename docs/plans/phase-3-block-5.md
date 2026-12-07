# Phase 3 block 5: queen death, the end of a colony, a new world

## Goal

A colony has a beginning and an end. The queen lives 1 to 2 colony years and then dies, leaving her body in the nest. Without her no eggs are laid; the brood still in the nest is raised, the workers live out their lives, and the colony dwindles. When the last worker and brood are gone the simulation stops and a card shows the run's numbers for about an hour, then a fresh world starts: new terrain and a new queen flying in. Each colony's numbers are kept in a history file. The founding brood pile no longer stacks up through the chamber ceiling.

## Evidence from planning

A headless run at the real pace (seed 42, 1,300,000 ticks at `--speed 1000`, 346 s wall) reached day 150 with 39 workers, two new chambers, food at its cap of 1.0, mean hunger about 0.15 and no hunger deaths. Draw-free tick time 0.9 ms, RSS flat at 109 MB. So the colony is healthy at the real pace; earlier starvation came from `--brood-speed 50` (hunger days shrink below trip times). Growth stops only at the hard caps (`MAX_WORKERS`, `BROOD_MAX`), and `Colony.hatch` drops pupae past `MAX_WORKERS`. Levelling off without hard caps is block 6.

## Done when

- The queen gets `life_d` drawn from `QUEEN_LIFE_D` when she lands and dies when her age passes it. She also dies after `QUEEN_ALONE_D` days alone in an open nest (no born workers, none carrying a pupa) while her reserve is at or below `FEED_MIN_RESERVE`. Her death sets `queen.phase = "dead"` and `queen_cause` (`"age"` or `"alone"`), and leaves a queen body item where she stood that cleaners never carry.
- After her death no eggs are laid; larvae are still fed by nurses and pupae still come out; workers keep their roles, age and die. Every use of `queen.phase` in the simulation handles `"dead"`.
- The colony has ended when the queen is dead and no born worker, no brood and no carried pupa is left. Then the simulation stops (sky and light go on), and the end card (layout A) shows for `END_S` sim seconds with a countdown in minutes; then a new world starts with a seed drawn from the colony's rng, and the colony number goes up by 1.
- The card shows: "Colony N has ended", the queen's cause and life in colony years and in days on screen, workers raised, most workers at once, eggs laid, chambers dug, food brought in, deaths of old age and of hunger, and "A new world begins in M minutes." Numbers match the colony's counters.
- When the colony ends, one JSON line with those numbers, the seed, the start and end sim time and the queen's cause is appended to `colonies.jsonl` next to the save file; the file keeps the last `HISTORY_MAX` lines. Runs without a save path write no history.
- With 30 eggs and larvae in the founding pile, no brood item draws above the founding chamber's top row; new chambers' piles likewise stay inside their chamber.
- A save taken while the queen is alive, after her death, and during the end card each resume to the same state (the card resumes with its remaining time); saves from block 4 and earlier load, and a queen without `life_d` gets the middle of `QUEEN_LIFE_D` with her age set from `sealed_t`.
- Three colony cycles in one headless process (lifetimes patched short) leave the object count after the third reset within 5 percent of after the first.
- Stats show `colony_n`, `queen_age_d`, `queen_life_d`, `peak`, `ended` (0 or 1), `end_left` (sim s of the card left, 0 when none).
- Screenshots: the queen's body in the chamber, the end card by day and at night, the new world's queen flying in. With `--test-workers 50`, headless draw time per frame stays within 1.2 times this block's start (measured, written in status).

## Design reference

`docs/design/phase-3-block-5.html`, rendered with pygame (memory 774 MB available, no Chromium) to `.screenshots/phase-3-block-5/demo-a.png` (chosen) and `demo-b.png`. Layout A: the whole scene dimmed with black at alpha 110, a 520 px wide card centred, panel colour at alpha 225, 20 px padding; title at font size 32, the cause line at 20 (dim), seven rows at 22 with the label left (text) and the value right (accent), the countdown at 20 (accent). Font: `pygame.font.Font(None, size)` (pygame's bundled font, no system font). New tokens in `palette.py` `UI`: panel `#15171c`, text `#d8dce4`, dim `#969ca8`, accent `#b3916a`. The demo's numbers are made up.

## Numbers

| What | Value | Constant |
| --- | --- | --- |
| Queen lifespan (owner: raise later when more is going on) | 365 to 730 colony days | `QUEEN_LIFE_D` |
| Days alone with an empty reserve before the queen dies | 30 | `QUEEN_ALONE_D` |
| End card on screen | 3,600 sim s (1 hour at speed 1) | `END_S` |
| Colonies kept in the history file | 100 | `HISTORY_MAX` |

At the real pace a colony then lasts about 1 to 2 colony years plus the decline (workers live 90 to 150 days), about 4.5 to 9 days on screen.

## Steps

1. **Queen lifespan and death.** `Queen.arrive`: `life_d = rng.uniform(*QUEEN_LIFE_D)` (new slot), `age` 0, `alone_t` 0.0 (new slot), `cause` "" (new slot). `Colony.update`: the queen's `age += dt` in every phase after `flying`; in `colony` phase, `alone_t += dt` while no born worker exists and the reserve is at or below `FEED_MIN_RESERVE`, else 0. New `Colony.kill_queen(cause)`: `phase = "dead"`, `cause` set, `task = ""`, `carrying = None`, adds `{"kind": "body", "x", "y", "t": 0.0, "dumped": False, "dir", "queen": True}` at `fall(world, x, y)`. `Queen._dead` does nothing. `roles.refuse_inside` skips items with `queen` True. Audit every `queen.phase` and `q.phase` use (`roles.decide`, `brood.step`, `Colony.update`, `workers`, `render`, `state`): `brood.step` treats the nest as open when `nest.opened` (not `phase == "colony"`), the queen feeds larvae only in `sealed`; `decide` keeps working with a dead queen. Tests in new `tests/test_queen_death.py` (`LIFE_DAY_S` patched small): she dies at her life, not before; the alone rule; the body is not fetched by cleaners; no laying after death; larvae still get fed and pupae come out after her death. Check: pyflakes on the files, `python3 -m pytest -q tests/test_queen_death.py tests/test_claustral.py tests/test_nursing.py tests/test_midden.py tests/test_roles.py`.
2. **Colony end and the run summary.** Colony counters: `number` (1), `peak` (most born workers at once, updated in `update`), `start_t` (sim time of the colony's creation, 0.0), `t` (sim s since creation). `Colony.ended()`: queen dead, no born worker, no brood, no worker holding a pupa. `Colony.summary()`: dict with `colony`, `seed` (world seed), `start_t`, `end_t`, `queen_cause`, `queen_life_y` (age in colony years, 2 decimals), `screen_days` (`t / 86400`, 1 decimal), `born`, `peak`, `laid`, `rooms` (finished new chambers), `finds`, `deaths_age`, `deaths_hunger`. Tests in `tests/test_queen_death.py`: `ended()` false while a pupa is held or brood is left, true after; summary numbers match counters after a short patched run. Check: `python3 -m pytest -q tests/test_queen_death.py tests/test_colony.py tests/test_brood_rooms.py`.
3. **End card, history and a new world.** `AntFarm`: `end_left` (sim s, 0.0) and `summary` (dict or None). In `update`, once `colony.ended()`: store the summary, append it to `colonies.jsonl` in the save file's folder (keep the last `HISTORY_MAX` lines; skip without a save path; write errors are printed without the data and ignored, like save errors), set `end_left = END_S`, stop calling `colony.update`. While `end_left > 0` count it down by dt; at 0 call new `AntFarm.new_world(seed)` with `seed = colony.rng.randrange(2**31)`, colony number + 1, and save at once. `_build_world` uses `new_world` for a fresh start too. `new_world` replaces world, colony and renderer (the sky stays) and drops references to the old ones. `render.py`: when the module passes a summary, draw the dimmed scene and the card (layout A) over everything; text surfaces built once per change of the minutes shown, not per frame. `palette.py`: `UI` tokens. Tests in new `tests/test_colony_end.py` (patched short lives, headless): the card shows after the end and goes after `END_S`; the new world has a different seed and colony number 2; the history file gets one line per colony and keeps `HISTORY_MAX`; no history without a save path; three cycles in one process keep the object count (gc) within 5 percent after the first reset; the card's text lists the summary numbers. Check: `python3 -m pytest -q tests/test_colony_end.py tests/test_modules.py tests/test_render.py tests/test_loop.py`.
4. **Brood piles stay inside their chamber.** `brood.pile_layout`: the pile width starts at `PILE_W` and widens in steps of 4 px until the pile's top is at or below the chamber's top row plus 1 cell (founding: `ctop`; a room: its top row), at most the chamber floor's width. The egg clump uses the same rule. Tests in `tests/test_brood.py` and `tests/test_brood_rooms.py`: with 30 eggs and larvae in pile 0, every item's top in pixels is at or below `2 * (ctop + 1)`; a room pile of `PILE_CAP` pupae stays inside its room; small piles keep today's layout (positions unchanged for up to 8 items). Check: `python3 -m pytest -q tests/test_brood.py tests/test_brood_rooms.py tests/test_render.py`.
5. **Save, resume and stats.** `state.ANT_DEFAULTS`: `life_d` already defaults to None (queen: the middle of `QUEEN_LIFE_D`, `age` from `sealed_t`), `alone_t: 0.0`, `cause: ""`. Colony saves `number`, `peak`, `start_t`, `t` (read with `.get`). The module saves `end_left` and `summary` beside the world and colony (missing: 0.0 and None). Stats in `Colony.stats` and `AntFarm.stats`: `colony_n`, `queen_age_d`, `queen_life_d` (1 decimal), `peak`, `ended`, `end_left`. `FORMAT` stays 1. Tests in `tests/test_state.py` and `tests/test_resume.py`: round trips with the queen alive, dead, and during the card; a block 4 save loads with the queen's life set; the restored run continues to the same counts. Check: `python3 -m pytest -q tests/test_state.py tests/test_resume.py tests/test_savefile.py tests/test_recorder.py`.
6. **Draw the queen's body; screenshots; timing.** `sprites.py`: `QUEEN_BODY_FINE_TEXT`, the queen side frame 0 flipped vertically with the antenna-tip row dropped (as the worker body was made); fresh in the queen colours, dried in the `dead` colours after `DRY_D` like worker bodies. `bank.refuse_sprite` picks it for items with `queen` True. Test in `tests/test_sprites.py` and `tests/test_render.py`: the queen body draws, fresh then dried. Screenshots into `.screenshots/phase-3-block-5/` from a scratch script (not committed) with `QUEEN_LIFE_D` and worker lives patched short, seed 42, and said so in status: `build-queen-body.png`, `build-end-day.png`, `build-end-night.png`, `build-new-world.png`, with 4x `-zoom` crops of the body; compare the card with `demo-a.png`. Draw time with `--test-workers 50`, headless, at this block's start and now, in status. Check `free -m` first; no Chromium. Check: `python3 -m pytest -q tests/test_sprites.py tests/test_render.py tests/test_modules.py`.
7. **Docs.** `docs/decisions.md` (owner and planner rows are in; add what the build decides), `docs/status.md`, README (queen life and death, the end card, the history file, new stats), `docs/owner-todo.md` (read the end card at arm's length on the Pi screen, day and night; watch one full cycle at `--brood-speed 20` with a short queen life). `docs/roadmap.md` "Later and parked": the owner's camera ideas (below). Commit.

## Data model

Additive, save `FORMAT` stays 1.

- `Queen` slots: `life_d` (colony days; `Ant` already has the slot), `alone_t` (sim s), `cause` ("", "age", "alone"). `queen.phase` gains `"dead"`.
- Refuse item for the queen: `{"kind": "body", "x", "y", "t", "dumped": False, "dir", "queen": True}`.
- Colony: `number` (int, 1), `peak` (int), `start_t`, `t` (float sim s).
- Module save: `end_left` (float), `summary` (dict as in step 2, or None).
- New file `colonies.jsonl` in the save folder: one summary per line, last `HISTORY_MAX`.

## Effects on other areas

- Runner: none; the module still gets `update`, `draw`, `stats`. The card is drawn by the module.
- Autostart: none. A new world replaces the save at once, so a power cut during the card resumes the card, and after it, the new world.
- Performance: the card's text is built once per minute; the dimmed scene is cached. While the card shows, the simulation does no work.
- Memory: old world, colony, renderer and nav fields must be released on a new world (checked in step 3; the soak check later covers it over days).

## Skills and rules the builder must keep

- CLAUDE.md: work on `dev`, plain commit messages without attribution, no em dashes, light checks only, long checks only through the test-runner when the owner names the time. Secrets: none here; history lines hold only colony numbers.
- Roadmap ground rules: no pygame in the simulation modules (`colony.py`, `brood.py`, `roles.py`, `workers.py`, `rooms.py`); the card lives in `render.py`; stats for tuning; old saves load.
- Roles change only through `Colony.pick_role`.

## Out of scope

- The colony levelling off on its own instead of hard caps, pupae dropped past `MAX_WORKERS`, a full-lifecycle check (block 6).
- Showing past colonies from the history file.
- Touch to skip the card (touch still only wakes the screen).
- New queens (gynes), nuptial flights, workers laying eggs after the queen dies.

## Left out on purpose

- Workers carrying the queen's body out: she is twice a worker's size; real colonies often leave her for a long time, and it needs its own carry sprite.
- Queen death by hunger: her reserve has no running cost today; the alone rule covers the dead end where nothing can feed her.
- Layout B for the card: the owner chose A (easier to read at arm's length).

## Decisions

- Queen lifespan 1 to 2 colony years for now ("later we can increase this when there is more interesting stuff going on"). Owner.
- When the colony dies, show stats about the run; layout A, the centred card; about 1 hour on screen; then a new world. Owner.
- Keep a history of colony stats (last 100). Owner.
- Colony size stays about 80 workers for now. Owner: "we get the basics done and then we can think about expanding".
- Parked for later, owner's idea: a wider world with sideways scrolling (like Terraria), maybe up for trees, an action camera that follows something interesting or goes where an event is about to happen, and moving the camera with a finger. Goes in the roadmap's "Later and parked".
- Split: queen death and the end here; tuning to a stable colony in block 6. Planner, from the real-pace run above.

## Next blocks

- Block 6: the colony levels off on its own: laying slows as the colony nears its target size and with low food, instead of hard caps that drop pupae; `--brood-speed` no longer shortens hunger (so fast checks do not starve); a lifecycle check tool that judges a stats file (grows, levels off, no hunger spiral, queen dies, colony ends, a new world starts) run on CI; then phase 3 done and merged to `main`.

## Next steps

Review round 2: no blocking findings. Next, plan block 6:

```
/clear
```
```
/model opus
```
```
/plan-next phase 3
```
