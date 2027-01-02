# Event sign: review

## Round 1, 2027-01-02, against main...HEAD (4359e41)
1. [blocking] modules/antfarm/sign.py:95, the hollows count takes every open record of `world.hollows`, earthworm tunnels included. A worm that visits the nest opens its own tunnel (`earthworm.extend`, `world._open_hollow`), so the list says "The ants broke into an old hollow" and the board shows "Old hollow the ants broke in" for 3 minutes, though there is no old hollow and the ants broke into nothing. Reproduced: a record of kind "worm" turning open gives both. Fix: leave out kind "worm", as `colony.stats` does (colony.py:1688), with a test.
2. [blocking] modules/antfarm/sign.py:200, a calm event under way is returned before the quiet hint, so the 10 minute hint never shows while a flood, big prey or earthworm is on the board. A flood stands for hours (rise, 900 to 3600 s standing, 7200 s soaking away) and a spider may come all that time; only the 3 minute hint is left. Plan "Done when" and the owner's decision ask for the quiet hint from 10 minutes before. Reproduced with `spider_wait` 500 and each of the three: `hint` is QUIET, the board shows the event. Fix: put the quiet hint above the calm events (under the threats, the close hint and the short flash), with a test.
3. [minor] modules/antfarm/sign.py:181, the flood is saved but the sign's open events are not, so a restart during a flood notes "Flood in the lowest room" a second time in the saved list.
4. [minor] modules/antfarm/sign.py:107, the board says "Spider is out hunting", the design sheet the owner chose from says "Spider is hunting near the nest". `.screenshots/event-sign/real-states.png` was built from a hand written line with the sheet's words, so it does not show the real one. "Out hunting" fits a spider that stalks far from the nest; keep it or take the sheet's words.

Checked and fine: CI push run 53222115826 on 4359e41 passed (4 test jobs; soak, lifecycle and nests not run on a push). The sign only reads the colony and draws no number from its streams; `news` is additive and read with a default; the list outlives a restart and a new colony; a tap on the board or on the open list drops no food and its second tap does not zoom; held-up spiders and beetles give no hint; queens coming back are counted before the flight ends; the board and list are redrawn over a freshly blitted view; screenshots of the board, its five states and the list match look B (dark warning board as decided in the plan); no em dashes, no attribution in the commits.

Verdict: fix the findings above

### Fixes
1. Fixed (087f73f): a worm's tunnel does not count, with a test.
2. Fixed (087f73f): the quiet hint now shows over a flood, big prey, earthworm or flight; test for the first three.
3. Fixed (087f73f): the first look after a restart takes the entry already in the list, with a test.
4. Kept: "Spider is out hunting", since it often stalks far from the nest (planner, provisional; the owner was told and can change it).

## Round 2, 2027-01-02, against main...HEAD (057cd7a)

Verdict: No blocking findings

Checked and fine: CI push run 53223259662 on 057cd7a passed, and 53222856506 on 5dbd0d6 (the round 1 code fixes) passed (4 test jobs each; soak, lifecycle and nests not run on a push). Round 1 finding 1: a hollow of kind "worm" is no longer counted, other kinds still are, with a test. Finding 2: the quiet hint now stands above the calm events and under the threats, the close hint and the short flash; a flight already holds both threats up, so the hint cannot hide it; tests for flood, big prey and earthworm. Finding 3: the first look after a restart takes the matching entry in the saved list and the next flood is noted again, with a test; spiders and beetles are not saved, so no old count is lost by it. Finding 4: the wording is kept, provisional, the owner can change it. The fix touched only `sign.py` and its tests.
