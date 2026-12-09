# Phase 4 block 4: terrain that blends like Terraria (look B)

## Goal

The ground reads as smooth natural soil, not a grid of blocks, while it stays a grid underneath. Phase 4 block 3 only rounded the edges between open space and soil. The owner wants what Terraria does where two kinds of tile meet: dirt against stone, topsoil against dirt, grass on topsoil. The line between them wobbles and interlocks instead of following cell edges, and the harder material gets a thin darker outline.

The owner chose look B on 2026-12-09, from mockups on the live farm's own world:
- the options: `docs/design/phase-4-block-4-options.png` (A today, B, C);
- B larger: `docs/design/phase-4-block-4-b.png`;
- the script that made them: `docs/design/phase-4-block-4-proto.py`. Treat it as the reference for the look. It is a mockup, not production code.

## Done when

- **Merged material edges.** Where two different solid materials meet (grass, topsoil, dirt, clay, stone, spoil), each screen pixel of the 2 px edge layer takes its material from the cell at its position moved by a smooth noise offset, about ±1.5 cells (`BLEND_WARP`). The offset is fixed per world (from the world seed), so the same world always looks the same and nothing shimmers.
  - Open space is never moved: tunnel walls, the surface line and chamber shapes stay exactly where the open mask and block 3's rounding put them, so ants still line up with walls.
- **Outline.** Where two solid materials meet, the pixel on the harder side is darkened by `BLEND_OUTLINE` (0.72 of its colour). Hardness order: stone, clay, dirt, topsoil, spoil, grass.
- **Pixel texture.** Solid pixels (not spoil) take a texture variant per pixel from a fixed per-world pattern instead of one shade per cell, so a cell is not a visible 2x2 block.
- **A soil rim and lit stones.** Solid pixels touching open space are darkened by `BLEND_RIM` (0.8), except grass. Stone pixels with a non-stone pixel above are lightened by `BLEND_STONE_HI` (1.18). These soften tunnel walls and give stones a lit top, as in the mockup.
- **It follows the light and the rain.** Night dimming and wet soil (phase 7) still apply to every pixel, outline and rim included, as they do today.
- **Digging redraws only the tiles it touches,** through block 3's tile mechanism. The incremental-equals-full test covers the new layer.
- **Performance on the Pi.**
  - A full rebuild once per new world.
  - One dug cell at most about 2 ms above block 3's figure (`docs/decisions.md`, 2026-12-08: 5.80 / 8.66 / 9.16 ms).
  - Steady frames unchanged, because the layer is cached.
  - Measured with the same method as block 3 and written in decisions. If it is over, say so with the numbers rather than cutting the look silently.
- **Screenshots** in `.screenshots/phase-4-block-4/`: the whole farm at 1x, the nest at 4x and deep stones at 4x, at noon, plus one at night and one wet. Compare by eye with `docs/design/phase-4-block-4-b.png`.

## Steps

1. **Fixed per-world fields.**
   - `edges.py` (or a new `blend.py`, if that keeps `edges.py` readable): per world, two smooth noise offset fields at 2 px resolution and a texture variant field. Use the prototype's two-octave value noise (scales 5 and 2 px), seeded from the world seed with `numpy.random.default_rng`, never the `random` module.
   - Built once per world and kept with the renderer, not saved.
   - Tests in a new `tests/test_blend.py`: same seed gives the same fields, a different seed different ones, and offsets within ±`BLEND_WARP` cells.
   - Check: pyflakes, `python3 -m pytest -q tests/test_blend.py`.
2. **Merged edges in the edge layer.**
   - Apply the solid-to-solid material swap after block 3's quarter rounding, inside the same tile build, with the same rule as the prototype: only where both the pixel's own material and the sampled one are solid.
   - Tests:
     - open pixels are identical to block 3's output;
     - only solid pixels change, and only to a material found within `BLEND_WARP` + 1 cells;
     - the incremental build equals the full build after digs;
     - block 3's edge tests still pass.
   - Check: `python3 -m pytest -q tests/test_blend.py tests/test_edges*.py`.
3. **Outline, rim, stone highlight and texture.**
   - In the colour step (the LUT path in `render.py`), either as extra shade levels or as a per-pixel factor array built with the tile. Pick whichever keeps a frame without digging as cheap as today, and record the choice.
   - Light and wet apply on top.
   - Tests: the outline lands on the harder side; the rim never touches grass; the light and wet factors still scale every pixel.
   - Check: `python3 -m pytest -q tests/test_blend.py tests/test_render.py`.
4. **Timing and screenshots.**
   - Pi timing as in Done when, written in decisions.
   - Screenshots as in Done when, with `--at`, `--weather` and `--camera`.
   - Check: `python3 -m pytest -q tests/test_render.py tests/test_camera*.py`.
5. **Docs.**
   - `docs/decisions.md`: constants, the colour-path choice, timings.
   - `docs/status.md`: 500 words at most.
   - README: one line on the look.
   - Commit, no push.

## Numbers

| What | Value | Constant |
| --- | --- | --- |
| Edge wobble, cells | 1.5 (noise amplitudes 2.2 and 0.8 px at scales 5 and 2 px, as in the prototype) | `BLEND_WARP` |
| Outline on the harder material | 0.72 | `BLEND_OUTLINE` |
| Soil rim at open space | 0.8 | `BLEND_RIM` |
| Stone top highlight | 1.18 | `BLEND_STONE_HI` |

## Data model

None saved. Per-world fields live in memory and are rebuilt from the seed.

## Effects on other areas

- The renderer's edge layer and colour step. Ants, items, trails, weather drawing and the camera are unchanged.
- Performance as in Done when.

## Skills and rules the builder must load and keep

- CLAUDE.md: `dev`, plain commits with no attribution, no em dashes, light checks only, no push.
- Roadmap ground rules: no pygame in the simulation modules (this is renderer work, so pygame is fine there); only changed cells are redrawn.

## Out of scope

- Drawing close-ups natively at zoom (sharper 4x): later. This block keeps the 2 px layer scaled up.
- A darker back wall in dug space, and light fading with depth (parked Terraria ideas).

## Left out on purpose

- **Look C (dither):** the owner chose B.
- **Grass blades drawn as sprites:** the wobble already gives the grass line tufts, as in the mockup.

## Decisions

- Look B, chosen by the owner 2026-12-09 from `docs/design/phase-4-block-4-options.png`.

## Next steps

```
/clear
```
```
/model sonnet
```
```
/build docs/plans/phase-4-block-4.md
```

Or unattended, in the terminal:

```
pwsh scripts/run-block.ps1 docs/plans/phase-4-block-4.md -OpusEffort medium
```

Or detached:

```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 docs/plans/phase-4-block-4.md -OpusEffort medium -NoQuestions > .run-block/phase-4-block-4.log 2>&1 &
```
