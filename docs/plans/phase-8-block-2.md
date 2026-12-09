# Phase 8 block 2: true-scale grass and small plants on a back layer

Phase 8 (living surface) in seven blocks (`docs/roadmap.md`):
- Block 1 (done, reviewed, CI fixes after): world 1200x360, drawn by view, wide shot on the nest, old saves carried in.
- Block 2 (this plan): true-scale grass (thick blades, 60 to 130 cells tall) and small plants grow from the seed on a layer behind the ants.
- Block 3: climbing blades, stems, trunks and branches (rare: searching foragers, ants going to aphids).
- Block 4: trees with roots.
- Block 5: aphids and honeydew.
- Block 6: passing creatures.
- Block 7: wind on grass, leaves and seeds.

## Why

- Goal: roadmap phase 8 block 2, "grass tufts and small plants grow on the surface from the seed, drawn on a layer behind the ants, not as soil cells. Ants walk past in front of them." The owner chose true scale with thick blades (option D of `docs/design/phase-8-block-2.html`): an ant is 6 cells (about 4 mm), so a cell is about 0.7 mm, and real grass blades are 2 to 6 mm wide and 40 to 90 mm tall. Thick blades are what block 3's ants will climb.
- Evidence: block 1's renderer composes the view's sky and ground into `big` only on change, then blits sprites each frame (`Renderer.draw`, `_compose_big`). A static layer composed into `big` between the sky and the ground costs nothing per frame. The surface row of natural ground is `GRASS` (`World._make_cells`); spoil, tunnels and the entrance replace or cover it.
- Alternatives: (a) plants as soil cells: they would block digging and walking, and the roadmap says back layer. (b) Plants as sprites in the blit list: per-frame cost for about 100 static shapes. (c) Saved plant state: nothing changes over time in this block (owner: seasons later), so plants come from the seed and the world's cells, and nothing is saved.
- Risk: draw cost (an extra colorkey blit per compose and a repaint per light or wet step), plants floating or buried when the surface changes, the look at night. Each step below has a test or a measurement.
- How we will know: `tools/perf.py` before and after; tests on visibility, determinism and the layer; screenshots at noon, night, rain and zoom 3.

## Goal

Thick true-scale grass clumps, short tufts and a few low plants stand on the surface across the world, behind the ants, dimmed with the light and darkened when wet. They grow only where the top cell is grass and come back where spoil washes off.

## Done when

- A new world has grass clumps across the full width, about 11 per 400 columns (stratified: one per slot of about 36 columns, random within the slot), each 2 to 5 blades; blades 3 to 9 cells wide at the base, 60 to 130 cells tall, tapering to a point, with a lighter midrib line; short tufts (thin blades 4 to 12 cells) about 22 per 400 columns; clover patches and dandelion leaf rosettes (no flowers: seasons later) about 3 per 400 columns; all from the world seed, the same every time.
- A plant shows only while every root column under its base has `GRASS` as its top cell (the cell at `world.surface[x]`); covered by spoil, dug out or in the entrance keep it hides, and it shows again when the grass cell is the top cell again (rain wash). A plant whose root columns change surface row moves with it.
- The layer sits behind ants, food, refuse, brood and rain, and in front of the sky; the ground is drawn over the blade bases so they tuck into the soil.
- Plant colours follow the ground light (night dim) and wetness (`WET_DARK` for grass) on the same steps as the ground.
- A frame with nothing changed still returns False. Per-frame cost is unchanged: plants are composed into `big` only when `big` is rebuilt.
- Budget against a fresh `tools/perf.py` run on the commit before this block (same machine, same scenario): draw medians at zoom 1 and 2 within 10 percent, tick median within 10 percent, CPU within 1 point, steady RSS at most 10 MB more. Over budget: written down with the cause after one attempt at the named remedy.
- Light checks pass (pyflakes, py_compile, the named tests).

## Steps

