# Roadmap

Phases in order. Each phase lists its goal and "Done when". Blocks are planned from here by /plan-next.

Ground rules for every phase:
- Pi 4 (2 GB), 800x480 DSI touchscreen, Bookworm, Python 3.11, system pygame 2.1.2. Always on: low CPU, no growth in memory over days.
- The world is a 160x96 cell grid rendered to a 160x96 surface and scaled 5x (nearest neighbour) to the screen.
- Simulation runs on fixed ticks, separate from drawing. A speed multiplier runs more ticks per frame for fast-forward testing.
- Ants never run per-ant A*. They step downhill on BFS distance fields that are precomputed per target and rebuilt only when tunnels change.
- Modules share one interface: `start()`, `update(dt)`, `draw(surface)`, `handle_touch(x, y)`. The runner knows nothing about ants.
- No LLM or "queen brain". Colony decisions go through one plain `decide()` hook so a brain can be swapped in later.

## Phase 1: Runner and static nest

Goal: a fullscreen runner that hosts a module, and the ant farm module drawing a fixed nest.

- `main.py` runner: opens the window (fullscreen on the DSI screen, windowed with `--windowed`), loads a module by name, fixed tick loop, frame cap (about 15 fps), CLI options `--module`, `--speed`, `--tps`, `--screenshot PATH`, `--ticks N` (run headless for N ticks, then exit).
- `modules/base.py`: the Module interface.
- `modules/antfarm/`: `config.py` (all tunables), `palette.py` (the colours; this is the design tokens file), `world.py` (grid of cell types: sky, surface, dirt, tunnel, chamber; named rooms: entrance shaft, queen chamber, nursery, food store, trash), `render.py` (world to 160x96 surface, cached base layer redrawn only when the grid changes).
- Nest layout is generated from a seed, so it is the same every run unless the seed changes.

Done when: `python3 main.py` shows the nest fullscreen on the touchscreen; `--screenshot` writes an 800x480 PNG headless; unit tests cover the grid and room layout; CPU at idle is under 10 percent.

## Phase 2: Ants that move

Goal: ants walk the tunnels using distance fields.

- Distance fields: BFS from each target (each room, the entrance, the surface), stored as flat arrays, rebuilt only when the grid changes.
- Ant entity with position, role, state; wandering inside the nest and stepping toward targets.
- Ants drawn as 1 cell; colours from the palette (orange foragers, blue nurses).
- Headless soak: `--ticks` with a high `--speed` runs a long simulation, and a test checks memory and object counts do not grow.

Done when: ants move through tunnels only (never through dirt), reach any room they are sent to, and a 1,000,000 tick soak run finishes with stable memory.

## Phase 3: Foraging loop

Goal: food comes in from the surface and the colony eats it.

- Food spawns on the surface on a timer, with a cap on how much lies around.
- Foragers leave by the entrance shaft, walk the surface to the nearest food, carry one unit back to the food store, drop it, repeat.
- Stored food is drawn in the food store chamber (green pixels that fill the room).
- The colony eats stored food each tick in proportion to its size.

Done when: with no other changes, stored food rises and falls in a visible cycle and never goes negative; tests cover pick up, carry, drop and consumption.

## Phase 4: Queen, brood and lifecycle

Goal: the colony grows and shrinks on its own.

- Queen (3x2 cells, red) in the queen chamber lays eggs while stored food is above a threshold.
- Brood: egg, larva, pupa, then a new worker. Nurses carry eggs to the nursery and feed larvae from the food store.
- Roles: new workers become nurses or foragers based on colony needs, decided in `decide()`.
- Ants age and die; hunger kills ants when food runs out. Bodies are carried to the trash chamber.
- Pace: real-life timings roughly halved, tuned so growth is visible within a day of watching but never stalls. Exact timings are an owner decision at planning time.

Done when: from a starting colony the population grows, levels off, and recovers after food is cut; a fast-forward run shows no extinction spiral and no unbounded growth.

## Phase 5: Touch, autostart and dimming

Goal: an appliance you can leave running.

- Tapping the surface strip drops a food pellet where you tapped (touch mapped from 800x480 to cells).
- Autostart on boot, fullscreen, restarted automatically if it crashes (systemd user service or labwc autostart; decided at planning).
- Dimming on a day/night cycle through the real backlight (`/sys/class/backlight/10-0045/brightness`, 0 to 255, writable without sudo); the sky colour follows the same cycle. Schedule and levels in config.
- Logs go to a small rotating file or the journal, never growing without bound.

Done when: after a reboot the farm is on screen within a minute, a tap drops food, the screen dims at night and brightens in the morning, and killing the process brings it back.

## Phase 6: Digging

Goal: the nest grows.

- Workers dig new tunnels and chambers when the colony needs room (a `decide()` call), carrying each dirt cell out through the entrance and dropping it on a spoil pile at the surface.
- Distance fields rebuilt when the grid changes, at most a few times a second.

Done when: you can watch an ant remove dirt cell by cell and carry it up; a growing colony ends up with more chamber space.

## Phase 7: Majors and visitors

- Majors: larger workers (2x2 cells) that defend and help with heavy digging.
- Rare spider (or similar) raids from the surface; majors and workers fight back; losses are real.

Done when: over a long fast-forward run, raids happen rarely, the colony survives most of them, and every dead ant ends in the trash chamber.

## Later and parked

- Module switcher: more modules and a way to switch between them (touch gesture or schedule).
- Queen brain: an optional smarter `decide()` behind the same hook. Not now.
- Save and restore colony state across restarts.
