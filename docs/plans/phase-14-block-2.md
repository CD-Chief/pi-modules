# Phase 14 block 2: the season palettes

## Why

- Goal: the farm shows which season the colony is in. Block 1 gave the clock and the winter behaviour, but winter still looks like summer.
- Evidence: the look is approved (owner, 2026-12-26, `docs/design/phase-14-seasons.png`). That sheet recoloured screenshots; the demos of this block draw the same colours with the real renderer: `docs/design/phase-14-block-2-seasons.png` (four seasons) and `docs/design/phase-14-block-2-flowers.png` (three flower sizes), both from `docs/design/phase-14-block-2-sheet.py`.
- Alternative: tint the finished frame each draw. Rejected: it costs time on every frame and also tints ants and soil. A palette swap repaints once per season change, the same work as a light step.
- Risks: (1) a cached surface keeps the old season's colours, above all the sway frames in wind. (2) A renderer test that pins summer colours starts to depend on the clock; `tests/conftest.py` keeps seasons off, so it should not. (3) The sky object outlives a world, so a new colony could start under a winter sky.
- How we will know: `tests/test_season_look.py`, four screenshots beside the demo, one perf run in spring (the season with the most to draw).

The phase in blocks: 1 clock and winter behaviour (reviewed), 2 this one, 3 snow layer, frost, flakes for rain, fallen and blowing autumn leaves, aphids and trails under snow (not planned).

## Goal

The sky, grass, clover, rosettes and shrubs take the colours of the colony's season, small flowers stand in the grass in spring, and `--season` holds a season's look for screenshots.

## Done when

- `tests/test_season_look.py`, `tests/test_sky.py`, `tests/test_shrubs.py`, `tests/test_wind.py` and `tests/test_perf_tool.py` pass, pyflakes is clean, and the CI push run is green.
- In summer every drawn pixel is as before.
- Screenshots of the four seasons match `docs/design/phase-14-block-2-seasons.png` in colour, and spring shows flower option C.
- The spring perf run has draw1, draw2 and CPU within 10 percent of the phase 13 block 1 numbers (step 4), or the difference is recorded in status for the review.

## Steps

One commit each. Check per step: `python3 -m pyflakes` on the changed files and `timeout 300 python3 -m pytest -q` on the test files named.

### 1. Season colours and the sky

Files: `modules/antfarm/palette.py`, `modules/antfarm/sky.py`, `tests/test_season_look.py` (new). Run the new file and `tests/test_sky.py`.

- `palette.py`: `SEASON_WORLD`, `SEASON_DAY` and `world(season)`, as under "Data model". Copy the hex values from `SEASON` and `SKY_DAY` in the demo script; do not import the script.
- `world("summer")` returns `WORLD` itself (the same object). Other seasons return `{**WORLD, **SEASON_WORLD[season]}`, built once and kept in a module dict. An unknown name returns `WORLD`.
- `sky_colors(elev, morning, day=None)`: `day` replaces `SKY["day"]` in the last key; None keeps today's result. Night, twilight, sunrise and sunset stay the same in every season.
- `Sky.season = "summer"` in `__init__`, and `Sky.set_season(name)`: when the name differs, store it and set `self._next = None`, so the next `refresh` recomputes. It does not refresh by itself. `refresh` passes `SEASON_DAY.get(self.season)`. The top and low colours are already in the sky's key, so nothing else changes. Gloom mixes on top, as today.
- Tests: summer returns `WORLD` itself; every key in `SEASON_WORLD` exists in `WORLD` with the same number of colours; soil, tunnel, root, aphid and food colours are the same in all seasons; the noon sky is `SEASON_DAY["winter"]` in winter and `SKY["day"]` in summer and autumn; the night sky is equal in all four; after `set_season` the next `refresh` returns True by day without waiting a second.

### 2. The renderer swaps palettes, and `--season`

Files: `modules/antfarm/render.py`, `modules/antfarm/__init__.py`, `main.py`, `tests/test_season_look.py`. Run the new file, `tests/test_shrubs.py` and `tests/test_wind.py`.

