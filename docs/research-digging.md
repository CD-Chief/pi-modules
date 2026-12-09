# Research: nest digging

For the nest digging phase (`docs/roadmap.md`, after phase 8, before phase 9). Written 2026-12-09 from search summaries and abstracts, not full papers: every claim is unverified until a plan checks it at the source. Extends `docs/research.md`.

## Today in the code

`modules/antfarm/rooms.py` plans a chamber as a stamped rectangle (`ROOM_W` 18 to 28, `ROOM_H` 4 to 6) at the end of a slanted tunnel, of kind chain, branch or beside, when the room needed (`ROOM_QUEEN` + `ROOM_ANT` per worker + `ROOM_BROOD` per brood item) passes `ROOM_FILL` of the chamber cells. Diggers then work the planned cells (`faces`). The shape is decided up front; digging only fills it in.

## What to take, ranked

Cost is for the Pi 4 at today's load (16 to 18 percent CPU in rain).

1. **Room follows the colony, by crowding** (Buhl et al. 2005; Toffin et al. 2009; Kuan et al. 2023). Dug area grows almost in proportion to the number of workers, and digging slows and stops as the area per ant passes a threshold. In the fire ant model the only cue is how often an ant bumps into others. Take: a crowding number per chamber (ants and brood per open cell, already countable) that starts and stops digging, instead of one colony-wide `ROOM_FILL`. Cost: low, a count per chamber every `ROOM_CHECK_S`.

2. **Shape grows out of digging, not a stamp** (Toffin et al. 2009, 2010). In 2D lab nests, digging starts as a round cavity; past a size threshold (sooner with more ants and in cohesive soil) buds form along the wall and some grow into side galleries. Take: a new chamber starts as a seed cell and a target size; each dig picks the next wall cell by weight (next to recent digging, near the crowd, not too far from the seed, softer soil), with seeded chance. Outlines come out lobed and lopsided, and a crowded chamber sprouts a gallery. Cost: medium; a weighted pick over the chamber's wall cells per dig (tens of cells), and nav rebuilds as today.

3. **Digging where others dug** (Khuong et al. 2016, Lasius niger). Lasius niger workers drop building pellets where others dropped them, guided by a pheromone in the soil that fades; how long it lasts sets the nest's form. Take: a fading "recently dug" mark on cells next to a dig, raising their weight in item 2. This is what makes work cluster into lobes instead of spreading evenly. Cost: low, a small dict of marks with a decay, like the trail map.

4. **Real proportions** (Lasius niger 3D imaging study; Tschinkel casts of other species). Lasius niger chambers and galleries take about 30 percent of the nest volume, about 12 mm wide and 5.5 to 6 mm high (about two ant lengths by one). In Camponotus casts, shafts link up to about 10 flat chambers; near the surface chambers are long and tunnel-like, deeper ones compact. In Aphaenogaster, shafts down leave from chamber edges. Take: flat chambers about one ant high; long near the top, compact deeper; new shafts leave from an edge. Cost: none, rules in the planner.

5. **Soil bends tunnels** (Lasius flavus work, via the same search; Toffin 2010 on cohesive soil). Layer boundaries in the soil shape where tunnels run. Take: a few seeded soil bands and stones with a dig cost, so tunnels follow a band or go round a stone; roots from phase 8 block 4 the same. Cost: low; a per-cell hardness read when picking the next dig.

6. **Effort is uneven** (arXiv 2026 preprint on fire ants). About 30 percent of workers do about 70 percent of the digging. Take: a few keen diggers per colony (a per-ant trait, seeded) so most digging is done by the same ants; reads as character on the camera. Cost: none.

7. **Cave generators, for the look only.** Drunkard's walk plus a cellular automaton smoothing pass (Jeremy Kun, B678/S345678) and Perlin worms (a carving head whose direction follows noise). Not how ants work, but a cheap way to vary a planned tunnel's path or roughen a chamber edge. Cost: low, run once per plan. Rank last: items 2 and 3 should give the variety on their own.

## Projects read

| Project | Licence | Worth taking |
|---|---|---|
| MaxBittker/sandspiel | MIT | Falling sand cell rules in Rust/WASM; only the idea of per-cell material update rules, which our spoil settling already has |
| PieKing1215/FallingSandEngine | see repo | Noita-like chunked cell sim; chunk sleeping (update only chunks that changed) if soil gets more physics |
| winder/DSAnts | see repo | Destructible tile grid on a Nintendo DS; not read (as in `research.md`) |
| antkeeper/antkeeper-source | GPL-3.0 | 3D colony game; not a side view, little to take for digging |
| Idle Ant Farm (itch.io) | closed | Has a "realistic digging" mode built on a paper; the paper was not found |

No open-source side-view ant farm with emergent digging turned up; the papers are the better source. Licence note: take ideas, not code, from GPL projects.

## Sources

- Khuong et al. 2016, Stigmergic construction and topochemical information shape ant nest architecture, PNAS 113(5): https://pmc.ncbi.nlm.nih.gov/articles/PMC4747701
- Toffin et al. 2009, Shape transition during nest digging in ants, PNAS: https://pmc.ncbi.nlm.nih.gov/articles/PMC2773997
- Toffin, Kindekens, Deneubourg 2010, Proc. R. Soc. B: https://pmc.ncbi.nlm.nih.gov/articles/PMC2982035
- Buhl et al. 2005, Self-organized digging activity in ant colonies: https://link.springer.com/article/10.1007/s00265-004-0906-2
- Buhl et al. 2004, Nest excavation in ants: group size effects: https://doi.org/10.1007/s00114-004-0577-x
- Colony size and tunnel branching: https://pmc.ncbi.nlm.nih.gov/articles/PMC4198125
- Kuan et al. 2023, Agitated ants (fire ant excavation CA): https://crablab.gatech.edu/pages/publications/pdf/ram_interface_2023.pdf
- Workload inequality in fire ant excavation (preprint): https://arxiv.org/pdf/2603.00281
- Cooperative excavation in ants and robots, eLife 2022: https://elifesciences.org/articles/79638.pdf
- Tschinkel nest casting and architecture: https://www.bio.fsu.edu/~tschink/publications/2015-beauty.pdf, https://complete.bioone.org/journals/journal-of-insect-science/volume-5/issue-9
- Lasius niger nest imaging: https://pmc.ncbi.nlm.nih.gov/articles/PMC3262427
- Cave generation: https://jeremykun.com/2012/07/29/the-cellular-automaton-method-for-cave-generation/, https://unity.com/blog/engine-platform/procedural-patterns-to-use-with-tilemaps-part-2
- Sandspiel: https://github.com/MaxBittker/sandspiel; FallingSandEngine: https://github.com/PieKing1215/FallingSandEngine
