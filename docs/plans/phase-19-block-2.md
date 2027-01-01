# Phase 19 block 2: real food in the nest

## Why

- Goal (owner, 2026-12-31): what is picked up is what is brought and stored. Today food is one number (`col.food`, at most `FOOD_MAX` 3.0, 0.02 a load) and the heap is a fixed pattern that does not depend on what came in.
- Evidence, copy of the farm's save (78 workers, PC, one run each):
  - 2,600 sim s brought 369 loads: 244 honeydew, 85 insect or prey, 40 seeds. More than half of the food (4.3 of 7.8) was lost to a full store.
  - The food room (84 cells, ragged floor) draws 1 pellet. Pieces of the approved sizes, dropped like sand, fit 12 to 15 times at half its height, 14 to 25 at three quarters. That is about 0.3 food.
  - One winter (49 days, nobody forages) eats 2.6 food. With 3.0 in store 0.4 is left; 1.5 is gone on day 25, 0.8 on day 17, 0.4 on day 9 (1 ant starved, 78 lived).
- So pieces alone in today's room would cut the store to a tenth. Two things keep the winter safe: more and bigger food rooms, as the colony needs them (a hall of 336 cells fits 45 to 51 pieces at half height), and honeydew, two thirds of what comes in, kept beside the pieces.
- Alternative: one drawn piece stands for ten loads. Rejected: the owner wants the piece that was carried in.
- Risk: a smaller store means fewer eggs, and colonies are already smaller than in earlier runs (`docs/status.md`, Open). So step 7 compares with the runs of 7d29571, and the block does not merge on a clear drop.

## Goal

A seed or a bit of prey that an ant carries home is put down in the food room as that piece, lies on the ragged floor and on other pieces, is eaten bite by bite and then gone.

## Done when

- A piece can be followed: the kind picked up is the kind carried, and the kind put down (test).
- `col.food` is always the sum of the pieces and the honeydew (test, over a run).
- A save with pieces loads the same; a save from before this block loads with about the same food.
- On the copy of the farm: the colony digs the food rooms it needs, and a winter kills at most 2 more ants of hunger than today's code in the same run.
- CI lifecycle and nests are not clearly worse than on 7d29571 (mean workers at least 90 percent, peaks at least 50).

## Steps

One commit each. Each step: `python3 -m pyflakes modules/antfarm tools tests/<file>` and `timeout 300 python3 -m pytest -q <the files named in the step>`.

1. **Pieces.** New `modules/antfarm/store.py` (no pygame), `config.py`, new `tests/test_pieces.py`.
   - A piece: see Data model. `shape(kind, look)` gives its px rows from its own `random.Random(look)`, by the rule under Looks; a seed keeps today's sprite. `size(piece)` is what is left: the shape cut from its right end to `left / FOOD_LOAD` of its columns, at least 1.
   - `settle(col, room)`: drops the room's pieces in list order onto the floor, 2 px a cell, sliding like `brood._drop`, never above `STORE_HEIGHT` of the room's height at that column. Reads the open cells, so it holds on a ragged floor. Runs only when the pieces, the room or `world.version` changed.
   - `fits(col, piece)`: the first food room (in order) and column that takes it, tried at `STORE_TRIES` columns drawn from `random.Random(look)`. No draw from `col.rng`.
   - Tests: a look gives the same shape twice; no piece in soil, over another by more than 1 px, or above the limit, on three seeds of grown rooms; a dug or filled cell settles them again.
2. **What was found is what is carried.** `food.py` (`take`), `creatures.py`, `workers.py`, `ants.py`, `state.py`, `tests/test_pieces.py`, `tests/test_forage.py`.
   - New ant field `load`, a piece or None, set wherever `carrying` becomes "seed" or "prey": seed, insect, caterpillar, grub, worm; a caught small creature is an insect. `carrying` keeps its values, so tasks, trails and captions do not change.
   - A prey bit fed to larvae (`prey_left`) uses `load["left"]` instead.
