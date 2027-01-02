# pi-modules

Always-on display modules for a Raspberry Pi 4 with a 5 inch 800x480 DSI touchscreen.
One runner hosts swappable modules that share a simple interface (start, update, draw, handle_touch).

First module: **antfarm**, a pixel-art side-view ant colony.

## Running

```
python3 main.py                      # fullscreen, new random terrain
python3 main.py --windowed           # in a window
python3 main.py --seed 42            # same terrain every time
python3 main.py --speed 100          # sim runs 100x faster
SDL_VIDEODRIVER=dummy python3 main.py --ticks 100000 --speed 1000   # headless fast-forward
SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --screenshot .screenshots/terrain.png
python3 tools/stats.py data/antfarm/stats.jsonl                     # summary of tuning data
python3 tools/suite.py --jobs 8                                     # the whole test suite, files side by side (not on the Pi)
python3 tools/raids.py data/antfarm/save.json                       # spider raids on a copy of a save, never written
python3 tools/hunts.py data/antfarm/save.json --kind grub             # big prey hunts, same rules
python3 main.py --hunt caterpillar --new-world --data-dir /tmp/hunt    # that prey comes again and again (check)
python3 tools/digins.py data/antfarm/save.json --visits 2              # beetle visits on a copy of a save, never written
python3 main.py --persist --beetle --data-dir /tmp/dig                 # a beetle digs in again and again (check, on a copy)
python3 main.py --persist --flight --data-dir /tmp/flight             # winged ants fly again and again, some queens return (check, on a copy)
python3 main.py --persist --winged --data-dir /tmp/winged               # winged brood and waiting ants (check, on a copy)
python3 main.py --persist --water --data-dir /tmp/water                 # puddles and dew at once (check, on a copy)
python3 main.py --persist --flood --data-dir /tmp/flood                 # the lowest room floods at once (check, on a copy)
python3 tools/floods.py data/antfarm/save.json --home                   # one flood on a copy of a save, never written
python3 main.py --persist --hollow --data-dir /tmp/hollow               # an old burrow is broken into (check, on a copy)
python3 tools/hollows.py data/antfarm/save.json                         # one break-in on a copy of a save, never written
python3 main.py --persist --worm --data-dir /tmp/worm                   # an earthworm digs through the soil (check, on a copy)
python3 tools/worms.py data/antfarm/save.json                           # one worm visit on a copy of a save, never written
python3 tools/crossings.py data/antfarm/save.json                        # what ants do at the entrances, on a copy of a save, never written
python3 tools/pantry.py data/antfarm/save.json --winter                  # what comes into the food rooms, then a winter, on a copy of a save, never written
```

From a desktop session on the Pi, fullscreen needs:
`WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=/run/user/1000 SDL_VIDEODRIVER=wayland python3 main.py`.
Escape or closing the window exits. Other options: `--module`, `--tps`, `--fps`, `--ticks`, `--settings`, `--data-dir`, `--new-world`, `--persist`, `--brood-speed`.

Sky options: `--at 2026-12-07T16:00` fixes the sky's start time (naive times are local), and
`--sky-speed 720` runs the day at 720 times real speed (a full day in 2 minutes). Both are for
checks and screenshots; without them the sky follows the real sun.

A new world starts with a winged queen flying in. She lands, rests, grooms and sheds her wings
(they stay on the ground), then walks about looking for a spot to dig. She then digs a shaft and
a founding chamber one cell at a time, carries every pellet of soil out and drops it beside the
entrance where it settles into a mound, and finally packs the last cells into the top of the
shaft to seal herself in. At normal speed that takes about 50 minutes (about 45 to 60 in the
checks).
Once sealed in, she raises her first brood alone: after two colony days of rest she lays a
clutch of 8 eggs, eats 2 of them, and feeds the larvae from her own body reserves. The larvae
spin cocoons, and small, pale first workers (nanitics) come out about 13 hours of real time
after she landed and darken over a few colony days. A second batch of 4 eggs follows from colony
day 34. One colony day is 864 sim seconds (about 14 real minutes at the normal speed). The brood
lies in one pile at the far end of the chamber. `--brood-speed 50` makes the brood grow 50 times
faster, for checks and screenshots only (the queen cannot keep up with her routine at that pace,
and the setting is not saved).

