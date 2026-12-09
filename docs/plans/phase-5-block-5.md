# Phase 5 block 5: no laying past what the colony can feed, even with a full store

## Goal

The colony settles without starvation waves. Lifecycle run 48255191991 (dev at 3264650, seed 42, 2026-12-09) still fails:
- 83 of 224 born workers starved, up to 21 in 10 days;
- the peak reached 86, and workers plus brood reached 121 (limit 120);
- the two halves of the window differ by 22 percent.

Larvae now do much better (18 of 244 died, was 114 of 377).

The cause is in the stats. The exception `food_ok` takes when the store is near full (`FOOD_SURPLUS`, block 4 round 1) opens the gate whatever the need:

| Day | Store | Coming in, per day | Needed, per day | Laying | Workers | Brood |
| --- | --- | --- | --- | --- | --- | --- |
| 150 | 2.97 | 0.385 | 0.62 | on | 28 | 54 |
| 165 | 2.96 | 0.472 | 0.72 | on | 40 | 60 |
| 180 | 2.84 | 0.475 | 0.83 | off | 60 | 60 |

Then 79 workers hatch, food goes to 0 by day 195, and 49 starve by day 210. The same happens at days 345 to 360.

The exception exists for a real reason: with a full store foragers rest, so measured intake drops to about what is eaten, and without it the queen would never lay again (the round 1 finding). So the rule must estimate what the colony could bring in when foragers are idle, not open the gate.

The data shows the colony's true intake tops out at about 0.45 to 0.48 food a day, even with 49 to 71 foragers out at days 195 and 345. Food sources on the surface are the limit (`m_food_items` 0 to 2).

## Done when

- `food_ok` no longer returns True only because the store is near full. With the store at or above `FOOD_SURPLUS * FOOD_MAX`, intake counts as `food_in_d * FULL_HEADROOM`: idle foragers could bring a little more. Otherwise it counts as `food_in_d`. The gate stays `intake >= food_need_d(...)`.
- A brood cap that grows with the colony slows the pipeline: `len(brood) <= BROOD_PER_WORKER * workers + BROOD_BASE`. It lives in `brood_ok`, next to the per-nurse and safety rules. So a small colony cannot stack up 60 brood before the food gate sees the cost.
- `tests/test_trails.py::test_refusal_waits` passes. It fails on dev today, on CI and on the Pi. Find the cause: a test fault, or a real change from block 4 or the weather. Fix the right side, and say which in decisions.
- **Tests:**
  - a full store with intake below need does not lay;
  - a full store with intake above need lays;
  - the stall case from block 4 round 1 (full store, idle foragers, intake equal to use) still lays slowly through the headroom;
  - the brood cap at its edge.
- **Lifecycle:** the builder cannot run it. Status gives the push and run commands. Target: hunger deaths at most 10 percent of born, the safety limit never reached, the two halves within 15 percent.

## Numbers (planner values; the lifecycle run judges)

| What | Value | Constant |
| --- | --- | --- |
| Intake counted with a full store | `food_in_d` × 1.15 | `FULL_HEADROOM` |
| Brood per worker | 0.4 | `BROOD_PER_WORKER` |
| Brood allowed with no workers | 8 | `BROOD_BASE` |

A rough check at day 150:
- Intake 0.385 × 1.15 = 0.44 against a need of 0.263 + 0.02 + 0.00625 × brood. Laying stops at about 25 brood, not 60.
- At 60 workers the cap allows 32 brood, and the food gate (0.475 × 1.15 = 0.55 against 0.43 + 0.02 + 0.00625 × brood) stops at about 16.
- So the colony should creep toward about 65 and settle, instead of jumping to 86.

## Steps

1. **The trails test.**
   - Find why `test_refusal_waits` fails (`trail_ignores` stays 0 after the first update), and fix it.
   - Check: `python3 -m pytest -q tests/test_trails.py`.
2. **The gate with headroom and the brood cap.**
   - `brood.food_ok` and `brood.brood_ok` as in Done when, with the constants in `config.py`. Remove `FOOD_SURPLUS` as a bypass, keeping it as the "near full" line for the headroom.
   - Tests in `tests/test_level.py` (the four cases in Done when) and `tests/test_brood.py`. Fix tests that pinned the bypass, and say which.
   - Check: `python3 -m pytest -q tests/test_level.py tests/test_brood.py tests/test_food_trend.py tests/test_opening.py tests/test_nursing.py tests/test_forage.py`.
3. **Docs.**
   - `docs/decisions.md`: the numbers, and why (the table above).
   - `docs/status.md`, at most 500 words, with the push and lifecycle commands waiting.
   - The builder does not push. Commit.

## Data model

None. Config: `FULL_HEADROOM`, `BROOD_PER_WORKER`, `BROOD_BASE` added; `FOOD_SURPLUS` no longer a bypass.

## Effects on other areas

None outside the laying rule. The live farm is unchanged until it is updated.

## Skills and rules the builder must load and keep

- CLAUDE.md: work on `dev`, plain commits with no attribution, no em dashes, light checks only, no push.
- Every chance uses `colony.rng`. Old saves load.

## Out of scope

- Food sources and foraging amounts (phase 5 blocks 1 to 3).
- The judge's thresholds.

## Left out on purpose

- **Laying scaled smoothly by the surplus:** try the headroom and the cap first. If this run still swings, the next block tries it.

## Decisions

- The owner chose to fix and re-run after run 48255191991 (2026-12-09). Planner: the headroom and the brood cap, instead of only removing the bypass, which would stall a full colony.

## Next steps

Review round 1: no blocking findings. Owner: push and run the lifecycle check:

```
git push origin dev
```
```
gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle
```

Next block (phase 4 block 4, terrain look B, planned and not built):

```
/clear
```
```
/model sonnet
```
```
/build docs/plans/phase-4-block-4.md
```

Or unattended, in the terminal:

```
pwsh scripts/run-block.ps1 docs/plans/phase-4-block-4.md -OpusEffort medium
```

Detached, no questions:

```
setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-4-block-4.md -NoQuestions -OpusEffort medium > .run-block/phase-4-block-4.log 2>&1 &
```