3. **The store is the pieces.** `store.py`, `colony.py`, `workers.py`, `brood.py`, `winged.py`, `shelter.py`, `state.py`, `tests/test_store.py`, `tests/test_state.py`.
   - `col.pieces` and `col.honey` replace the number. `col.food` becomes a read-only property, their sum, kept until one of them changes. Every place that wrote it goes through `store.add(col, load)`, `store.add_honey(col, amount)` or `store.eat(col, want, first)`.
   - `eat` takes from honeydew first for grown ants (`first="honey"`), from prey first for a nurse's crop when larvae are hungry (`first="prey"`), then from whatever is there: nobody starves beside food. Of the pieces the topmost goes first, so the pile never loses one from underneath.
   - `store.cap(col)`: `HONEY_MAX` plus `FOOD_LOAD` for every `PIECE_CELLS` cells of the food rooms. It replaces `FOOD_MAX` in `roles.decide`, `brood.food_ok`, `brood._eat_starved` and the unload. Before there is a food room it counts the founding chamber.
   - Old saves: `food` becomes honeydew up to `HONEY_MAX`, the rest pieces (seeds and insects by turns) as far as they fit; what does not fit is kept as honeydew above the limit until it is eaten.
4. **Full, and more food rooms.** `colony.py`, `rooms.py`, `workers.py`, `flood.py`, `intruder.py`, `winged.py`, `tests/test_pantry.py`.
   - `col.pantries()`: every finished food room. All places that leave out `col.pantry()` leave out all of them.
   - `store.need(col)`: `FOOD_ANT` for every born ant, times `NEED_SPARE`.
   - `pantry_due` also when no piece has fitted for `PANTRY_FULL_S`, `store.cap` is below the need and no food room is being dug. There is no limit on how many.
   - The new room's target is the shortfall in cells (`PIECE_CELLS` for every `FOOD_LOAD`), at least the first food room's. Its half width and half height follow from the target in the proportions of `PANTRY_HALF`. A site is only checked for the tunnel and the first few cells, so its size never rules it out; when no site is found it is tried again after `PANTRY_FULL_S`, and other digging gets its turn. Like the first, it may go over `ROOM_MAX`, and it counts for `store.cap` once finished.
   - No room for a piece: a searcher walks past seeds and insects (honeydew and hunts go on). An ant already on its way home with one feeds it to the nestmates in the room; it counts in `food_over`.
   - Pieces under a new wall or in a filled cell are settled again, never lost.
5. **Drawing.** `sprites.py`, `render.py`, `palette.py`, `tests/test_render.py`, `tests/test_store.py`.
   - Pile A in the colours of the sheet: skin on top, pale ragged cut edge. A sprite per look and size, cached, at most `PIECE_SPRITES`. The ant carries that same piece. The old heap goes.
   - Honeydew: today's golden drops along the wall of the food room, one for each `HONEY_MAX / 8`, until block 3 puts it in living ants.
   - `tools/perf.py` before and after: draw at most 5 percent slower.
6. **Following it.** `colony.py` (stats `pieces`, `honey`, `food_rooms`, `store_cap`), `tests/test_colony.py`, new `tools/pantry.py SAVE`: like `tools/crossings.py` it prints what was found, carried, put down, eaten and lost by kind, and the food rooms. `--winter` moves the copy to the first day of winter and prints the store and hunger deaths at its end.
7. **Checks, docs, push.** The two farm-copy runs of `tools/pantry.py` against 7d29571; screenshots at zoom 2 and 3 into `.screenshots/phase-19-block-2/`; README, `docs/decisions.md`, `docs/status.md`, `docs/roadmap.md`, `docs/owner-todo.md` (watch one ant from the ground to the pile). Push `dev`, wait once for CI, start lifecycle and nests; the review judges them.

## Time budget

On the PC (`docs/pc-setup.md`): the full suite about 3 minutes, a farm-copy run under 2. None on the Pi.

## Data model

Save format 1, additive:

| Where | Key | Default | Meaning |
| --- | --- | --- | --- |
| colony | `pieces` | from `food` | list of `{"kind", "look", "left", "room", "x"}` in the order put down |
| colony | `honey` | from `food` | honeydew in store |
| ant | `load` | None | the piece it carries, `{"kind", "look", "left"}` |

