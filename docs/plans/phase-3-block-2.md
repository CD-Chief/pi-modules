# Phase 3 block 2: the nest opens, workers take roles

## Goal

The first nanitics dig through the plug and open the nest. From then on every born worker takes a role through one plain `decide()` hook and a response-threshold rule: nurses feed the larvae and the queen from the colony's food, diggers open (and later widen) the nest, foragers go out onto the surface and come home with food. Food is a stopgap until phase 4: foragers find it by chance while they wander near the entrance. The queen goes on laying while food allows, and brood laid after opening becomes full-size workers.

## Done when

- From a sealed colony with a fast test pace, the plug is opened by nanitics (not the queen) after the first nanitic is `OPEN_AGE_D` old; no plug grain lands in the shaft; `nest.opened` turns true and the queen's phase becomes `colony`.
- After opening, every born worker has a role in `nurse`, `dig`, `forage`, `idle`; roles change only through `decide()` and `pick_role`; young workers nurse more often than old ones (tested over many draws).
- Larvae are fed from `colony.food` only while there is at least one nurse; the queen's reserve refills from food; food never goes below 0 or above `FOOD_MAX`.
- Foragers leave through the opened shaft, stay within `FORAGE_RANGE` of the entrance, find food only while above ground, and add it to `colony.food` when they reach the chamber; about 1 in 4 returns with a visible prey bit (rust `#8a3b22`), the rest with a full crop (nothing drawn).
- The queen lays again after opening while her reserve and the brood cap allow; new brood comes out as full-size workers.
- A save taken after opening resumes with roles, food and the open nest; a phase 3 block 1 save and a phase 2 save still load.
- Stats show nurses, diggers, foragers, idle, food, finds and opened.
- Screenshots: the opened entrance with grains beside it, a forager with a prey bit on the grass, nurses at the pile. With `--test-workers 50`, headless draw time per frame stays within 1.2 times this block's start (measured, written in status).

## Design reference

`docs/design/phase-3-block-2.html`, option B (rust), approved from the headless screenshot `.screenshots/phase-3-block-2/prey-bit.png` (Pi memory under 800 MB, no browser opened). The prey bit is a 3x3 square in rust `#8a3b22`, placed by `pellet_pos` exactly like the spoil pellet, dimmed with the ground light like the spoil pellet. Nothing else on screen is new: opening uses the existing spoil grains, roles use the existing sprites.

## Numbers (planner values; block 5 tunes them)

| What | Value | Constant |
| --- | --- | --- |
| First nanitic's age before opening starts | 1 colony day | `OPEN_AGE_D` |
| Role re-pick, per ant, after a finished task | every 60 to 180 sim s | `ROLE_CHECK_S` |
| Age bands (colony days since coming out): nurse, dig, forage | under 20, 20 to 40, over 40 | `NURSE_AGE_D`, `DIG_AGE_D` |
| Thresholds: task the age prefers, other tasks | 0.2, 0.6 | `THETA_PREF`, `THETA_OTHER` |
| Larvae one nurse can feed | 4 | `NURSE_LARVAE` |
| Queen's reserve refill from food (while a nurse exists) | 0.05 per colony day | `QUEEN_FEED_D` |
| Laying after opening: interval, cap on brood | 0.5 to 1.0 days, 30 items | `LAY_OPEN_D`, `BROOD_MAX` |
| Food store cap; one find | 1.0; 0.02 | `FOOD_MAX`, `FOOD_LOAD` |
| Surface supply (finds per colony day, a bucket capped at one day) | 20 | `FINDS_PER_DAY` |
| Chance to find, per sim second above ground | 0.02 | `FIND_P` |
| Search before giving up and going home | 60 to 180 sim s | `SEARCH_S` |
| Distance from the entrance a forager wanders | 40 cells | `FORAGE_RANGE` |
| Share of returning foragers with a visible prey bit | 0.25 | `PREY_P` |
| Idle rest in the chamber | 10 to 40 sim s | `IDLE_S` |
| Workers raised at most (performance guard; block 3 adds death) | 80 | `MAX_WORKERS` |

Food uses the same units as the queen's reserve (egg 0.02, a larva 0.005 per colony day). With 20 finds a day the supply is 0.4 per colony day, against about 0.15 used by 10 larvae, the queen and her laying, so food rises to the cap and the forage stimulus drops: fewer foragers when the store is full.

## Steps

