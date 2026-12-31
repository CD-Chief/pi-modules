# Phase 11 block 7: world personality, colony traits and the lifecycle rule

## Why

- Goal: block 6's world traits get the colony side (owner, 2026-12-23, roadmap phase 11 "World personality", block 7): growth pace (the queen's laying rate within safe bounds), forage boldness (scout share, trip length) and dig eagerness. The lifecycle judge's levels rule is loosened to 30 percent (owner answer, 2026-12-23).
- Evidence: every world lays at `LAY_OPEN_D` (0.5 to 1.0 days), scouts 1 in 8 trips (`SCOUT_P` 0.125), searches `SEARCH_S` 120 to 300 s, and makes 30 percent of workers keen diggers (`KEEN_SHARE`). The lifecycle run of phase 11 failed only the levels rule (halves differ 25 percent against `HALVES_DIFF` 0.15).
- How: four keys appended to `traits.roll` after block 6's draws (block 6 values do not move): `lay_pace`, `scout_p`, `trip_len`, `keen_share`. The code reads the trait where it read the constant. Multipliers are 1.0 in `base()` and only multiply a value already drawn, so base worlds draw nothing new and pinned tests keep their streams.
- Alternative: a trait on `BROOD_PER_WORKER` or `LAY_MARGIN_D` for growth. Rejected: those set the level the colony settles at, the very thing the lifecycle rules judge; the laying interval changes the pace while food and brood rules still cap it.
- Risk: food intake and growth move per world. Ranges stay narrow around today's values; the CI lifecycle run (seed 42, rolled traits) and the live-save check judge them. Only one roll is judged on CI; other seeds are a device check for the owner.
- How we will know: `tests/test_traits.py` and the step test files pass; the live-save run shows no rise in hunger deaths or dead larvae against block 6's run on the same save; the dispatched CI lifecycle run passes with `HALVES_DIFF` 0.30 (judged by the review).

Not a light plan: 4 steps, schema change (additive keys in `traits`), balance.

## Goal

Every world also rolls how fast its queen lays in the open colony, how often its foragers scout, how long they search, and what share of its workers are keen diggers. The lifecycle judge accepts halves that differ up to 30 percent; mean, peak, hunger deaths and dead larvae rules stay.

## Done when

