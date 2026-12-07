# Phase 3 block 6: deaths from each individual's own state, with chances

## Goal

Every member of the colony lives or dies by its own state, not by colony rules. Larvae have their own hunger and starve when nobody feeds them; nurses (or the queen) eat a starved larva and get a little food back. Eggs and pupae need care and die when left untended. The queen's reserve has a daily cost; she starves when it runs out. Workers starving is a chance that rises with hunger. Every death of this kind is a chance per day that grows with neglect, so two neglected larvae do not die on the same tick. The "dies alone" rule goes, and the colony ends when nothing is alive.

## Done when

- Each larva has `hunger` (0 to 1), rising by `1 / LARVA_STARVE_D` per colony day; a larva fed in a brood step loses hunger by `days / LARVA_SATED_D`. Nurses (open nest) and the queen (sealed) feed the hungriest larvae first, then the oldest. A larva dies with chance `LARVA_DIE_D * h^2` per day, `h = max(0, (hunger - 0.5) / 0.5)`. A starved larva is eaten: `LARVA_FOOD_BACK` goes to `colony.food` (open, a born worker alive) or the queen's reserve (sealed or no worker, queen alive), else it is simply gone.
- Eggs and pupae have `neglect` (0 to 1): it rises by `1 / BROOD_NEGLECT_D` per day while no carer is alive and drops to 0 when one is. Carers: the queen while alive, any born worker. An egg or pupa dies with chance `BROOD_ROT_D * neglect^2` per day. A dead egg is gone; a dead pupa becomes a `case` refuse item at its pile (cleaners carry it out). A pupa due to come out waits while no carer is alive.
- The queen's reserve loses `QUEEN_UPKEEP_D` per colony day in every phase after landing. Below `QUEEN_LOW` she dies with chance `QUEEN_DIE_D * ((QUEEN_LOW - reserve) / QUEEN_LOW)^2` per day, cause `"starved"`. `QUEEN_ALONE_D`, `queen.alone_t` and cause `"alone"` are no longer used (the slot and old summaries still load; the card still words `"alone"`).
- A born worker with hunger above `WORKER_HUNGRY` dies with chance `WORKER_DIE_D * ((hunger - WORKER_HUNGRY) / (1 - WORKER_HUNGRY))^2` per day; at hunger 1 it dies for certain (as now).
- `Colony.ended()`: the queen is dead, and no born worker, no brood item and no carried pupa is left. A colony whose workers all die ends by itself (eggs and pupae rot, larvae starve, the queen starves), with no special rule.
- All chances use `colony.rng`, so a seed gives the same run.
- Founding still works: on seeds 1 to 3 at the test pace the nest opens and the first nanitics come out (`tests/test_opening.py`, `tests/test_claustral.py` pass, values adjusted where the upkeep changes them, and say which).
- A 150-day real-pace run of seed 42 runs on GitHub (new manual job, see step 6), and its stats are compared with the planning baseline (day 150: 39 workers, food at its cap, no hunger deaths) and written in status.
- The end card shows the new cause and a "Brood lost" row; the summary and history line gain `brood_lost`.
- Saves resume with larval hunger, neglect and the new counters; block 5 and older saves load.
- Stats: `dead_eggs`, `dead_larvae`, `dead_pupae`, `food_back`, `larva_hunger` (mean over larvae, 2 decimals, 0 with none), `deaths_hunger` keeps counting workers.

## Numbers (planner values; block 7 tunes them)

| What | Value | Constant |
| --- | --- | --- |
| Days from fed to fully hungry, a larva | 6 | `LARVA_STARVE_D` |
| Days of feeding that take a larva's hunger from 1 to 0 | 1 | `LARVA_SATED_D` |
| Larva death rate per day at hunger 1 | 1.0 | `LARVA_DIE_D` |
| Food (or reserve) back from a starved larva | 0.004 | `LARVA_FOOD_BACK` |
| Days untended to full neglect, eggs and pupae | 4 | `BROOD_NEGLECT_D` |
| Egg or pupa death rate per day at full neglect | 0.5 | `BROOD_ROT_D` |
| Queen's reserve cost per day | 0.002 | `QUEEN_UPKEEP_D` |
| Reserve below which the queen may starve | 0.1 | `QUEEN_LOW` |
| Queen death rate per day at reserve 0 | 0.2 | `QUEEN_DIE_D` |
| Worker hunger from which death is possible | 0.7 | `WORKER_HUNGRY` |
| Worker death rate per day at hunger 1 (then certain) | 1.0 | `WORKER_DIE_D` |

