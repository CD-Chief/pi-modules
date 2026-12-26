# Phase 14 block 1: the season clock, and how the colony lives through winter

## Why

- Goal: a colony year with seasons, so growth comes in yearly waves (owner, 2026-12-25, roadmap phase 14). This block is the clock and the behaviour. The approved look (`docs/design/phase-14-seasons.png`) follows in blocks 2 and 3.
- Evidence, *Lasius niger*: laying stops in autumn, no eggs are left, the larvae winter and pupate in the following spring. Source: a summary of Martinez 2013 in the PDF at https://www.explorecology.com/wp-content/uploads/2020/05/Life-cycle-relationships-between-butterflies-plants-ants-1.pdf (read through a search result, not in full). https://antwiki.org/wiki/Lasius_niger says small larvae may be present in winter.
- Evidence, food: a worker eats 0.00625 food a day (`MEAL_FOOD / STARVE_D`), so 60 workers need about 18 food for 49 winter days, and the store holds 3.0. Winter must slow hunger; at a tenth, 60 workers need about 1.8.
- Alternative: treat winter as one long rain shelter. Rejected: a shelter ends after `SHELTER_MAX_S` or when ants are hungry, and it recruits pluggers. Winter gets its own flag, and shared "stay in" checks read both.
- Risks: (1) the colony shrinks too far, since no worker hatches for weeks; ageing slows with the cold. (2) The spring laying gate waits for the food trend to recover. (3) `tests/data/save-400x240.json.gz` is at colony day 255, which is winter, so pinned tests and the perf tool run with seasons off.
- How we will know: `tests/test_seasons.py`, one run on a copy of the live save through a winter, and the CI lifecycle run with two new checks.

The phase in blocks:

1. This one: clock, winter behaviour, lifecycle checks, caption fix.
2. Season palettes: sky, grass, clover, shrubs and flowers, swapped at a season change, plus a `--season` option for screenshots.
3. Snow layer, frost, flakes for rain, fallen and blowing autumn leaves; aphids and trails under snow.

## Goal

The colony clock gives a season. In late autumn the queen stops laying and larvae stop pupating. In winter nobody goes out, the ants rest in the deeper rooms, and hunger and ageing run at a tenth. In spring the held larvae pupate together and laying starts again.

## Done when

- `tests/test_seasons.py`, `tests/test_follow.py` and `tests/test_lifecycle_tool.py` pass, pyflakes is clean, and the CI push run is green.
- On the copy of the live save: once 600 sim s of winter have passed no worker is above ground, `m_laid` does not rise in winter, at least 60 percent of the workers alive at the start of winter are alive at its end, and nobody dies of hunger in winter.
- The CI lifecycle run is started and its id is in `docs/status.md`. The review judges it.

## Steps

One commit each. Check per step: `python3 -m pyflakes` on the changed files and `timeout 300 python3 -m pytest -q` on the test file named.

### 1. Caption fix (phase 13 carry-over)

Files: `modules/antfarm/captions.py`, `tests/test_follow.py`.

- In `_step`, with `share_t > 0`, `share_food` and task `queen`: "feeding the queen" only when `abs(a.x - q.x) <= C.SHARE_DX` and `abs(a.y - q.y) <= C.SHARE_DY` for `q = col.queen`, else "sharing food with a nestmate". Task `feed` is unchanged.
- Tests: the existing "feeding the queen" row puts the ant beside the stub queen (10, 90); a new row with the queen far away gives "sharing food with a nestmate".

### 2. The season clock

Files: `modules/antfarm/seasons.py` (new, no pygame), `config.py`, `colony.py`, `__init__.py`, `tests/conftest.py`, `tools/perf.py`, `tests/test_seasons.py` (new).

