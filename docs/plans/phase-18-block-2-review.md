# Review: phase 18 block 2 (earthworm)

## Round 1, 2026-12-31, against main...HEAD (03a76d1)
1. [blocking] modules/antfarm/earthworm.py:363, `allowed` works out `falling` for every worm tunnel on every tick, also while the wait of 12 to 24 hours runs. For an opened tunnel `falling` goes through `_loose`, `contacts` and `_beside` over all its cells (line 280). Stumps are kept for good, so this never stops. Measured on a copy of the farm's save on the Pi: 0.9 ms a call with a finished stump of 153 cells, about 4 ms with a tunnel of 560 to 595 cells; mean tick without falls 8.7 ms against 5.0 ms on the same copy without a worm. On CI the lifecycle run 52984056464 spent 2845 s in ticks and took 49 minutes, against 1017 s and 19 minutes for run 52967195909; the mean tick was about 0.9 ms with two or three open stumps and 0.09 to 0.15 ms without an open one. This breaks the plan ("nothing per tick without a worm") and the rule to stay light on CPU. Fix expected: with no worm and nothing to fall, a tick does not walk any tunnel's cells (for example keep the answer per record, worked out at most once a sim second or in `fall`; a finished stump is not worked out again every tick), the wait before the next worm still starts when the last tunnel has stopped falling, and a test that counts the calls over many ticks with a finished stump.
2. [minor] modules/antfarm/earthworm.py:308, each fall of an opened tunnel changes `world.version`, so every 4 s the nav fields are built again (about 55 ms each on the Pi, several in one tick). Same copy of the farm: 99th percentile of the tick 198 ms while falling against 29 ms without a worm, for the whole fall. This is also what the 350 ms tick of the build's check is made of: single ticks of this kind happen without a worm too (worst 221 ms). Fix expected, if done: several cells at once, less often, at the same pace.
3. [minor] tests/test_earthworm.py:237, the plan's step 3 asks for each reason of `allowed`; winter (`indoors`), the beetle's burrow and an ended colony are not tested.

Checked and fine: push CI run 52983041634 on f66b1b5 (last build commit) passed, as did 52984129729 and 52984144022 (docs only). Soak run 52983997084 passed (one worm, past). Lifecycle run 52984056464 fails only "levels off" (mean 33.9), as the plan allows; six worms, no hunger deaths. Routes keep out of the forbidden cells; 40 visits on the hand made nest left no unreachable cell after the fall; on the farm copy a visit route fits in 18 of 120 tries and a passing one in 25, the test save has no wall the worm may use. The present farm gets no worms (`world.worms` defaults False), the save and old saves, the director and caption with the worm as the event's ant, the redraw of swapped cells, stats, flag, tool, README, decisions and device check. The screenshots match look A of the demo.

Verdict: fix the findings above

### Fixes
1. Fixed in 4c76f6e: whether an opened tunnel still has cells to fall is kept per record (worked out once, then by `fall`), and a finished stump is looked at once a sim minute. Test counts the calls.
2. Fixed in 4c76f6e: an opened tunnel falls 4 cells every 16 s instead of 1 every 4 s, so the same pace with a quarter of the new nav fields. Not measured again on the farm copy.
3. Fixed in 4c76f6e: winter, the beetle's burrow and an ended colony are tested.

## Round 2, 2026-12-31, against main...HEAD (44fcbae)

No findings.

Checked and fine: push CI run 52992009185 on 44fcbae (holds 4c76f6e) passed. Round 1 fix 1: a finished stump is looked at once a sim minute, a sealed tunnel is not walked to be asked whether it still falls, the cache is filled again after a load, and the wait for the next worm runs beside a finished stump and only starts after the last cell. The one minute before a side passage is marked is far inside the five colony days before a passage may be packed. On the test save on the Pi the earthworm's step took 0.044 ms a tick with three finished stumps (272 cells, placed by a script) and 0.015 ms with none. Fix 2: 4 cells every 16 s is the planned pace, recorded as a provisional decision; its slow ticks were not measured again on the farm copy. Fix 3: winter, the beetle's burrow and an ended colony are tested.

Long checks run again in this review on 44fcbae: soak 52993144487 passed; lifecycle 52993139535 fails only "levels off" (mean 33.9, as before the fix, allowed by the plan). Its simulation took about 29 minutes, against 49 before the fix and 19 for run 52967195909 without an earthworm. With open stumps its mean tick was 0.33 to 0.48 ms (before the fix 0.46 to 0.89). The rest was not traced: it was already about 1.5 times slower than run 52967195909 in the first tenth, before any stump, so part of it is likely the runner, and no code outside `fall` walks an opened tunnel's cells on a tick.

Verdict: No blocking findings
