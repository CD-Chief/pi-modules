# Owner to-do

Things the owner does by hand.

- Open VS Code (and Claude Code) in `~/modules`, not `~`, so the repo commands load. Accept the workspace trust prompt once; until then the read-only allowlist in `.claude/settings.json` is ignored.
- Run blocks unattended from a terminal in `~/modules`: `pwsh scripts/run-block.ps1` (PowerShell 7.7 is installed in `/opt/microsoft/powershell/7`). Close the browser demo first to save memory.
- Overnight, with no questions: `mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Autonomous -EndPhase 2 > .run-block/overnight.log 2>&1 &` (drop `-EndPhase 2` to run every phase), then `tail -f .run-block/overnight.log` to watch (Ctrl+C stops only the watching). Stop it with `pkill -f run-block.ps1`. In the morning read `docs/owner-review.md`: every choice Claude made for you, with the demos to look at. Long checks are not run overnight.

## Phase 1 block 2: device checks (not run overnight)

- Close the browser (`pkill -x chromium`), run `WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=/run/user/1000 SDL_VIDEODRIVER=wayland python3 main.py` and watch `top` for 30 seconds (target under 10 percent CPU).
- Dimming: run with `--at` set to 30 minutes after today's local sunset and `--sky-speed 60` for 2 minutes; `cat /sys/class/backlight/10-0045/brightness` should read 40, and the starting value after Escape. Tap while dimmed: full brightness for 60 s.
- `--sky-speed 720`: watch a day pass in 2 minutes.

## Phase 2 block 1: device checks (not run overnight)

- Fullscreen with `--test-workers 20` (same command as above) and watch `top` for 30 s with the browser closed (target under 10 percent CPU); write the number here.
- Look at the ants on the real screen at arm's length. Confirm shape A, or pick B or C from `docs/design/phase-2-block-1.html`.

## Phase 2 block 2: device checks (not run overnight)

- Watch the founding at `--speed 10` on the real screen for 5 minutes (about 50 sim minutes). Confirm shape A and the spoil colours, or pick another from `docs/design/phase-2-block-2.html`.
- Watch `top` while she digs (target under 10 percent CPU).

## Phase 2 block 3: device checks (not run overnight)

- Start the farm, wait for the queen to land, stop it with Esc, start again: the same world and queen should come back.
- Pull the power once while she digs; on restart it should resume and lose at most 5 minutes.
- `python3 main.py --new-world` gives a fresh world.
- Long soak, for the test-runner when you name the time (15 to 25 minutes): `SDL_VIDEODRIVER=dummy python3 main.py --seed 42 --new-world --persist --ticks 1000000 --speed 1000 --test-workers 50 --data-dir <scratch dir>` then `python3 tools/soak.py <scratch dir>/antfarm/stats.jsonl`.

## Phase 2 block 5: device checks (not run overnight)

- Look at the farm on the Pi screen at arm's length: fine ants, side views on floors and walls, top view on the back wall of the chamber.
- Refine the grids if you like with `tools/sprite_preview.py --views` (the queen drafts especially).
- Fullscreen with `--test-workers 20`, browser closed, watch `top` for 30 s (target under 10 percent CPU); write the number here.

## Phase 3 block 1: device checks

- Watch a brood on the Pi screen: `python3 main.py --new-world --brood-speed 20 --speed 10 --data-dir /tmp/brood` (a fresh world in a scratch folder, so the real save is left alone). Eggs, larvae, cocoons and small pale nanitics should appear in the pile at the far end of the chamber.
- Refine the nanitic top view drafts (`NANITIC_E_FINE_TEXT`, `NANITIC_NE_FINE_TEXT` in `modules/antfarm/sprites.py`) if you like.
- Look at the night screen with brood: `.screenshots/phase-3-block-1/build-night.png`, then on the Pi after sunset.
- Confirm `FEED_COST_D = 0.005` (the planned 0.02 starved the first brood; see decisions.md).

## Phase 3 block 2: device checks

