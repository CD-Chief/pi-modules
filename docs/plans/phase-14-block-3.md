# Phase 14 block 3: snow, frost and autumn leaves

## Why

- Goal: finish the approved seasons look. Winter gets snow on the soil, frost on the plants and flakes instead of rain; autumn gets fallen and falling leaves in autumn colours.
- Evidence: the look is approved (owner, 2026-12-26, `docs/design/phase-14-seasons.png`). The demos draw it in the real renderer: `docs/design/phase-14-block-3-winter.png` and `docs/design/phase-14-block-3-autumn.png`, both from `docs/design/phase-14-block-3-sheet.py`. There, frost took 4 to 6 ms and snow 3 to 5 ms per plant layer repaint on the Pi (a repaint takes about 35 ms and happens at changes only).
- Alternative: a separate snow layer blitted each frame. Rejected: painting into the plant layer costs nothing per frame, and the sway frames get it too.
- Risks: (1) real rain darkens colours through `_tone`, so snow would turn grey (step 1 sets wet to 0 in winter). (2) Ants, food and aphids are cached blits, so a season change must rebuild them. (3) Falling leaves in calm autumn weather cause extra redraws.
- How we will know: `tests/test_season_snow.py` and `tests/test_season_leaves.py`, screenshots beside the demos, one perf run in winter with rain.

This is the last block of phase 14: 1 clock and winter behaviour, 2 season palettes (both reviewed), 3 this one.

## Goal

In colony winter the ground lies under snow, plants carry frost, real rain falls as snowflakes, and aphids and surface litter are out of sight. In colony autumn coloured leaves lie on the soil and fall from the shrubs.

## Done when

- `tests/test_season_snow.py`, `tests/test_season_leaves.py`, `tests/test_season_look.py`, `tests/test_wind.py` and `tests/test_render_view.py` pass, pyflakes is clean, and the CI push run is green.
- In spring and summer every drawn pixel is as before, wind and rain included.
- Winter and autumn screenshots match the demos: snow option A, leaf option B.
- The winter perf run has draw1, draw2 and CPU within 10 percent of the numbers in step 4, or the difference is in status for the review.

## Steps

One commit each. Check per step: `python3 -m pyflakes` on the changed files and `timeout 300 python3 -m pytest -q` on the test files named.

### 1. Snow on the soil and frost on the plants

Files: `modules/antfarm/palette.py`, `config.py`, `plants.py`, `render.py`, `tests/test_season_snow.py` (new). Run the new file and `tests/test_season_look.py`.

- `plants.snow(seed)`: a list with one depth in frame px per column, a slow random walk from its own stream, as `snow` in the demo script. `Renderer.__init__` keeps it as `self.snow`, before the first `_paint_flora`.
- `_paint_flora`, only when `self.season == "winter"`, after all plants, for the still layer and for sway frames:
  - Frost first: every plant pixel with no plant pixel above it, within the painted span, takes the frost colour (numpy on `pixels2d`, as `frost` in the demo; delete the array views before the next draw call on the surface).
  - Then snow, per column in the span: from `depth` px above the top of the surface cell down to 2 px below that top. Bottom px in the shade colour, top px white, the rest the body colour, as `paint_snow` with `k = 1`. The ground is drawn over it, so ragged soil edges show no sky. Snow closes the entrances, as on the approved sheet.
  - All colours through `_tone`, so snow dims at night. In a sway frame subtract `ox` from x; the snow does not move.
- `_wet_step(season)`: 0.0 in winter. Pass the new season from `draw` (there `self.season` is still the old one) and `self.season` from `__init__`.
- `_flora_state`: in winter append `tuple(w.surface)`, so a changed surface repaints the snow. `surface_rev` already goes up at each surface change.
- Tests: same seed gives the same depths, all within `SNOW_PX`, and `plants.make`, `shrubs` and `flowers` for seed 42 are unchanged; snow colours are in the layer in winter and in no other season; a column's top snow pixel is at `2 * surface - depth`; a plant's top pixel is frost in winter; sway frames hold snow at the same pixels as the still layer; raising a column's surface (with `surface_rev`) repaints once; with weather wet at 1 the snow colour is the same as when dry; night snow is darker than day snow.

### 2. Flakes, and what lies on the ground

Files: `modules/antfarm/render.py`, `config.py`, `palette.py`, `tests/test_season_snow.py`. Run the new file and `tests/test_render_view.py`.