- Config, one group "Seasons (phase 14 block 1)": `SEASONS_ON = True`, `SEASON_DAYS = (("spring", 82), ("summer", 148), ("autumn", 86), ("winter", 49))` (365 colony days; 19.7, 35.5, 20.6 and 11.8 real hours), `SEASON_START_D = 82.0` (day of the year at colony time 0: the first day of summer), `LAY_STOP_D = 30.0`, `WINTER_PACE = 0.1`, `WINTER_REST = 6.0`.
- `seasons.at(t)` takes sim s since the colony began and returns `(name, day in the season, year)`. The day of the year is `(t / C.LIFE_DAY_S + SEASON_START_D) % 365`; the year counts from 1. With `SEASONS_ON` False it always returns `("summer", 0.0, 1)`.
- `seasons.holding(t)`: True in winter and in the last `LAY_STOP_D` days of autumn.
- `seasons.indoors(col)`: `getattr(col, "shelter", False) or getattr(col, "winter", False)`.
- `Colony` class attributes, runtime only: `season = "summer"`, `winter = False`, `hold = False`, `pace = 1.0`. They are on the class because `state.colony_from_dict` builds with `Colony.__new__`.
- `Colony.season_step()`, called in `update` right after `self.t += dt`: sets `season`. `winter` and `hold` are set only while `nest.opened`; a sealed founding nest is never put into winter. `pace` is `WINTER_PACE` in winter, else 1.0. When `winter` turns True it calls `SH.recall(self)`.
- Stats: `season` (name), `season_d` (1 decimal), `year`, in `Colony.stats` and `AntFarm.stats`.
- `tests/conftest.py`: an autouse fixture sets `SEASONS_ON` False, like `traits_off`. `tools/perf.py` sets `C.SEASONS_ON = False` before it loads the save, so its numbers stay comparable.
- Tests: each boundary; the lengths add up to 365; the start is summer; the year turns at day 283 of the colony; off means summer; `holding` turns True 30 days before winter; a sealed nest does not go into winter; a save round trip gives the same season after one update.

### 3. Brood and queen: laying stops, larvae are held over, the cold slows all

Files: `brood.py`, `colony.py`, `workers.py`, `roles.py`, `tests/test_seasons.py`.

- Laying: in `Queen._sealed`, phase `colony`, `want_lay_open` counts only when `not col.hold`. `laying_ok` in the stats gets the same condition.
- `brood._sub(..., hold=False)`, a new last argument: a larva that is due to pupate stays a larva while `hold`. Eggs still become larvae and pupae still come out.
- `brood.step`, read with `getattr` and defaults for stub colonies: pass `hold`, and pass `C.BROOD_STEP_S * pace` to `_sub` as its `dt`, so age, larval hunger and neglect all slow down. `feed_open` keeps the normal step.
- `brood.wants_now(b, winter)`: in winter only a larva with hunger at or above `LARVA_DANGER`, else `wants_food(b)`. Used in `workers.hungry_larvae`, in `roles.decide` for the nurse stimulus, and for `_cover_need` in `feed_open`. `feed_order` is unchanged.
- `pace` also multiplies: `hunger_step(a, dt * col.pace)` in `workers.update`, `a.held["age"]`, `a.age` in `Colony.update`, and the upkeep in `queen_check`. The queen's own age and her life in days run on as today.
- `set_weather`: `warm` is False in winter, so no brood is carried up.
- Tests, with `SEASONS_ON` on and `SEASON_START_D` or `col.t` set to reach a season: no laying while holding, laying possible in spring; a grown, fully fed larva stays a larva in late autumn and winter and pupates in spring; a late autumn egg becomes a larva, a pupa hatches; over one winter day a worker's hunger and age rise by a tenth of a summer day; the queen's age rises by a full day; a mildly hungry larva calls no nurse in winter, one in danger does.

### 4. Nobody outside, the colony rests deep

Files: `workers.py`, `roles.py`, `creatures.py`, `food.py`, `colony.py`, `tests/test_seasons.py`.

- Use `seasons.indoors(col)` in place of `col.shelter` in: `_start_forage`, `_start_clean`, the `out` or `corner` choices in `_run_clean`, the forage line in `roles.decide`, the spawn wait in `creatures.step`, `fill_check` and `fill_target`. `shelter.py` keeps its own flag, so storms still plug and unplug the entrance.
- `roles.decide` in winter: `dig`, `forage` and `clean` are 0. `pick_role` does not raise forage from an ant's hunger in winter.
- `_start_dig` goes home in winter, as with the rain plug. A digger already carrying soil finishes its trip.
- `pick_room` in winter: from the founding chamber and the finished rooms without the pantry, sorted by their lowest floor row, pick at random among the deepest `n // 2 + 1`.
- `_rest`: the rest time is multiplied by `WINTER_REST` in winter.
- `food.step`: no countdown and no spawn in winter; items still spoil. A tap still drops food; it lies there until it spoils.
- Tests: foragers that are out when winter starts are below ground within 600 sim s, and none goes out in the next 600; a food carrier still unloads; a hungry worker in winter stays in and eats from the store; no spawns and no creatures in winter; `pick_room` never gives the pantry or the shallowest of three rooms; foragers leave again in spring.

### 5. Judge, live-save check, docs

Files: `tools/lifecycle.py`, `tests/test_lifecycle_tool.py`, `README.md`, `docs/roadmap.md`, `docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`.