- Watch the nest open and foragers go out on the Pi screen: `python3 main.py --new-world --brood-speed 20 --speed 10 --data-dir /tmp/open` (a scratch folder, so the real save is left alone). Nanitics should dig through the plug from below, soil should land beside the entrance, and workers should walk out onto the grass and come back.
- Check the rust prey bit at arm's length (about 1 in 4 returning foragers carries it). Zoomed headless view: `.screenshots/phase-3-block-2/build-foragers-zoom.png`.

## Phase 3 block 3: device checks

- Watch a cleaner carry a body out and the midden grow on the Pi screen: `python3 main.py --new-world --brood-speed 20 --speed 10 --data-dir /tmp/midden` (a scratch folder, so the real save is left alone). At fast brood speeds workers starve soon after opening (hunger runs on colony days; block 5 tunes), so bodies come early.
- Check bodies (on the back, legs up) and the dried grey colour at arm's length, by day and at night. Headless views: `.screenshots/phase-3-block-3/build-body-zoom.png`, `build-carry-zoom.png`, `build-midden-day-zoom.png`, `build-midden-night-zoom.png`.

## Phase 3 block 4: device checks

- Watch a new chamber dug and pupae carried into it on the Pi screen: `python3 main.py --new-world --brood-speed 20 --speed 10 --data-dir /tmp/rooms` (a scratch folder, so the real save is left alone). At fast brood speeds workers may starve or die of age before a chamber is finished (block 5 tunes), so it may take a few tries or seeds.
- Check how the nest shape reads at arm's length on a few seeds (`--seed 7`, `--seed 19`, ...). Headless views: `.screenshots/phase-3-block-4/build-rooms.png`, `build-dig-zoom.png`, `build-carry-zoom.png`, `build-pupae-zoom.png`, `build-night-zoom.png`.

## Phase 3 block 5: device checks

- Read the end card at arm's length on the Pi screen, by day and at night. Headless views: `.screenshots/phase-3-block-5/build-end-day.png`, `build-end-night.png`; the queen's body: `build-queen-body-zoom.png`.
- Watch one full cycle (queen death, decline, card, new world): set `QUEEN_LIFE_D = (2.0, 3.0)` in `modules/antfarm/config.py` for the run only (no setting for it), then `python3 main.py --new-world --brood-speed 20 --speed 10 --data-dir /tmp/cycle` (a scratch folder, so the real save is left alone). Put the value back after.

## Phase 3 block 6: the real-pace run on GitHub

- After `dev` is pushed, start the 150-day run of seed 42: `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle` (watch with `gh run watch`). The stats file is kept as an artifact for 14 days; compare day 150 with the planning baseline (39 workers, food at its cap, no hunger deaths).
- Watch brood die on the Pi screen if you like: `python3 main.py --new-world --brood-speed 20 --speed 10 --data-dir /tmp/wellbeing` (a scratch folder). At fast brood speeds larvae starve often (block 7 tunes).

## Phase 3 block 7: the whole-life run and the Pi

- After `dev` is pushed, start the whole-life run of seed 42: `gh workflow run checks.yml --ref dev -f ref=dev -f job=lifecycle` (about 3 hours; watch with `gh run watch`). The job fails if `tools/lifecycle.py` fails a check; its log shows one PASS or FAIL line per check.
- Watch the spoil mound shrink on the Pi screen over a few hours (one grain every 2 minutes at speed 1).
- Done 2026-12-09: the live farm runs `main` ac0e178 (backup `/home/pi/farm-data.backup-2026-12-09`).
- Once a grown colony exists, watch `top` on the Pi (up to about 60 workers against 25 before).

## Phase 4 block 1: device checks

- Stop the live farm (`docs/live-farm.md`), then run the touch probe for 30 s: touch with one finger, then pinch with two:
  `cd /home/pi/modules && WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=/run/user/1000 SDL_VIDEODRIVER=wayland python3 tools/touch_probe.py --seconds 30 --out /home/pi/farm-data/touch-probe.jsonl`
- If it prints `pinch: yes`, set `"touch": {"gestures": "pinch"}` in `settings.local.json`.
- Start the farm again and try swipe, pinch (or the fallback double tap steps), double tap and the 30 s return on the real screen.
- At 4x with the farm busy, watch `top` for 30 s (target under 10 percent CPU) and read `cam_zoom_ms` in `stats.jsonl`.

