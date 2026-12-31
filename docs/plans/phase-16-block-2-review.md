# Review phase 16 block 2

Plan: `docs/plans/phase-16-block-2.md`.

## Round 1, 2026-12-31, against main...HEAD (ea1a5d2)

1. [minor] modules/antfarm/spider.py:103 (`_gone`, called at :299), the `--spider` demo removes the spider in any state once it is 100 cells right of the entrance, and it picks prey up to `SPIDER_SEE` beyond where it stands. Reproduced with an ant 125 cells right of the entrance: the spider vanishes during the stalk. By the code the same happens in a leap or a meal, and then the eaten ant leaves no body. Only the demo, which the device check uses; a normal visit leaves past the world's edge, where no ant is. Fix: in the demo, leave only in run, stop or flee.

Checked and fine:

- CI push run 52892581499 (ea1a5d2, HEAD) and 52891931849 (82d752c, the last code commit) passed.
- CI lifecycle: the build's run 52892543573 failed with "no rows with m_colony_n 1". Its first colony was gone by about 150000 s, and its rows had been rotated out of the stats. Judged not from this block: the weather comes from the real clock, so runs differ by start time. Two runs of 3000000 ticks on the block (52893970895) and on the commit before it (52893984462) match in every column but save size, as no spider comes under 40 workers. A second full run on HEAD, 52895033444, fails only "levels off" (mean 32.2), as the plan allows; it had 3 raids and 4 spider deaths, peak 53, the queen died of age and a new world started.
- Worst tick: the raid check's 122 to 359 ms is not from the raid. On a copy of the live save on the Pi, 9000 ticks without any spider peaked at 314 ms (path field rebuilds), with spiders called every 90 s at 186 ms.
- The states, caps, alarm, defence, fallen bodies, drawing, camera event, end card row, save keys and the raid tool match the plan; the raid numbers are within "Done when". Spider and alarm choices draw from `col.spider_rng`. An ant killed while carrying spoil, a body or a pupa drops it as before. The three screenshots are there and match demo look A. No attribution in commits, no em dashes in the diff.

Verdict: No blocking findings
