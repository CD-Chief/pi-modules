# Research: ant behaviour, open-source sims, drawing ants

Collected 2026-12-07 from three research passes. Background for planning, not decisions. **Unverified:** the biology section was written largely from memory of the literature, and the performance numbers are estimates. Check a claim against its source, or measure it on the Pi, before a plan depends on it. Code from GPL projects is for learning only: copy nothing from them.

## What to take, ranked

1. **One threshold rule drives every job.** Each ant has its own threshold per task. `P(engage) = s^2 / (s^2 + theta^2)`, where `s` is the task's stimulus (hungry larvae, empty larder, digging needed). Doing a task lowers that ant's threshold a little; not doing it raises it. Age shifts thresholds: young ants nurse, middle-aged ants dig, old ants forage. Many ants (often over half) are idle at any moment, with exponential rest times. It is cheap, needs no central plan, and looks right. (Bonabeau, Theraulaz, Deneubourg 1996; Theraulaz et al. 1998)
2. **Stop-start motion is the biggest visual win for the least CPU.** Ants move, then pause for 0.2 to 2 s (much longer when idle). They stop for about 0.5 to 1 s when two ants meet. Use a correlated random walk: heading noise of about 20 to 40 degrees when searching, 5 to 10 on a trail. A small bonus for cells next to a wall keeps ants hugging tunnel walls. Only walking ants animate, so idle ants cost nothing.
3. **Pheromones are numpy uint8 or float arrays, one per kind** (to-food, to-home, alarm, maybe building). Decay them with one array operation every N ticks, not per frame; a 96k-cell decay is well under a millisecond. No diffusion for trails (they are narrow); a little for alarm. Sense with 3 probes (left, centre, right) as plain array lookups. Avoid the 32-raycast approach of AntSimulator: it is too heavy for Python.
4. **Use the Deneubourg choice function on trails.** Weight each candidate cell by `(k + c)^n`, with k about 20 and n about 2. Higher k means more wandering. A fraction of ants (10 to 30%) lose the trail, which is how new food is found. Trails fade in about 10 to 30 minutes without reinforcement. Let trails encode distance: an ant's deposit weakens with time since it left food (Lague's "run-out time"). Erode trails that nobody confirms, so a used-up food source empties out (AntSimulator: 0.2 chance of multiplying the cell by 0.99 when followed with no food at the end).
5. **Digging is stigmergic and slows by itself.** A digger at a tunnel face picks up a soil cell with a probability that falls with crowding at the face and with carry distance. It carries the pellet out along the BFS field and drops it at the surface near the entrance, slightly clumped near earlier drops. Dropped soil can fall and settle into a heap. Tunnels come out about 2 cells wide. A depth target grows with worker count. Chambers are wide and low, about 5 to 10 body lengths across, connected by narrow tunnels. Read first: Rasse & Deneubourg 2001 (Lasius niger nest size regulation), then Khuong et al. 2016 (PNAS) and Buhl et al. 2004/2006.
6. **Hunger and crop make roles feel real** (from the Kingdom Ant Farm devlog, closest design match found). Each ant has a crop (food it carries to share) and its own hunger. Nurses leave to forage when their crop runs low. The queen lays based on her body condition, not on a timer. Food sharing (trophallaxis) has a cooldown so food does not bounce back and forth. Their reported bugs to watch for: a starving queen, a clogged entrance, food hoarding.
7. **Per-ant variation and staggered updates.** Give each ant random traits (speed plus or minus 20%, turn noise, a "liberty" chance to leave the trail) and a random phase for direction updates (every 0.15 to 0.25 s) and pheromone laying. Update only a share of ants per frame. This breaks lockstep and avoids CPU spikes.
8. **Brood develops by degree-days, not fixed timers.** Development rate is about `max(0, T - T0)` with T0 near 8 to 10 C. At 20 to 25 C: eggs 2 to 3 weeks, larvae 2 to 4, pupae 2 to 3. The first 3 to 10 workers (nanitics, visibly smaller) appear 6 to 8 weeks after founding. Nurses move brood shallow and warm by day, deeper at night or in the cold. Real time is far too slow for a display, so pick a time scale; the ratios still give the right story.

## Lasius niger facts (unverified, check before relying on them)