- `Rain.step(..., snow=False)` and `Rain.draw(..., snow=False)`. With snow: the same drops and the same count, falling at `FLAKE_FALL_PX_S`, moved sideways by wind (`FLAKE_WIND_PX_S * wind * dt`) plus a small sway from the drop's index and the real time (no random draws), drawn 2 by 2 px. A flake ends at the soil line less `SNOW_PX[0]`, so it melts into the snow. Without snow every number and random draw is as today.
- The renderer passes `snow=self.season == "winter"`; the flake colour is `mix(self.sky.low, SNOW["body"], 0.85)`. Flakes fall only when the real weather has rain, as the roadmap says.
- Aphids: `_cl_pos()` returns `[]` in winter. That also ends the shifts, drops and sway redraws. The cached list itself stays.
- `_build_blits` in winter: skip items (bodies, cases, wings) above the soil line (`it["y"] < surface[x]`), they lie under the snow; lift food above the soil line by the column's snow depth, so food you tap stays in view. Items inside the nest draw as today. The colony's data does not change.
- Add `self.blits_season`; a season change rebuilds the blits in that same draw, like `blits_light`.
- Tests: rain in winter draws 2 by 2 flakes and no rain drops, summer the other way round; a flake falls slower than a drop; none is drawn below the soil line; a surface body and the aphids are not in `blit_list` in winter and are back in spring after one draw; a body inside the nest stays; food on the ground is lifted by the snow depth; `col.items` and `col.foods` are equal before and after.

### 3. Autumn leaves

Files: `modules/antfarm/plants.py`, `palette.py`, `config.py`, `wind.py`, `render.py`, `tests/test_season_leaves.py` (new). Run the new file and `tests/test_wind.py`.

- Lying leaves: `plants.fallen(seed)`, a list of `{"x", "c"}` from its own stream, one per equal slot, clear of the sides as `flowers` is. Option B of the demo: 6 by 3 px, right half 15 percent darker, one of four colours, at the soil line, through `_tone`. Painted in autumn only, after the shrubs, still in sway frames.
- `plants.fallen_shown(world, f)`: the surface cells of columns x to x + 2 are all solid, so no leaf hangs over an entrance. `_flora_state` in autumn appends the surface row or None per leaf; add the columns to `plant_cols`.
- `Drift.set_season(name)`, called where the renderer sets its season (in `__init__` and in `set_tone`). It clears the items when it enters winter or leaves autumn; in winter nothing spawns.
- Drift in autumn: leaf colours from `FALLEN`, and a settled leaf keeps its own colour; the sprite cache key gets an autumn flag. `Drift.spots` is a list of frame points: `_paint_flora` (still layer only) fills it in autumn with the leaf positions of the shown shrubs in the span, else it is empty.
- Spawning in autumn: always a leaf, never fluff. With a spot inside the view, a leaf starts at a random one, in any wind, every `LEAF_FALL_GAP_S * uniform(0.5, 1.5) / (1 + 2 * wind)` s. Without a spot in view, today's rule from the view's left edge, with its wind limit. `DRIFT_MAX`, `SETTLED_MAX` and `DRIFT_STEP_S` stay.
- Other seasons draw the same random numbers in the same order as today.
- Tests: `fallen` is the same per seed and changes no other plant list; lying leaves show in autumn only and not over an opened column; in calm autumn weather with a shrub in view a leaf falls from a shrub leaf's position and settles in an autumn colour; no shrub in view and calm means no leaves; never more than `DRIFT_MAX` in the air; autumn to winter clears the drift; a summer run with a fixed seed in wind gives the same items as a `Drift` without `set_season`.

### 4. Screenshots, perf run, docs

Files: `README.md`, `docs/roadmap.md`, `docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`. No test file.

- Perf run, once, in the background: `SDL_VIDEODRIVER=dummy timeout 900 python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain --season winter`. Compare with phase 14 block 2 (spring, rain, same save): ticks 0.992, draw1 4.978, draw2 4.853, CPU 13.65, RSS 159.4; and with phase 13 block 1 (summer): draw1 4.2, draw2 4.668, CPU 13.2. Noise is about 10 percent; no second run.
- Screenshots into `.screenshots/phase-14-block-3/`: `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --new-world --season winter --weather rain --at 2026-06-21T12:00:00 --camera 1,1200,330 --screenshot .screenshots/phase-14-block-3/winter.png`, the same with `--season autumn --weather clear`, and both at zoom 3. The world differs from the demo's; compare snow, frost and leaves, not plants.
- Before step 1, take a summer and a spring screenshot the same way; after step 3 take them again and compare them byte for byte.
- README "Seasons": snow, frost, flakes for rain, leaves. Roadmap: block 3 built. Owner-todo: change "snow and leaves come with block 3" in the block 1 device check, and add "in winter: snow over the entrances, flakes when it rains outside, tapped food lies on the snow; in autumn: leaves fall from the shrubs, not too many". Decisions and status as usual.

