# Roadmap

Phases in order. Each phase lists its goal and "Done when". Blocks are planned from here by /plan-next.

Renumbered 2026-12-08 (owner): the action camera became phase 4, so foraging is 5, appliance 6, weather 7, threats 8. Decisions and plans written before that date use the old numbers (4 foraging, 5 appliance, 6 weather, 7 threats).

Renumbered 2026-12-09 (owner): the living surface became phase 8, so threats is 9.

Renumbered again 2026-12-09 (owner, evening): phase 8 ends after its grass block and fix 3 (food across the surface); food sharing is phase 9, nest digging phase 10, the rest of the living surface (trees, aphids with climbing, creatures, wind) phase 11, threats phase 12, zoom 0.5 last. Plans written before this use the old numbers.

Reordered 2026-12-25 (owner): after phase 12 come following an ant (13), seasons (14), winged ants and more queens (15), threats (16), zoom 0.5 last. Plans written before this call threats phase 13.

Reordered 2026-12-30 (owner: start on threats): phase 14 fixes 1 and 2, threats (16), winged ants (15), then the proposed phases 17 (water) and 18 (old hollows and a burrower), zoom 0.5 last. Phase numbers stay as they are.

Background reading for planning: `docs/research.md` (ant behaviour, open-source sims, drawing ants; unverified, so check a claim before a plan depends on it).

Ground rules for every phase:
- Pi 4 (2 GB), 800x480 DSI touchscreen, Bookworm, Python 3.11, system pygame 2.1.2 and numpy 1.24. Always on: low CPU, no growth in memory over days.
- The world is a 400x240 cell grid rendered to a 400x240 surface and scaled 2x (nearest neighbour) to the screen. Only changed cells are redrawn.
- Species: Lasius niger for now. All species colours and sizes live in one palette/species table so a species switch can come later.
- Ants are small directional sprites, dark on pale tunnels. Recognisable shape (head, thorax and gaster with thin waists), legs only if they visibly move, and stop-start motion. Size settled by the owner: slim, 6 cells long and 2 wide, in 4-cell tunnels (`docs/design/ant-sizes.html`); the exact hand-drawn shape is chosen from a sprite demo in phase 2.
- Colony time runs about 50x real time (first workers about a day after the queen lands); the day cycle follows the real sun.
- Touch: a tap wakes a dimmed screen. From phase 4, swipe pans, pinch zooms and a double tap returns the camera to auto.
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
- The spoil mound wears down: grains crumble away slowly from its highest point, so the mound shrinks back toward the old ground over many hours while fresh digging stays visible (owner, 2026-12-08; for block 7). Phase 7 rain replaces it.
- Pace: real timings roughly halved; exact values set at planning.

Done when: from a landed queen, a fast-forward run reaches a stable colony with no extinction spiral and no unbounded growth; tests cover each lifecycle step.

## Phase 4: Action camera and smoother look

Goal: the farm is watched like a nature film: the camera follows what is happening, the owner can look around by touch, and close-ups look good.

- Owner, 2026-12-08. Always on: an auto director follows events from the simulation (a new queen landing, the queen laying, pupae coming out, a forager bringing prey, diggers at a new chamber face, refuse carried out, the end card), holds each shot at least about 20 s, eases between shots, and returns to the whole farm now and then. Events carry a place, a weight and a decay, so any later phase can add its own.
- Touch: a swipe pans and a pinch zooms in whole steps from 1x to 4x (the pixel art stays crisp); a double tap returns to auto at once; after 30 s without a touch the camera eases back to auto. A single tap still wakes the dimmed screen.
- Multi-touch on the ft5x06 under labwc and SDL 2.26 is unproven: the first block starts with a touch probe on the Pi and keeps a fallback (one-finger drag to pan, double tap to step the zoom) if pinch does not arrive.
- Zoomed drawing: the 800x480 frame is scaled up from the view rectangle (nearest neighbour), only while zoomed. Sharper close-ups drawn at zoom can come later.
- Smoother look, as in Terraria (owner): tunnel, chamber and surface edges use tiles chosen by their neighbours (auto-tiling) so walls and corners read rounded instead of square; settled spoil and the mound edge too. Cached per cell, redrawn only with changed cells. Chosen from a demo.
- Stats: camera mode, shots per hour, current target kind; draw time with zoom.

Done when: left alone, the camera visits several kinds of event within an hour and returns to the whole view now and then; swipe, pinch (or the fallback) and double tap work on the Pi screen; 30 s after the last touch it is back on auto; tunnel and surface edges look rounded at 1x and 4x; CPU on the Pi stays under the 10 percent target while zoomed.

## Phase 5: Foraging and pheromones

Goal: realistic food finding.

- Food appears on the surface (seeds, small insects, honeydew spots) on a timer, with a cap.
- Foragers leave the nest and explore with a meandering walk. They find food only by touching it.
- A forager with food heads home and lays a trail pheromone. Pheromones are a grid that fades and spreads (numpy).
- An ant that meets a trail chooses whether to follow, from its role, hunger state and the trail's strength. No instant rush.
- Food carried into a food store; the colony eats from it in proportion to its size.
- Touch: tapping the surface drops a food item there. Ants find it the normal way.

Done when: food is found by chance, a trail builds up and fades after the food is gone, some ants ignore the trail, and stored food rises and falls without going negative.

## Phase 6: Appliance

Goal: run for days with no attention.

- Autostart on boot, fullscreen, restarted automatically on a crash.
- Logs bounded (journal or a small rotating file).
- Soak test over days on the device; CPU and memory checked.

Done when: after a reboot the farm is on screen within a minute, killing the process brings it back, and a 3 day run shows flat memory.

## Phase 7: Weather

Goal: the sky and the ants react to weather.

- Weather states: clear, cloudy, rain, wind. More and darker clouds before rain, rain drops, wet soil darkens.
- Ants stay inside in rain, may plug the entrance, and foraging pauses.
- Rain washes the spoil mound down; this replaces the phase 3 wear, which is then removed.
- Weather also drives the action camera (owner, 2026-12-08): rain starting, a storm, strong wind and ants plugging the entrance are events for the auto director, so the camera goes to the surface or the entrance when the weather changes.
- Follows the real local weather (free Open-Meteo forecast, no key, rounded coordinates from the local settings), loosely: the state and timing match, the visuals are stylised. Falls back to simulated weather when offline.

