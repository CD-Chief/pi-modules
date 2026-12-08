# Roadmap

Phases in order. Each phase lists its goal and "Done when". Blocks are planned from here by /plan-next.

Background reading for planning: `docs/research.md` (ant behaviour, open-source sims, drawing ants; unverified, so check a claim before a plan depends on it).

Ground rules for every phase:
- Pi 4 (2 GB), 800x480 DSI touchscreen, Bookworm, Python 3.11, system pygame 2.1.2 and numpy 1.24. Always on: low CPU, no growth in memory over days.
- The world is a 400x240 cell grid rendered to a 400x240 surface and scaled 2x (nearest neighbour) to the screen. Only changed cells are redrawn.
- Species: Lasius niger for now. All species colours and sizes live in one palette/species table so a species switch can come later.
- Ants are small directional sprites, dark on pale tunnels. Recognisable shape (head, thorax and gaster with thin waists), legs only if they visibly move, and stop-start motion. Size settled by the owner: slim, 6 cells long and 2 wide, in 4-cell tunnels (`docs/design/ant-sizes.html`); the exact hand-drawn shape is chosen from a sprite demo in phase 2.
- Colony time runs about 50x real time (first workers about a day after the queen lands); the day cycle follows the real sun.
- Touch does nothing in the farm for now, apart from waking a dimmed screen.
- Simulation runs on fixed ticks, separate from drawing. A speed multiplier runs more ticks per frame for fast-forward testing.
- Navigation inside the nest uses BFS distance fields per target, rebuilt only when tunnels change. No per-ant A*. Outside the nest, foragers explore and follow pheromones; they do not know where food is.
- Ants are realistic: they sense only what is next to them, and every ant makes its own choice (follow a trail or not, keep working or rest), weighted by its state.
- Modules share one interface: `start()`, `update(dt)`, `draw(surface)`, `handle_touch(x, y)`. The runner knows nothing about ants.
- No LLM or "queen brain". Colony decisions go through one plain `decide()` hook so a brain can be swapped in later.
- A new world (fresh random terrain, a newly landed queen) starts when the colony dies or on request. Otherwise the colony is saved every few minutes and resumes after a restart.
- Tuning data from day one: every module reports a `stats()` dict; the runner appends it, with its own timing and memory numbers, to a bounded JSON Lines file at a fixed sim interval, in live and headless fast-forward runs alike. Every phase adds the numbers it needs for tuning (population by role, brood, food, trail strength, alarms).

## Phase 1: World and sky

Goal: the runner, a fresh random world, and a living sky that follows the real day.

- `main.py` runner: fullscreen on the DSI screen (`--windowed` for testing), loads a module by name, fixed tick loop, frame cap (about 15 fps), CLI options `--module`, `--speed`, `--tps`, `--seed`, `--screenshot PATH`, `--ticks N` (headless run, then exit).
- `modules/base.py`: the Module interface.
- Terrain from a seed: uneven surface, soil layers (topsoil, dirt, clay), stones. A new seed for every new world.
- Species palette (Lasius niger) as the design tokens file.
- Sky: real-time day and night from the owner's location (sunrise and sunset computed locally, location in a git-ignored local settings file), drifting clouds, stars at night.
- Backlight dimming on the same cycle through `/sys/class/backlight/10-0045/brightness` (0 to 255, writable without sudo).

Done when: `python3 main.py` shows a new random world fullscreen, the sky matches the time of day outside, clouds drift, the backlight dims after sunset; `--screenshot` works headless; CPU under 10 percent.

## Phase 2: Ants that move and dig

Goal: ant sprites move through the world, and digging changes it.

- Ant entity, directional sprites as chosen in the sprite demo, stop-start walking with small turns and pauses. Ants walk on any open cell that touches solid ground or a wall.
- Distance fields (BFS) per target, rebuilt after digging at most a few times a second.
- Digging: an ant takes one cell of soil, carries it to the entrance and drops it on a spoil mound beside the entrance.
- Founding: a winged queen lands on the surface, sheds her wings, picks a spot, digs a shaft and a founding chamber, and seals herself in.
- Save and resume: colony and world saved every few minutes; restored on start.
- Headless soak: long `--ticks` run with high `--speed`, memory and object counts stable.

Done when: each new world opens with the queen landing and digging her chamber cell by cell; a restart resumes where it left off; a 1,000,000 tick soak has flat memory.

## Phase 3: Brood and lifecycle

Goal: the founding queen raises a colony that grows and shrinks on its own.

- Claustral founding: the sealed queen lays the first eggs and raises the first small workers (nanitics) on her own reserves, then they open the nest.
- Brood: egg, larva, pupa, worker. The queen lays while stored food allows. Nurses move brood and feed larvae.
- Roles from colony needs through `decide()`: nurse, digger, forager. Workers start as nurses and move outward with age, as real ants do.
- Death from age and hunger. Bodies and waste carried to a refuse chamber (midden).
- Workers dig new chambers when the colony needs room.
- The spoil mound wears down: grains crumble away slowly from its highest point, so the mound shrinks back toward the old ground over many hours while fresh digging stays visible (owner, 2026-12-08; for block 7). Phase 6 rain replaces it.
- Pace: real timings roughly halved; exact values set at planning.