- `kind`: seed, insect, caterpillar, grub or worm. `look`: 0 to 65535, drawn once when the piece is taken, from its own stream. `left`: food in it, `FOOD_LOAD` when whole. `x`: px column it was dropped at; the row is worked out.
- `food` is still written, so older code loads the save with the right total.
- An ant saved with `carrying` "seed" or "prey" and no `load` gets a seed or an insect.

Constants (`config.py`), all provisional:

| Constant | Value | Meaning |
| --- | --- | --- |
| `HONEY_MAX` | 1.5 | honeydew the colony can keep; half of today's store |
| `STORE_HEIGHT` | 0.5 | share of the room's height the pile may reach (0.75 next to the wall) |
| `STORE_TRIES` | 16 | columns tried for a piece (planned 12); `HEAP_WIDE` 18 px and `HEAP_SLOPE` 0.55 keep the heap in the middle |
| `PIECE_CELLS` | 11 | room cells a piece takes, for the store's limit (planned 7; measured 8.8 to 12.1 in rooms of 101 to 700 cells) |
| `FOOD_ANT` | 0.034 | food an ant eats in a winter (2.64 for 78 ants) |
| `NEED_SPARE` | 1.2 | the store the colony wants, as a multiple of that |
| `PANTRY_FULL_S` | 600 | sim s without a place before the next one is planned |
| `PIECE_SPRITES` | 256 | drawn pieces kept |

For the farm's 78 ants the need is about 3.2: 1.5 honeydew, 0.2 in today's room, and 1.5 or about 820 cells in new ones. Step 7 shows whether the winter holds.

## Looks

- Size in px before the cut: caterpillar 7 by 6, worm 7 by 4, grub 6 by 5, insect 5 by 5. Width times 0.5 to 1.2, height times 0.55 to 1.05, at least 2 by 2.
- Rows from top to bottom: a light skin row, the body colour, a dark last row. One end is a pale cut, ragged by a pixel here and there; about one piece in seven is cut at both ends. A piece wider than 4 may slant at the top by one px every 3.
- Now and then a mark: a light spot on a caterpillar, dark leg dots under an insect. Half of the pieces face the other way.
- Colours: the animal's own (green, pink, cream, brown), with a paler cut.

## Effects on other areas

- Balance: food, laying and growth. This is the main risk, see Why.
- Random draws: ants take other ways to the store, so a seeded run differs from before. A test that fails because of it gets its cause fixed, not another seed.
- Speed: `col.food` is read several times a tick, so its sum must be kept, not worked out each time. The pile is settled only on a change.
- Save size: at most about 60 pieces, under 5 KB.
- Runner, autostart: none.

## Skills and rules for the builder

- Skill `build`; `pygame` drawing as in the files it changes.
- CLAUDE.md: work on `dev`, no attribution in commits, no em dashes, the farm's data never goes to GitHub.
- The looks are approved (owner, 2026-12-31): pile A and uneven pieces. The sheets are in `.screenshots/phase-19-food/` (git-ignored) and in the transfer folder, which must never be committed: look at them, copy nothing from there into the repo.

## Out of scope

- Honeypot ants (block 3) and breaking food down, with teamwork at a heavy find (block 4). The roadmap had honeypots in this block; together it would be about 12 steps, too much for one session.
- Why colonies are smaller than in earlier runs.

## Left out on purpose

- Food that rots in the room: nothing asks for it, and it would make winters harder.
- Seeds and prey sorted apart: the owner chose the mixed pile.

## Decisions

- Owner, 2026-12-31: pile A; uneven pieces; honeydew in living ants, hanging from the ceiling (block 3).
- Owner, 2027-01-01: the colony builds as many food rooms as it wants or needs, of any size; honeypots are a block of their own, right after this one, and until then honeydew shows as golden drops; what no longer fits is left on the ground or fed to nestmates.

## Next steps

```
/clear
```
```
/model sonnet
```
```
/fix docs/plans/phase-19-block-2-review.md
```