- `tools/lifecycle.py`: two checks, added only when rows carry `m_season`, on the first colony while the queen lives. A winter counts when the rows also show the spring after it. No complete winter: both FAIL with that text.
  - "survives winter": for every complete winter, workers in its last row are at least 60 percent of those in its first row, with at most 3 hunger deaths in between.
  - "yearly waves": `m_laid` rises by at most 1 within a winter, and the most workers in the 100 days after it are at least 1.1 times the number in its last row.
- The existing checks and limits stay. "levels off" was tuned without seasons; if it is the only FAIL in the CI run, record the numbers as an owner decision and do not change the limit.
- Tests: rows without `m_season` still give 8 lines; a good winter passes; a crash, laying in winter, no regrowth and no complete winter each fail the right check.
- Live-save check (below), then README (a short "Seasons" section: lengths, what the colony does, where the constants are), roadmap (block 1 built, blocks 2 and 3 named), decisions, status, and a device check in owner-todo: "the first winter on the farm: nobody outside, ants resting in the deep rooms, laying and foraging again in spring".
- Push, wait once for the push run, then start the lifecycle run and write its id in status: `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle`.

## Live-save check

The block's one headless run on the Pi, in the background while step 5 is written:

1. Copy `/home/pi/farm-data/antfarm/save.json` to a scratch data dir (`<dir>/antfarm/save.json`). Never write to `/home/pi/farm-data`.
2. In the copy set `colony.t` to `219 * 864` (15 days before winter) and `colony.start_t` to `sim_time - colony.t`. This is harder than real life, since the queen has only just stopped laying.
3. `SDL_VIDEODRIVER=dummy timeout 900 python3 main.py --persist --ticks 648000 --speed 1000 --data-dir <dir>` (75 colony days: 15 autumn, 49 winter, 11 spring).
4. Read `stats.jsonl` for the numbers in "Done when" and write them in decisions. If the time limit cuts it short, judge what is there and say so.

## Time budget

About 30 minutes plus the CI push run. One headless run on the Pi, stopped at 15 minutes. No perf run: drawing does not change, and the tick gets one cheap calculation. No other seeds or new-world runs. The CI lifecycle run is started, not waited for.

## Data model

None saved. The season follows from the saved `colony.t`. New stats keys: `season`, `season_d`, `year` (`m_season` and so on in `stats.jsonl`).

## Effects on other areas

- Live farm: it was at colony day 179 on 2026-12-26, which is autumn. Winter starts at day 234, about 13 real hours of running later, and lasts about 12 hours. The look stays summer until blocks 2 and 3 are in.
- Runner, autostart, other modules: none.
- Director: fewer events in winter, so more wide shots; a follow starts only when an ant is on a trip.
- Soak: 1,000,000 ticks is 116 colony days, all summer.
- `--brood-speed` speeds up the year too, since it shortens the colony day.

## Skills and rules the builder must load and keep

- `.claude/skills/build/SKILL.md` and CLAUDE.md: no em dashes, plain commits with no attribution, light checks only, push `dev` at the end.
- No new random draws outside winter: summer behaviour must stay the same draw for draw.
- Modules import `seasons`; `seasons` imports only `config`.
- A failing seeded test is fixed at its cause, never by pinning another seed.
- The farm's data never goes to GitHub.

## Out of scope

- Anything drawn: palettes, snow, frost, leaves, season captions, a season shot for the director.
- Mating flights and extra queens (phase 15).

## Left out on purpose

- Plugging the entrance for the winter: the storm plug already exists, and a snow layer comes in block 3.
- Foragers working harder in autumn: the live store is already full at 3.0.
- Following the real calendar: the colony clock was chosen on 2026-12-25.
- A bigger food store: slower hunger is enough and keeps the food balance of the other seasons.

## Decisions

- Seasons on the colony clock: Claude for the owner, 2026-12-25. Season lengths and look: owner, 2026-12-26. Caption fix: owner, 2026-12-26.
- Provisional (overnight): a colony starts on the first day of summer.
- Provisional (overnight): laying stops and larvae are held from 30 days before winter.
- Provisional (overnight): hunger, ageing and brood run at a tenth in winter; the queen's age does not slow.
- Provisional (overnight): nobody goes out in winter, not even when hungry; refuse waits for spring.
- Provisional (overnight): behaviour first, look in blocks 2 and 3.
- Provisional (overnight, review): the lifecycle run fails "levels off" with seasons (mean 27.6 workers); limit and code stay as they are until the owner decides.

See `docs/owner-review.md`.

## Next steps

No blocking findings. Plan phase 14 block 2 (season palettes):

```
/clear
```
```
/model opus
```
```
/plan-next phase 14
```

Or unattended, in the terminal or detached:

```
pwsh scripts/run-block.ps1 -Phase "phase 14" -MaxBlocks 1 -OpusEffort medium
```
```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 14" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-14.log 2>&1 &
```
