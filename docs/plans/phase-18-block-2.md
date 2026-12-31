# Phase 18 block 2: an earthworm in the soil

## Why

- Goal (roadmap phase 18): now and then something digs through the soil and leaves a tunnel that slowly falls in, or that the ants take over when it meets the nest. Never through the queen's room.
- Evidence, routes (`docs/design/phase-18-block-2-sheet.py`, 200 to 400 random routes each, two grown nests of 66 and 95 workers and the 38 worker test save): a route from under the picture up into the soil and down again fits in 18 to 25 percent of the tries and never met a nest, because from below it always reaches a room's floor first. A route right through a side passage never fitted. A route that comes level from the side, breaks in through a side wall and ends there fitted in 24 percent (66 workers) and 14 percent (95 workers); the test save has no wall it may use. So the worm either passes by, or puts its head in and draws back.
- Evidence, use: keeping 30 cells of the way beside the nest leaves 93 to 117 open cells. Room plans went from 15 of 16 to 15 of 16 in both nests, so the stump does not get in the way of digging.
- Evidence, reuse: a sealed worm tunnel is an old hollow (cell value 9). Break-ins, explorers, the look and the lifted gap rule of block 1 work on it as they are.
- Alternative: a mole cricket. Rejected for now: it is wider than the tunnel, and people would expect it to fight or eat brood, which is a block of its own.
- Risk: a side passage that leads to the stump gets packed and ants are shut in. Step 2 marks every passage the tunnel touches, as block 1 does for the first one.

## Goal

In worlds made from now on an earthworm comes by every half to whole sim day. Its tunnel falls in behind it, or stays as a nook when it broke into the nest.

## Done when

- A worm comes up from under the picture, leaves a sealed tunnel, and goes out of the picture again. An hour later the tunnel falls in, cell by cell, from its far end, until nothing is left and its record is gone.
- About half of the worms aim at the nest, if it has a wall they may use. They break in from the side and draw back. Ants explore, the part within 30 cells of the nest stays open, the rest falls in, and no ant is shut in.
- No worm digs into the shaft, an entrance, the queens' rooms, the store, a room with brood or a room being dug, nor out the soil under any floor.
- The farm that runs now gets no worms; old saves load; a save in the middle of a visit loads and the tunnel falls in.
- `python3 main.py --worm` shows a visit at once on any farm with an open nest.
- CI is green on `dev` (known fails in `docs/status.md` aside).

## Steps

One commit each. Each step: `python3 -m pyflakes modules/antfarm main.py tools tests/<file>` and `timeout 300 python3 -m pytest -q tests/<file>`.

1. **The route.** New `modules/antfarm/earthworm.py` (no pygame), `config.py`, new `tests/test_earthworm.py`.
   - `route`, `forbidden`, `cover`, `passages`, `walls`, `find` from the sheet, without the mode "through" (it never fits). Constants into `config.py`.
   - `find(col, rng, visit)` returns a `Route`: `points` one cell apart, `cells` as `[(cell, index)]`, `visit`. `point(s)` interpolates, for the drawing.
   - `forbidden` as in the sheet, and with the cells of all hollows and worm tunnels, so two never meet. `cover` keeps a wall of one cell from what is forbidden, 25 rows under the surface, no stone, nothing within 3 rows under a chamber.
   - Tests: 200 seeds on a hand made nest keep every rule above; a visit ends at an allowed side wall; no route when home, store and brood rooms are all there is; same seed, same route.
2. **The tunnel in the world.** `world.py`, `earthworm.py`, `hollows.py`, `tests/test_earthworm.py`.
   - `World.swap(x, y, mat, shade)`: one solid material for another (soil to `HOLLOW`, `HOLLOW` to `SPOIL`). Sets cells, shade and `dirty`, leaves `open`, `walk` and `version` alone, so a sealed worm costs no new nav fields. Asserts that both are solid.
   - `World.worms` (bool, see Data model), False in `__init__`, saved.
   - `extend(world, h, cells)`: while sealed the cells become `HOLLOW` by `swap`; the first one with an open cell of the nest on a side opens the record through `World._open_hollow(cell, by)`, `by` being that nest cell. Once open (a digger may have done it) new cells become `TUNNEL` and join `world.hollow_open`.
   - `contacts(world, h)`: indices of its cells with an open cell on a side that is not its own. Each done or unfinished spur holding such a neighbour gets `hollow: True`.
   - `fall(col, h)`: one cell to `SPOIL` with `fill_shade`. Sealed: the lowest index first. Open: only cells further than `WORM_KEEP` from every contact, the furthest first; when an ant (`col.bodies()`) or an item lies on that cell it waits, never forced. The cell leaves `cells`, `at`, `tunnel` and `hollow_open`.
   - `HO.adopt` skips kind "worm" as it skips "root".
   - Tests: digging sealed cells keeps `world.version`; a break-in by the worm and one by a digger; `Nav` reaches the whole stump after the fall and each cell left is within the limit; a spur touched second is marked; round trip and an old world dict.