Done when: the sky roughly matches the weather outside, the colony visibly changes behaviour in rain, and pulling the network cable switches to simulated weather without errors.

## Phase 8: Living surface (wider world and grass)

Goal: a wider world above ground, with true-scale grass, as in Terraria (owner, 2026-12-09). Cut short on 2026-12-09 (owner): the rest moved to phase 11.

- Wider and taller world (block 1): the world grows past one screen, wider for more surface and nest room, taller for trees. Size chosen at planning against memory and CPU. The camera pans across it (swipe, the auto director). Only what is on screen is drawn; navigation and trail work stay limited to where ants are. Older saves (400x240) still load.
- Grass and plants (block 2): true-scale grass (thick blades 3 to 9 cells wide, 60 to 130 tall) and small plants grow on the surface from the seed, drawn on a layer behind the ants, not as soil cells. Ants walk past in front of them (owner, 2026-12-09). Flowers and seasons later.
- Fixes: the camera clock on resume (fix 1), ants rest across the room floor instead of the doorway (fix 2), food across the whole surface (fix 3, below).
- Food across the surface (fix 3, owner 2026-12-09): food appears along the whole surface at today's spacing, not only within `FOOD_RANGE` (80) of the entrance; the forage range (`FORAGE_RANGE`, 90) grows with the colony; the food rate is checked again (the live colony took in about 0.4 a day against 0.42 used, so hunger sent most ants out). Hunger still sends ants out (owner: hungry ants are hungry); sharing (phase 9) spreads the food.

Done when: the camera pans across a world wider than the screen; grass stands on the surface with ants walking past; food turns up across the surface and a grown colony reaches further; the lifecycle and soak checks still pass; CPU and memory are no higher than before the phase.

## Phase 9: Food sharing (owner, 2026-12-09)

Goal: food passes from mouth to mouth (trophallaxis), as in a real colony, instead of every ant eating from the store by itself.

- A forager coming home with food in its crop feeds nestmates it meets on the way and in the chambers, hungriest first, before the rest goes to the store.
- Hungry ants inside ask nestmates for food (touch and wait); a fed ant passes some on. Nurses feed the larvae from their crops.
- Seen up close: two ants face to face, still for a moment; the director can cut to it now and then.
- Blocks (owner, 2026-12-10): block 1 crops, sharing between workers, begging, the director cut; block 2 nurses fill their crops at the store and feed larvae and the queen from them, prey to larvae, a tuning run.
- Fix 1, before block 2 (owner, 2026-12-11): foragers explore widely. The live farm on fix 5 showed most ants idle near the entrance: the store sits near full, so the forage stimulus is near 0, and the range is only 2 cells per worker (100 at 50 workers). Real foragers keep exploring when food is plentiful. Plan: `docs/plans/phase-9-fix-1.md`.
- Block 3 (owner, 2026-12-11, block 2 split): prey fed to larvae, and brood kept in piles sorted by stage (eggs, larvae, pupae apart), and the queen walking in her chamber with a few workers tending her. Less crowding in the chambers comes with phase 10.
- Block 2 tuning run: a slower growth ramp (owner, 2026-12-11, option 1 of 2). The live colony boomed from 6 workers at day 60 to 58 at day 172 (about one real day), then levelled at 46 to 55 as deaths of age caught up. Keep the founding pace; while the colony is small, the queen lays less often and the brood allowed per worker is lower, aiming at roughly 20 to 30 workers by day 170, the same 50 to 70 later. Judge it with the lifecycle run on CI. Check first-year sizes of Lasius niger colonies at a source.
- Keeps: the food numbers of phase 5 (store, food gate, brood cap) add up the same; CPU within today's numbers (contacts only between ants within a cell or two).

- Owner decisions, 2026-12-22 (for the unattended run to the end of phase 11):
  - Fix 4, first: revert try A of fix 3 (`FEED_BOOST` 3.0, `NURSE_LARVAE` 4; mean 46.1 passed, only the halves rule failed at 32 percent), then retune early growth so the halves match, judged on the full CI lifecycle run (not the headless check), recording workers at queen day 170. If the judge still fails after its tries: record the result as known and go on to block 3; do not change the judge.
  - Block 3 brood: eggs and larvae stay with the queen; pupae are carried to a separate chamber (dig a small one if the young nest has none). Queen: rests most of the time, takes a few slow steps around her chamber every few minutes; 2 to 4 workers stay around her, facing her, grooming and feeding. Looks approved (owner, 2026-12-22, `docs/design/phase-9-block-3.png`): A, tenders in a ring close round the queen facing her, eggs by her head, larvae beside, a nurse holding a prey bit to a larva; D, cocoons heaped two or three high against the end wall of their own chamber.

Done when: food reaches hungry ants that never went out; sharing shows on screen; the lifecycle and soak checks still pass.

## Phase 10: Nest digging (owner, 2026-12-09)

Goal: each nest grows differently and looks like a real one: irregular chambers, more room as the colony grows, no stamped rectangles.

The live colony showed the problem: 69 ants in 669 dug cells and 4 chambers, crowded, and nothing dug, because a new chamber is planned only when the room needed (then 6 cells per worker, 2 per brood, 20 for the queen) passes 80 percent of the dug cells. `ROOM_ANT` went to 10 on 2026-12-09 as a stopgap.

