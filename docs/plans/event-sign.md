# Event sign

Goal: the owner rarely sees an event unless right there. A wooden board at the top left says what comes next, and a tap on it lists what happened.

## Done when

- A threat shows a quiet hint from 10 minutes before, a clear one from 3 minutes before, then its name; a threat that is held up shows nothing.
- Seasons show a countdown; a mating flight a countdown or what it waits for.
- A tap on the board opens and closes the list of the last events, without dropping food.
- The list survives a restart and a new colony.
- Same seeded colonies as before (the sign draws no random number and changes nothing in the simulation).

## Steps

1. `modules/antfarm/sign.py` (no pygame): `hint`, `coming`, `Sign` (the line to show, the news). Tests in `tests/test_sign.py`.
2. `modules/antfarm/sign_look.py`: the board, the swing, the list; renderer blits them. Tests in the same file.
3. Wiring in `__init__.py`: step, draw, tap, save key `news`, stats `sign` and `news_n`; the camera cuts to a spider, beetle, raid, break-in and swarm.
4. Draw time before and after (`tools/perf.py`), screenshots, docs.

## Data model

Save, top level: `news`, a list of at most `NEWS_MAX` `{"t": wall seconds, "text": str}`. Additive; older saves read as empty.

## Left out on purpose

- The sea of small events (feeding, digging): the sign would never rest.
- Floods, big prey, earthworms and old hollows ahead of time: only a notice when they start.
- Messages to a phone; how old the queen is.

## Decisions

- Owner, 2027-01-02: look B (wooden board) from `docs/design/event-sign.png`; threats get vague hints, a quiet one 10 minutes before and a different one closer by, which must not keep the owner waiting long.
- Planner: the closer hint at 3 minutes; warnings in light text on a dark board (the red on wood of the sheet was hard to read); the list closes by itself after 30 s.

## Next steps

```
/clear
```
```
/model sonnet
```
```
/review-block docs/plans/event-sign.md
```