A grown colony raises winged queens and males that fly out on one summer day. Up to two of
the mated queens come down again near the entrance, pull off their wings and walk into a free
room each (at most three such queens), where the nurses feed and tend them. Two colony days
later they lay too. All queens share one laying pace, so the colony does not grow faster, and
each queen's eggs and larvae stay in her own room. One colony day after the founding queen
dies, the queen who has been there longest takes her place.

When the first nanitic is a colony day old, the nanitics dig through the plug from below and
push the soil out beside the entrance; the nest is open and the queen goes on laying while her
reserve and a cap of 30 brood items allow. Each born worker takes a role (nurse, dig, forage
or idle) from what the colony needs and its own age, and picks again every few minutes: young
workers mostly nurse, old ones mostly forage. Nurses feed the larvae and the queen from the
colony's food. Until phase 4 brings real food, foragers find food by chance while they wander
the surface within 40 cells of the entrance (at most 20 finds a colony day) and carry it home;
about 1 in 4 comes back with a small rust prey bit in its jaws, the rest with a full crop.
Brood laid after opening becomes full-size workers (at most 80 for now).

Workers get hungry and die. Each born worker's hunger rises over 8 colony days (of 864 sim
seconds; `--brood-speed` does not shorten them) from fed to
starved; at 0.3 it walks to the chamber and eats from the colony's food (from the queen's
reserve while the nest is sealed), and hungry workers lean to forage. A worker dies of old
age after 90 to 150 colony days (nanitics half) or of hunger, and leaves a body on its back,
legs up, which dries to a dusty grey after 3 days. Empty cocoon cases and prey husks are
refuse too. Middle-aged workers mostly take the `clean` role: they carry refuse out and drop
it on the grass where they choose, more readily next to refuse already lying there, so a
midden forms on its own. While the nest is sealed, refuse waits at the shaft end of the
chamber floor. Refuse on the midden goes after 30 days (bodies) or 10 (cases, husks), 60
items at most.

The nest grows. Every 30 sim seconds the colony compares the room it needs (20 cells for
the queen, 6 per born worker, 2 per brood item) with the room it has; past 0.8 of it, it
picks a site for one new chamber at random from valid candidates: chained down from a
chamber's far end, branched down from its near end, or beside it at about the same depth,
with a random size and slant, so every nest takes its own shape (at most 8 new chambers,
3 solid cells between chambers, clear of stone, the edges, the surface and the clay).
Diggers dig the planned tunnel and chamber cell by cell and carry each pellet out to the
mound. Brood is sorted by stage: nurses carry pupae (12 per chamber) to the nearest finished
new chamber, where the workers come out; eggs and larvae stay with the queen who laid them. Resting and
eating workers spread over all finished chambers; food is still brought to the first one.
A pile too tall for its chamber widens so it stays below the chamber's ceiling.

Honeydew is kept in honeypot ants when a food room is tall enough: up to 5 ants (one per 8
born workers) hang still from its ceiling with a golden belly that swells and shrinks, and
others fill them and drink from them mouth to mouth. From 25 ants the colony digs one tall
food room if it has none. What the bellies do not hold hangs as golden drops, and so does a
dead honeypot's honeydew.

Everything lives or dies by its own state, by chance, so two neglected larvae do not die
on the same tick. Each larva has its own hunger, rising over 6 colony days unfed; nurses
(or the sealed queen) feed larvae in danger (hunger 0.5 and up) first, hungriest first,
then the rest oldest first, so a short-handed brood finishes growing. A larva past half hunger
may starve, more likely the hungrier it is; the nurses or the queen eat it and get a little
food back. Eggs and pupae need care (the living queen or any born worker): left untended
they grow neglected over 4 days and may rot; a rotten pupa leaves a cocoon case the
cleaners carry out, and a pupa due to come out waits for a carer. The queen's reserve
costs 0.002 a colony day (of 864 sim seconds, as worker hunger); below 0.1 she may starve.
A worker above hunger 0.7 may starve, and at hunger 1 it does.