## Time budget

About 30 minutes plus the CI push run. One headless run on the Pi: the perf run, stopped at 15 minutes. Screenshots take seconds each. No live-save check and no CI lifecycle run: nothing in the simulation changes.

## Data model

Nothing saved, no new stats keys. New constants:

- `palette.SNOW = {"body": "#f4f8fa", "shade": "#d6e0ea", "top": "#ffffff", "frost": "#e6eef4"}` and `palette.FALLEN = ("#c8642a", "#d88e2e", "#a8442a", "#e0b040")`, as RGB like the rest.
- `config.py`, group "Snow and leaves (phase 14 block 3)": `SNOW_PX = (3, 7)`, `SNOW_STEP_P = 0.35`, `FLAKE_FALL_PX_S = 40.0`, `FLAKE_WIND_PX_S = 30.0`, `FLAKE_SIZE = 2`, `FALLEN_PER_400 = 30`, `LEAF_FALL_GAP_S = 8.0`.
- `plants.SNOW_MIX = 0x5709`, `plants.FALLEN_MIX = 0x1EAF`.

Drift items keep their shape; the colour index runs 0 to 3 in autumn, 0 to 2 otherwise. `set_season` clears the items when autumn ends, so an index of 3 never reaches the other seasons' sprites.

## Effects on other areas

- Live farm: after the update it shows the look of its colony season at once. The first snow comes with its first winter.
- Performance: about 10 ms more per plant layer repaint in winter, nothing per frame. Flakes cost what rain costs. In calm autumn weather with a shrub in view, up to about 3 extra redraws a second.
- Runner, autostart, other modules: none.

## Skills and rules the builder must load and keep

- `.claude/skills/build/SKILL.md` and CLAUDE.md: no em dashes, plain commits with no attribution, light checks only, push `dev` at the end.
- Draw only: no draws from the colony's random stream, no change to `colony.py`, `food.py` or `weather.py`.
- Copy values from the demo script; do not import it.
- A failing seeded test is fixed at its cause, never by pinning another seed.

## Out of scope

- The lifecycle "levels off" limit, which waits for the owner.
- What the colony does in winter (block 1), including a digger that carries one load out as winter starts.

## Left out on purpose

- Snow that builds up and melts over some hours: a season changes in one step (block 2). Can be added later as depth steps.
- Flakes in dry winter weather: the roadmap ties them to real rain.
- Snow on clouds, creatures and ants: the few ants still outside as winter starts walk through the snow for a short while.
- Bare shrubs in winter: the approved sheet keeps the leaves, grey and frosted.
- The pheromone overlay (`--trails`) in winter: a check tool, not part of the look.

## Decisions

- Look per season: owner, 2026-12-26 (`docs/design/phase-14-seasons.png`).
- Provisional (overnight): snow option A, 3 to 7 px deep as drawn on the approved picture, not 3 to 7 cells as its text says.
- Provisional (overnight): snow closes the entrances.
- Provisional (overnight): leaf option B, 6 by 3 px, about 30 per 400 columns.
- Provisional (overnight): in autumn leaves also fall in calm weather, from the shrubs only.
- Provisional (overnight): in winter aphids and surface litter are hidden, and food lies on top of the snow.
- Provisional (overnight): flakes only when it really rains.

See `docs/owner-review.md`.

## Next steps

Block reviewed, no findings: phase 14 is done. Before merging: the lifecycle check still fails "levels off" (owner decision, `docs/owner-review.md`), and the device checks are in `docs/owner-todo.md`.

Merge the phase (owner):

```
git checkout main
```
```
git merge --no-ff dev -m "Merge dev into main"
```
```
git push origin main
```
```
git checkout dev
```

Plan phase 15:

```
/clear
```
```
/model opus
```
```
/plan-next phase 15
```

Or unattended, in the terminal or detached:

```
pwsh scripts/run-block.ps1 -Phase "phase 15" -MaxBlocks 1 -OpusEffort medium
```
```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 15" -MaxBlocks 1 -OpusEffort medium -NoQuestions > .run-block/phase-15.log 2>&1 &
```
