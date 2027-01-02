# Phase 19 block 3: honeypot ants

## Why

- Goal (owner, 2026-12-31): honeydew is kept in living ants, not in drops. A few ants hang still from the food room's ceiling (look C) with a golden belly that swells and shrinks; others fill them and drink from them mouth to mouth.
- Evidence (PC, 2027-01-02, food rooms grown on the test save, six seeds each, `docs/design/phase-19-block-3-sheet.py --places`): places for an ant with a full belly of 11 px:

| Food room | Places |
| --- | --- |
| First one (84 cells) | 0 in all six |
| 300 cells | 1 to 3 |
| 450 cells | 2 to 4 |
| 600 cells (before the rule about stones) | 2 to 4 |
| 850 cells | 1 to 5, mostly 4 or 5 |

- So the first food room is too low for the approved look. The farm copy dug a second one of 852 cells in the block 2 check; a smaller colony may never dig one.
- Beetles, floods and earthworms already keep out of food rooms (`burrow._forbidden`, `flood.lowest`, `earthworm` `keep`), so honeypots need no escape.
- Alternative: squeeze smaller ants into the first room. Rejected: no place even at a 9 px belly in five of six rooms.
- Risk: up to 5 ants no longer work, and meals take a walk to the food room. Step 6 compares with block 2.

## Goal

Honeydew goes into hanging ants as soon as a food room is tall enough, and comes out of them mouth to mouth. What they cannot hold stays as golden drops.

## Done when

- `col.food` is always the pieces, the drops and the bellies together (test, over a run with fills, drinks and a death).
- A honeypot that dies leaves all its honeydew as drops, and the others take it up (test).
- A save with honeypots loads the same; a save from before loads with the same food, and its drops move into bellies.
- On the farm copy: honeypots hang, are filled and drunk from, and a winter starves at most 2 more ants than today's code in the same run.
- CI lifecycle and nests: mean workers at least 90 percent of the block 2 runs (lifecycle 28.0 in its window; nests 22.7, 23.4 and 20.5), peaks no more than 5 lower (46; 56, 52 and 58).

## Steps

One commit each. Each step: `pi-python -m pyflakes <changed files>` and `timeout 300 pi-python -m pytest -q <the files named in the step>`. New code goes in `modules/antfarm/honeypot.py` (no pygame).

1. **Places and the books.** `honeypot.py`, `store.py`, `ants.py`, `state.py`, `config.py`, new `tests/test_honeypot.py`, `tests/test_store.py`.
   - `places(col)`: `[(room, x, top)]` over `col.pantries()`, by the rule in the sheet's `places` with `POT_R`: an even ceiling (2 px) over 5 px, no stone above it, every belly column under the same roof and 2 px off the floor, 2 px between bellies. Kept until `world.version` or the food rooms change.
   - Ant field `pot`: None for everyone else, else the honeydew in its belly. `holders(col)` lists the honeypots.
   - `Larder`: `loose` is what hangs as drops; `honey` becomes a read-only property, `loose` plus the bellies. `add_honey(col, amount)` still stops at `HONEY_MAX` for the sum and goes to `loose`. The `food` setter empties pieces and bellies and sets `loose`. `drops` and `drawn` use `loose`. Every change of a belly clears `_food`.
   - `eat` takes honeydew from `loose` first, then from the fullest belly. New argument `pot`: that belly first.
   - Saved: see Data model.