- `Renderer.__init__` gets a last argument `season=None` (a fixed look). Keep the palette passed in as `self.base_palette`. `_season()` returns the fixed look if there is one, `"summer"` without a colony, else `seasons.at(getattr(colony, "t", 0.0))[0]`. Read it from `t`, not from `colony.season`: a loaded colony says summer until its first update, and the first frame would flash.
- `_season_palette(name)`: `self.base_palette` in summer, else `palette.world(name)` (import the module under another name, since the constructor has a `palette` argument).
- In `__init__`, before `sky.refresh(force=True)`: set `self.season`, call `sky.set_season(self.season)`, and set `self.palette`. This also resets the sky for a new world.
- `set_tone(light, wet=0.0, season=None)`: None keeps the current season. When light, wet or season changed: store them, swap `self.palette`, rebuild the colour table, `recolour(lazy=True)`, `_paint_flora()`, as today. One repaint, even when light and season change together.
- `draw`: get the season, call `sky.set_season` before `sky.refresh()`, and pass the season to `set_tone`.
- `_sway_update`: add `self.season` to the key. Without it the sway frames keep the old colours, because `flora_key` holds positions only.
- Root, aphid and sprite caches need no season key: their colours do not change.
- `main.py`: `--season` with choices spring, summer, autumn, winter, default None, help "hold this season's look (screenshots, checks); the colony keeps its own season". `settings["season"] = args.season`. `AntFarm` passes `season=self.settings.get("season")` in both places that build a `Renderer`.
- Tests, with `SEASONS_ON` on and a stub or real colony whose `t` reaches a season (`t_of` in `tests/test_seasons.py` shows how): the first frame of a renderer built in winter uses winter grass; moving `t` over the autumn boundary makes `draw` return True once, repaints flora once and changes a blade pixel and a grass cell to autumn colours, and the next draw returns False (clear weather, still clock); in wind the sway frames are rebuilt in the new colours; a new renderer in summer on a sky left in winter shows the summer sky; the fixed look wins over the clock; with `SEASONS_ON` off it is summer; `--season` parses and refuses other words.

### 3. Spring flowers

Files: `modules/antfarm/plants.py`, `modules/antfarm/palette.py`, `modules/antfarm/config.py`, `modules/antfarm/render.py`, `tests/test_season_look.py`. Run the new file and `tests/test_wind.py`.

- `plants.flowers(seed)`: a list of `{"x", "h", "c"}` from its own stream (`seed ^ FLOWER_MIX`), so the plants of a seed stay the same. One per equal slot across the world, clear of the sides by `PLANT_EDGE + 4`, as `flowers` in the demo script does. `h` is the stalk in frame px, `c` 0 for white (60 percent) or 1 for yellow.
- A flower shows only in spring and only while the top cell of its column is grass.
- Drawn in `_paint_flora` after the shrubs, inside the painted span only: a 1 px stalk in the `stalk` colour and option C's head (3 by 3 px cross of petals with a middle), all through `_tone`. In a sway frame the head and stalk top move by `round(WD.bend(C.SWAY_PX * C.SWAY_SHRUB_K * ws, WD.phase(bx), k))`; the foot stays.
- `_flora_state`: in spring, append per flower its surface row or None, so digging or a mound under a flower repaints the layer. In other seasons append nothing. Add the flower columns to `plant_cols`. Flowers do not count in `flora_shown`.
- Tests: the same seed gives the same flowers; `plants.make` and `plants.shrubs` for seed 42 are not changed by it; petals are in the flora layer in spring and in no other season; a flower goes when its top cell stops being grass; the foot does not move in a sway frame.

### 4. Screenshots, perf run, docs

Files: `tools/perf.py`, `README.md`, `docs/roadmap.md`, `docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`. Run `tests/test_perf_tool.py`.

