# Phase 9 fix 4: try A reverted, nurses come for grown larvae too, early growth for the halves rule

## Why

- Goal: the owner's decision of 2026-12-22 (`docs/roadmap.md` phase 9): revert try A of fix 3 (`FEED_BOOST` 3.0, `NURSE_LARVAE` 4; that run's mean 46.1 passed, only the halves rule failed at 32 percent), then retune early growth so the halves match, judged on the full CI lifecycle run, with the workers at queen day 170 recorded. If the judge still fails after the tries, record it as known and go on to block 3. The judge does not change.
- Evidence (the kept stats of CI lifecycle runs 50695671808, values of fix 3, and 50702598776, try A; read by the planner on 2026-12-22):
  - The store is full (2.96 to 3.0) at every 20-day mark from day 155 to 400 in both runs. Food is not what holds the colony back.
  - Nurses are 0 to 4 for most of the first half while 5 to 18 workers are idle. `feed_cover` swings from 0.03 to 1.0. Dead larvae are 6 of 40 laid by day 155.
  - Run 50695671808, workers by queen day: 9 (155), 17 (180), 22 (200), 26 (240), 32 (260), 43 (300), 50 (340), 62 (400). That is steady growth through the whole window, so the first half (37.4) sits far under the second (54.8).
  - The cause is in `modules/antfarm/roles.py:52`. The nurse stimulus counts only larvae with `fed < 1.0`. A grown larva (`fed` 1.0) waits until `LARVA_D` (18 days; `LARVA_FEED_D` is 12) and gets hungry on the way (`LARVA_STARVE_D` 6, danger from 0.5). `feed_order` and `feed_cover` count it (`fed < 1.0 or hunger > 0`), but the stimulus does not. So nurses leave while larvae still need food, larvae starve, and few nurses means few brood allowed: `brood_ok` caps the brood at `BROOD_PER_NURSE * max(1, nurses)` (8 with 0 or 1 nurse). Laying stalls in a young colony, which explains the slow first half.
  - Fix 3's headless young-colony check and the CI run agree up to day 195 (24 against about 24), so a headless run on the same seed is a fair guide for the early part. The window from day 250 is only seen on CI.
- Alternative: raise the birth rate or `BROOD_PER_WORKER`. Both treat the symptom: the brood stays capped by the nurse count, and larvae still starve. A larger `BROOD_PER_NURSE` is kept as the one second lever if the stimulus change alone grows too slowly.
- Risk: more nurses in a big colony means fewer foragers. The old-colony check (73 workers) records nurses, foragers, food in and the store. Faster early growth may overshoot and fall, which fails the halves the other way. The CI run shows it.
- How we will know: the CI lifecycle judge passes, or after the allowed tries its lines are recorded as known.

## Goal

Try A is reverted. Every larva that wants food (the same set `feed_order` uses) draws nurses. A young colony keeps its larvae fed and grows early enough that the two halves of the window from day 250 match. The CI lifecycle judge decides.

## Done when

- `FEED_BOOST` 3.0 and `NURSE_LARVAE` 4 in `modules/antfarm/config.py`, with their comments.
- One helper in `modules/antfarm/brood.py`, `wants_food(b)`: True for a larva with `fed < 1.0` or `hunger > 0`. It is used by `feed_order`, by the `feed_cover` need count in `feed_open`, and by the nurse stimulus in `roles.decide`, so the three always agree.
- The nurse stimulus is `min(1.0, wanting / (NURSE_LARVAE * max(1, nurses)))`, where `wanting` counts larvae for which `wants_food` is True. The queen term stays.
- Tests in `tests/test_roles.py`: a grown larva (`fed` 1.0) with hunger 0.3 raises the stimulus; a grown larva with hunger 0 does not; the existing cases still pass.
- Young-colony check (headless, on the Pi, one run per try): `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --new-world --persist --test-workers 0 --ticks 2000000 --speed 1000 --data-dir <scratch dir>`, started in the background and waited for by PID. From its `stats.jsonl`, record workers, nurses, idle, brood (eggs, larvae, pupae), `feed_cover`, `dead_larvae` and `laid` at queen day 155, 170, 200 and the last row. Compare with run 50695671808 above (9, 17 at 180, 22 at 200; nurses 0 to 4; dead larvae 9 by day 200).
  - Aim: at least 30 workers at queen day 200 and dead larvae no higher than 9 by then.
  - If the aim is missed, the one second change allowed: `BROOD_PER_NURSE` 8 to 12, with one more young-colony check. Record both tries.
- Old-colony check (the live-save check, balance changes): a copy of `/home/pi/farm-data.backup-2026-12-11-before-new/antfarm/save.final.json` (73 workers), 2592 sim s at dt 0.1, on 4c2c3c5 and on the new code, as fix 3 did. Record workers, nurses, foragers, idle, hunger deaths, mean worker hunger, `dead_larvae`, mean `feed_cover`, store, `food_in_d`, `food_use_d`. Expected: no hunger deaths added, `dead_larvae` no higher, store above 2.0.
- Perf: `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain`, numbers in the decisions row (the stimulus now walks the brood once more per role pick; expected flat).
- The CI full suite is green on the pushed commit.
- The CI lifecycle run, started after the push: `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle`, waited for with `gh run watch <id> --exit-status`. Record every judge line, and from its kept stats (`gh run download <id>`) the workers at queen day 170, 200, 250 and 400.
  - Pass: say so in status and decisions.
  - Fail: record the lines. Tries: this build is try 1. Review round 1 may ask for one more try (try 2) in the fix, only with a value from this plan (`BROOD_PER_NURSE` up to 12, or `NURSE_LARVAE` back to 4 if the build changed it, never the judge or the ramp). After try 2, or if the review asks for none, the result is recorded as known in decisions and status (owner rule, 2026-12-22) and the next block is block 3. The review treats a recorded known failure as not blocking.