2. **Who hangs.** `honeypot.py`, `colony.py`, `workers.py`, `alarm.py`, `intruder.py`, `share.py`, `shelter.py`, `poses.py`, `tests/test_honeypot.py`.
   - `want(col)`: the smallest of `POT_MOST`, one per `POT_PER` born workers, and the number of places. 0 while the nest is closed.
   - `step(col, dt)`, every `POT_CHECK_S`: when fewer hang than wanted, the youngest free ant starts: role idle or nurse, `intruder._may_carry`, not small, no crop, hunger under `EAT_AT`, below ground. No random draw. One per check.
   - Its role becomes idle, `pot` 0.0 and its task `hang`; `target` is its place. It walks by `room_field` and then `walk_to` the cell under the ceiling, and stays there. After `POT_WALK_S` without getting there it is an ordinary ant again.
   - `workers.update` hands an ant with `pot` not None to `honeypot.run` right after hunger, thirst and shares. It eats from its own belly, then from the store.
   - It sips from `loose` at `POT_SIP` a sim s while it has space, so drops shrink and bellies grow.
   - It stops (`pot` None, task "") when the belly is empty and either there are more than wanted or it is hungry with nothing in store. When its place is gone it takes another; without one its honeydew goes to `loose`.
   - `Colony.kill`: the belly goes to `loose`, even above `HONEY_MAX`. The next check picks a new one.
   - Left alone by alarm (`_can_react`), carrying and exploring (`_may_carry`), plugging (`shelter._recruit`), chance food shares (`share.step`), role changes (`pick_role`) and poses (`eligible`). It still counts as a born worker.
3. **Fill and drink.** `honeypot.py`, `workers.py`, `tests/test_honeypot.py`, `tests/test_nurse_feed.py`.
   - New task `drink` for a visitor, `target` the honeypot's cell. What it does follows from the ant: with `carrying` "crop" it fills, a nurse that came from `fill` takes its crop, anyone else eats a meal.
   - The way: `room_field` to the honeypot's room, then `walk_to` the free cell beside the head (`POT_MOUTH`: 3 columns left or right, 1 row under the ceiling, whichever is walkable). Nobody walks on the ceiling.
   - There it waits while the honeypot is in a share, then both stand `SHARE_S` with the drop at the mouth (`share_t`, `share_food`), and the food passes at the start, as in `share.transfer`. It counts in `food_in`, `food_used` and `food_over` exactly as the unload and the meal do now.
   - Which one: to fill, the fullest with space; to drink, the fullest. What does not fit goes to the next, then to `loose`.
   - Foragers with honeydew go there instead of the floor; `unload_room` names the honeypot's room. Hungry ants go there when a honeypot holds a meal. A nurse goes there when it would take honeydew: no hungry larvae, or no prey in store.
   - After `POT_WAIT_S` in the room, or when the honeypot is gone, the visitor does what it does today (unload, eat or fill from the store). So nobody starves beside food and no load is stuck. In winter it works the same.
4. **A food room tall enough.** `honeypot.py`, `colony.py`, `tests/test_pantry.py`.
   - `pantry_due` is also true when all food rooms are done, there are `POT_FROM` born workers, `loose` is at least `POT_MAX`, and no food room has a target of `POT_ROOM` cells or more. So at most one room is dug for this.
   - Its size is the larger of `POT_ROOM` and what block 2 works out. A failed search waits `PANTRY_FULL_S` in memory, so other digging gets its turn.
5. **Drawing and words.** `sprites.py`, `render.py`, `captions.py`, `palette.py`, new `tests/test_honeypot_look.py`, `tests/test_follow.py`.
   - Look A of the sheet: `hang` and `belly`, the ant head up, belly radius 3 (empty) to `POT_R` by the square root of how full it is. Cached by radius and light; the golds go in `palette.py`. Drawn after the pile and before the other ants.
   - A change of radius counts as a drawn change (`colony.version`). Visitors use the back wall sprite facing the head.
   - Following and outlining a honeypot works like any ant.
   - Captions: role word "Honeypot"; "hanging full of honeydew" (from half full), "waiting to be filled", "going to hang in the food room"; visitors "filling a honeypot ant" and "drinking from a honeypot ant".
6. **Stats, checks, docs, push.** `colony.py` and `__init__.py` (stats `pots`, `pot_honey`, `pot_fills`, `pot_drinks`), `tools/pantry.py` (the same numbers, and the drops), `tests/test_colony.py`, `tests/test_pantry_tool.py`.
   - On a copy of the farm save: `tools/pantry.py SAVE --limit 6000 --winter`, on 32761c2 and on the new code, both at once.
   - `tools/perf.py` before and after: draw and tick at most 5 percent slower, beyond the spread between runs.
   - Screenshots at zoom 2 and 4 into `.screenshots/phase-19-block-3/`, compared with the sheet.
   - README, `docs/decisions.md`, `docs/status.md`, `docs/roadmap.md`, `docs/owner-todo.md` (device check: watch a forager fill one, and judge the size on the real screen). Push `dev`, wait once for CI, start lifecycle and nests; the review judges them.