## Phase 4 block 2: device check

- Leave the farm alone for an hour with an opened colony, then count the shots in `stats.jsonl`:
  `grep -o '"cam_kind":"[a-z]*"' /home/pi/farm-data/antfarm/stats.jsonl | sort | uniq -c`
  and read `cam_shots`. Watch a few shots for pace and say if close-ups should be longer, shorter or more often wide.

## Phase 4 block 3: device check

- Look at the farm at 1x and pinch (or double tap) to 4x on the nest. Say C or D: wall line off or on (`EDGE_LINE` in `modules/antfarm/config.py`; D is built). Demo `docs/design/phase-4-block-3.html`.
- With the farm busy (diggers at work), watch `top -d 5` for the farm's process at 1x and at 4x (target under 10 percent CPU), and read `edge_ms` and `edge_tiles` in `/home/pi/farm-data/antfarm/stats.jsonl`. A dug cell now costs about 9 ms a frame against 2 ms before.

## Phase 6 block 1: install and device checks

- Install the service (see `docs/live-farm.md`, "Install the service"):
  `pkill -f "python3 main.py --settings"`
  `bash /home/pi/modules/scripts/appliance-install.sh`
  `systemctl --user start antfarm`
- Reboot and time until the farm is on screen (target under a minute).
- `pkill -9 -f "python3 main.py"` brings it back within about 15 s.
- `systemctl --user stop antfarm` keeps it stopped.
- `tail /home/pi/farm-data/farm.log` shows start, stop and restart lines.
- Confirm screen blanking is off (`sudo raspi-config`, Display Options, Screen Blanking) so only the farm's dimmer controls the screen.

## Phase 6 block 2: 3 day run

- After the service is installed and the block 1 checks are done, note the time: `date -Iseconds`.
- Leave the farm alone 3 days. Claude and VS Code sessions may run; that is the real load.
- Then run the judge, with the time you noted:
  `cd /home/pi/modules && python3 tools/health.py /home/pi/farm-data --since <the time noted>`
- Paste the output into the review or status. If a check fails on a healthy looking farm, the limit is the constant at the top of `tools/health.py`.

## Phase 7 block 1: rain on the device

- Close the browser. Run `cd /home/pi/modules && python3 main.py --weather rain` fullscreen.
- In another terminal run `top` for 30 s and note the farm's CPU (target under 15 percent).
- Look at the rain and the wet soil at arm's length. If drops or wet soil look wrong, pick B or C of each from `docs/design/phase-7-block-1.html`.

## Phase 7 block 2: storm plug on the device

- Run `cd /home/pi/modules && python3 main.py --weather rain` on a colony with an open nest (or wait for a real shower once block 4 is in).
- Watch the entrance: ants come in, two workers close the shaft top with soil; after the rain (or after 1.5 sim hours under fixed rain) it is dug open again and grains appear beside it.
- Note whether the camera visits the entrance for rain, storm, plug and unplug.

## Phase 7 block 3: rain washes the mound on the device

- After a shower (or `cd /home/pi/modules && python3 main.py --weather rain` for half an hour), the spoil mound beside the entrance is lower and, where it had a steep step, wider.
- On dry days the mound stays as it is.

## Phase 7 block 4: live weather on the device

- If `location` in `settings.local.json` is still `0.0, 0.0`, set the real latitude and longitude.
- Restart the farm. After 1 minute: `cd /home/pi/modules && tail -n 1 data/antfarm/stats.jsonl` shows `"weather_src": "live"` and `wx_ok` at least 1; the state roughly matches the window.
- Pull the network cable (on Wi-Fi: `nmcli radio wifi off`, you run it). Wait 45 minutes: `"weather_src": "sim"`, no traceback in `data/farm.log`, one `weather offline` line.
- Plug back in (or `nmcli radio wifi on`). Within 5 minutes `"weather_src": "live"` again, and one `weather live` line.
- To turn live weather off: `"weather": {"live": false}` in `settings.local.json`.

## Phase 8 block 1: device checks (not run overnight)