1. **Roles core.** New `modules/antfarm/roles.py` (no pygame, pure). `decide(colony)` is the one colony hook (roadmap ground rule): returns stimuli `{"nurse", "dig", "forage"}` in 0 to 1: `dig` is the share of plug cells still solid when the nest is sealed and some worker is at least `OPEN_AGE_D` old, 0 otherwise (block 4 adds room); `nurse` is `min(1, hungry larvae / (NURSE_LARVAE * max(1, nurses)))`; `forage` is `1 - food / FOOD_MAX` once `nest.opened`, 0 before. `prefs(age_days)`: task order by age band (young: nurse, dig, forage; middle: dig, nurse, forage; old: forage, dig, nurse). `engage(s, theta) = s*s / (s*s + theta*theta)` (0 when both are 0). `pick_role(ant, stim, rng)`: walk the ant's prefs, `THETA_PREF` for the first and `THETA_OTHER` for the rest, take the first task where `rng.random() < engage`; none gives `idle`. `ants.py`: move the slots `task`, `timer`, `target`, `carrying` from `Queen` to `Ant` and add `role`, `role_t` (defaults in `__init__`: `""`, 0.0, None, None, `"test"`, 0.0); test workers keep role `test` and their phase 2 random walk forever. Constants in `config.py` (table). Tests in new `tests/test_roles.py`: each stimulus at its edges (sealed, no old nanitic, opened, food full and empty, no larvae); `engage` values; young ants pick `nurse` more often than old ones over 2,000 draws with fixed rng; old ants pick `forage` most when all stimuli are 1; all stimuli 0 gives `idle`. Check: pyflakes on the files, `python3 -m pytest -q tests/test_roles.py tests/test_ants.py tests/test_colony.py`.
2. **Nanitics open the plug.** New `modules/antfarm/workers.py`: `update(a, dt, col)` runs a born worker's tasks by role, returns True when anything drawn changed; `Colony.update` calls it for every worker whose role is not `test` (test workers keep `a.update`). Role `idle`: walk to the `("chamber",)` field, rest `IDLE_S`, then re-pick. Re-pick (via `col.decide()` and `roles.pick_role`) when `role_t` runs out at the end of a task, and at once when a digger finds no plug cell. Role `dig`: `nest.next_plug(world, nest)` (new in `nest.py`): the deepest still-solid plug cell with an open side; stand on `stand_cells(world, x, y, y + 1)` cells (rows below it only) (`("face", x, y)` field, as the queen does), dig for `DIG_CELL_S`, then `col.push_out(shade)` (new): the grain appears at the grass row of the first column past `nest.keep` on the mound side (`-nest.side`) and settles with the existing grain rules, so it never falls into the shaft. When any shaft column x0..x1 has none of its plug cells solid, set `nest.opened = True` (new `Nest` attribute, default False) and the queen's phase becomes `colony`; diggers go on until all plug cells are open. Brood items get `"small"`: True when laid while sealed, False after; `hatch` sets `a.small` from it (`.get("small", True)`), gives the role `idle` and `role_t = 0`, and stops at `MAX_WORKERS`. In `tests/test_claustral.py` patch `C.OPEN_AGE_D = 1e9` in `test_first_brood` so the block 1 checks hold unchanged. Tests in new `tests/test_opening.py` (`LIFE_DAY_S` patched to 20 as in test_claustral, short rests): seeds 1 to 3 open the nest; nothing digs a plug cell before the first nanitic is `OPEN_AGE_D` old; the queen never digs after sealing; every grain from the plug lands outside `nest.keep`; `nest.opened` and the queen's `colony` phase follow; all plug cells end open. Check: `python3 -m pytest -q tests/test_opening.py tests/test_claustral.py tests/test_founding.py tests/test_nest.py`.
3. **Nurses, food and the queen in the open colony.** `colony.food` (float, 0) on `Colony`. `brood.step` feeding: while the queen is `sealed`, as now (her reserve); once the nest is open, larvae with `fed < 1` are fed from `colony.food` only, at most `NURSE_LARVAE * nurses` of them per step (oldest first), each at the same rate and cost as before; nothing is fed when food is 0 or there is no nurse. While a nurse exists and food is above 0 the queen's reserve gains `QUEEN_FEED_D` per colony day, taken from food (reserve at most 1.0). Food is clamped to 0 to `FOOD_MAX`. Role `nurse` in `workers.py`: walk to the `("pile",)` stand cells, stand facing the pile for `TEND_S`, then rest in the chamber `IDLE_S`, then re-pick when due. Queen: new phase `colony` reuses the `sealed` routine (home, rest, lay at the pile) with `brood.want_lay_open(queen, brood)`: reserve above `LAY_MIN_RESERVE`, `day >= next_lay`, `len(brood) < BROOD_MAX`; next lay `rng.uniform(*LAY_OPEN_D)` days later; no egg eating, no tending. `sealed_t` keeps counting. Tests in `tests/test_brood.py` (feeding source sealed and open; nurse cap; no feeding with 0 food or no nurse; queen refill; food bounds; `want_lay_open` and the cap) and new `tests/test_nursing.py` (an opened colony built by the step 2 helper with food set to 0.5: larvae become pupae, new eggs are laid and become full-size workers, food never below 0). Check: `python3 -m pytest -q tests/test_brood.py tests/test_nursing.py tests/test_opening.py tests/test_claustral.py`.
4. **Foragers (the stopgap).** Role `forage` in `workers.py`: task `out` walks the `("out",)` field (sources: the grass-row walk cells of the columns within `FORAGE_RANGE` of the entrance, outside `nest.keep`) until above ground; task `search` uses the normal random walk (`Ant.update`), turning back (heading flipped) past `FORAGE_RANGE`; each sim second above ground (`y < world.surface[x]`) it finds food with chance `FIND_P` if `colony.supply >= 1` (`supply` refills by `FINDS_PER_DAY` per colony day, capped at `FINDS_PER_DAY`; a find takes 1); on a find `carrying` becomes `"prey"` with chance `PREY_P`, else `"crop"`; after `SEARCH_S` with no find it goes home empty. Task `home` walks `("chamber",)`; on arrival with a load, `colony.food += FOOD_LOAD` (clamped), `colony.finds += 1`, `carrying = None`, then rest `IDLE_S` and re-pick when due. `NAV_CACHE` from 6 to 10 (chamber, pile, out, face cells). Tests in new `tests/test_forage.py` (an opened colony, food 0, all workers made foragers): food rises; finds only above ground; no forager past `FORAGE_RANGE` plus a few cells; finds per colony day never above `FINDS_PER_DAY` plus the bucket; prey share between 0.1 and 0.4 over 200 finds with fixed rng; food at the cap lowers the forage stimulus. Check: `python3 -m pytest -q tests/test_forage.py tests/test_roles.py tests/test_nav.py`.
5. **Save, resume and stats.** `state.py`: `ANT_DEFAULTS` gains `task: ""`, `timer: 0.0`, `target: None`, `carrying: None`, `role: None`, `role_t: 0.0`; after loading, a worker with `role` None gets `idle` if `small` (a block 1 nanitic) else `test`. `colony_to_dict` adds `food`, `supply`, `finds` (read with `.get`, 0). `nest_from_dict` reads each attribute with `d.get(k, default from a fresh Nest())` so `opened` and later fields load from old saves. `FORMAT` stays 1. `Colony.stats` and `AntFarm.stats` add `nurses`, `diggers`, `foragers`, `idle`, `food` (2 decimals), `finds`, `opened` (0 or 1). Tests in `tests/test_state.py` and `tests/test_resume.py`: round trip after opening (roles, tasks, carrying, food, supply, `opened` equal); a block 1 save (built by deleting the new keys) loads with nanitics `idle` and test workers `test`; a phase 2 save still loads; the restored colony continues to the same counts as one that never stopped (same rng). Check: `python3 -m pytest -q tests/test_state.py tests/test_resume.py tests/test_savefile.py tests/test_telemetry.py`.
6. **Draw the prey bit; screenshots; draw time.** `palette.WORLD["prey"] = _rgb("#8a3b22")`. `sprites.SpriteBank`: `self.prey`, one 3x3 surface per light level (like the brood, `dim` by level), built once. `render.py`: the pellet for any ant with `carrying` set: an int is the spoil shade (queen, as now), `"prey"` the prey bit at the current light level, `"crop"` nothing; position by `pellet_pos(..., bank.facing(a))` as now. Tests: `tests/test_sprites.py` (prey surfaces per level, full light equals the palette); `tests/test_render.py` (a forager with `"prey"` draws a rust pellet at the head; `"crop"` draws none; the queen's spoil pellet unchanged). Screenshots with seed 42, `--new-world`, `--brood-speed 50` into `.screenshots/phase-3-block-2/` (pick `--ticks` from the stats: `opened` 1, then foragers out): `build-opened.png` (entrance and grains), `build-foragers.png` (a prey bit on the grass, zoom if needed), `build-nurses.png` (nurses at the pile); compare with `prey-bit.png`. Draw time with `--test-workers 50`, headless, before (this block's start) and after, in status. Check `free -m` first; no Chromium. Check: `python3 -m pytest -q tests/test_sprites.py tests/test_render.py tests/test_modules.py`.
7. **Docs.** `docs/decisions.md` (the owner and planner rows are in; add what the build decides), `docs/status.md`, README (roles, food stopgap, new stats), `docs/owner-todo.md` (watch the nest open and foragers go out at `--brood-speed 20` on the Pi screen; check the prey bit at arm's length). Commit.

## Data model

Additive, save `FORMAT` stays 1.

- `Ant` slots (moved from `Queen`): `task` (str), `timer` (float), `target` (tuple or None), `carrying` (None, int spoil shade, `"prey"` or `"crop"`); new: `role` (`"test"`, `"idle"`, `"nurse"`, `"dig"`, `"forage"`), `role_t` (float, sim s until the next re-pick).
- `Queen.phase` gains `"colony"` (after `sealed`).
- `Nest.opened` (bool, default False).
- `colony.food` (float 0 to `FOOD_MAX`), `colony.supply` (float, finds available), `colony.finds` (int, total finds brought home).
- Brood item dict gains `"small"` (bool; True when laid while sealed; read with `.get("small", True)`).
- `state.ANT_DEFAULTS` adds `{"task": "", "timer": 0.0, "target": None, "carrying": None, "role": None, "role_t": 0.0}`; `nest_from_dict` reads with defaults; `colony_from_dict` uses `.get` for `food`, `supply`, `finds`.
- Config: the table's constants; `NAV_CACHE = 10`.

## Effects on other areas

- Founding and the claustral routine: unchanged until opening; `test_first_brood` pins `OPEN_AGE_D` so its checks keep their meaning.
- Brood: feeding source switches at opening; the larva and egg rules are unchanged.
- Navigation: more cached fields while workers work; opening changes `world.version` a dozen times (rebuilds throttled by `NAV_REBUILD_S`). Foragers stay within `FORAGE_RANGE` so the chamber field (`NAV_MAX_DIST = 96`) reaches them.
- Runner: stats records gain keys (JSON Lines tolerates them; `tools/soak.py` unchanged).
- Performance: up to `MAX_WORKERS` born workers, each a few comparisons per tick; one 3x3 blit per carrying ant. Memory: 9 tiny prey surfaces.
- Soak: at the real pace the 1,000,000 tick soak (100,000 sim s) now opens the nest (about 43,000 sim s) and runs foragers for the rest; worker count rises slowly (no death until block 3), capped at `MAX_WORKERS`. `tools/soak.py` compares the second half; growth there is small, but the test-runner should note it.

## Skills and rules for the builder

- CLAUDE.md rules: `dev` only, `git status` first and commit only your files, one commit per step, plain messages with no attribution, no em dashes, light checks only.
- No Chromium. Screenshots with `main.py --screenshot`; check `free -m` first.
- No new dependencies. Plain lists for per-cell loops, numpy for whole grids (decisions.md). No per-frame surface creation.
- New save fields only through `ANT_DEFAULTS`, `.get` or Nest defaults, never a `FORMAT` change.
- Ants sense only what is next to them: foragers do not know where food is (the find is a chance per second above ground); roles come from `decide()` stimuli and each ant's own draw, never assigned by the colony.

## Out of scope

- Real food items, trails and pheromones, tapping to drop food (phase 4).
- Worker hunger, death, bodies, cocoon cases and the midden (block 3).
- Digging new chambers and moving brood between piles (block 4); `dig` stimulus is 0 after opening until then.
- Tuning to a stable colony (block 5).
- Weather keeping foragers in (phase 6); the busier surface ideas (parked on the roadmap).

## Left out on purpose

- Threshold learning (doing a task lowers that ant's threshold): age bands and stimuli are enough to show the pattern; block 5 can add it if roles flicker.
- Nurses carrying brood: with one pile there is nowhere to carry it; it comes with chambers in block 4.
- Callow colours for full-size workers: only nanitics have callow sets; full-size callows need more sprite levels, later if the owner wants them.
- Trophallaxis between workers: food is one colony number until worker hunger in block 3.
- A visible food store: Lasius niger keeps food in crops, not in piles; nothing to draw.
- Widening the entrance beyond the plug: the opened shaft is the phase 2 shaft.

## Decisions

Owner, 2026-12-07:

- Food stopgap: chance finds while foragers wander the surface near the entrance, with a daily supply cap (A).
- Returning foragers: most with a full crop (nothing drawn), about 1 in 4 with a small prey bit; colour B rust `#8a3b22`, chosen from `.screenshots/phase-3-block-2/prey-bit.png` (headless, memory under 800 MB).
- Opening starts when the first nanitic is about 1 colony day old; soil pushed out beside the entrance.
- Busier surface later: aphids and honeydew, other small creatures, moving plants and debris, parked on the roadmap (nuptial flights not chosen).
- Still open: `FEED_COST_D = 0.005` (provisional from block 1).

Planner:

- Roles by the response-threshold rule (research item 1) with age bands; `decide()` returns stimuli only.
- Brood laid while sealed becomes nanitics, after opening full-size workers.
- The numbers in the table are first guesses; block 5 tunes them from fast-forward runs.

## Next blocks

- Block 3: worker hunger and death from age and hunger; bodies, cocoon cases and waste carried to a midden.
- Block 4: workers dig new chambers when the colony needs room; brood piles per chamber, nurses carry brood.
- Block 5: fast-forward from a landed queen to a stable colony, tuning, tests for each lifecycle step.

## Next steps

Review round 1: no blocking findings. Next: plan phase 3 block 3.

```
/clear
```
```
/model opus
```
```
/plan-next phase 3
```