An unfed larva has an even chance of dying by about day 5 and nearly certainly by day 7. A queen with no workers left starves within about 130 days (reserve 0.3 at her last egg, drained at 0.002 a day, then a few days below `QUEEN_LOW`). Upkeep over founding (about 55 days) costs 0.11 of the reserve; the planning run opened with 0.38 left.

## Steps

1. **A chance helper; larval hunger, starvation and food back.** `brood.py`: `chance(rng, rate_d, days)` (True with probability `1 - exp(-rate_d * days)`); new eggs get `hunger` 0.0 and `neglect` 0.0. `_sub` and `feed_open`: larval hunger rises; feeding lowers it; feeding order hungriest first, then oldest; `step` gets the rng (`colony.rng`) and returns deaths with `(out, changed)` (keep the return shape for callers, add the counts to colony counters `dead_larvae`, `food_back`). A starved larva goes to `food` or the reserve as in Done when. Tests in new `tests/test_wellbeing.py` (`LIFE_DAY_S` patched small, fixed rng): unfed larvae die between days 3 and 8 (seeds 1 to 20, all die, none before day 3); fed larvae never die; hungriest-first feeding with too few nurses keeps the oldest alive; food back lands in `food` or the reserve; `food` and the reserve stay within their bounds. Check: pyflakes on the files, `python3 -m pytest -q tests/test_wellbeing.py tests/test_brood.py tests/test_nursing.py tests/test_claustral.py`.
2. **Care for eggs and pupae.** `neglect` per item as in Done when; carers counted once per brood step. Dead eggs go; dead pupae become `case` refuse at their pile stand (via `Colony.add_refuse`, through the brood step's return or a colony hook, no import cycle); a due pupa waits without a carer. Counters `dead_eggs`, `dead_pupae`. Tests in `tests/test_wellbeing.py`: with no carer, eggs and pupae die within the expected days (seeds 1 to 20); with a carer, none die; a dead pupa leaves a case that cleaners fetch; a due pupa waits and comes out once a worker appears. Check: `python3 -m pytest -q tests/test_wellbeing.py tests/test_brood_rooms.py tests/test_refuse.py tests/test_midden.py`.
3. **The queen's upkeep and starvation.** `Colony.queen_check`: upkeep from her reserve every step after landing (not below 0); the starvation chance; remove the alone rule (leave `alone_t` in the slots, unused). `kill_queen("starved")`. `render.CAUSES` gains `"starved": "starved"`. Tests in `tests/test_queen_death.py`: the reserve falls by the upkeep; a queen with reserve 0 dies within days (seeds 1 to 20); a queen fed by nurses never starves over 200 days; the alone tests replaced by: all workers killed, queen reserve as it is, the colony ends within 200 days with cause `starved` or `age`. Check: `python3 -m pytest -q tests/test_queen_death.py tests/test_colony_end.py tests/test_claustral.py tests/test_opening.py`.
4. **Workers starve by chance.** `Colony.deaths`: hunger at or above 1 dies as now; above `WORKER_HUNGRY` the chance per step. Tests in `tests/test_hunger.py` and `tests/test_death.py`: with food 0, all workers die between the expected days; none die below `WORKER_HUNGRY`; counts by cause still match. Check: `python3 -m pytest -q tests/test_hunger.py tests/test_death.py tests/test_forage.py`.
5. **The end, the summary and the card.** `ended()` as in Done when; `summary()` adds `brood_lost` (`dead_eggs + dead_larvae + dead_pupae`); the card's rows gain ("Brood lost", n) as the eighth (three columns, three rows). Tests in `tests/test_colony_end.py`: `test_card_text` with the new row; a colony left with only eggs and a dead queen ends once they rot. Check: `python3 -m pytest -q tests/test_colony_end.py tests/test_queen_death.py tests/test_render.py`.
6. **Save, stats, the real-pace run on CI.** Brood items: `hunger`, `neglect` read with `.get` (0.0); colony counters `dead_eggs`, `dead_larvae`, `dead_pupae`, `food_back` saved and read with `.get`. Stats as in Done when, in `Colony.stats` and `AntFarm.stats`. `.github/workflows/checks.yml`: `workflow_dispatch` gains inputs `job` (`soak` or `lifecycle`, default `soak`, so today's manual soak is unchanged) and `ticks` (default 1300000); a job `lifecycle`, run only on a manual dispatch with `job: lifecycle`, that runs `python3 main.py --seed 42 --new-world --persist --ticks TICKS --speed 1000 --data-dir life-data`, then `python3 tools/stats.py life-data/antfarm/stats.jsonl`, and uploads the stats file. The builder does not push; status says the run waits for a push and gives the command: `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle`. Tests in `tests/test_state.py` and `tests/test_resume.py`: round trip with hungry larvae and neglected brood; a block 5 save loads. Check: `python3 -m pytest -q tests/test_state.py tests/test_resume.py tests/test_savefile.py`. The workflow is checked by eye against the existing jobs (no YAML tool on the Pi); the push runs it.
7. **Docs.** `docs/decisions.md` (owner rows are in; add what the build decides), `docs/status.md` (with the CI run command waiting), README (individual deaths with chances, the queen's upkeep, the new stats; fix the block 5 round 2 wording in README and the `QUEEN_ALONE_D` comment in config), `docs/owner-todo.md`. Commit.

## Data model

Additive, save `FORMAT` stays 1.

- Brood item: `hunger` (float 0 to 1, larvae), `neglect` (float 0 to 1, all stages); both read with `.get`, 0.0.
- Colony: `dead_eggs`, `dead_larvae`, `dead_pupae` (ints), `food_back` (float), read with `.get`.
- Summary and history line: `brood_lost` (int); queen cause gains `"starved"`.
- `Queen.alone_t` stays in the slots, unused; `QUEEN_ALONE_D` removed from config.

## Effects on other areas

- Runner: none. Other modules: none.
- CI: a new manual job; push and nightly runs unchanged.
- Performance: a few random draws per brood item per brood step (1 sim s); brood is at most 30 items. Negligible.
- The colony's balance changes: brood beyond what the nurses can feed now dies instead of waiting. Block 7 tunes so the colony levels off.

## Skills and rules the builder must keep

- CLAUDE.md: work on `dev`, plain commit messages without attribution, no em dashes, light checks only. Long runs go to GitHub Actions, not the Pi (owner); the builder does not push.
- Roadmap ground rules: no pygame in the simulation modules; each ant decides from its own state; colony choices through `decide()` and plain helpers; stats for tuning; old saves load.
- Every chance uses `colony.rng`, never the `random` module directly.

## Out of scope

- Levelling off without the hard caps (`MAX_WORKERS`, `BROOD_MAX`), pupae dropped past `MAX_WORKERS`, `--brood-speed` shortening hunger, a lifecycle judge tool (block 7).
- Mould, temperature, humidity; brood moved for care.
- Faster tests (owner: later).

## Left out on purpose

- A new sprite for a dead pupa: it reuses the cocoon case; a mouldy look needs a demo and can come with weather (phase 6).
- Feeding stage for eggs and pupae: in Lasius niger only larvae feed (owner agreed); eggs and pupae need care instead.
- Showing a nurse eating a larva: the larva disappears from the pile; the food comes back in the counters.

## Decisions

- Deaths from each individual's state: larval hunger, care for eggs and pupae, the queen's reserve cost; the colony ends when nothing is alive. Owner ("death is based on each ant's individual wellbeing and not a rule").
- Every such death is a chance that rises with neglect, not a fixed cut-off. Owner ("add probabilities too").
- Runs that take long go to GitHub through `gh`. Owner.
- Numbers: planner values, block 7 tunes.
- Phase 3 gets a block 7 for levelling off and the lifecycle check. Planner (this block is already 7 steps).

## Next blocks

- Block 7: the colony levels off on its own (laying slows with low food and few nurses, no hard caps that drop pupae); `--brood-speed` no longer shortens hunger; `tools/lifecycle.py` judges a stats file (grows, levels off, no hunger spiral, the queen dies, the colony ends, a new world starts) and runs in the CI `lifecycle` job; then phase 3 done and merged to `main`.
- Later (owner): faster tests: cache the opened colony per seed, `--durations` on CI, a `slow` mark.

## Next steps

Reviewed, round 1: no blocking findings (`docs/plans/phase-3-block-6-review.md`); the three minor ones go to block 7. Push `dev` and run the 150-day lifecycle job first, so block 7 is planned with its stats:

```
git push origin dev
```
```
gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle
```

Then plan block 7:

```
/clear
```
```
/model opus
```
```
/plan-next phase 3
```

Or run block 7 unattended (plan, build, review, fix), in the terminal:

```
pwsh scripts/run-block.ps1 -Phase "phase 3" -MaxBlocks 1
```

Or detached, stopping instead of asking:

```
setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 3" -MaxBlocks 1 -NoQuestions > .run-block/phase-3-block-7.log 2>&1 &
```