The colony levels off by itself, with no cap on brood or workers. A full meal costs 0.05
food, so each worker costs about 0.006 food a colony day, against at most 0.4 a day of
finds. Nurses refill the queen's reserve only while the colony has more than 0.2 food, so
she lays less when food runs short, and she lays only while the brood is under 8 items per
nurse. Growth should stall at about 60 workers. A safety limit of 120 workers plus brood
stops her laying (nothing is ever thrown away); a run that reaches it fails the lifecycle
check. The spoil mound wears down: every 120 sim seconds one settled grain above the old
ground goes from the highest column (not in the entrance's keep, nor under an ant or item,
nor while grains fall), so a big mound clears over many hours.

A colony ends with its last queen. A queen lives 1 to 2 colony years (`QUEEN_LIFE_D`) unless
she starves first. She leaves her body in the chamber (the cleaners leave it there). With another
queen in the nest or on her way in, that queen takes over, the old body fades and the colony goes
on, so with a flight each summer it may last for years. Without one no more eggs are laid and the
brood left is raised while workers live. When nothing is alive (no queen, worker or brood) the simulation stops and a card shows the colony's numbers (the queen's
cause and life, workers raised, most workers at once, eggs laid, chambers dug, food
brought in, deaths of old age and of hunger, brood lost) for an hour of sim time, with a countdown in minutes; the sky goes on. Then a new world starts
with a new seed and a new queen flying in, and the colony number goes up. Each ended colony's
numbers are appended as one JSON line to `colonies.jsonl` beside the save file (the last 100
are kept; runs without a save write none).

`--test-workers 20` puts 20 walking workers on the surface, for looking at the sprites and for
CPU checks (capped at 200).

## Drawing the ant sprites

The sprites are text grids in `modules/antfarm/sprites.py`, one character per pixel (`.` is empty,
the letters are colours listed in `SpriteBank`). Draw the east-facing and north-east-facing grids,
two leg frames each; the other directions are mirrored and turned from them. The preview reloads on
every save and shows a mistake in red:

```
WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=/run/user/1000 SDL_VIDEODRIVER=wayland python3 tools/sprite_preview.py
python3 tools/sprite_preview.py --png .screenshots/sprites/preview.png --watch   # a picture to keep open in VS Code
python3 tools/sprite_preview.py --compare   # 2x worker next to the fine (real screen pixel) draft
python3 tools/sprite_preview.py --views     # the farm's choice: side views on floors, walls, ceilings; top view on the back wall
```

The farm draws the fine grids, at the real screen pixels: `WORKER_E_FINE_TEXT` and
`WORKER_NE_FINE_TEXT` (top view), `WORKER_SIDE_FINE_TEXT` (side profile), the `QUEEN_*_FINE_TEXT`
grids, `QUEEN_WINGED_FINE_TEXT` and `WINGS_ITEM_FINE_TEXT`. The 2x grids are kept only for
`--compare`. The view follows what the ant touches: on a floor or ceiling the side profile faces
east or west, on a wall it faces up or down with the legs on the wall, and with nothing next to
it (the back wall of a dug room) the top view shows its walking direction.
The ground is drawn at 2 screen pixels per cell, with rounded edges between open and solid
cells and a darker wall line on the tunnel side (`modules/antfarm/edges.py`). Where two soil
materials meet the line wobbles and interlocks with a thin darker outline on the harder side, as
in Terraria (`modules/antfarm/blend.py`, look B).

## Saving