- `tools/perf.py`: `--season` with the same four choices, default None, passed as `settings["season"]`. `SEASONS_ON` stays off there, so the default run stays summer.
- Perf run, once, in the background: `SDL_VIDEODRIVER=dummy timeout 900 python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain --season spring`. Compare with phase 13 block 1 (rain, same save): ticks 1.004, draw1 4.2, draw2 4.668, CPU 13.2, RSS 159.3. Run noise is about 10 percent; no second run.
- Screenshots into `.screenshots/phase-14-block-2/`, one per season: `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --new-world --season spring --weather clear --at 2026-06-21T12:00:00 --camera 1,1200,330 --screenshot .screenshots/phase-14-block-2/spring.png`, and spring again at zoom 3. The world differs from the demo's; compare colours and flowers, not plants.
- README: in "Seasons", replace "The look does not change yet." with what changes, and name `--season`. Roadmap: block 2 built. Owner-todo: change the "look stays summer" line in the block 1 device check, and add "watch a season change on the farm: sky and plants change together, no old colours left when the wind blows". Decisions and status as usual.

## Time budget

About 30 minutes plus the CI push run. One headless run on the Pi: the perf run, a few minutes, stopped at 15. The screenshots take seconds each. No live-save check and no CI lifecycle run: nothing in the simulation changes.

## Data model

Nothing saved, no new stats keys. New constants:

- `palette.SEASON_WORLD = {"spring": {...}, "autumn": {...}, "winter": {...}}`, each with overrides for `grass` (2 colours), `blade` (4), `clover`, `clover_hi`, `stalk`, `shrub_stem`, `shrub_leaf` (3).
- `palette.SEASON_DAY = {"spring": (top, low), "winter": (top, low)}`: spring `#78aedf`, `#9bc6eb`; winter `#9fbbd3`, `#b1c7d9`. These are the sheet's sky mixes worked out.
- `palette.FLOWER = {"petal": ("#f4f0e0", "#f2d04a"), "heart": ("#f2d04a", "#c8902a")}`, white first, as RGB like the rest.
- `config.py`, group "Season look (phase 14 block 2)": `FLOWERS_PER_400 = 30`, `FLOWER_H = (6, 26)`, `FLOWER_WHITE = 0.6`. `plants.FLOWER_MIX = 0x3F10`.

## Effects on other areas

- Live farm: it was in colony autumn on 2026-12-26, so after an update the plants turn gold at once, and winter follows.
- Performance: one repaint of the view and the flora layer at a season change, about four times in 3.7 days. Per frame only a cheap season lookup.
- Runner: one new option. Autostart and other modules: none.

## Skills and rules the builder must load and keep

- `.claude/skills/build/SKILL.md` and CLAUDE.md: no em dashes, plain commits with no attribution, light checks only, push `dev` at the end.
- Draw only: no draws from the colony's random stream and no change to `colony.py`.
- `seasons.py` keeps importing only `config`.
- A failing seeded test is fixed at its cause, never by pinning another seed.

## Out of scope

- Block 3: snow on the ground, frost on plant edges, snowflakes in place of rain, autumn colours for the blowing and settled leaves, aphids and trails in winter.
- The lifecycle "levels off" limit, which waits for the owner.

## Left out on purpose

- A slow fade between seasons: each step would repaint the layers, and the approved plan is a swap. Can be added later.
- The caption clod keeps its green tufts: it is a sign on the screen, approved as it is.
- Shrub bark, roots and soil keep their colours: the sheet changes plant greens and sky only.
- Different sunrise, sunset and night colours per season: the approved sheet shows day only.

## Decisions

- Look per season: owner, 2026-12-26. Season colours on the colony clock: Claude for the owner, 2026-12-25.
- Provisional (overnight): flower option C, four petals and a middle, on short stalks in the grass, about 90 across the world.
- Provisional (overnight): exact colours per plant part, taken from the sheet's ramps.
- Provisional (overnight): the season changes in one step, without a fade.
- Provisional (overnight): `--season` changes the look only, not what the colony does.

See `docs/owner-review.md`.

## Next steps

Reviewed, round 1: no blocking findings. Plan block 3 (snow, frost, leaves):

```
/clear
```
```
/model opus
```
```
/plan-next phase 14
```

Or unattended, in the terminal or detached:

```
pwsh scripts/run-block.ps1 -Phase "phase 14" -MaxBlocks 1 -OpusEffort medium
```
```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 14" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-14-block-3.log 2>&1 &
```