- **Founding:** the queen seals herself in a small chamber a few cm deep and lives on her own reserves until the first workers open it.
- **Colony and lifespan:** mature colonies have 4,000 to 15,000 workers. Queens live 15 to 28 years, workers about 1 to 2 years.
- **Activity:** foraging is mostly by day, rising with temperature from about 10 to 35 C. Activity stops below about 5 to 8 C. In rain, foraging drops sharply and ants stay in; plugging the entrance is reported but uncertain. Foragers are about 10 to 30% of the colony. They tend aphids for honeydew and recruit nestmates with trails.
- **Alarm and fights:** alarm pheromone acts fast, fading within seconds to a minute; alarmed ants run fast and re-emit it. Workers spray formic acid and swarm an intruder, but the species is mild and often flees. Fights are slow wrestling. Dead ants and refuse go to a midden, outside or far from the brood.
- **Speed:** about 1 to 2 cm/s, roughly 3 to 5 body lengths per second. Do not scale this literally; pick what looks right.

## Drawing ants at this scale (estimates, confirm with the sprite demo)

- **Size:** a true-to-scale 4 mm ant would be about 14 cells long on this screen, too big for the tunnels, so ants are stylised. Below 5 cells long the three body parts merge into a blob. Suggested worker size: about 7 cells long (head 2, thorax 2, gaster 3) and 3 cells wide. The waists are a 1-pixel gap or a lighter pixel.
- **Colour, no outline:** body about (35, 25, 20), with a 1-pixel highlight about (60, 45, 38) on top of the gaster. Pale tunnels give the contrast an outline would.
- **Directions:** 8, drawn by hand. That is 5 unique drawings (E, NE, N, SE, S) with the other 3 mirrored. Skip runtime rotation: a 7-pixel sprite turns to mush. 2 leg frames, only while walking.
- **Queen and larger workers:** the queen uses the same layout at 11 to 13 px with a big gaster; a larger worker is about 1.3x. The whole set is about 30 small surfaces, baked at startup.
- **Carried items:** drawn as 2 to 3 px at a per-direction offset from the head: a soil pellet, a cream larva or egg, a bright food crumb. This avoids baking a sprite for every combination.
- **Smoother motion:** drawing ants on the 800x480 screen layer, not on the 400x240 world surface, allows 1-pixel steps. This trade-off is still open.

## Rendering and running for days (estimates, measure on the Pi)

- **Rates:** sim at about 8 ticks per second; draw at 15 to 20 fps, dropping to about 5 when nothing moves.
- **Blitting:** keep a clean pre-scaled background, restore the dirty rects under ants, and blit ants with `Surface.blits`. Use `transform.scale` into a pre-allocated surface.
- **No per-frame allocations:** convert every surface once at startup and cache rendered text. Leaks over days usually come from per-frame `font.render` or new surfaces.
- **Background effects:** bake soil grain, tunnel-wall shading (a darker edge facing away from the light) and moisture darkening (about 8 levels, from a lookup table) into per-cell colours. Update only changed cells.
- **Day and night:** one alpha overlay quantised to about 16 levels, updated every few seconds, with the soil dimmed less than the sky. Stars are 30 to 50 fixed pixels. Clouds are 2 to 3 pre-rendered sprites. Rain is 40 to 80 short streaks in the sky only.
- **Video driver:** test the SDL video driver on the device (Wayland vs x11 under labwc, through `pygame.display.get_driver()`). KMSDRM only works without the desktop.
- **Backlight:** dim through `/sys/class/backlight/*/brightness`. The maximum value depends on the panel, and writing needs a udev rule or root.
- **Touch ideas:** tap to drop a food crumb, tap an ant to show its role, tap the sky for rain.

## Projects read

| Project | Stack, licence | Worth learning |
|---|---|---|
| johnBuffer/AntSimulator | C++/SFML, MIT | Per-cell to-home and to-food intensities; per-ant `liberty_coef` 0.001 to 0.01; direction and marker updates every 0.25 s with random phase; trail erosion; repellent markers on empty food; BFS wall-distance field builder |
| SebLague/Ant-Simulation | Unity C#, GPL-3.0 | 3 sensors; trail strength from marker age (evaporate 45 s), run-out time 30 s; steering as a sum of random, target and avoidance forces |
| Nikorasu/PyNAnts | Python/pygame/numpy, GPL-3.0 | Closest to our stack: numpy pheromone array decayed in one op, drawn with `surfarray`; two pheromones in one RGB array. Avoid its per-ant `transform.rotate` and `get_at` (only about 42 ants at 60 fps) |
| Kingdom Ant Farm devlog | Closed source, write-up only | Side view like ours: grain digging, soil heaps settling, chamber planner from population and brood, hunger and crop roles, queen laying from condition |
| Fire-ant excavation CA (Georgia Tech) | Paper | Digging slows in three phases as tunnels deepen: a natural stopping rule |
| winder/DSAnts | Nintendo DS | Destructible underground tile grid on very low-spec hardware; not read |

Not covered yet: the NetLogo Ants model, SimAnt clones, falling-sand games, and the original papers themselves.