The colony is saved to `data/antfarm/save.json` every 5 sim minutes and when the runner exits
cleanly (Esc, Ctrl+C, SIGTERM). The previous save is kept as `save.prev.json`; a save that cannot
be read is renamed `save.bad.json` and the farm falls back to the previous one, then to a new
world. A live start resumes from the save (a save wins over `--seed`).
`python3 main.py --new-world` starts a new world, and deleting the file does the same. Headless
`--ticks` and `--screenshot` runs neither read nor write the save unless `--persist` is given.
A save during the end card resumes the card with its time left; a new world is saved at once.

## Settings

Local settings live in `settings.local.json` (git-ignored). Copy `settings.example.json` and
fill in your location. Missing file means defaults. With no location, sunrise is near 06:00 and
sunset near 18:00 local time.

### Backlight

In live fullscreen runs the runner dims the backlight after dark. Defaults:

```json
"backlight": {"enabled": true, "path": "/sys/class/backlight/10-0045/brightness",
              "day": 255, "night": 40, "wake_seconds": 60}
```

It reaches `night` when the sun is below -6 degrees and `day` from +3 degrees. Turn it off with
`"enabled": false`; set `"night": 0` for a dark screen. A tap while dimmed gives full brightness
for `wake_seconds` and is not passed to the module. The original value is restored on exit. If
the file is missing or not writable, one line goes to stderr and dimming stays off.

## Live weather

On the live farm the weather follows the real local weather from Open-Meteo (free, no key),
fetched every 15 minutes in a background thread. The coordinates from `location` are rounded to
1 decimal before the request and never logged. With no good reply for 40 minutes (no network)
the simulated weather takes over, and live returns with the next good reply. Live is off for
`--at`, `--sky-speed`, `--ticks`, `--screenshot`, `--weather`, the `0.0, 0.0` placeholder
location, and with `"weather": {"live": false}` in `settings.local.json`. `--weather sim` runs
the simulated weather on the live farm.

## Touch and camera

The runner turns touch into gestures (`runner/gestures.py`) and hands them to the module. Mode
is set in `settings.local.json` with `"touch": {"gestures": "fallback"}` (default) or `"pinch"`.

- Fallback (any screen): drag pans, double tap steps the zoom 1x, 2x, 3x, 4x, then back to auto.
- Pinch: drag (one or two fingers) pans, pinch zooms in whole steps, double tap goes back to auto.
- In both, a tap that wakes the dimmed screen does nothing else, and the camera goes back to
  auto 30 s after the last touch. A small "2x manual" badge shows while the camera is held.
- `--camera Z,X,Y` holds the camera at zoom Z on frame point X,Y (for screenshots and checks).
- `python3 tools/touch_probe.py --seconds 30 --out probe.jsonl` records raw touch events and
  prints `pinch: yes` when two fingers arrive on this screen.

Left alone, the camera follows an auto director (`modules/antfarm/director.py`): the
simulation emits events (the queen flying in or laying, a pupa coming out, prey carried home,
digging at a chamber face, refuse carried out, the end card) and the director films the
strongest for at least 20 s, eases to the next, follows a moving ant, and shows the whole farm
for 30 s after every three close-ups or when nothing is happening. A later phase adds an event
kind with one row in `CAM_EVENTS` (`config.py`) and one `col.events.emit(kind, x, y, ant)` call.

Now and then (first about two minutes after a start, then at most every ten) the director follows
one working forager, digger or nurse for one to two minutes, with a cream outline round it. A
caption at the bottom left names its job and what it is doing; touching the screen takes over.

## Seasons

A colony year is 365 colony days on the colony clock (about 3.7 real days): spring 82, summer
148, autumn 86, winter 49. A colony starts on the first day of summer. From 30 days before
winter the queen stops laying and larvae do not pupate. In winter nobody goes out, the ants rest
in the deeper rooms, no food appears, and hunger, ageing and brood run at a tenth (the queen's
age does not slow). In spring the held larvae pupate and laying starts again. The constants are
the "Seasons" group in `modules/antfarm/config.py`. Stats keys: `m_season`, `m_season_d`,
`m_year`.

The sky (day only), grass, clover, rosettes and shrubs take the season's colours in one step, and
small flowers stand in the grass in spring. `python3 main.py --season winter` holds a season's
look for screenshots and checks; the colony keeps its own season.