- Research first (done 2026-12-09: `docs/research-digging.md`; recheck claims at the source when planning): read nest digging models and open-source ant and falling-sand projects, and write `docs/research-digging.md` with what to take, ranked, each with a source link and a cost on the Pi. Questions: what real Lasius niger nests look like (casts: flat chambers joined by shafts, size by depth, by colony size); the rules that make shapes emerge (digging where others dug, crowding, soil moisture and hardness, the pellet templates of Khuong et al. 2016, Buhl et al. 2004 on dug area per ant); how open-source sims make tunnels (ant colony sims, Noita and falling-sand engines, cave generators, cellular automata, Perlin worms). Extends `docs/research.md` ("Projects read"); claims stay unverified until checked.
- Room by crowding: diggers start when ants per open cell nearby pass a level, so space follows colony size (replaces or retunes `ROOM_ANT`, `ROOM_FILL`).
- Emergent chamber shapes: a planned chamber is a seed and a rough size; diggers pick the next face by a stimulus (recent digging near it, crowding, distance from the seed, softness), so outlines come out lobed and lopsided, seeded per world.
- Variety by chance and depth: wide flat chambers near the top, smaller and further apart deeper; side galleries and dead ends; soil layers, stones and (phase 11) roots bend tunnels.
- Queen and brood (owner, 2026-12-09): the queen and her egg and larva pile move deeper as the nest grows (sorting by stage and the queen walking come in phase 9 block 2).
- Brood moved with temperature (owner, 2026-12-11): workers carry brood up to warm chambers near the surface by day and down at night or in the cold (check at a source first); needs chambers at several depths.
- A bigger nest with less crowding (owner, 2026-12-11): the colony has 50 to 70 ants, so it needs more and larger chambers, room for ants to spread out, and space to see larvae fed and brood carried.
- Passages that are not used much (owner, 2026-12-11): real nests have extra galleries, side branches and old tunnels; some stay quiet.
- More entrances as the nest grows, where a gallery comes near the surface.
- Pantry chamber (owner, 2026-12-10): a food store chamber dug as the colony grows, and the store heap moves there from the founding chamber. The owner chose this knowing that Lasius niger keeps its food mostly in crops and has no pantry; seed granaries belong to harvester ants (check at a source when planning).
- Fix on the way: a new room may overlap a room already dug (`rooms.valid` counts the overlap as its own cells); the live nest's rooms 3 and 4 are one chamber.
- Owner decisions, 2026-12-22:
  - Chambers mixed: long flat galleries near the top (about one to two ants high, lobed, uneven), one or two larger rounded brood halls deeper; grown by the digging rules of the research, not stamped.
  - Brood moved by the live outdoor temperature (Open-Meteo) and the sun, simulated when offline: warm sunny days bring pupae and larvae up, nights and cold days down.
  - Entrances: up to 3, a new one opens where a gallery comes near the surface once the colony has about 40 workers; each gets its own small spoil mound.
  - Pantry: a heap of food bits (seeds, prey bits, honeydew drops in the approved food colours) on the chamber floor that grows and shrinks with the store.
  - Looks approved (owner, 2026-12-22, `docs/design/phase-10.png`, generator `docs/design/phases-9-11-sheets.py`, whose `grow_chamber` is a working prototype of the growth rule): B lobed, uneven outlines; P1 the pantry as one heap mid-floor whose size follows the store; E1 a small cone of spoil on both sides of each extra entrance; F1 a backfilled tunnel shows as packed spoil a shade off the soil.
  - Old tunnels: galleries unused for a long time are slowly backfilled with spoil now and then, so the nest keeps changing (never a path the colony uses, never the queen's or brood chambers).
- Keeps: saves load (rooms already dug stay), navigation rebuilds and CPU within today's numbers.

Done when: three seeded worlds grown to 60 workers show clearly different nests with irregular chambers; the dug area grows with the colony; lifecycle and soak pass.

## Phase 11: Living surface, part 2 (from phase 8)

Goal: trees, aphids, creatures and wind on the wide surface of phase 8.

- Trees with roots (block 1): a few trees per world, trunk and branches on the back layer, roots drawn into the soil; digging passes through roots.
- Aphids (block 2, with climbing): aphid clusters on grass stems and branches that ants climb to, tend and milk for honeydew; this joins the food store of phase 5 and keeps the colony's food intake about the same.
  - Climbing (in block 2): stems, blades, trunks and branches are walkable for an ant that chooses to climb (a searching forager, an ant going to aphids), with sprites facing up and down. An ant can stand on a blade or a branch and come back down. Climbing is rare, mostly exploring foragers; whatever is up a blade or tree is found by an ant that climbs and meets it (owner, 2026-12-09).
  - Climbing joins aphids (owner, 2026-12-09): with nothing up the grass to find yet, climbing on its own shows little. Climbing comes with the aphids block, kept rare; a climb camera shot only if climbs are rare enough.
- Passing creatures (block 3): now and then a beetle, springtail, ladybird or woodlouse crosses the surface; some can become prey. Threats stay in phase 12.
- Built (blocks 1 to 4), phase check block 5; personality blocks 6 and 7, brood look block 8 (owner, 2026-12-23); natural exits block 9 (owner, 2026-12-25; block 9 built, `docs/plans/phase-11-block-9.md`); merge waits for the owner.
- Wind (block 4): grass and leaves sway with the weather's wind (phase 7), and leaves and seeds blow across the surface.
- Load: the farm is already above the 10 percent CPU target in rain (16 to 18 percent measured 2026-12-09). Every block measures CPU, draw and tick time, and RSS on a headless run against today's numbers, and the phase must not make the farm heavier. Moving things (sway, leaves, creatures) use cached frames and update only near the camera.

- Owner decisions, 2026-12-22:
  - Looks approved (owner, 2026-12-22, `docs/design/phase-11.png`): shrubs a seeded mix of the three kinds S1 low round bush, S2 sapling, S3 spreading twigs, with roots; aphids A1 pale green and round, clustered on a stem, a honeydew drop when stroked; ants climb facing up and down as drawn; creatures as drawn but a bit bigger (about 1.3x: springtail about 9 px, ladybird 16, woodlouse 25, ground beetle 32 at zoom 1, a worker being 14); leaves green, yellow and brown and white seed fluff as drawn.
  - Shrubs, not trees: several low bushes or saplings that fit on screen when zoomed out, stems and branches on the back layer, roots into the soil. Block 1 becomes shrubs with roots.
  - Aphids: green clusters on grass stems and shrub shoots; ants stroke them, a honeydew drop shows, carried home in the crop.
  - Creatures, one at a time, about 2 to 4 crossings per real hour, the director cuts to some: springtails (hop; can be caught as prey), woodlouse (slow, ignored), ladybird (walks up stems near aphids, ants chase it off, no fight), ground beetle (quick, ants avoid it).
  - Wind: grass and shrubs sway with the live wind (cached frames); in wind a few leaves and seed fluff drift across and settle; settled leaves fade.
  - Load: up to 10 percent more CPU or draw time than before the phase is allowed; record it. Past that, cut the feature back.
- World personality (blocks 6 and 7, owner, 2026-12-23): every world should differ in many ways; randomness is the point of the farm. Each world rolls its own traits once, at creation, from its seed, within ranges the lifecycle check passes, and saves them (new additive key `traits`). A save without traits (the live farm) rolls them once on load from its seed and keeps them, so the owner's farm gets a personality too, without a restart of the world. Rooms, tunnels and ants already there stay; new traits only steer what happens next.
  - Block 6 built (2026-12-23), nest and surface traits: extra entrances (0 to 3 per world, each opening at its own rolled colony size, at a random suitable room rather than always the shallowest; limits loosened so the live nest can get one, 46/22 worked for `EXIT_DEPTH` / `EXIT_GAP`); climbing (a rolled climb chance, and trail followers climb with a chance, not always); pantry heap size; chamber shape (gallery and hall weights, `GROW_EXP` within the range the nests judge accepts). The nests judge then checks traits make nests differ; try `JACCARD_MAX` back at 0.5.
  - Block 7 built (2026-12-23), colony traits (balance: live-save check and CI lifecycle): growth pace (queen laying rate within safe bounds), forage boldness (scout share, trip length), dig eagerness. The lifecycle judge's levels rule loosened (owner): halves may differ up to 30 percent; mean, peak, hunger deaths and dead larvae rules stay.
  - Traits shown nowhere on screen; printed in `farm.log` at start and by a small `tools/traits.py <save>`.
  - Owner answers, 2026-12-23: wind load accepted as it is (CPU 11.3 to 12.7 percent of one core; the 10 percent rule was relative); climbing kept (16 percent of trips is fine); lifecycle levels rule loosened as above.
- Brood look (block 8, owner, 2026-12-23; look approved, `docs/design/brood-look.png`, option D, drawn by `docs/design/brood-look-sheet.py`): today's packed rows and the pupa pyramid look too orderly, and the cocoon sprite reads as a brick.
  - Low heaps like the food heap: one heap on the flattest stretch of the chamber floor, pupae in the middle, larvae beside, eggs in a small clump at one end; about 1 in 7 larvae lies on its own where a nurse set it down. Pupa rooms: one low loose heap.
  - Nothing deeper than an ant on the floor can reach (7 px, a worker's height); every item rests with its middle on the floor or on brood below, only its ends may hang over (nothing floats). Items settle by a drop and roll rule (roll off a high spot to the lower side).
  - Varied cocoons: six shapes (today's, plump, long, young without the dark tip, tilted up, tilted down), either way round, a few silk shades; larvae face either way. Each item keeps its shape, side, shade and spot until a nurse moves it (no jitter); the carried cocoon keeps its look.
  - A little life: larvae lift their heads and wriggle now and then (more when hungry, settle when fed); a cocoon twitches when a nurse passes or picks a neighbour up, very rarely on its own. A few at a time, two-frame swaps.
- Natural exits (block 9, owner, 2026-12-25): extra entrances are found by digging, not stamped. On the live farm the stamped exit (phase 11 block 6, `rooms.exit_shaft`) came out a ruler-straight 2-wide diagonal (one fixed slant), ran up through an old 6-row spoil heap as a chimney, and its mouth sits at the foot of that spoil wall: 17 to 18 foragers stayed knotted at the mouth for at least 120 sim s (copy of the live save, 2026-12-25).
  - When the colony's traits say an exit is due (`exit_at`, unchanged), a digger in a finished room near the surface starts an ordinary upward side tunnel with the normal tunnel rules (wobble, lean, the usual width), shaped by stones and soil. If it breaks the surface it becomes an entrance; if it meets stone or clay or runs too long it stops and stays a dead-end side tunnel (so whether a world gets 0, 1 or 2 extra entrances is real chance).
  - The breakthrough stops at the real ground (the old ground line, `nest.ground`), never up through a spoil heap; its spoil goes beside the mouth, never on it; no spoil dump of any entrance lands on the keep columns of another entrance.
  - Saves: an existing exit stays as dug; on load, spoil standing more than a mound step above the old ground on or right beside any entrance's mouth is levelled to a low cone, so a blocked mouth opens.
  - How we will know: a headless run on a copy of the live save (the knotted exit) clears the knot; three seeded worlds grown to the exit sizes show wobbly exits or dead-end attempts, no straight shafts; ants pass every mouth.
Done when: trees stand on the surface with roots; ants climb to aphids and milk them; creatures and blowing leaves show up now and then; the lifecycle and soak checks still pass; CPU and memory no higher than before.

## Phase 12: Small animations (owner, 2026-12-23)

Goal: small animations for everything, so the farm looks alive close up. Each block starts with a moving demo (HTML, about 15 fps) for the owner to approve.

- Block 1 look approved (owner, 2026-12-23): `docs/design/phase-12-block-1.gif` (still `phase-12-block-1-still.png`, drawn by `docs/design/phase-12-anim-sheet.py`): antenna up, forward and tapping; cleaning with the front leg over the antenna and a head dip; resting low on the floor with legs tucked (never floating); grooming a nestmate by head bobs; ants out of step with each other. Blocks: 1 workers (built 2026-12-23), 2 queen and brood (emerging callow), 3 surface.
- Block 2 look approved (owner, 2026-12-23): `docs/design/phase-12-block-2.gif` (still `phase-12-block-2-still.png`, drawn by `docs/design/phase-12-anim-sheet-2.py`): queen laying (gaster draws in twice, tip dips, an egg set down); queen cleaning (front leg over the antenna, head dip); tenders grooming her at gaster and head, out of step; a callow coming out (a nurse bites the cocoon's end, the pale head shows, it pulls out a little at a time with its legs kicking, the nurse backs off, the empty case stays for the midden, it stands finding its feet, then only the antenna moves; about 6 s). The director cuts to a hatching now and then, with a cooldown like the creature cuts, not to every one.
- Block 3 built on `dev` (2026-12-23). Look approved (owner, 2026-12-23): `docs/design/phase-12-block-3.gif` (still `phase-12-block-3-still.png`, drawn by `docs/design/phase-12-anim-sheet-3.py`): walking legs for all four creatures, each at its own pace (today they glide with still legs); idle moves: springtail antenna twitch and a crouch before a hop, woodlouse antennae feeling ahead, ladybird tipping up the back of its wing cases with the pale wing showing (fully open before it flies off its stem), beetle antennae sweeping; aphids shift a pixel now and then, a honeydew drop when stroked.
- Workers: antennae waving while standing, self-cleaning (front legs over the antennae, a head rub), grooming each other, settling low when resting, jaws working when digging or feeding a nestmate.
- Queen: self-cleaning, the gaster pulsing when she lays, a tender grooming her. Built on `dev` (block 2, 2026-12-23).
- Brood: a new adult working its way out of its cocoon, a nurse pulling at the silk (block 8 of phase 11 brings the wriggle and twitch). Built on `dev` (block 2, 2026-12-23).
- Surface: aphids shifting their legs, the ladybird flicking its wing cases, beetle and woodlouse antennae.
- Cost: short frame swaps on cached sprites, only near the camera, a few at once; every block measures CPU, draw and RSS (perf tool) against the phase start.

Done when: idle, cleaning and grooming animations show on workers and the queen, a callow emerges from its cocoon, surface creatures and aphids move a little; CPU and draw time within 10 percent of the phase start.

## Phase 13: Following an ant (owner, 2026-12-25)

Built 2026-12-26 (block 1, the whole phase); review next.

Goal: now and then the camera follows one ant for a minute or two and a short caption on screen says what it is doing right now.

- The director picks an ant (a forager on a trip, a digger, a nurse carrying brood) and follows it, then goes back to its usual cuts; touch still takes over.
- A caption names the job and the step, in plain words (for example "Forager: carrying food home", "Nurse: moving a larva"), and changes when the ant's task changes.
- Look approved (owner, 2026-12-26): option E from `docs/design/phase-13-captions-dirt.png` (drawn by `docs/design/phase-13-caption-sheet-2.py`): a turf clod bottom left, ragged soil edges drawn in cells with a soft shadow, speckles and a pebble, grass tufts on its top edge, the job word in cream and the step in pale text on one line. The followed ant gets a cream outline (`docs/design/phase-13-captions-outline.png`, drawn by `docs/design/phase-13-outline-shot.py` and `phase-13-caption-sheet-3.py`): 1 screen px cream ring with a 1 px dark ring outside it, only outside the ant and what it carries (the leg gaps stay), from the zoomed sprite's mask, cached per sprite frame and zoom, drawn after the zoom. No manual badge while following.
- Cost: the caption is cached text, redrawn only when it changes.

Done when: the director follows single ants now and then with a caption that tracks the ant's task; CPU and draw time within 10 percent of the phase start.

## Phase 14: Seasons (owner, 2026-12-25)

Blocks: 1 season clock and winter behaviour (built 2026-12-26, `docs/plans/phase-14-block-1.md`), 2 season palettes (built 2026-12-26, `docs/plans/phase-14-block-2.md`), 3 snow, frost and leaves (built 2026-12-26, `docs/plans/phase-14-block-3.md`).

Goal: a colony year with seasons, so growth comes in yearly waves.

- Seasons run on the colony clock: a colony year (365 colony days) is about 3.7 real days (decided by Claude for the owner, 2026-12-25, from "just continue"). The real calendar was the other choice.
- In winter the queen stops laying, foragers stay in, the brood rests (check *Lasius niger* overwintering at a source: brood held over as larvae).
- Look approved (owner, 2026-12-26): `docs/design/phase-14-seasons.png` (drawn by `docs/design/phase-14-season-sheet.py`): spring fresh light greens with small white and yellow flowers and a brighter sky; summer as now; autumn gold grass, rust and orange clover and shrub leaves, fallen leaves on the soil and a few blowing; winter grey-blue sky with flakes, frost on the upper edges of plants, a ragged snow layer 3 to 7 cells deep on the soil, plants grey-olive, nobody outside. Palette sets per season, swapped at a season change. Season lengths (owner: winter half a real day): spring about 20, summer 36, autumn 21, winter 12 real hours.
- Weather keeps following the real local weather, but its look follows the colony season: real rain shows as snow in colony winter, plus frost and autumn leaves on the phase 11 trees.

- Carry-over from the phase 13 review (owner, 2026-12-26), in the first block: a nurse on its way to the queen that stops to share with a nestmate is captioned "sharing food with a nestmate" unless the queen is within `SHARE_DX`, `SHARE_DY` (today it says "feeding the queen"; `modules/antfarm/captions.py`).

Done when: a long fast-forward run shows the yearly waves and the colony survives its winters; the lifecycle and soak checks pass.

### Phase 14 fixes (owner, 2026-12-30)

- Fix 1, readable nest (built and reviewed 2026-12-31, `docs/plans/phase-14-fix-1.md`): nurses get their own places round the brood, ants rest on the back wall and side walls, working ants are drawn over idle ones.
- Fix 2, entrances (built 2026-12-31, `docs/plans/phase-14-fix-2.md`). The live nest shows three pale stubs that look like entrances abandoned halfway. They are the dead-end climbs of phase 11 block 9: all three tries of this world failed ("entrance", "long", "room"), dead-end climbs are never packed, and three tries is the limit, so this nest can never get a second entrance.
  - Dig only a climb whose planned route reaches the surface; a route that fails in planning costs no try and is tried again later. This replaces the block 9 rule that a dead end uses up its attempt.
  - Pack the old dead-end climbs with spoil like other unused tunnels, and give worlds that used up their tries on dead ends new ones.
  - Dug from inside, as now: a gallery is dug upward, the last soil is broken through, and the first pellets land round the new hole. No source found yet for how *Lasius niger* opens extra entrances (one search, 2026-12-30): check before planning. Only the founding queen digs from outside.
  - Irregular mouths: uneven width, one lip higher than the other, a crumbled funnel instead of a clean slot, loose pellets, different for every entrance. Demo first. Must still take the rain plug.

## Phase 15: Winged ants, the mating flight and more queens (owner, 2026-12-25)

Goal: a grown colony raises winged queens and males that fly out on one warm summer day, and some new queens come back as extra queens.

- How it works in life: new winged queens and males leave together and mate in the air with ants of other nests; a mated queen drops, sheds her wings and starts a nest. The old queen mated once and keeps the sperm for life, so she never mates again.
- In the farm: no other colonies on screen (owner, 2026-12-25). On the flight day males from elsewhere fly in from off screen; our winged queens and males climb out, take off, and mate in the air. Most new queens fly away; a few drop, shed their wings and are taken back into the nest as extra queens, each laying.
- Several queens: the brood and tenders split between them. *Lasius niger* colonies usually keep one queen, so more than one is a liberty for the display (owner wants several queens).
- Look approved (owner, 2026-12-26): `docs/design/phase-15-winged.gif` (still `phase-15-winged-still.png`, drawn by `docs/design/phase-15-winged-sheet.py`): the winged queen is the game's founding queen (`QUEEN_WINGED_FINE_TEXT`); a new winged male (`MALE_TEXT` in the sheet), slim, about worker length, small head with a big eye, long antennae, wings past the gaster; in flight legs tucked and two wings beating up, level, down (a faint blur), level, hinged at the thorax. Take-off: a queen climbs a grass blade, beats her wings at the tip, flies off with a wobble, males follow. Males fly in from the edge at different heights, one joins a queen in the air. Back home: a mated queen glides down, lands, pulls off her wings (`WINGS_ITEM_FINE_TEXT` left on the ground) and walks into the nest.

- Blocks (planned 2026-12-31): 1 the flight day, nothing raised yet; 2 winged brood, raised in spring and waiting in the rooms; 3 mated queens come back as extra queens; 4 they lay, brood and tenders split.

Done when: a grown colony holds a flight in colony summer, some queens come back and lay; the lifecycle and soak checks pass.
- Block 1 (the flight day) is built on `dev` (2026-12-31). Block 2 (winged brood) is built (`docs/plans/phase-15-block-2.md`). Block 3 (queens that come back) is built on `dev` (`docs/plans/phase-15-block-3.md`); block 4 (they lay, and one takes over when the founding queen dies) is built on `dev` too (`docs/plans/phase-15-block-4.md`). The phase is built.

## Phase 16: Threats, alarm and defence

Goal: rare attacks, panic and defence.

- Attackers with different behaviour: a hunting spider on the surface, a ground beetle digging in. No rival colonies (owner, 2026-12-25).
- Alarm pheromone released when an ant is attacked; it spreads and fades fast. Ants that sense it switch to alarm mode: fast erratic running, some rush to the attacker, nurses carry brood deeper.
- Fights and losses; bodies go to the midden.
- Built 2026-12-31: block 1 (the spider walks), block 2 (hunting, alarm, defence, bodies; brood carried deeper moved to block 4).
- Larger workers for defence: Lasius niger has no true majors (workers vary only a little in size), so this comes with the species switch or as a slightly larger worker class. Owner decision at planning.

- Owner, 2026-12-30:
  - Spider first. Its legs are jointed and move by themselves, not drawn frames: each foot stays planted on the ground while the body moves on, then lifts and steps to a new spot, legs taking turns.
  - Threats only appear once the colony has a certain size.
  - Bigger prey that fights back: it is swarmed, dies, and is taken apart and carried home piece by piece. This is also the more varied food.
- Block 1 (the spider's body and gait, harmless for now) is built on `dev` (2026-12-31), blocks 2 and 3 too, block 4 (the ground beetle) as well. Then phase 15 (winged ants).
- Proposed by Claude, open until planning:
  - Legs: eight legs of two segments; the joint is worked out from hip and foot (two-bone inverse kinematics), feet find the real ground height, two groups of four alternate (built in block 1).
  - Limits: nothing before 40 workers, one threat at a time, a few losses per raid at most, none in winter.
  - Blocks: 1 spider body and gait, 2 hunting, alarm and defence, 3 big prey (caterpillar, beetle grub, earthworm) with the food balance check, 4 the ground beetle digging in.

Done when: in a long fast-forward run, raids are rare, alarm spreads and calms down, and the colony survives most attacks.

## Phase 17: Water (owner idea, 2026-12-30; details proposed by Claude)

Goal: ants drink, and heavy rain can flood a small part of the nest.

- Block 1, drinking: dew drops on blades in the morning and small puddles in dips after rain, which dry up; ants stop to drink. No deaths from thirst. Built and reviewed 2026-12-31: `docs/plans/phase-17-block-1.md`.
- Block 2, controlled flooding: only in a long heavy rain, only from about 50 workers, at most once a colony year. Water runs in and stands in the lowest room, never above a fixed share of the nest and never in the last dry room; workers carry the brood up; it soaks away within hours. The queen cannot drown. Planned 2026-12-31: `docs/plans/phase-17-block-2.md`. Built 2026-12-31, review open: `docs/plans/phase-17-block-2.md`.

Done when: ants drink at dew and puddles; a flood fills at most its share, brood is moved, and the colony survives in the lifecycle check.

## Phase 18: Old hollows and a burrower (owner idea, 2026-12-30; details proposed by Claude)

Goal: things to find underground.

- Block 1, hollows: a new world gets 0 to 5 sealed holes in the soil (old root channels, an empty burrow, a small cave). The colony does not know of them; diggers break in by chance, explore, and may use one as a room. Some hold a find, such as seeds or an old husk. Planned and built 2026-12-31: `docs/plans/phase-18-block-1.md`.
- Block 2, a burrower: now and then an earthworm or mole cricket digs through the soil and leaves a tunnel that slowly falls in, or that the ants take over when it crosses the nest. Never through the queen's room. Planned 2026-12-31: `docs/plans/phase-18-block-2.md`.
- New worlds only; the live farm gets no hollows (owner, 2026-12-30).

Done when: in seeded worlds some colonies break into a hollow and use it and others never find one; lifecycle and soak pass.
- Block 2 built 2026-12-31: an earthworm digs through the soil of a new world now and then; `docs/plans/phase-18-block-2.md`.

## Faster simulation (owner, 2026-12-31): right after phase 19 block 1

Built 2026-12-31 (`docs/plans/faster-simulation.md`): path fields in C, mound tops, moves kept per cell, tests side by side. A digging colony runs 4.3 times faster, a quiet one 1.3 times. The ant functions followed on 2027-01-01 (`docs/plans/faster-ants.md`): another 1.4 to 2.3 times. Still open for more: repairing a field round a dug cell.

Goal: test runs up to 10 times faster (the owner's engineering friend says that is possible; they did not say how, and the owner asked Claude to find the way). It also takes load off the Pi. Same behaviour: a seeded run gives the same result before and after.

Measured on the Pi with 3e53cba, 4000 ticks each, other work running (so times are rough):
- Colony digging (`tests/data/save-400x240.json.gz`): mean 12.1 ms a tick, 78 percent of it path fields (`nav.bfs`, 3206 builds at about 12 ms). Every dug cell makes every field in use stale.
- Quiet colony (copy of the farm, 58 workers): mean 5.0 ms, paths 14 percent; the rest is spread over many small ant functions (`workers.update`, `ants.moves`, `world.is_open`, `walkable`).

Steps, proposed by Claude:
- First profile a lifecycle and a nests run, and time the test files, to see what share each part has there.
- Path fields: a small compiled C function for `bfs` with the Python one as fallback (gcc is on the Pi; CI needs it installed), and repairing a field round a dug cell instead of building it again.
- Then the ant functions: walkable neighbours kept per cell and updated on a dig, fewer calls per ant and tick.
- Runs side by side: more seeds or shorter runs at once instead of one long one, where the check allows it.

Done when: equal seeded results, and the lifecycle and nests times on CI before and after are written down (now about 18 to 29 and 44 to 49 minutes).

## Phase 19: Crossing entrances and real food in the nest (owner, 2026-12-31)

Next after phase 18. Four blocks, on the live farm too; the honeypot ants are a block of their own, block 3, and breaking food down is block 4 (owner, 2027-01-01, `docs/plans/phase-19-block-2.md`). Evidence from a copy of the farm's save (3e53cba, 60 workers, 2 entrances).

- Block 1, crossing entrances (owner; built 2026-12-31): ants wandering on the surface walk over an entrance, down one wall and up the other, instead of stopping there. Measured over 1226 sim s: 1,176 arrivals at an entrance from outside, 0 crossed, 1,171 turned back, 5 went in. Likely causes to check: a searcher a cell below the ground switches to task `out`, whose field (`workers.out_field`) leads to the nearest ground, the side it came from, and `_run_forage` then turns its heading away from the mouth; an ant on a trail (`_run_trail`) turns back as well, perhaps because trails are only laid above ground. Ants going home or out to forage keep using the entrance as now. Check: the same count, with most wandering ants crossing at both entrances.
- Block 2, real food in the nest (built 2027-01-01, reviewed 2027-01-02; owner: what is picked up is what is brought and stored; pellets are too simplified). Today food is one number (`col.food`, at most `FOOD_MAX` 3.0, 0.02 a load, so a full store is 150 loads) and the heap is a fixed pattern of pellets that does not depend on what came in. On the live farm it draws 1 pellet, since `food._pantry_layout` needs a flat floor run (3 cells there). About two thirds of the food brought in is lost to the full store (`food_over` 302, `food_in` 145).
  - Wanted: each piece an ant carries in is put down in the food room as that piece (a seed, a caterpillar or insect bit), rests on the ragged floor and on other pieces, and is saved with its kind, place and what is left of it. Ants eat from real pieces, which shrink and go; the store is the sum of the pieces. The save's stored number becomes pieces on load.
  - Owner, 2027-01-01: the limit is the space in the food rooms, not `FOOD_MAX`; when they fill up the ants dig another, as many and as big as the colony needs. The live pantry (about 84 cells) is too small for 150 pieces.
- Block 3, honeypot ants. Honeydew (owner, 2026-12-31: in living ants, not drops; golden drops until then): it is liquid and carried in the crop, so a few ants stay in the food room as living stores, with big golden swollen bellies. Foragers fill them mouth to mouth, hungry ants and nurses drink from them, and the belly grows and shrinks with what is inside. To settle in the plan: how many ants and how much each holds, who takes over when one dies of age (its honeydew must not vanish unseen), and where they go in a flood or a beetle raid.
- Block 3 built 2027-01-02 (`docs/plans/phase-19-block-3.md`), not yet reviewed.
- Block 4, breaking food down (owner: ants can break food into smaller pieces so it fits). Small finds are carried in whole, by several ants when heavy. Teamwork is visible (owner, 2026-12-31): the ants round a heavy find tug at it, now and then in different directions, before it moves. What does not fit the entrance or the tunnel is cut up where it lies; what fits is cut up in the food room. Every cut shows on the piece, and the pieces add up to the find. Husks go to the refuse as now.
- Looks (owner, 2026-12-31; sheets `.screenshots/phase-19-food/sheet.png` and `sheet2.png` with their scripts, git-ignored): pile A, mixed pieces in the colour of the animal or seed they came from. Every cut piece differs in size and shape (block 4): random length and height, slanted or ragged pale cut edges; the shape is saved or comes from a saved seed, so a piece keeps its look from the find to the pile. A forager carries that same piece; today every prey bit is one red-brown sprite.
- Honeypot ants (owner, 2026-12-31: look C): they hang still from the food room's ceiling. Ants reach them over the back wall, which they already walk on, and fill or drink mouth to mouth beside the head. No ceiling walking.
- Seen while making the sheets: 8 biting ants cover a big prey almost completely, so the owner never noticed one. Consider fewer ants on top, or places along the edge, in block 4.
- Blocks 2 to 4 change the food balance (more of what is found counts): lifecycle on CI and a live-save check. Watch tick time and save size with a few hundred pieces. A design sheet with looks first.

Done when: ants cross both entrances of the live farm; a find can be followed from the ground to the food room and seen there until it is eaten; big finds are seen being cut up; the pile grows and shrinks with the seasons.

## Event sign (owner, 2027-01-02; built and reviewed 2027-01-02, on the live farm, `docs/plans/event-sign.md`)

One block, before phase 19 block 3. Look B, the wooden board. Goal: the owner rarely sees an event unless right there; a small sign on the screen says what comes next.

- A sign in a corner, in the turf style of the ant captions, for big events only. Two or three drawn versions first; the owner picks the look and the wording.
- Threats, spider and beetle (owner): a vague hint, no time and no name, that does not keep the owner waiting long. Two steps: a quiet hint about 10 minutes before, a different and more noticeable one closer by (proposed: 3 minutes). The same hints for every threat. Only when the threat is really about to come; if something holds it back, the hint goes and comes back later.
- Seasons: an exact countdown. Mating flight: a countdown, or what it waits for (daylight, dry weather).
- When an event starts, the sign says what it is and the camera goes there.
- A tap on the sign lists the last big events and when they happened (proposed).
- Floods, big prey and old hollows cannot be known ahead: only a notice when they start.
- Left out: messages to a phone.

Done when: on the live farm a threat shows both hints and then comes, and the list shows what was missed.

## Phase 20: More wild behaviour (owner, 2026-12-31; details proposed by Claude)

After phase 19. The owner picked these from a list; thieves (robber ants, a rove beetle) and a pecking bird were turned down. Teamwork carrying is in phase 19 block 4.

- Block 1, guards: a few ants stand watch at each open entrance and check arriving ants with their antennae. They are the first to meet a spider or beetle and to raise the alarm. Few in a small colony, none in winter or in a shelter. They must not block the crossing from phase 19 block 1.
- Block 2, aphid herding: today foragers milk aphids and an ant chases a ladybird off a stem. New: some ants stay with a cluster and guard it, ladybirds eat aphids when nobody does, and ants carry aphids to a fresh stem.
- Block 3, sunbathing brood: built in phase 10 block 2, but it needs 20 C outside (`WARM_C`) from the live weather; the highest in the farm's kept stats (the last days of December) is 10.5 C, so it never shows in the cold months. New: warmth follows the farm's own season and time of day as well, so cocoons go up on sunny days and back down at night.
- Block 4, graveyard: bodies go to the midden with the other refuse today. New: they get a pile of their own, away from the food room and the entrances.

Done when: each can be seen on the live farm without a check flag; lifecycle and soak pass.

## Phase 21: More prey (owner, 2026-12-31; details proposed by Claude)

After phase 20; needs the real food pieces and the cutting up of phase 19. The owner approved all seven. Each behaves differently and leaves pieces of its own colour and shape in the food room. Two or three per block, a design sheet with looks first.

- Block 1: the woodlouse (already drawn and crossing the surface) can be hunted: it rolls into a ball, ants roll it over or wait until it opens; grey armour plates. The grasshopper: it kicks and jumps off with ants still holding on; the biggest feast; its long green legs are carried home whole.
- Block 2: termites: a small group crosses in a line and is raided; many small pieces. A fly or mosquito: it lands for a moment and ants sneak up; clear wings are carried upright.
- Block 3: the snail: slow, foams to keep ants off, rarely caught; its empty shell may stay on the ground (at most one or two, so they do not pile up). The moth: comes at night, falls down tired, a hunt after dark.
- Block 4: a beaten spider can die, be cut up and eaten, not only driven off.
- Balance: every kind is extra food, so all prey shares one budget and each kind comes less often as kinds are added. Lifecycle on CI and a live-save check per block. One big prey at a time, as now; the termite group counts as one.

Done when: each kind has been seen hunted and carried home on a copy of the farm, and the colony size stays in the range it had before.

## Zoom out to 0.5 (owner, 2026-12-09: last on the road)

Goal: one zoom step out, showing about twice the width and height of zoom 1.

- The camera works in whole steps 1 to 4 (`camera.py`); 0.5 needs fractional zoom through the camera, director, pinch, double tap and the badge.
- The view at 0.5 is 1600x960 frame pixels, four times the drawing; draw it at 1 px per cell instead of composing at 2 and scaling down, or it costs too much CPU.
- The world is 720 frame pixels tall, less than the 960 the view needs: fill above with sky or clamp the zoom where the world fits.

Done when: pinch and the director reach 0.5; CPU, draw time and RSS at 0.5 stay within the phase 8 budget.

## Later and parked

- Seasons: now phase 14 (owner, 2026-12-25).
- Owner's camera ideas (phase 3 block 5 planning; the action camera is now phase 4; the wider world is now phase 8): a wider world with sideways scrolling, maybe up for trees; an action camera that follows something interesting or goes where an event is about to happen; moving the camera with a finger.
- Species switch (for example a species with real majors, such as Camponotus or Pheidole).
- Module switcher: more modules and a way to switch between them.
- Queen brain: an optional smarter `decide()` behind the same hook.
- Founding chamber variety: small random changes per world (chamber width and depth, shaft lean, a lumpy floor). Workers' digging in phase 3 brings the real variety: local digging rules, so each nest grows differently (owner, 2026-12-07).
- Ideas from Terraria (owner, 2026-12-07; rounded edges by auto-tiling moved to phase 4): a darker back wall in dug space; light fading with depth; water as cells that flow and settle (rain soaking in, flooded tunnels, fits phase 7); trees and plants on the surface with roots in the soil (now phase 8).
- Ceiling walking (dropped, owner 2026-12-25: walls are enough): ants walk on tunnel ceilings, with upside-down sprites; allows a ring-shaped mound on both sides of the entrance and a plug just above the chamber (owner, 2026-12-07).
- A busier surface (owner, 2026-12-07; foragers from phase 3 block 2 are the first step; aphids, creatures and wind are now phase 8): aphid clusters on grass stems that ants tend and milk for honeydew (phase 5); other small creatures crossing now and then, such as beetles, springtails, a ladybird or a woodlouse, some becoming prey (phase 5) or threats (phase 8); grass that sways with the wind and leaves and seeds blowing across (phase 6).