3. **The visit.** `earthworm.py`, `colony.py`, `state.py`, `__init__.py`, `captions.py`, `config.py`, `tests/conftest.py`, `tests/test_earthworm.py`.
   - `EW.init(col)` beside `IN.init` (both places), `EW.step(col, dt)` before `HO.step`. Own stream `random.Random(world.seed ^ WORM_MIX)`, as the beetle has; no draw from `col.rng` before a break-in.
   - `allowed(col)`: `world.worms` or the flag; open nest; colony alive; not `indoors`; no storm plug, beetle, burrow, flood, flight or other worm; no worm tunnel still falling in.
   - After the wait: one try a sim second, at most `WORM_TRIES`, then `WORM_RETRY_S`. Visit with chance `WORM_VISIT_P` when `walls` is not empty and fewer than `WORM_KEPT` stumps are left, else past.
   - `col.worm`: slots `route`, `s`, `state` ("dig", "back"), `hole` (the record itself, not its index), `x`, `y`, `timer`, `told`. It digs in bites of `WORM_BITE_S` at `WORM_DIG` cells a sim second. Before a bite the new cells are checked again with `forbidden`; if one is refused, or at the end of a visit, it goes "back" along its own tunnel at `WORM_BACK`. It is gone once its tail is under the picture.
   - Once it is gone `hole["t"]` counts; from `WORM_STAND_S` one `fall` every `WORM_FALL_S`. A record without cells is removed from `world.hollows` only when no ant has the task "explore" and `world.breaches` is empty (both hold indices).
   - `new_world` sets `world.worms = C.WORMS_ON` beside `HO.place`. Fixture `worms_off` in `tests/conftest.py` beside `hollows_off`.
   - Event `"worm"` (`CAM_EVENTS` 7.0, 90.0, 3) with the worm as its ant, when a third of its way is dug; add `col.worm` to the list in `_direct`. A break-in already sends "hollow". Caption for `explore` in a worm's tunnel: "exploring a worm's tunnel".
   - Tests: a whole visit of each kind; refused half way; each reason of `allowed`; a save in the middle; the record goes and explorers keep the right index; the present farm (no key) never gets one.
4. **The look.** `render.py`, `palette.py`, `tests/test_earthworm_look.py` (new).
   - Look A of the demo: `draw_worm` of the sheet with the colours of `palette.BIG_PREY["worm"]`, dimmed by the light, on one small surface with the colour key. Made again only when the key changes (light, position in half cells, ring phase), only within a margin of the view, as `_intruder_step`; drawn under the ants. Rings swell in a wave that runs with the way crawled.
   - Tests: pixels of the worm in a sealed and an open tunnel; nothing made out of view or when nothing moved; the picture without a worm is the same as before.
5. **Flag, stats, tool.** `main.py`, `__init__.py`, `colony.py`, `earthworm.py`, `tests/test_colony.py`, `tools/nests.py`, new `tools/worms.py`, README.
   - `--worm` (`settings["worm"]`, `EW.demo(col)` at both places where `--hollow` is read): the first one at once, a visit if a wall allows it, then again `WORM_DEMO_GAP_S` after the last tunnel stopped falling. With the flag `WORM_STAND_S` is 60.
   - Stats `worms` (total this run), `worm` (0 or 1), `worm_tunnels` (records), `worm_open` (opened ones), also in the module's list. `hollows` and `hollows_open` leave kind "worm" out, in `colony.stats` and `tools/nests.py`.
   - `tools/worms.py SAVE [--json PATH]`, after `tools/hollows.py`: one demo visit up to the end of the fall, at most 60 sim minutes; prints kind of visit, cells dug, open at the end, explorers, ants outside the reach of home at the end (must be 0), deaths by cause, tick mean and worst.
   - Tests: the flag, the stats keys, the tool on the test save for a few ticks.
6. **Check, push.** `docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`, `docs/roadmap.md`.
   - One run of `tools/worms.py` on a scratch copy of `/home/pi/farm-data/antfarm/save.json`, in the background with its output in a file. No death may come from the worm.
   - Two screenshots into `.screenshots/phase-18-block-2/`: the worm half way, and the break-in.
   - Owner to-do (device check): `cp -a /home/pi/farm-data /tmp/worm && python3 main.py --persist --worm --data-dir /tmp/worm`.
   - Push `dev`, wait once for the CI push run. Then start `gh workflow run checks.yml --ref dev -f ref=dev -f job=soak` and the same with `-f job=lifecycle`, write both run ids in status.md and do not wait: the roadmap wants both at the end of this phase. The review reads them; only the known "levels off" fail may be left.