- Light checks pass on each step's test files.

## Steps

1. Revert try A (`modules/antfarm/config.py`).
   - `FEED_BOOST` 3.0, `NURSE_LARVAE` 4. Tests that read these constants follow them; fix any test that hard-codes 5.0 or 8.
   - Check: `timeout 300 python3 -m pytest -q tests/test_roles.py tests/test_nurse_feed.py`, then `python3 -m pyflakes modules/antfarm`.

2. Nurses come for every larva that wants food (`modules/antfarm/brood.py`, `modules/antfarm/roles.py`, `tests/test_roles.py`).
   - `wants_food(b)` and its three uses, as in Done when. `roles.py` already imports from the package; import `brood` there without a cycle (`brood` does not import `roles`; check).
   - Tests as in Done when.
   - Check: `timeout 300 python3 -m pytest -q tests/test_roles.py tests/test_nurse_feed.py`, then `python3 -m pyflakes modules/antfarm tests/test_roles.py`.

3. Young-colony check and, only if needed, the second lever (`modules/antfarm/config.py`).
   - Run the young-colony check on the new code. If the aim is missed, set `BROOD_PER_NURSE` 12 and run it once more. Keep the better try; record both.
   - Commit only if a value changed. Check (when a value changed): `timeout 300 python3 -m pytest -q tests/test_level.py tests/test_roles.py`, then `python3 -m pyflakes modules/antfarm`.

4. Old-colony check and perf (no code; numbers for step 5).

5. Docs, push, CI (`docs/decisions.md`, `docs/status.md`).
   - One decisions row: the cause, the change, the young-colony tries, the old-colony check, perf.
   - Push `dev` (`git push origin dev`), wait for the suite. Start the lifecycle run, wait, and add its judge lines and the workers at day 170, 200, 250 and 400 to the decisions row and status.
   - Status: fix 4 built, its lifecycle result, and next: review of fix 4, then block 3.

## Live-save check

The old-colony check in Done when (a copy of `save.final.json`; the farm's data stays on the Pi). The live farm's own save is a young sealed colony (colony day about 26 when restarted on 2026-12-20), where nursing has not started, so it shows nothing for this fix.

## Data model

None. No new save keys; `wants_food` is a function. Config values only change as above.

## Effects on other areas

- Runner, autostart, other modules: none.
- CPU: one more pass over the brood list per role pick (brood under 60 items), and `feed_order` and `feed_open` use the same test as before. Perf checks it.
- Lifecycle: more nurses while larvae wait to pupate, so more brood allowed and fewer larval deaths in a young colony; in a big colony a few more nurses and fewer idle ants.
- Block 3 (prey to larvae, brood piles by stage, queen tenders) builds on this feeding flow.

## Skills and rules the builder must load and keep

- `CLAUDE.md`: work on `dev`, light checks only, plain commits with no attribution, no em dashes, one push of `dev` at the end.
- Block 1's books: every unit of food is counted once in `food_in` and once in `food_used`. Food in a crop is neither in the store nor used.
- Waiting: tests in the foreground with `timeout`; the young-colony and old-colony runs in the background, waited for by PID; CI with `gh run watch`. Never `until ! pgrep -f`.
- The farm's save never goes to GitHub; scratch copies go in the scratchpad.

## Out of scope

- The judge (`tools/lifecycle.py`) and the growth ramp (`RAMP_MIN` stays 1.0).
- Block 3 work: prey, piles by stage, the queen walking.
- Deploying to the live farm (after the review).

## Left out on purpose

- Birth rate (`LAY_EVERY_D`) and `BROOD_PER_WORKER`: the brood is capped by the nurse count, not by these.
- A higher hunger threshold for asking (count a larva only above some hunger): the feeding loop already feeds any larva with hunger above 0, and the stimulus should match it.
- Eggs and pupae in the nurse stimulus: their care (`cared`) does not depend on nurses today.
- Headless runs of the whole life on the Pi: a long check; the CI run judges.

## Decisions

- Owner, 2026-12-22: revert try A, retune early growth for the halves rule, judge on the full CI lifecycle run, record workers at queen day 170; if it still fails, record it as known and go on to block 3; the judge stays.
- Planner, 2026-12-22: the lever is the nurse stimulus (cause found in the CI stats), with `BROOD_PER_NURSE` up to 12 as the only second lever. Provisional (overnight): "the tries" are try 1 in the build and at most one more in fix round 1 (`docs/owner-review.md`).

## Next steps

```
/clear
```
```
/model sonnet
```
```
/build docs/plans/phase-9-fix-4.md
```
```
pwsh scripts/run-block.ps1 docs/plans/phase-9-fix-4.md -OpusEffort medium
```
```
setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-9-fix-4.md -NoQuestions -OpusEffort medium > .run-block/phase-9-fix-4.log 2>&1 &
```