In colony winter snow lies on the soil and closes the entrances, plants carry frost, real rain
falls as snowflakes, and aphids and surface litter are out of sight (food you tap lies on the
snow). In colony autumn coloured leaves lie on the soil and fall from the shrubs, also in calm
weather.

## Tuning data

Every run appends one JSON line per stats interval to `<data_dir>/<module>/stats.jsonl`
(rotated at 5 MB, 3 old files kept). Module keys are prefixed `m_`: `m_ants`, `m_walking`,
`m_queen` (the queen's phase) and `m_items` come from the colony, and since phase 2 block 2
`m_dug` (cells dug), `m_spoil` (pellets settled in the mound), `m_nav_builds` and `m_nav_ms`
(distance fields built, and the total time spent building them). Block 3 adds `objects`
(Python object count, from the runner) and `m_grains`, `m_nav_cache`, `m_saves`, `m_save_ms`,
`m_save_kb`. Phase 3 adds the brood keys (`m_eggs`, `m_larvae`, `m_pupae`, `m_nanitics`,
`m_reserve`, `m_laid`, `m_eaten`) and the open colony's `m_nurses`, `m_diggers`,
`m_foragers`, `m_idle`, `m_food`, `m_finds` and `m_opened` (0 or 1), then `m_deaths_age`,
`m_deaths_hunger`, `m_cleaners`, `m_refuse_in` (refuse waiting inside), `m_midden` (refuse
dropped outside) and `m_hunger` (mean of born workers), then `m_rooms` (finished new
chambers), `m_room_cells` (open cells of all chambers), `m_room_need`, `m_room_work`
(cells left to dig), `m_room_fails` (checks with no valid site) and `m_pupae_moved`, then
`m_colony_n` (colony number), `m_queen_age_d`, `m_queen_life_d`, `m_peak` (most born workers
at once), `m_ended` (0 or 1, the end card shows) and `m_end_left` (sim s of the card left),
then `m_dead_eggs`, `m_dead_larvae`, `m_dead_pupae`, `m_food_back` (food or reserve back
from starved larvae) and `m_larva_hunger` (mean over larvae), then `m_workers` (born workers), `m_born`,
`m_worn` (mound grains worn away) and `m_laying_ok` (1 while the brood and safety rules let
the queen lay). `python3 tools/soak.py data/antfarm/stats.jsonl` judges a long run: rss and
object counts must stay flat (exit 0 pass, 1 fail, 2 too short).

## Checks

GitHub Actions (`.github/workflows/checks.yml`) runs lint and the full test suite on every push
to `dev` and `main`, and the 1,000,000 tick soak every night at 03:17 UTC on `dev`, on every push
to `main`, and on demand from the Actions tab ("Run workflow"). It uses Debian Bookworm's own
packages on an ARM runner, so the Python, pygame and numpy versions match the Pi. Each soak keeps
its stats file for 14 days as a download. A `--ticks` run keeps every stats row in one file;
the running display rotates it.

The lifecycle check runs on demand only: `gh workflow run checks.yml --ref dev -f ref=dev -f
job=lifecycle` runs the whole life of seed 42 at the real pace (6,000,000 ticks, about 690
colony days, up to 3 hours), then `python3 tools/lifecycle.py life-data/antfarm/stats.jsonl`
judges it and the job fails if any check fails: the first colony grows (peak 40 or more),
levels off (mean 45 to 75 workers from day 250 to the queen's death, halves within 15
percent, a window of 60 days at least), has no hunger spiral, stays under the safety limit,
its queen dies of age, it ends and a new world starts; with seasons it also survives each
winter and grows again in the spring after it. The tool reads rotated stats parts
too and prints one PASS or FAIL line per check.

```
python3 -m pytest -q tests
python3 -m pyflakes main.py runner modules tests tools
```

The colony limits itself: once the nest is open the queen lays only while the food coming in covers what the workers eat plus what the brood on the way will eat as workers.
