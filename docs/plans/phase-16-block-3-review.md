# Review: phase 16 block 3, big prey

Plan: `docs/plans/phase-16-block-3.md`.

## Round 1, 2026-12-31, against main...HEAD (7107bc1)

1. [blocking] modules/antfarm/bigprey.py:266 (`run_grip`), an ant's place on the body comes from its index in `q.foes` and `BIG_SLOTS` alternates head end and tail end, so when one biter leaves (report, hunger, alarm, death) every ant after it gets the other side and walks across the body. Reproduced with 5 biters on a caterpillar: the first left for help and all 4 others changed place (offsets -8, 5, -5, 2 became 8, -8, 5, -5), walking for about 3 s without biting. With under 6 biters one may leave every `BIG_REPORT_S` (6 s), so about half the biting time can go and the swarm runs to and fro. Fix expected: each ant keeps the place it got when it grabbed on (the lowest free one), and a test that removing one biter leaves the others' target columns unchanged.
2. [minor] modules/antfarm/bigprey.py:91 (`spawn`), a prey can come, and stay, where no forager walks: beyond the open mouth of an extra exit. On a copy of the live save (31 Dec, 73 workers) an exit was dug at 32 to 41 cells left of the entrance within 300 sim s; a grub then crawled 46 to 134 cells left for 900 s and no forager came within reach on the surface except one scout and two carriers (none tried to grab). A caterpillar hunt on the same copy also ended without a kill. The traffic rule is older than this block; a placement that avoids a stretch behind a mouth would fix it for the prey.

Checked and fine:

- CI push runs 52900393760 (75837af, the last code commit) and 52901139520 (7107bc1, HEAD) passed.
- CI lifecycle run 52901097419 (75837af) fails only "levels off" (mean 33.0), as the plan allows. Queen died of age, new world started, winter 28 of 28.
- Food items with a length (index, touch, take, spawn gap and cap, save key `dir`), the living prey's states and conditions, `--hunt`, the spider demo fix, the swarm's ways out, recall, share, alarm, captions, camera events, drawing (no `_build_blits` for a moving body, segments on their own ground), `tools/hunts.py` and the docs match the plan. Prey choices draw from `col.big_rng`. The three screenshots are there and follow demo look A; the green caterpillar is faint against green plants (already a device check). No attribution in commits, no em dashes.
- "Done when" 80 percent of loads taken failed in 3 of 6 hunts in the build. Already recorded as an open owner decision; not counted as a finding. Not rerun as a full check.

Verdict: fix the findings above

### Fixes

1. Fixed (b72e668): each ant keeps the lowest free place it got when it grabbed on; test added.
2. Fixed (b72e668): no prey comes behind an open mouth. When mouths on both sides leave less than `BIG_NEAR` of room, it comes closer to the entrance, between the two (provisional, `docs/owner-review.md`).
