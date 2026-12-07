# Phase 2 block 4: owner changes after the overnight review

## Goal

Apply the owner's answers from going through the overnight demos on 2026-12-07: rounded clouds, darker ground at night, a slanting founding shaft. Record the confirmed choices and park ceiling walking.

## Done when

- Clouds are drawn in style B (rounded puffs with a shaded underside), as in `docs/design/phase-1-block-2.html`.
- At full night the ground is 45 percent darker (was 20).
- A new world's founding shaft slants one cell sideways every two rows below the ground, toward the chamber side, as shape B in `docs/design/phase-2-block-2.html`; the queen still digs it, reaches the chamber and seals the top, on every tested seed.
- Saves made before this block still resume (the stored nest plan is used as is).
- Docs record the owner's answers; ceiling walking is on the roadmap under Later and parked.

## Design reference

- Clouds: `cloudB` in `docs/design/phase-1-block-2.html` (around line 108). Underside colour: `mix(cloud colour, sky top colour, 0.35)`.
- Nest: `SHAPES.B = k => k >> 1` and `planNest` in `docs/design/phase-2-block-2.html` (around line 241).

## Steps

1. **Cloud style B.** `modules/antfarm/sky.py`: `Cloud.build(color, under)` draws style B on the colorkey surface, sized `w` by `3u` as now (`u = max(2, round(w / 8))`): body `(2, u, w-4, 2u)`, wider middle `(0, u+1, w, 2u-2)`, two top puffs `(round(0.15w), 1, round(0.3w), u)` and `(round(0.4w), 0, round(0.3w), u+1)`, underside line `(2, 3u-1, w-4, 1)` in `under`. `Sky._build` passes `under = mix(color, top, 0.35)` and rebuilds sprites only when either colour changes. Update the docstring. Tests in `tests/test_sky.py`: underside row has the under colour, the four corners are transparent, the top puff pixel is opaque, sprites are not rebuilt when colours are unchanged. Check: pyflakes on the file, `python3 -m pytest -q tests/test_sky.py tests/test_render.py`, screenshots at day and sunset (`--at`) into `.screenshots/phase-2-block-4/`, compared with the demo's B panels.
2. **Darker ground at night.** `modules/antfarm/config.py`: `NIGHT_GROUND_DIM = 0.45`. Fix any test that assumes 0.2 (use the constant, not a number). Check: `python3 -m pytest -q tests/test_sky.py tests/test_render.py`; a night screenshot (`--at` two hours after local sunset, `--test-workers 20`) to confirm dark ants still stand out from the pale tunnels; note it in status.
3. **Slanting shaft (shape B).** `modules/antfarm/nest.py` `_layout`: for each shaft row `row`, the column offset is `((row - base) // SHAFT_SLANT) * s` for rows at or below `base`, 0 above it (the shaft top that cuts through uneven ground stays straight). Shaft cells above the surface are skipped as now. The chamber starts at `back + ((SHAFT_DEPTH - 1) // SHAFT_SLANT) * s`, so it joins the shaft's last row. The plug stays the straight top rows (`y < surf[x] + PLUG_ROWS` within `x0..x1`). `_columns` and the margin check include the shifted shaft cells; stone avoidance and the fallback are unchanged. Add `SHAFT_SLANT = 2` (rows per sideways step; 0 means straight) to `config.py`. Saves: no format change; a resumed nest uses its stored cell lists. Tests: `tests/test_nest.py`, the shaft's x range moves by one cell every two rows toward `side` and the chamber touches the bottom shaft row; with `SHAFT_SLANT = 0` the plan equals the old straight one; `tests/test_founding.py`, founding completes (all cells dug, plug sealed, queen in the chamber) for seeds 1 to 8 in a headless run; `tests/test_resume.py`, an old-style straight nest dict still loads and finishes. Check: `python3 -m pytest -q tests/test_nest.py tests/test_founding.py tests/test_spoil.py tests/test_resume.py tests/test_nav.py`, plus screenshots mid-dig and after sealing into `.screenshots/phase-2-block-4/`, compared with demo panel B.
4. **Docs.** `docs/decisions.md`: one dated row per owner answer below. `docs/owner-review.md`: append "## Owner answers, 2026-12-07" listing each overnight choice as confirmed or changed. `docs/status.md`: remove the confirmed items from Open owner decisions, keep phase 2 block 3's (not yet asked). `docs/roadmap.md`, Later and parked: "Ceiling walking: ants walk on tunnel ceilings, with upside-down sprites; allows a ring-shaped mound on both sides of the entrance and a plug just above the chamber (owner, 2026-12-07)." Commit.

## Data model

One new constant `SHAFT_SLANT` in `config.py`. Save file unchanged (format 1): the nest is stored as cell lists, so old and new plans both load.

## Effects on other areas

- Sky: cloud sprites gain an underside line; they are rebuilt on the same colour changes as now. No change in redraw rate.
- Night: the ground light factor goes down further at night; no CPU change.
- Nest: the queen walks a staircase (one cell sideways every two rows). Walkability rules already cover floors and walls; the founding tests prove she gets down and back up. Mound placement uses `x0`, `x1` and `keep` from the straight top part, unchanged.
- Soak and stats: unchanged.

## Skills and rules for the builder

- CLAUDE.md rules: `dev` only, one commit per step, plain messages with no attribution, no em dashes, light checks only.
- Keep the saved-data format additive: do not change `nest_to_dict` or `nest_from_dict`.
- Before taking screenshots or opening anything, check `free -m`; never open Chromium for this block (screenshots come from `main.py --screenshot`).

## Out of scope

- Ceiling walking, a two-sided mound, a plug above the chamber (parked).
- Phase 2 block 3's choices (save every 5 minutes, `--new-world` only, test runs leave the save alone): not yet put to the owner.
- Merging into `main` and the 1,000,000 tick soak (after this block, through the test-runner).

## Left out on purpose

- Nest shape C (bending shaft): the owner chose B.
- A setting to pick the cloud style at run time: one style is enough; the function is small to swap.

## Decisions

Owner answers, 2026-12-07, after viewing the demos on the Pi screen:

- Clouds: B, rounded puffs (changed from A).
- Ground at night: strong, 45 percent darker (changed from 20).
- Night backlight: 40 of 255, tap wakes for 60 s (confirmed after seeing 40 on the real screen).
- Cloud drift: slow, 11 to 33 minutes across, 40 percent cover (confirmed).
- Ant shape: A, slim from above (confirmed). Walking pace and the queen's landing scene (confirmed).
- Nest shape: B, slanting shaft (changed from A).
- Spoil coloured by layer, founding about 50 minutes (confirmed).
- One-sided mound and plug at the top of the shaft: keep for now; ceiling walking goes on the roadmap for later.

## Next steps

Review round 1: no blocking findings. Next, build phase 2 block 5:

```
/clear
```
```
/model sonnet
```
```
/build docs/plans/phase-2-block-5.md
```