- Take a backup of the data folder first (`docs/live-farm.md`, "Update it"), then update the farm to the commit of this block. The first start migrates the 400x240 save into the middle of the 1200x360 world and writes it back at the new size; an older build cannot read it (the backup is the way back).
- Swipe to both world edges (they stop at the edge), pinch to zoom, double tap: the wide shot should return to the nest within 30 s, centred on the entrance.
- CPU in rain against the baseline: `python3 tools/health.py` (CPU median); the baseline before this block was 16 to 18 percent in rain on the farm, 13 percent in `tools/perf.py`.
- The live colony carried over: workers, brood, rooms, items and the food store as before; new land on both sides and more sky above.

## Phase 8 block 2: device checks (not run overnight)

- Look at the grass at arm's length: are the blades thick enough, and do they hide too much of the sky or the ants? Tell the planner if clumps should be fewer or thinner (`PLANT_CLUMPS_PER_400`, `PLANT_BLADE_W` in `config.py`).
- The mound and the entrance should be bare of grass; after rain washes the mound, grass should come back there.
- Night: the grass is dim, not bright green. Rain: it is darker, with the ground.
- Dusk and dawn: watch for a brief stall (a plant repaint is about 42 ms on the Pi) when the light steps.
- CPU against the block 1 numbers: `python3 tools/health.py` (CPU median, rain and clear).

## Phase 11 block 1: device checks (not run overnight)

- Shrubs and roots at zoom 1 and 2, dusk tone, and a tunnel dug through a root (it should show as open tunnel). Is the sapling lost behind the grass? Tell the planner if shrubs should be taller or the grass shorter near them.
- Draw time at zoom 2 (draw2 med 4.41 against 3.91 ms in one run on the Pi): `python3 tools/health.py`.

## Phase 11 block 2: device checks (not run overnight)

- Aphids on blades and shrub stems at zoom 2 and 3, an ant climbing up and down, the honeydew drop at a milking ant, the aphids camera shot (`aphids` event, zoom 3). Are the aphids too pale on the light blades (colour `aphid` in `palette.py`)?
- Climbs per trip: 16 percent in the live-save check against a limit of 1 in 10, mostly trail followers going to aphids. If the owner wants fewer, lower `CLIMB_P` (now 0.04) or `APHID_DEW_MAX`.
- Files: `modules/antfarm/aphids.py`, `workers.py`, `render.py`, `config.py`, `tests/test_aphids.py`, `tests/test_climb.py`.

## Phase 11 block 3: device checks (not run overnight)

- A creature crossing now and then: springtail hopping and caught, woodlouse, ladybird up a stem near aphids chased off, beetle with ants turning away; the director's creature shots. Do the sizes read right against a worker (9, 16, 25, 32 px)?
- Files: `modules/antfarm/creatures.py`, `sprites.py`, `render.py`, `workers.py`, `tests/test_creatures.py`.

## Phase 11 block 4: device checks (not run overnight)

- A real wind spell: do grass and shrubs sway (4 frames, 0.4 s) without looking jumpy, do climbers and aphids stay on their stems, do leaves and fluff drift east and settle, fade after 40 s. CPU in wind on the device (headless: draw2 +27 percent, CPU +17 percent against the base; if too much, lower `DRIFT_MAX` or `DRIFT_GAP_S` in `config.py`).
- Files: `modules/antfarm/wind.py`, `render.py`, `config.py`, `tests/test_wind.py`.

## Phase 11 block 5: device checks and merge (not run overnight)

- Sapling crown behind tall grass (zoom 1 and 2); a climber on its blade and a milking drop; each creature kind seen once in the world.
- Leaves in wind: smooth enough at one move per 0.3 s (`DRIFT_STEP_S` in `config.py`; 0.2 smoother, costs more draw time)? CPU in wind on the device (`python3 tools/health.py`).
- Merge, after the review and the phase 10 merge: `git checkout main && git merge --no-ff dev -m "Merge dev into main"`.

## Phase 11 block 7: device checks

- Other worlds (`python3 main.py --seed 1 --new-world`, and so on) to see slow and fast layers, bold and shy foragers. Or a lifecycle dispatch with another seed if the input is added.

## Phase 11 block 8: device checks

- Brood heap and wriggle on the farm at zoom 3 or 4: heaps low and loose, cocoons in several shapes and tones, a larva lifting its head now and then, a cocoon twitching when a nurse passes. Look at the founding chamber when the store is full (little floor left for brood).

