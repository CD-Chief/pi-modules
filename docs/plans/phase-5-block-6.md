# Phase 5 block 6: food in the crop is delivered before a worker changes role

Light plan

## Goal

A forager carrying food home (`carrying` in `workers.FOOD_CARRIES`: seed, prey or crop) can be given a new role before it arrives, for example when the storm sends ants home. `Colony.pick_role` resets `task` and `timer` but leaves `carrying`, so the food is never unloaded: it is lost to the store and the ant holds it for good.

`tests/test_shelter.py::test_room_digging_in_storm` found it. It fails since fa3b172 (the colony's food changed, so the timing did): after the storm plug, a `clean` worker resting with `carrying == "crop"`. Seen on CI run 48260994822 and on the Pi.

Fix: a worker with food keeps its trip home and unloads first. Its role pick is put off until then, so `role_t` stays due and it picks right after unloading.

Alternative: drop the food into the store at the moment of the role change. Rejected: food would teleport home. Risk: low. How we will know: the test and the full suite pass on CI.

## Done when

- **The trip finishes first.** `Colony.pick_role(a)` on a worker carrying food leaves its role and task unchanged. The worker walks on and unloads as today (food into the store, finds counted), then picks its role on the next due check.
- **The storm still holds.** The shelter and plug rules still send it home: home is where it unloads.
- **Tests:**
  - in `tests/test_forage.py` or `tests/test_shelter.py`: a forager with `"crop"` asked to re-pick still unloads, and food in the store rises by `FOOD_LOAD`;
  - it picks a role afterwards;
  - `test_room_digging_in_storm` keeps its intent (no spoil carried and no `carry` task during the plug). Food in a crop is allowed only while the ant is on its way home.
- **The full suite** passes on CI after the push.

## Steps

1. **`Colony.pick_role`, and the tests above.**
   - Check: `python3 -m pytest -q tests/test_shelter.py tests/test_forage.py tests/test_trails.py tests/test_roles.py` (whichever exist).
2. **Docs:** a row in `docs/decisions.md`, and `docs/status.md` at most 500 words. Commit, no push.

## Data model

None.

## Effects on other areas

None.

## Skills and rules the builder must load and keep

- CLAUDE.md: `dev`, plain commits with no attribution, no em dashes, light checks only, no push.

## Out of scope

Anything else in foraging or the storm rules.

## Next steps

Review round 1: no blocking findings. Push `dev` and check CI (full suite):

```
git push origin dev
```
```
gh run list --branch dev --workflow checks.yml --limit 1
```

Then the lifecycle run for phase 5 block 5:

```
gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle
```

When CI and the lifecycle run are green, the next phase:

```
/clear
```
```
/model opus
```
```
/plan-next phase 8
```