1. Baseline and plant data (`modules/antfarm/plants.py` new, `modules/antfarm/palette.py`, `modules/antfarm/config.py`, `tests/test_plants.py` new, `docs/decisions.md`).
   - First: run `tools/perf.py --save tests/data/save-400x240.json.gz --warm 0` with `--weather rain` and `--weather clear` on the current commit; write both JSON objects in a decisions row "Baseline for phase 8 block 2" (say whether the live farm was running).
   - Palette tokens in `palette.WORLD` (from the demo): `"blade": ("#3f7a2e", "#4f8f3a", "#5fa046", "#6fb052")`, `"clover": "#4c8a3c"`, `"clover_hi": "#6aa857"`, `"stalk": "#5b8c3a"`, `"moss": "#3d6b2c"`.
   - Config (with comments): `PLANT_CLUMPS_PER_400 = 11`, `PLANT_CLUMP_BLADES = (2, 5)`, `PLANT_BLADE_W = (3, 9)` (cells at the base), `PLANT_BLADE_H = (60, 130)`, `PLANT_TUFTS_PER_400 = 22`, `PLANT_TUFT_H = (4, 12)`, `PLANT_LOW_PER_400 = 3` (clover and rosettes), `PLANT_EDGE = 6` (no roots this close to the world's sides).
   - `plants.py` (no pygame): `make(seed)` returns a list of plant dicts built from `random.Random(seed ^ 0x9A57)` across `GRID_W`: `{"kind": "clump" | "tuft" | "clover" | "rosette", "x": root column, "roots": (x0, x1) root columns, "blades": [...]}` for clumps and tufts, where a blade is `{"dx": base offset in px from the root column's left edge, "w": base width px, "h": height px, "lean": tip offset px, "shade": 0..3}` (px = frame pixels, 2 per cell); clover and rosette carry their own small shape numbers (leaflet radius, stem heights, leaf length) scaled to true size from the demo's option D (`plantScale` 4). Blades of a clump are ordered tallest first (drawn behind). Roots are the columns under the base widths.
   - `blade_outline(b, x0, y0)`: the tapered polygon (two quadratic edges from the base corners to the tip, 8 points each) and the midrib polyline, in frame px, from the base point. Block 3 will reuse it for climbing, so it lives here, not in the renderer.
   - `shown(world, p)`: True when every root column's top cell (`world.cells[world.surface[x], x]`) is `GRASS`.
   - Tests: the same seed gives the same list, another seed a different one; counts per 400 columns within the configured numbers plus or minus 30 percent; no root within `PLANT_EDGE` of the sides; blade sizes within ranges; `blade_outline` is closed, symmetric about the midrib at the base, and its top point is the tip; `shown` is False after `set_cell(x, surface[x] - 1, SPOIL)` with `surface[x]` raised (as a spoil drop does), True again after the cell is cleared and the surface restored; False on a column dug to `TUNNEL`.
   - Check: `python3 -m pytest -q tests/test_plants.py`, pyflakes on `modules/antfarm/plants.py tests/test_plants.py`.

2. The plant layer in the renderer (`modules/antfarm/render.py`, `modules/antfarm/__init__.py` for stats, `tests/test_render.py`).
   - The `Renderer` builds `self.plants = plants.make(world.seed)` once per world (not saved). A layer surface `self.flora` covers the plant band only: full frame width, rows from `min(surface) - max blade height - 4` to `max(surface) + 1` (frame px), colorkey `COLORKEY`.
   - `_paint_flora()`: fills the layer with the colorkey, then draws every shown plant with `pygame.draw.polygon` (blades, filled, no antialiasing), `pygame.draw.lines` (midrib, one shade lighter), and circles or ellipses for clover and rosettes, colours times the ground light and the grass wet factor (the same numbers `build_lut` uses for grass). Called at construction, when `set_tone` changes light or wet, and when the set of shown plants changes. The base of each plant sits at its root column's current `surface` row.
   - Shown set: recomputed when `world.surface_rev` changes or when dirty cells touch a surface row (check in `draw` before `_redraw_tiles` clears `dirty`); a tuple of shown flags compared with the last one; repaint only when it differs or a shown plant's surface row moved.
   - `_compose_big`: blit the sky, then the part of `self.flora` under the view (if the view meets the band), then the ground `base` as today. Nothing changes in the per-frame part.
   - Stats per record: `plants` (shown count), `flora_ms` (repaint ms since the last record), `flora_builds`.
   - Tests: a pixel at a shown blade's middle (in the sky above the surface) has a blade colour in a view with no ants; an ant sprite over that pixel draws in front; after a light step the blade pixel is darker and `flora_builds` grew by one; spoil over a clump's root hides it at the next draw; a draw with nothing changed returns False and does not repaint; the layer stays within the band (its height is under 2 x (`max(PLANT_BLADE_H)` + 40) px).
   - Check: `python3 -m pytest -q tests/test_render.py tests/test_plants.py tests/test_modules.py`, pyflakes on `modules/antfarm tests/test_render.py`.

3. Measure, screenshots, docs (`docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`).
   - `tools/perf.py` as in step 1; a decisions row "Phase 8 block 2 against the baseline" with both JSON objects and the comparison. Over budget: one attempt (paint only plants whose bounding box meets the band slice under the view, or cut the layer into 256 px wide chunks painted when they come into view, as the ground's stale tiles do), then write down and leave.
   - Screenshots to `.screenshots/phase-8-block-2/`: `noon.png` (wide shot of seed 42 with a nest), `night.png` (`--at` at local midnight), `rain.png` (`--weather rain`), `zoom3.png` (`--camera 3,...` on a clump with an ant near its base), `mound.png` (the mound bare, clumps either side). Read each: blades stand on the surface (no gaps or floating), the mound and entrance are bare, ants draw in front, night is dim, rain darker.
   - Decisions rows: plant numbers and look (true scale, thick blades, option D); visibility rule (top cell grass); not saved; layer order; repaint triggers; owner notes on climbing (below).
   - Owner to-do: device check "Phase 8 block 2": the grass at arm's length (thickness, how much it hides), at night and in rain, and CPU against the block 1 numbers.
   - Status: block built, light checks, numbers; not run: full suite, soak (CI on push).

## Data model

- Save: none. Plants come from the world seed (`plants.make(seed)`) and the world's cells; nothing is written. Save format stays 1.
- Config: `PLANT_*` constants above. Palette: `blade`, `clover`, `clover_hi`, `stalk`, `moss`.
- Stats: `plants`, `flora_ms`, `flora_builds` (module stats, additive).
- A blade: `{"dx", "w", "h", "lean", "shade"}` in frame px from its root column, plus `blade_outline` for geometry; block 3 builds climbing on these.

## Effects on other areas

- Runner, autostart: none.
- Colony, ants, navigation, food, trails: none (the layer is drawn only; ants do not see plants until block 3).
- Performance: per frame nothing; per `big` rebuild one more colorkey blit of at most the view's size; per light or wet step one repaint of about 100 plants (a few ms). Memory: the band layer is about 2400 x 330 px x 4 bytes, about 3 MB.
- Carried-in live colony: the same seed gives plants across the whole world; the old mound and the entrance stay bare by the visibility rule.
- Later blocks: block 3 (climbing) uses `blade_outline`; block 7 (wind) will sway blades (cached frames); seasons (flowers, winter colour) parked by the owner.

## Skills and rules the builder must load and keep

- `CLAUDE.md` (dev branch, light checks only, plain commits with no attribution, no em dashes, screenshots folder).
- Ground rules in `docs/roadmap.md` (low CPU, no memory growth, only changed things redrawn, the runner knows nothing about ants).
- `docs/decisions.md` rows on the renderer by view and lazy recolour (phase 8 block 1), wet soil (phase 7 block 1), terrain look B (phase 4 block 4).
- The demo `docs/design/phase-8-block-2.html` option D is the look to match.

## Out of scope

- Climbing (block 3), trees and roots (block 4), aphids (block 5), creatures (block 6), wind and sway (block 7).
- Flowers, seasons, growth and dying back (owner: later, with the seasons).
- Plants as obstacles: ants walk past in front, food and refuse lie in front.
- Ants reacting to plants in any way.

## Left out on purpose

- Saving plants: nothing about them changes over time in this block; the seed and the cells give the same picture after a restart.
- Per-plant sprites in the blit list: about 100 static shapes would cost every frame for no gain.
- Lazy chunked painting from the start: one repaint is a few ms and happens only on light, wet or shown changes; chunking is the remedy if step 3 measures otherwise.
- Option E (denser): the owner chose D, so the ants, mound and sky stay visible between clumps.

## Decisions

- Look: true scale with thick blades (option D of `docs/design/phase-8-block-2.html`: blades 3 to 9 cells wide, 60 to 130 tall, about 11 clumps per 400 columns, short tufts between, low clover and rosettes). Owner, 2026-12-09 ("thicker, because the ants climb on it", fewer clumps than E).
- Over time: plants are fixed per world and reappear where spoil washes off; seasons and flowers later. Owner, 2026-12-09.
- Climbing (for block 3 and phase 9): ants climb grass rarely, mostly exploring foragers; something up a blade (later a spider) is found by an ant that climbs and meets it, which then attacks, runs, or calls others with pheromone; nothing "knows" it is there. Owner, 2026-12-09.
- Budget: as block 1 (draw and tick within 10 percent, CPU within 1 point), memory at most 10 MB more. Planner.

## Next steps

Review round 2: no blocking findings. Next: plan phase 8 block 3 (climbing).

```
/clear
```
```
/model opus
```
```
/plan-next
```
```
pwsh scripts/run-block.ps1 -Phase "phase 8" -MaxBlocks 1 -OpusEffort medium
```
```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 8" -MaxBlocks 1 -NoQuestions -OpusEffort medium > .run-block/phase-8-block-3.log 2>&1 &
```
