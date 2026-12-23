# Phase 11 block 1: shrubs with roots

## Goal

A few seeded shrubs stand on the wide surface (roadmap phase 11, block 1, owner 2026-12-22: shrubs, not trees). Each world gets a mix of the three approved forms from `docs/design/phase-11.png`: S1 low round bush, S2 sapling, S3 spreading twigs. Stems, branches and leaves are drawn on the back plant layer behind the grass; roots are drawn into the soil, over solid cells only, so a tunnel dug through a root shows as open tunnel (digging passes through roots; the simulation does not change).

The data is built for block 2 too: stems and branches are polylines in frame px from the base, so climbing can walk them later.

## Done when

- `plants.shrubs(seed)` gives the same list for the same seed and a different one for another; 4 shrubs on the 1200-column world (`SHRUBS_PER_400` 1.25, rounded), all three forms present on seeds 1, 2, 3 and 42 (cycled from a seeded shuffle), none within `SHRUB_GAP` columns of another shrub or `PLANT_EDGE + 40` of the sides.
- The grass, tufts, clover and rosettes of a seed are unchanged (`plants.make(seed)` returns the same as before the block; shrubs use their own random stream).
- In the renderer, shrubs paint into the flora layer before the other plants (so grass stands in front), the band reaches the tallest shrub, and each shrub's paint box uses its own reach.
- Roots are drawn after the ground and before the sprites, only over solid cells: a test digs a cell under a shrub's root and the root pixels of that cell become the tunnel colour on the next draw; a root over solid soil stays.
- `stats()` gives `shrubs` (shown shrubs) and `root_ms` (time spent building root sprites); `flora_ms` and `root_ms` stay small (numbers recorded in decisions.md).
- `tools/perf.py` draw and tick medians within 10 percent of the run on the base commit (the phase's load rule), numbers in decisions.md.
- pyflakes clean on changed files; `tests/test_shrubs.py` and `tests/test_plants.py` pass on the Pi; CI push run green.

## Steps

### 1. Shrub data (`modules/antfarm/plants.py`, `config.py`, `palette.py`)

- Config (cells or px as noted, one line each, comments say provisional overnight):
  - `SHRUBS_PER_400 = 1.25` (4 on 1200 columns), `SHRUB_GAP = 160` columns between shrub bases.
  - Heights in frame px: `SHRUB_BUSH_H = (150, 210)`, `SHRUB_SAPLING_H = (240, 320)`, `SHRUB_TWIGS_H = (130, 190)`. The surface sits about 350 frame px below the top of the world, so a sapling fits on screen at zoom 1. Half widths: bush 0.6 to 0.75 of its height, sapling 0.4 to 0.5, twigs 0.75 to 0.9.
  - Roots in frame px: `SHRUB_ROOT_DEPTH = (50, 90)`, `SHRUB_ROOT_SPREAD = (60, 100)` (half width), `SHRUB_ROOTS = (6, 10)` main roots.
- Palette: `shrub_bark` (sapling trunk, "#6b4a30"), `shrub_stem` (bush and twig stems, "#5d7432"), `shrub_leaf` (three greens "#3f7f2f", "#55993c", "#6fb04f"), `root` (two browns "#7a5634", "#8f6a45"). Keep them in the palette table like the other plant colours.
- `plants.shrubs(seed)`: `random.Random(seed ^ SHRUB_MIX)` (new constant), base columns by slots with the gap rule (draw slot columns, drop one that breaks the gap, try again up to a fixed number of times; never loop forever), forms from a seeded shuffle of the three cycled over the count. One dict per shrub (data model below). Generators `_bush`, `_sapling`, `_twigs`:
  - Bush (S1): 8 to 12 stems fanning up from the base (each a 3-point polyline, width 2 px), 70 to 110 leaves as small round blobs (radius 4 to 6 px) packed in an ellipse over the upper two thirds, shades 0 to 2.
  - Sapling (S2): one trunk (4 to 6 px wide, slight bend, 4 points), 3 branches from the upper half of the trunk (2 px, 3 points), 25 to 40 leaves per branch tip cluster and the crown.
  - Twigs (S3): 14 to 20 thin stems (width 1 to 2 px) fanning out wide from the base, each with 4 to 7 small leaves (radius 3 to 4 px) along it.
  - Roots for all forms: `SHRUB_ROOTS` main roots from the base downward and outward, each a 4 to 6 point polyline (width 3 px at the base, 1 px at the tip given per segment), some with one side root.
- No pygame in `plants.py` (as today).
- Tests (`tests/test_shrubs.py`, new): same seed same list, other seed differs; count and gap and side rules on seeds 1, 2, 3, 42; all three forms on those seeds; heights and root depths in range; every leaf and stem point inside `reach` and `h`; `plants.make(42)` unchanged by this step (compare to a fixed fingerprint taken before the change: count and the first and last plant's `x`).
- Check: `python3 -m pyflakes modules/antfarm/plants.py modules/antfarm/config.py modules/antfarm/palette.py tests/test_shrubs.py`, `timeout 300 python3 -m pytest -q tests/test_shrubs.py tests/test_plants.py`.

### 2. Shrubs on the plant layer (`modules/antfarm/render.py`)

- `Renderer.__init__`: `self.shrubs = PL.shrubs(seed)`; a paint box per shrub from its `reach`; `plant_cols` marks its root columns (so a dirty cell at its base triggers the flora check as for plants).
- Shown rule: a shrub shows while the top cell of its base column is solid ground (grass, topsoil, dirt, clay or spoil), so a spoil cone at its foot does not hide it; its base sits on that column's surface row (as plants do). Grass plants keep their rule.
- `_flora_state` includes each shrub (shown, base row); `_flora_band` top is the lower of the grass top and the tallest shrub's top (minus 4 px, clamped at 0).
- `_paint_flora`: shrubs first, inside the painted span only: stems as `pygame.draw.lines` with their width, leaves as `pygame.draw.circle`, colours through `self._tone` (ground light and grass wetness as plants). Count shown shrubs in `self.shrubs_shown`.
- `stats()` in `modules/antfarm/__init__.py`: add `shrubs` (and `root_ms` from step 3; 0.0 until then) next to `plants`; add both to any stat key list a test checks.
- Tests (`tests/test_shrubs.py`): a renderer on seed 42 (dummy driver, as `tests/test_render.py` builds one) paints its shrubs: a pixel at a known leaf of a shown shrub in the flora layer is a leaf colour; a shrub's band top is inside the layer; the shrub is painted before grass (a grass blade pixel that overlaps a leaf keeps the blade colour); `shrubs_shown` is 4 on the fresh world.
- Check: pyflakes on `render.py`, `__init__.py`, the test; `timeout 300 python3 -m pytest -q tests/test_shrubs.py tests/test_render.py`.

### 3. Roots in the soil (`modules/antfarm/render.py`)

- Per shown shrub a small root sprite (colorkeyed, frame px), built from its root lines at its base row and toned with the ground light (`self._tone` without the wet factor is fine; roots are under ground). Its cell box (x0, y0, x1, y1) is kept.
- Mask: after drawing the lines, set to the colorkey every pixel whose cell is open (`world.cells` is AIR or TUNNEL in the box, repeated 2x with numpy, written with `surfarray.pixels2d` or a blit of a mask surface). So roots show only in solid soil, walls included, and a dug cell shows the tunnel.
- Rebuild a shrub's root sprite when: the tone changes (in `set_tone`, with the flora repaint), its base row changes, or a dirty cell lies in its cell box (check in `draw` before `_redraw_tiles` clears `w.dirty`; a box test per dirty cell per shrub, only 4 shrubs). Time it into `self.root_ms`.
- `_compose_big`: after `self.big.blit(self.base, ...)`, blit each root sprite that meets the view. Draw order is then sky, plants, ground, roots, then rain and sprites (ants walk in front of roots).
- Tests: on a world with a shrub, a root pixel over solid soil is a root colour in the composed view; dig the cell under it (`world.dig`), draw again, the same pixel is no longer a root colour and the root sprite was rebuilt once (`root_builds` counter); a dirty cell outside every root box rebuilds no root sprite; a tone change rebuilds them.
- Check: pyflakes on `render.py` and the test; `timeout 300 python3 -m pytest -q tests/test_shrubs.py`.

### 4. Perf, screenshot, docs (`docs/decisions.md`, `docs/status.md`, `docs/owner-todo.md`)

- Perf (the block changes drawing): `SDL_VIDEODRIVER=dummy python3 tools/perf.py --save tests/data/save-400x240.json.gz --warm 0 --weather rain --json <scratch>/after.json` on this block's head, and the same with `git stash`-free worktree of the base commit (`git worktree add <scratch>/base <base sha>`, run there, `git worktree remove`) for `before.json`. Two short perf runs, no grow run. Record draw med, tick med, CPU, RSS, `flora_ms`, `root_ms` for both in decisions.md. Over 10 percent more draw time: thin the bush leaves first (the leaf count is one config pair) and say so.
- Screenshot: one `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --new-world --screenshot .screenshots/phase-11-block-1/shrub.png --camera 2,X,Y` (the camera hold flag in `main.py`; X, Y the frame point of the first shrub's base, printed from `plants.shrubs(42)`), plus one at zoom 1 over the same point. Look at both; record what shows. If a form is missing from view, that is fine: device check.
- decisions.md: the numbers above, the shown rule, roots drawn only (no sim change), the separate random stream.
- owner-todo.md: device check "shrubs and roots at zoom 1 and 2, dusk tone, a tunnel through a root".
- status.md: block 1 built, next review.
- Check: none beyond pyflakes on files touched in this step.

After step 4: push `dev`, wait once for the CI push run (`gh run list --branch dev --limit 3`, `gh run watch <id> --exit-status`), fix failing tests at most twice, record the run id in status.md.

## Time budget

About 30 minutes. No headless grow run, no live-save check (no balance change), no lifecycle CI run (no balance change). Two short `tools/perf.py` runs (base and head), two screenshots. Never fix a failing test by pinning another seed.

## Data model

Not saved (shrubs come from the world seed like plants; save format stays 1, no new keys). One dict per shrub from `plants.shrubs(seed)`:

```
{
  "kind": "shrub",
  "form": "bush" | "sapling" | "twigs",
  "x": int,                  # base column
  "roots": (x - 1, x + 1),   # root columns for the flora dirty check (as plants)
  "h": int,                  # frame px, base to the top leaf
  "reach": int,              # frame px half width of stems and leaves from the base centre
  "stems": [{"pts": [(dx, dy), ...], "w": int}],    # frame px from the base centre, dy < 0 up
  "leaves": [(dx, dy, r, shade)],                    # shade 0..2
  "root_lines": [{"pts": [(dx, dy), ...], "w": [int, ...]}],  # dy > 0 down; one width per segment
  "root_box": (dx0, dy0, dx1, dy1),                  # frame px bounds of root_lines
}
```

The base centre is frame px (2 * x + 1, 2 * surface[x] + 1). Stats: `shrubs`, `root_ms` (render stats, not saved).

## Effects on other areas

- Runner, other modules, autostart: none.
- Simulation: none (roots are drawn only; digging, navigation and food unchanged). Pinned-seed sim tests are not affected.
- Drawing: a larger flora band and more shapes per flora repaint (on light or wet steps, view leaving the painted span); a few small root blits per composed frame. Measured in step 4 against the base commit; the phase may add at most 10 percent (owner, 2026-12-22).
- Memory: 4 small root sprites (under 200 by 100 px each) and a taller flora band (at most about 360 more rows of 2400 px, about 3 MB at 32 bits). Record RSS.

## Skills and rules the builder must load and keep

- `CLAUDE.md` (workflow, checks, no em dashes, no attribution in commits), `.claude/skills/build/SKILL.md`.
- Plants rules from decisions.md (grep "Plants (phase 8 block 2)" and "Plant repaint"): sizes in frame px, base at the surface row of its own column, repaint triggers, layer order sky, plants, ground.
- Light on the Pi: only `tests/test_shrubs.py`, `tests/test_plants.py`, `tests/test_render.py`; the rest on CI.

## Out of scope

- Climbing, aphids (block 2), creatures (block 3), wind sway and blowing leaves (block 4), the phase check (block 5).
- Roots that slow or block digging, or that ants walk along.

## Left out on purpose

- Roots as world cells: changing the soil grid touches digging, saves and navigation; drawing them over solid cells gives the look with no sim change.
- Shrubs in the save: they come from the seed, like grass.
- Hiding a shrub when spoil covers its foot: a big shrub blinking out under a spoil cone looks wrong; only a dug-out base column hides it.
- Per-shrub cached sprites for the canopy: the flora layer is repainted only on light steps; cache only if perf shows a cost.
- Keeping the founding entrance away from shrubs: changing the landing site would move every pinned seed; a shrub over the entrance is a device check item.

## Decisions

- Looks: S1, S2, S3 from `docs/design/phase-11.png`, a seeded mix (owner, 2026-12-22).
- Shrubs, not trees; stems and branches on the back layer, roots into the soil (owner, 2026-12-22).
- Load: up to 10 percent more CPU or draw time than before the phase, recorded (owner, 2026-12-22).
- Provisional (overnight): 4 shrubs per world, 160 columns apart; heights bush 150 to 210, sapling 240 to 320, twigs 130 to 190 frame px; roots 50 to 90 px deep; roots drawn over solid cells only (no sim change); a shrub shows while its base column's top cell is solid; own random stream so grass stays the same. See `docs/owner-review.md`.

## Next blocks

- Block 2: aphids (A1 clusters on grass stems and shrub shoots) with climbing (stems and branches walkable for a rare climbing forager, sprites up and down, honeydew drop, crop home); may split into 2a climbing and 2b aphids if it runs past 8 steps. Changes balance: live-save check and a CI lifecycle run.
- Block 3: passing creatures (springtail as prey, woodlouse, ladybird near aphids, ground beetle), one at a time, 2 to 4 crossings per real hour, director cuts.
- Block 4: wind (sway from cached frames, leaves and seed fluff drift and settle, settled leaves fade).
- Block 5: phase check (lifecycle and soak on CI, perf against the pre-phase numbers).

## Next steps

Review round 1: no blocking findings (`docs/plans/phase-11-block-1-review.md`). Block 1 is done. Next: block 2 (aphids with climbing).

```
/clear
```
```
/model opus
```
```
/plan-next phase 11
```
```
pwsh scripts/run-block.ps1 -Phase "phase 11" -MaxBlocks 1 -OpusEffort medium
```