- `traits.roll(seed)` returns the block 6 keys with the same values as before this block for any seed, plus `lay_pace`, `scout_p`, `trip_len`, `keen_share` in their ranges (Data model); 50 seeds give at least 10 distinct values of each. `traits.base()` gives `lay_pace` 1.0, `scout_p` `C.SCOUT_P`, `trip_len` 1.0, `keen_share` `C.KEEN_SHARE`.
- A save with block 6 traits (no block 7 keys) gets the four keys from `roll(seed)`, saved values win (block 6's `fill` already does this; a test proves it for the new keys).
- The queen's open-colony lay interval is `uniform(*C.LAY_OPEN_D) * traits["lay_pace"]`; the sealed (claustral) interval `LAY_EVERY_D` is unchanged.
- `workers.new_trip`: search time `uniform(*C.SEARCH_S) * traits["trip_len"]`; scout trip when `rng.random() < traits["scout_p"]`.
- A hatching worker is keen when `(born * KEEN_STEP + 0.5) % 1 < traits["keen_share"]`; an old save without `keen` fills it by `state.keen_by(i, share)` with the colony's `keen_share`. Workers already saved keep their flag.
- `tools/lifecycle.py` `HALVES_DIFF` 0.30; a lifecycle tool test shows halves 25 percent apart pass and 35 percent fail.
- pyflakes clean; step test files pass; CI push run green; CI lifecycle job dispatched by the build, its run id in `docs/status.md`.

## Steps

One commit each. Checks per step: `python3 -m pyflakes modules/antfarm tools tests/<the step's test files>` and `timeout 300 python3 -m pytest -q <the step's test files>`.

1. **Colony traits: roll and read.** Files: `config.py`, `traits.py`, `colony.py`, `workers.py`, `state.py`, `tests/test_traits.py`, `tests/test_forage.py`, `tests/test_keen.py`.
   - Config, after the block 6 `TRAIT_*` lines (comment "phase 11 block 7, provisional overnight"): `TRAIT_LAY_PACE` (0.85, 1.2), `TRAIT_SCOUT_P` (0.08, 0.18), `TRAIT_TRIP_LEN` (0.85, 1.2), `TRAIT_KEEN_SHARE` (0.2, 0.4).
   - `traits.base()` adds `"lay_pace": 1.0, "scout_p": C.SCOUT_P, "trip_len": 1.0, "keen_share": C.KEEN_SHARE`. `traits.roll` draws the four with `r.uniform`, in this order, after `grow_exp` (assign the dict first, then add the four, so the draw order is explicit).
   - `colony.py` queen lay (line ~333): open-colony interval times `col.traits["lay_pace"]` (only for `self.phase == "colony"`). Hatch (line ~649): `KEEN_SHARE` to `self.traits["keen_share"]`.
   - `workers.new_trip`: `a.timer = rng.uniform(*C.SEARCH_S) * col.traits["trip_len"]`; `if rng.random() < col.traits["scout_p"]`.
   - `state.keen_by(i, share=C.KEEN_SHARE)`; `colony_from_dict` passes `c.traits["keen_share"]` (traits are filled before the workers, line ~204).
   - Tests: `test_traits.py`: block 6 keys of `roll(s)` unchanged by this block (compare against a dict of the block 6 draws rebuilt in the test from `random.Random(s ^ 0x7A175)` in block 6 order, or a pinned roll of 2 seeds taken before the change); ranges and 10 distinct values over 50 seeds; base values; a saved block 6 dict gets the four from the roll. `test_forage.py`: `_TripCol` gets `self.traits = TR.base()`; tests that set `C.SCOUT_P` set `col.traits["scout_p"]`; new: `trip_len` 2.0 doubles the timer range, `scout_p` 0.0 gives no scouts. `test_keen.py`: `keen_share` 0.0 makes no hatch keen, 1.0 makes all; an old save fills by the colony's share. Queen: a short test (in `test_traits.py`, or the lay test file the builder finds) that `lay_pace` 2.0 puts `next_lay` between 1.0 and 2.0 days after an egg in the open colony, and the sealed interval ignores it.
2. **Lifecycle levels rule 30 percent.** Files: `tools/lifecycle.py`, `tests/test_lifecycle_tool.py`.
   - `HALVES_DIFF = 0.30` (comment: owner, 2026-12-23). The fail message already prints the rule.
   - Tests: built stats rows with halves 25 percent apart pass the levels rule, 35 percent fail it (use the file's existing row builder).
3. **Live-save check.** No code. The block's one headless run.
   - Copy `/home/pi/farm-data/antfarm/save.json` into `<scratch>/antfarm/save.json` (scratchpad), never write to `/home/pi/farm-data`. `python3 tools/traits.py <scratch>/antfarm/save.json` (expect "none saved, rolls:" with the four new keys). Run `SDL_VIDEODRIVER=dummy python3 main.py --persist --ticks 25920 --speed 1000 --data-dir <scratch>` (as block 6, 2592 sim s).
   - Record in one decisions row: the rolled traits (all keys), born workers, `food_in_d`, mean hunger if the stats give it, hunger deaths, `dead_larvae`, eggs laid, scouts, and block 6's numbers from the same kind of run (decisions, "Phase 11 block 6 feature run": born 100, `food_in_d` 1.67, hunger deaths 0, `dead_larvae` 1) beside them. The live farm keeps running, so the copy is newer than block 6's; say so. A hunger death rise or `food_in_d` under 1.4 goes into status as an open minor for the review, not a second run.
4. **Push, CI, docs.** Files: `docs/decisions.md`, `docs/status.md`, `docs/owner-review.md`, `docs/roadmap.md`, `docs/owner-todo.md`, this plan's Next steps.
   - Push `dev`, wait once for the push run, fix failing tests at most twice (the cause, never a new seed). Then dispatch without waiting: `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle`; run id in `docs/status.md`. If refused, write the command in `docs/owner-todo.md`.
   - Docs: decisions rows (ranges, the reads, `HALVES_DIFF`, the run); status (block 7 built, run ids; phase 11 then has every block built, review next); owner-review entry for the ranges (provisional overnight) and any build choice beyond this plan; roadmap phase 11 line "block 7 built"; owner-todo device check: other worlds (`--seed 1 --new-world` and so on, or a lifecycle dispatch with another seed if the owner adds the input) to see slow and fast layers.
   - No `tools/perf.py` run: a few dict reads, no draw change.

## Live-save check

Step 3: one headless run on a copy of the live save, 25920 ticks at dt 0.1. Balance compared with block 6's run on the same kind of copy. The CI lifecycle run (dispatched in step 4, judged by the review) is the long balance check.

## Time budget

About 30 minutes. One headless run on the Pi (step 3, under 15 minutes; block 6's same run fit). No perf runs, no grow runs, no extra seeds. The build waits only for the CI push run; the lifecycle job (up to 3 hours) is dispatched and judged by the review.

## Data model

- Colony `traits` dict gains (additive; missing keys rolled from the seed, saved values win): `"lay_pace": float, "scout_p": float, "trip_len": float, "keen_share": float`.
- Config ranges (provisional overnight): `TRAIT_LAY_PACE` (0.85, 1.2), `TRAIT_SCOUT_P` (0.08, 0.18), `TRAIT_TRIP_LEN` (0.85, 1.2), `TRAIT_KEEN_SHARE` (0.2, 0.4). Drawn uniform in this order after block 6's draws.
- `tools/lifecycle.py` `HALVES_DIFF` 0.30. No new stats, no new save keys outside `traits`.

## Effects on other areas

- Live farm: on its next start it rolls all traits once (block 6's and these); workers already there keep their keen flag; the laying pace changes only the next intervals.
- CI: lifecycle, soak and nests run rolled worlds with the new keys; seed 42's block 6 values stay the same.
- Tests: traits off by default (conftest); `base()` keeps today's numbers and rng draws.
- Runner, other modules, autostart, perf: none.

## Skills and rules the builder must load and keep

- CLAUDE.md Checks and Workflow: pyflakes plus only the step's test files on the Pi; push `dev`, wait once for CI; one headless run under 15 minutes; never write to `/home/pi/farm-data`.
- Traits draw only from their own stream; new draws only appended; multipliers never add colony rng draws.
- Saved data: format 1, additive keys only, read with defaults.
- Never fix a failing test by pinning another seed; no em dashes; plain commit messages without attribution.

## Out of scope

- Traits on screen (owner: nowhere).
- Phase 12, and the merges of phases 10 and 11 to `main` (owner).

## Left out on purpose

- A trait on the colony's level (`BROOD_PER_WORKER`, `LAY_MARGIN_D`, `FOOD_MAX`): the lifecycle mean and peak rules judge the level; pace is enough personality.
- A trait on the claustral laying (`LAY_EVERY_D`, `FIRST_CLUTCH`): founding is the riskiest stretch; it stays the same for every world.
- `SCOUT_FAR` or `SCOUT_TIME` traits: scout share and trip length already cover boldness; `SCOUT_FAR` was tuned for trail spread (phase 9 fix 2).
- A dig threshold trait (`THETA_KEEN`, `KEEN_SLACK`): the keen share alone moves dig eagerness without changing the role engine.
- A demo: nothing new on screen.
- A perf run: no draw or tick cost change.

## Decisions

All provisional (overnight), except the lifecycle rule; recorded in `docs/owner-review.md`.

- Growth pace: open-colony laying interval times `lay_pace` 0.85 to 1.2 (up to 15 percent faster, 20 percent slower); claustral laying unchanged.
- Forage boldness: `scout_p` 0.08 to 0.18 (today 0.125), search time times `trip_len` 0.85 to 1.2.
- Dig eagerness: `keen_share` 0.2 to 0.4 (today 0.3), for workers hatched from now on.
- Lifecycle levels rule: `HALVES_DIFF` 0.30 (owner, 2026-12-23, settled).

## Next blocks

None: block 7 is the last block of phase 11. After its review, phase 11 is done; merges of phases 10 and 11 wait for the owner.

## Next steps

Review round 1: no blocking findings (`docs/plans/phase-11-block-7-review.md`). Phase 11 is done. The merges of phases 10 and 11 to `main` wait for the owner; device checks are in `docs/owner-todo.md`.

When the owner is ready (phase 10 first, then phase 11; check `gh run list --branch dev --limit 3` is green):

```
git checkout main && git merge --no-ff dev -m "Merge dev into main"
```
```
git checkout dev
```