## Time budget

On the PC: the two farm runs together, and the performance runs one at a time. None on the Pi.

## Data model

Save format 1, additive:

| Where | Key | Default | Meaning |
| --- | --- | --- | --- |
| ant | `pot` | None | honeydew in a honeypot's belly; None: not a honeypot |
| colony | `pot_fills`, `pot_drinks` | 0 | counts |

- `honey` keeps its meaning, all honeydew in store, so older code still loads the right total. `loose` is not saved: on load it is `honey` minus the bellies, never under 0.
- New ant tasks: `hang` and `drink`. The role stays one of today's, so older code finds it.
- `pot` goes in `ANT_DEFAULTS` and in `NOT_COORD["ant"]` (`state.py`); `test_migrate.py` fails until it does.

Constants (`config.py`), all provisional:

| Constant | Value | Meaning |
| --- | --- | --- |
| `POT_MOST` | 5 | honeypots at most; five full ones hold `HONEY_MAX` |
| `POT_PER` | 8 | born workers for each one |
| `POT_MAX` | 0.3 | food in a full belly (15 loads) |
| `POT_R` | 5 | px radius of a full belly |
| `POT_CHECK_S` | 30 | sim s between checks |
| `POT_WALK_S` | 300 | sim s to reach its place |
| `POT_WAIT_S` | 30 | sim s a visitor waits in the room |
| `POT_SIP` | 0.002 | food a sim s from the drops |
| `POT_MOUTH` | (3, 1) | columns and rows from the grip to the visitor |
| `POT_FROM` | 25 | born workers before a tall room is dug for them |
| `POT_ROOM` | 600 | its cells |

## Effects on other areas

- Balance: the limit for honeydew stays `HONEY_MAX`. A tall room also adds about 1.1 to `store.cap`, which the laying gate and the urge to forage read; watch this in the long runs.
- Random draws: ants walk elsewhere, so seeded runs differ. Fix the cause of a failing test, never pin another seed.
- Speed: `col.food` is read several times a tick, so keep the list of honeypots instead of searching all workers each time.
- Runner, autostart, other modules: none.

## Skills and rules for the builder

- Skill `build`. CLAUDE.md: work on `dev`, no attribution in commits, no em dashes.
- The farm's data never goes to GitHub: work on a copy of `~/pc-transfer/farm-copy/antfarm/save.json` in `.screenshots/phase-19-block-3/` (git-ignored).

## Out of scope

- Breaking food down and teamwork at a heavy find: block 4, the last of this phase.
- Why colonies are smaller than in earlier runs.

## Left out on purpose

- Walking on the ceiling: the owner chose the way over the back wall.
- A longer life for honeypots: real ones may live longer, but it would change the balance.
- Fleeing: nothing that attacks reaches a food room.
- Taller first food rooms: this changes every young nest, and a later room does the job.

## Decisions

- Build, 2027-01-02, provisional (overnight): prey for a nurse is any piece that is not a seed; a meal is the hungry ant's own; a visitor that needs nothing turns round.
- Owner, 2026-12-31: look C, hanging still; filled and drunk from mouth to mouth beside the head, over the back wall; no ceiling walking.
- Owner, 2027-01-01: honeypots are their own block; drops until then.
- Provisional (overnight), 2027-01-02, all in `docs/owner-review.md`: belly size A (11 px); up to 5 honeypots, one per 8 ants, 0.3 food each; the youngest free ant takes over and a dead one's honeydew hangs as drops until it is taken up; drops stay for what does not fit in bellies; from 25 ants one tall food room is dug when none is there; they stay put in a flood or raid; the captions.
- Review round 1, 2027-01-02, provisional (overnight): the failed `nests-judge` of run 53271944838 is not a finding, since block 2's run failed the same three checks.

## Next steps

```
/clear
```
```
/model sonnet
```
```
/fix docs/plans/phase-19-block-3-review.md
```