Done when: from a landed queen, a fast-forward run reaches a stable colony with no extinction spiral and no unbounded growth; tests cover each lifecycle step.

## Phase 4: Foraging and pheromones

Goal: realistic food finding.

- Food appears on the surface (seeds, small insects, honeydew spots) on a timer, with a cap.
- Foragers leave the nest and explore with a meandering walk. They find food only by touching it.
- A forager with food heads home and lays a trail pheromone. Pheromones are a grid that fades and spreads (numpy).
- An ant that meets a trail chooses whether to follow, from its role, hunger state and the trail's strength. No instant rush.
- Food carried into a food store; the colony eats from it in proportion to its size.
- Touch: tapping the surface drops a food item there. Ants find it the normal way.

Done when: food is found by chance, a trail builds up and fades after the food is gone, some ants ignore the trail, and stored food rises and falls without going negative.

## Phase 5: Appliance

Goal: run for days with no attention.

- Autostart on boot, fullscreen, restarted automatically on a crash.
- Logs bounded (journal or a small rotating file).
- Soak test over days on the device; CPU and memory checked.

Done when: after a reboot the farm is on screen within a minute, killing the process brings it back, and a 3 day run shows flat memory.

## Phase 6: Weather

Goal: the sky and the ants react to weather.

- Weather states: clear, cloudy, rain, wind. More and darker clouds before rain, rain drops, wet soil darkens.
- Ants stay inside in rain, may plug the entrance, and foraging pauses.
- Rain washes the spoil mound down; this replaces the phase 3 wear, which is then removed.
- Follows the real local weather (free Open-Meteo forecast, no key, rounded coordinates from the local settings), loosely: the state and timing match, the visuals are stylised. Falls back to simulated weather when offline.

Done when: the sky roughly matches the weather outside, the colony visibly changes behaviour in rain, and pulling the network cable switches to simulated weather without errors.

## Phase 7: Threats, alarm and defence

Goal: rare attacks, panic and defence.

- Attackers with different behaviour: a hunting spider on the surface, a ground beetle digging in, a raid by rival ants.
- Alarm pheromone released when an ant is attacked; it spreads and fades fast. Ants that sense it switch to alarm mode: fast erratic running, some rush to the attacker, nurses carry brood deeper.
- Fights and losses; bodies go to the midden.
- Larger workers for defence: Lasius niger has no true majors (workers vary only a little in size), so this comes with the species switch or as a slightly larger worker class. Owner decision at planning.

Done when: in a long fast-forward run, raids are rare, alarm spreads and calms down, and the colony survives most attacks.

## Later and parked

- **Action camera, next after phase 3 (owner, 2026-12-08); placed as its own phase when planned, before foraging.** Always on: an auto director follows what is happening (a new queen landing, the queen laying, pupae coming out, a forager bringing prey, diggers at a new chamber face, refuse carried out, the end card), holds each shot at least about 20 s, eases between shots, and returns to the whole farm now and then. A swipe pans and a pinch zooms (whole steps 1x to 4x, so the pixel art stays crisp); a double tap returns to auto at once; after 30 s without a touch it eases back to auto (owner). A tap still wakes the dimmed screen. First block: the camera, zoomed drawing (scale the 800x480 frame up from the view rectangle, nearest neighbour) and the gestures, with a touch probe on the Pi first (multi-touch on the ft5x06 under labwc and SDL 2.26 is unproven); second block: the director (events with place, weight and decay from the colony) and the Pi CPU check. Later: tap an ant to follow it; sharper close-ups drawn at zoom instead of scaled.
- Owner's camera ideas (phase 3 block 5 planning): a wider world with sideways scrolling, maybe up for trees; an action camera that follows something interesting or goes where an event is about to happen; moving the camera with a finger.
- Species switch (for example a species with real majors, such as Camponotus or Pheidole).
- Module switcher: more modules and a way to switch between them.
- Queen brain: an optional smarter `decide()` behind the same hook.
- Founding chamber variety: small random changes per world (chamber width and depth, shaft lean, a lumpy floor). Workers' digging in phase 3 brings the real variety: local digging rules, so each nest grows differently (owner, 2026-12-07).
- Ideas from Terraria (owner, 2026-12-07): tunnel edge tiles chosen by their neighbours (auto-tiling) for rounded walls; a darker back wall in dug space; light fading with depth; water as cells that flow and settle (rain soaking in, flooded tunnels, fits phase 6); trees and plants on the surface with roots in the soil.
- Ceiling walking: ants walk on tunnel ceilings, with upside-down sprites; allows a ring-shaped mound on both sides of the entrance and a plug just above the chamber (owner, 2026-12-07).
- A busier surface (owner, 2026-12-07; foragers from phase 3 block 2 are the first step): aphid clusters on grass stems that ants tend and milk for honeydew (phase 4); other small creatures crossing now and then, such as beetles, springtails, a ladybird or a woodlouse, some becoming prey (phase 4) or threats (phase 7); grass that sways with the wind and leaves and seeds blowing across (phase 6).