## Phase 12 block 1: device checks

- Worker poses on the farm at zoom 3 or 4: antenna up and tapping, cleaning, resting low, grooming; not too busy. Tune `POSE_MAX`, `POSE_RATE`, `POSE_LOW_P` in `config.py` if it is.

## Phase 12 block 2: device checks

- Queen's chamber at zoom 3 or 4: laying pulse, cleaning, tenders out of step, a callow coming out; a hatch cut now and then, not too often. Tune `QPOSE_RATE`, `HATCH_CAM_S`, `EMERGE_S`, `NURSE_CELLS` in `config.py` if it is too busy or too rare.

## Phase 12 block 3: device checks

- Surface at zoom 3 or 4: creature legs and idle moves (springtail twitch and crouch, woodlouse and beetle antennae, ladybird lifting its wing cases), aphids shifting a pixel now and then, a honeydew drop under an aphid while an ant strokes them. Tune `APHID_SHIFT_RATE`, `SP_CROUCH_S`, `LB_OPEN_S` in `config.py` if it is too busy or too rare.

## Phase 11 block 9: device checks

- After the farm is updated (phase 14 fix 2), at zoom 3 or 4: an extra entrance dug from inside with a crumbled, uneven mouth and one higher spoil lip, no knot of ants; a storm plugs its throat and it is dug open again; over some days the old dead-end climbs are packed with soil (slowly, and only once no ant has used them for 5 colony days).

## Phase 13 block 1: device checks

- After the farm is updated, wait for a follow (first about 2 minutes after a start, if ants are at work): is 60 to 120 s right, does the pan feel smooth, do the words read well at arm's length.

## Phase 14 block 1: device checks

- The first winter on the farm: nobody outside, ants resting in the deep rooms, laying and foraging again in spring. The sky and plants change with the season (block 2); snow and leaves are in too (block 3).
- Watch a season change on the farm: sky and plants change together, and no old colours are left when the wind blows.

## Phase 14 block 3: device checks

- In winter: snow over the entrances, flakes when it rains outside, tapped food lies on the snow. In autumn: leaves fall from the shrubs, not too many.

## Phase 16 block 1: device check

- `python3 main.py --new-world --spider --data-dir /tmp/spider`: a spider walks past the nest again and again. Zoom to 3 and look at the walk: feet stay put while the body moves, and it comes to rest when it stops.

## Phase 16 block 2: device check

- `--spider` now costs ants: never use it with `/home/pi/farm-data`. A new world has too few ants, so use a copy of the farm: `cp -a /home/pi/farm-data /tmp/raid && python3 main.py --persist --spider --data-dir /tmp/raid`. In winter all ants are indoors, so do it after the first spring days. Watch: the stalk and leap, ants running and rushing the spider, the spider fleeing, a cleaner carrying a body away. Are the losses and the pace of a visit right?

## Phase 16 block 3: device check

- Use a copy of the farm, after the first spring days (all ants are indoors in winter): `cp -a /home/pi/farm-data /tmp/hunt && python3 main.py --persist --hunt caterpillar --data-dir /tmp/hunt` (also `grub`, `worm`). Watch: the body crawls, ants grab it, some are thrown off, one runs home for help, it dies and gets shorter as it is carried home. Are the size, the speed and the pace right?
- Files: `modules/antfarm/bigprey.py`, `bigprey_look.py`, `render.py`.

## Phase 16 block 4: device check

- After the first spring days (all ants are indoors in winter), on a copy of the farm: `cp -a /home/pi/farm-data /tmp/dig && python3 main.py --persist --beetle --data-dir /tmp/dig`. The beetle costs ants and brood: never use `--beetle` with `/home/pi/farm-data`. Watch: it walks up, digs, breaks into a room, nurses carry brood down, ants bite it, it backs out nose first and the ants pack the burrow. Are the size, the pace and the losses right? Is the dark body visible against the soil?

## Phase 15 block 1: device check

