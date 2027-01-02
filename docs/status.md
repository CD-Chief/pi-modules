# Status

Read first. Detail: decisions.md. Device checks: owner-todo.md.

Updated 2027-01-02 (phase 19 block 3: review round 1 fixed).

## Where we are

`main` (3e53cba, 2026-12-31) has everything up to phase 18 block 1. Phase 18 block 2 and phase 19 block 1 (both reviewed) are on `dev`, not merged.

Live farm: on 3ae471d (2027-01-02, up to the event sign; world from 2026-12-25), see `docs/live-farm.md`.

## Next

Faster simulation (`docs/plans/faster-simulation.md`): built and reviewed 2026-12-31 on the PC, round 1, no blocking findings, the one minor fixed. Same seeded results; times in `docs/decisions.md`. Nothing new is saved. Not measured on the Pi yet. The long CI runs on the code before and after the block give the same colonies, so its two fails are not from this block (`docs/decisions.md`). Long runs gain only about 1.2 to 1.3 times.

Faster ants (`docs/plans/faster-ants.md`): built 2027-01-01 on the PC, review round 1 (2027-01-02), no blocking findings, the one minor fixed (a test that could not fail). Same seeded results on four saves, 1.4 to 2.3 times faster (`docs/decisions.md`). CI push run 53052626701 and soak 53052668121 passed; lifecycle 53052664523 and nests 53052660917 give the same colonies as on 3d17dbc, with the same known fails, 1.7 to 1.9 times faster on runners of the same speed. Done on `dev`, not merged, not measured on the Pi.

Phase 18 block 2 (earthworm): review round 2, no blocking findings. Phase 18 is done on `dev`; device check in `docs/owner-todo.md`, the merge of block 2 waits for the owner. CI on 44fcbae: push run 52992009185 and soak 52993144487 passed, lifecycle 52993139535 fails only "levels off" (mean 33.9; 29 minutes).

Phase 19 block 1 (crossing entrances): built 2026-12-31 (`docs/plans/phase-19-block-1.md`). On a copy of the farm's save 100 percent of the wandering arrivals crossed the founding mouth and 97 percent the exit; CI push run 53007317048 passed (soak and lifecycle not run); device check in `docs/owner-todo.md`. Review round 1: no blocking findings; one minor can wait (an ant found past the middle of a narrow mouth is sent back). 

Phase 19 block 2 (real food in the nest): built 2027-01-01 on the PC (`docs/plans/phase-19-block-2.md`), reviewed 2027-01-02: round 1 fixed, round 2 no blocking findings (`docs/plans/phase-19-block-2-review.md`). The store is real pieces and honeydew, and the colony digs as many food rooms as it needs. On a copy of the farm it dug two more (852 and 88 cells) and came out of winter with 1.6 to 1.9 food, against 0.1 to 0.9 before. CI on aa4f0c7: push run 53164946549 passed; lifecycle 53164949353 and nests 53164952808 fail on the same known size checks as 7d29571, with about the same colonies (`docs/decisions.md`). Peaks 46, 56, 52 and 58; the plan asked for at least 50, so lifecycle (52 before) misses it. Not measured on the Pi. CI push run 53217703893 on 321412c passed. Done on `dev`, not merged. The long runs repeated on 2597bb6 after the fixes (lifecycle 53218330283, nests 53218333606) give the same peaks, means and food rooms. Left: the missed peak, the owner's to weigh before a merge.

Phase 19 block 3 (honeypot ants): built 2027-01-02 on the PC (`docs/plans/phase-19-block-3.md`), reviewed 2027-01-02: round 1 fixed (`docs/plans/phase-19-block-3-review.md`), among them a crash when a honeypot did not reach its place in time. On a copy of the farm (before the fixes) 4 ants hang, are filled and drunk from, and nobody starved; tick and draw within the spread (`docs/decisions.md`). Screenshots in `.screenshots/phase-19-block-3/` match the sheet. Not measured on the Pi; device check in `docs/owner-todo.md`. CI push run 53271565225 on f48f029 passed; nests run 53271944838 keeps to block 2 (fails the same three checks, not counted); lifecycle run 53271941702 failed on the crash and is repeated after the fixes (run 53275577562, on the fixed code), for the next review to judge. CI push run 53275266825 passed. Next: `/review-block docs/plans/phase-19-block-3.md`. After it block 4 (breaking food down), the last of the phase, still to plan.

Event sign (`docs/plans/event-sign.md`): built 2027-01-02 on the PC, reviewed 2027-01-02: round 1 fixed, round 2 no blocking findings (`docs/plans/event-sign-review.md`). Done on `dev`, not merged. Kept, provisional: the board says "Spider is out hunting", the design sheet "Spider is hunting near the nest" (the owner can change it). CI push run 53223259662 on 057cd7a passed. A wooden board at the top left: the next season or flight, two vague hints before a spider or beetle, what is going on, and on a tap the last six events (saved). The simulation is the same with it on or off. Not measured on the Pi; device check in `docs/owner-todo.md`.

Phases 15, 16 and 17 are done and merged; device checks in `docs/owner-todo.md`.

Open: on 9cf3bb7 all three nests worlds peak at 53 to 57 workers and miss the 60 (a7458bf: 60, 60 and 29), and the lifecycle mean is 27.6 (44fcbae: 33.9). Cause not known.

Known CI fails, both owner decisions: lifecycle "levels off" (mean 32.4, run 52868103477) and nests world 2 under 60 workers (run 52875746210).

## Open owner decisions

All provisional, in `docs/owner-review.md`:

- Phase 19 block 3 review (the failed nests judge not counted).
- Phase 19 block 3 build (what counts as prey for a nurse, what a meal is, a visitor that needs nothing turns round).
- Phase 19 block 3 plan (belly size A, up to 5 honeypots, drops when one dies, one tall food room from 25 ants, they stay put in a flood or raid, captions).
- Phase 18 block 2 fix (4 cells fall at once), build and plan.
- Phase 18 block 1 review (nests world 3 fail not blocking).
- Phase 18 block 1 plan (look A, hollows near the landing place, burrows and caves become rooms, seeds or a husk inside).
- Phase 17 block 2 build (`--flood` also in winter) and plan (look B, always the lowest room, 10 percent of the room cells, nobody dies).
- Phase 17 block 1 plan (look A, ants wade, only passing foragers drink).
- Phase 15 block 4 plan (one laying pace shared by all queens, brood in each queen's room, any number of takeovers, so a colony may never end).
- Phase 15 block 3 build (no tenders for an extra queen below 12 workers) and plan (two queens back per flight, three at most, a room each).
- Phase 15 block 2 build and plan.
- Phase 15 block 1 build and plan.
- Phase 16 blocks 1 to 4: plan, build, review and fix choices.
- Phase 14 fix 2 and blocks 1 to 3; phase 13 block 1; phases 12 and 11, all blocks; phase 10 block 7 fix 1.

Saved data: format 1, additive keys only (phase 18: world `hollows`, `worms`, cell value 9, spur `hollow`, task `explore`; older code cannot draw cell value 9), read with defaults; fields by block in `docs/decisions.md`; the `worms` keys (phase 18 block 2) the ant key `over` (phase 19 block 1), and the ant key `pot` with the colony keys `pot_fills` and `pot_drinks` (phase 19 block 3; tasks `hang` and `drink`) are not on `main` yet. Older code cannot load a big-prey body.