## Time budget

One headless run on the Pi (`tools/worms.py`), stopped at 15 minutes. If it is too slow, a shorter limit is fine as long as the break-in and some of the fall are in it; say so in decisions.md. No perf run.

## Data model

Save format 1, additive:

| Where | Key | Default | Meaning |
| --- | --- | --- | --- |
| world | `worms` | False | earthworms may come (worlds made from this block on) |
| world `hollows` entry | `kind` "worm" | none | a worm's tunnel: `tunnel` = all its cells, no seeds, no husk, `room` False |
| same | `at` | none | for each cell its index along the route, same order as `cells` |
| same | `t` | 0.0 | sim s since the worm left |

The worm itself is not saved: after a load its tunnel counts as left. Code from block 1 would load such a save and leave the tunnel as it is.

All numbers provisional (overnight):

| Constant | Value |
| --- | --- |
| `WORMS_ON`, `WORM_MIX` | True, 0x3041 |
| `WORM_FIRST_S`, `WORM_GAP_S` | (7200, 21600), (43200, 86400) |
| `WORM_TRIES`, `WORM_RETRY_S` | 60, 1800 |
| `WORM_NEAR`, `WORM_DEPTH`, `WORM_SPAN`, `WORM_LEVEL` | 90, (35, 105), (50, 120), 60 |
| `WORM_TOP`, `WORM_TURN` | 25, 0.09 |
| `WORM_VISIT_P`, `WORM_KEPT` | 0.5, 3 |
| `WORM_LEN` | 20 cells |
| `WORM_DIG`, `WORM_BITE_S`, `WORM_BACK` | 0.4 cells a sim s, 2.0, 1.0 |
| `WORM_STAND_S`, `WORM_FALL_S`, `WORM_KEEP` | 3600, 4.0, 30 |
| `WORM_DEMO_GAP_S` | 30 |

## Effects on other areas

- Runner and autostart: none, but `main.py` gets `--worm`.
- The live farm: nothing until its next new world.
- Balance: none meant. No food, no deaths, at most three stumps of about 100 cells that are no rooms.
- Performance: nothing per tick without a worm. With one, a few cells every 2 s and the tiles around them. One route try took under about 20 ms on the Pi, at most one a sim second.
- A flood drains when a tunnel is dug into its water (`flood._cells`), as with any digging.

## Skills and rules

CLAUDE.md Workflow and Checks. Pygame 2.1.2 only, no new dependencies. `earthworm.py` has no pygame. The farm's data never goes to GitHub, also not as a picture. No attribution in commits, no em dashes, push `dev` at the end, never `main`. A failing seeded test is fixed at its cause, not by another seed.

## Out of scope

- The two known CI fails and the starving at founding (owner decisions).
- Merging the phase.

## Left out on purpose

- A mole cricket: see Why.
- Ants that fight or eat the worm: the big prey on the surface already has an earthworm.
- A worm right through the nest: no route fitted, in 400 tries on one grown nest and 200 on the other.
- Holes in the grass: the worm stays under the soil, so rain, grass and entrances need no change.
- More worms after rain: small, can come later.
- `tools/perf.py`: its save has no worm, so it would measure nothing new.

## Decisions

Owner (2026-12-30): a burrower now and then; its tunnel falls in or is taken over; never through the queen's room; new worlds only (said of the hollows, read here as also for the burrower).

Provisional (overnight), in `docs/owner-review.md`:

- An earthworm, look A (demo `docs/design/phase-18-block-2.png`).
- It puts its head in from the side and draws back; about half of the visits aim at the nest.
- The ants keep 30 cells of the way, the rest falls in; at most three such stumps.
- One visit per half to whole sim day, not in winter.
- New worlds only, not the farm that runs now.
- Fix round 1: an opened tunnel falls 4 cells every 16 s (`WORM_FALL_N`).

## Build notes (2026-12-31)

All steps built; choices in `docs/decisions.md` and `docs/owner-review.md`. Screenshots match look A; the break-in one is from a hand made nest, as the test save has no wall the worm may use.

## Next blocks

None: this block ends phase 18. After it the roadmap has "Zoom out to 0.5".

## Next steps

No blocking findings. Phase 18 is done on `dev`.

Merge (the owner; this puts everything on `dev` since the last merge into `main`):

```
git checkout main && git merge --no-ff dev -m "Merge dev into main" && git push origin main && git checkout dev
```

Then plan phase 19:

```
/clear
```
```
/model opus
```
```
/plan-next phase 19
```

Or in the terminal:

```
pwsh scripts/run-block.ps1 -Phase "phase 19" -MaxBlocks 1 -OpusEffort medium
```

Detached (no questions):

```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 19" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-19.log 2>&1 &
```