- After the first spring days (nobody goes out in winter), on a copy of the farm: `cp -a /home/pi/farm-data /tmp/flight && python3 main.py --persist --flight --data-dir /tmp/flight`. Watch: winged ants walk out, queens climb blades, beat their wings and take off, males fly in from the edges, pairs fly together, all leave. Are the size, the pace and the number right? Does the farm stay smooth?

## Phase 15 block 2: device check

- On a copy of the farm: `cp -a /home/pi/farm-data /tmp/winged && python3 main.py --persist --winged --data-dir /tmp/winged` (never `--winged` on `/home/pi/farm-data`). Zoom into the rooms: queens' larvae and cocoons are clearly bigger than workers', winged ants wait in the rooms, move now and then and are fed. Are they easy to spot?

## Phase 15 block 3: device check

- After the first spring days, on a copy of the farm: `cp -a /home/pi/farm-data /tmp/queens && python3 main.py --persist --flight --data-dir /tmp/queens` (never `--flight` on `/home/pi/farm-data`). Watch: up to two queens a flight glide down near the entrance, shed their wings on the grass and walk into a room each; nurses feed and tend them. Is the landing smooth, and do they look right in their rooms?

## Phase 15 block 4: device check

- On a copy of the farm only: `cp -a /home/pi/farm-data /tmp/laying && python3 main.py --persist --flight --data-dir /tmp/laying`. Watch: the returned queens lay in their own rooms with eggs, larvae and tenders around them; after the founding queen dies one takes over and the old body fades. Never `--flight` on `/home/pi/farm-data`.

## Phase 17 block 1: device check

- After the first spring days, on a copy of the farm: `cp -a /home/pi/farm-data /tmp/water && python3 main.py --persist --water --data-dir /tmp/water`. Watch: puddles in the dips and dew on the grass at once; foragers stop, show a drop at the mouth and go on. Do the puddles read as water on the real screen, and are the small dew drops visible? (Look A; others in `docs/design/phase-17-block-1.png`.)

## Phase 17 block 2: device check (flood)

- `cp -a /home/pi/farm-data /tmp/flood && python3 main.py --persist --flood --data-dir /tmp/flood`: the lowest room empties (brood carried up if it lies there) and water rises a row every 90 s. Judge the look on the real screen. The check flag also floods in winter.

## Phase 18 block 1: device check (old hollows)

- On a copy of the farm: `cp -a /home/pi/farm-data /tmp/hollow && python3 main.py --persist --hollow --data-dir /tmp/hollow`: a burrow appears beside a room, ten seconds later it is broken into and ants explore it.
- A new world: `python3 main.py --new-world --data-dir /tmp/hollow-new`: sealed hollows are dusty and darker than the nest. Judge the look on the real screen (look A; others in `docs/design/phase-18-block-1.png`).

## Phase 18 block 2: device check (earthworm)

- On a copy of the farm: `cp -a /home/pi/farm-data /tmp/worm && python3 main.py --persist --worm --data-dir /tmp/worm`. Watch: a worm comes up from below at once, breaks in from the side if a wall allows it and draws back; ants explore; after a minute the far part of its tunnel falls in. Judge the look and the pace on the real screen (look A; others in `docs/design/phase-18-block-2.png`). Note any stutter when it arrives.

## Phase 19 block 1: device check (crossing entrances)

- On the farm, after the next update, watch both entrances for a few minutes: wandering ants should climb down one wall, cross and climb up the other; none should stand still in a mouth.

## Phase 19 block 2: device check (real food)

- On the farm, after the next update: follow one ant with a find from the ground to the food room; the piece in its jaws should be the one it puts down. Within a day or so a second, much bigger food room should be dug. Judge the heap and the golden drops on the real screen. Honeypot ants come in the next block.

## Phase 19 block 3: device check (honeypot ants)

- On the farm, after the next update: once the second food room is there, a few ants hang from its ceiling with golden bellies. Follow one forager with honeydew and watch it fill one from beside the head; later an ant drinks from it. Is the size right on the real screen (look A, 11 px; B and C in `docs/design/phase-19-block-3.png`)?

## Event sign: device checks

- Is the board easy to read from where you usually stand, and not in the way?
- Tap it: the list opens, a second tap closes it, no food drops.
- When a spider or beetle comes: did the two hints help you to be there, and was the wait short enough?
