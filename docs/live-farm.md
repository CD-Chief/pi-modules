# The live farm on the Pi

How the farm on the screen runs, saves and gets updated. Phase 6 (appliance) replaces the manual start with a systemd user service: autostart and crash restarts.

## Where it runs

- Code: `/home/pi/farm-live`, a git worktree of `/home/pi/modules` checked out at a fixed commit (detached), so work on `dev` never changes the running farm.
- Data: `/home/pi/farm-data/antfarm/` (`save.json`, `save.prev.json`, `stats.jsonl`). The app log is `/home/pi/farm-data/farm.log` (start, stop and crash lines, 1 MB plus 2 older files, kept across reboots). Under the service, stdout goes to the journal, which is lost on reboot (volatile).
- Settings: `/home/pi/modules/settings.local.json` (location, and `"touch": {"gestures": "pinch"}` since 2026-12-09).
- Touch: labwc passes real touch to apps only with `mouseEmulation="no"` on the screen's `<touch>` line in `~/.config/labwc/rc.xml` (set 2026-12-09; backup `rc.xml.bak-2026-12-09`; reload with `kill -HUP $(pgrep -x labwc)`). With `"yes"` (the Raspberry Pi OS default) every touch arrives as a mouse and pinch cannot work: the touch probe showed 0 finger events before and 2 fingers, `pinch: yes` after.
- Until the service is installed: started by hand, detached, nothing restarts it. With the service: started by the desktop autostart after login, restarted 10 s after any exit or crash, memory capped at 400 MB.

| Date | Commit | Build |
| --- | --- | --- |
| 2026-12-07 | ee77a09 | phase 3 block 4 |
| 2026-12-08 | 152a423 | phase 3 block 6 (reviewed); the colony resumed (34 ants, queen life 547 days) |
| 2026-12-09 | ac0e178 | `main` after phases 3 to 7 (lifecycle and soak passed); the colony resumed (58 workers, queen day 172); backup `/home/pi/farm-data.backup-2026-12-09` |
| 2026-12-09 | ac0e178 | same build; save tidied by hand (owner): 449 spoil cells above the original ground removed, 61 refuse pieces and the shed wings removed, 5 ants set down onto the ground; resumed with 62 workers; backup `/home/pi/farm-data.backup-2026-12-09-tidy` |
| 2026-12-09 | 729a826 | `dev`: phase 8 blocks 1 and 2, fix 1 (reviewed), plus the evening backlight (CI passed, not reviewed); save migrated to 1200x360, so ac0e178 cannot read it; resumed with 69 ants; backlight 160 after sunset; backup `/home/pi/farm-data.backup-2026-12-09-phase8` (400x240 save) |
| 2026-12-09 | 1dd923d | `ROOM_ANT` 10 (CI passed, not reviewed); resumed with 70 ants; backup `/home/pi/farm-data.backup-2026-12-09-roomant` |
| 2026-12-09 | 3ed613c | phase 8 fix 2 (reviewed): ants settle on a quiet floor cell instead of resting at the doorway; resumed with 69 ants; backup `/home/pi/farm-data.backup-2026-12-09-fix2` |
| 2026-12-09 | 0c0c357 | phase 8 fix 3 (reviewed): food over the whole surface, forage range grows with the colony (140 at resume); resumed with 74 ants; backup `/home/pi/farm-data.backup-2026-12-09-fix3` |
| 2026-12-09 | f59c550 | phase 8 fix 4 (reviewed; CI failed only `test_every_field_is_classified`, `prev_n` not classified for migration, no runtime effect): ants keep the floor pose on low mound steps, the mound relaxes; resumed with 73 ants; backup `/home/pi/farm-data.backup-2026-12-09-fix4` |
| 2026-12-10 | 21a343f | phase 8 fix 5 (reviewed, CI passed), merged into `main` as 8ab46ef: foragers draw a reach per trip, scouts, a side per forager, searchers leave the shaft, rain washes trails; resumed with 70 ants; first 5 min: 45 above ground (19 left, 26 right), 0 searchers in the shaft, tick 6.1 ms and CPU 20 percent (fix 4: 3.6 ms, 14 percent), watch `m_nav_ms`; backup `/home/pi/farm-data.backup-2026-12-10-fix5` |
| 2026-12-11 | f058b03 | `dev`: phase 9 block 1 (food sharing) and fix 1 (foragers roam the whole surface, base forage level), both reviewed, CI passed; resumed with 59 ants (15 above ground); backup `/home/pi/farm-data.backup-2026-12-11-fix1` |
| 2026-12-11 | f058b03 | same build, new world on the owner's request (`--new-world`, 21:01); the old colony (72 ants, queen day 408) is in `/home/pi/farm-data.backup-2026-12-11-before-new` (`antfarm/save.final.json` is its last save) |
| 2026-12-25 | 051d1fd | `dev`: phase 11 block 9 (natural exits dug as climbs, reviewed, CI passed); resumed with 7 ants, traits kept (saved); backup `/home/pi/farm-data.backup-2026-12-25-exits` |
| 2026-12-26 | fa21248 | `dev`: phase 13 (the director follows one ant with a turf clod caption and a cream outline; reviewed, CI passed); resumed with 6 ants, traits kept (saved); backup `/home/pi/farm-data.backup-2026-12-26-follow` |
| 2026-12-26 | 4bd470b | `dev`: phase 14 (seasons on the colony clock, winter behaviour, season looks; reviewed, CI passed); resumed with 17 ants in autumn day 38 of year 1 (first winter about 12 real hours later), traits kept; backup `/home/pi/farm-data.backup-2026-12-26-seasons` |
| 2026-12-11 | 8939346 | phase 9 fix 2 (reviewed, CI passed): scouts roam far; resumed the new world (queen digging, day 0.3); backup `/home/pi/farm-data.backup-2026-12-11-fix2` |
| 2026-12-20 | 8939346 | restarted by hand after the Pi was unplugged from 2026-12-12 03:17 (the save of 03:15 loaded; colony day 26, queen sealed; zero bytes trimmed from the end of `stats.jsonl`); backup `/home/pi/farm-data.backup-2026-12-20-unplug` |
| 2026-12-20 | 8939346 | service installed (owner): hand-started farm stopped, `bash /home/pi/farm-live/scripts/appliance-install.sh`, started through the session launcher; from now on update with `systemctl --user stop antfarm` / `start antfarm`; backup `/home/pi/farm-data.backup-2026-12-20-service` |
| 2026-12-23 | a302f22 | phases 9 to 11 (reviewed, merged into `main` as 8a6e9bf): food sharing, nest digging, shrubs, aphids, creatures, wind; resumed with 62 ants; backup `/home/pi/farm-data.backup-2026-12-23-phase11` |
| 2026-12-23 | 7827acc | a302f22 plus shrubs drawn in front of the grass (owner); resumed with 64 ants; backup `/home/pi/farm-data.backup-2026-12-23-shrubs` |
| 2026-12-23 | ca4570d | `dev`: phase 11 blocks 6 to 8 (reviewed, CI and lifecycle passed): world traits rolled on load (`exit_at` [49, 65], `pantry_base` 4, `grow_exp` 4.99, `lay_pace` 0.93), low brood heaps and varied cocoons; resumed with 65 ants (the oldest worker died of age a minute later); backup `/home/pi/farm-data.backup-2026-12-23-traits` |
| 2026-12-23 | 4341064 | `dev`: phase 12 (small animations, blocks 1 to 3 reviewed, CI passed): worker idle, cleaning, resting and grooming; queen laying and cleaning, tenders, callows coming out with a camera cut; walking legs and idle moves for the creatures, aphids shifting; resumed with 59 ants, traits kept (saved); first minutes CPU 20 percent, draw 4.7 ms; backup `/home/pi/farm-data.backup-2026-12-23-anim` |
| 2026-12-25 | 4341064 | same build, new world on the owner's request: seed 155040182, grown headless to its first worker (queen sealed, 1 worker, 3 eggs, 1 larva, 5 pupae), traits `exit_at` [58, 78, 88], `climb_p` 0.023; the old colony (96 workers; its exit knot, see roadmap phase 11 block 9) is in `/home/pi/farm-data.backup-2026-12-25-before-new` (`antfarm/save.final.json` is its last save) |
| 2026-12-31 | 3e53cba | `main` after phases 14 fix 1 to 18 block 1 (reviewed, CI and soak passed on 2dbea7c): clumping fix, entrances, threats, winged ants and more queens, water, old hollows; resumed with 66 ants and 25 pupae in spring day 7 of year 3, traits kept; first minute CPU 26 percent; backup `/home/pi/farm-data.backup-2026-12-31-phase18` |
| 2026-12-31 | 9669349 | `dev`: phase 18 block 2 (earthworm, new worlds) and phase 19 block 1 (ants cross the entrances), reviewed, CI and soak passed, 99 and 100 percent crossed on a farm copy; resumed with 79 ants and 9 eggs, spring day 20 of year 3; backup `/home/pi/farm-data.backup-2026-12-31-crossing` |
| 2027-01-02 | 3ae471d | `dev`: faster simulation and ants, phase 19 block 2 (real food), the lost nurses fix and the event sign, all reviewed, CI passed; updated from the PC over SSH; resumed with 38 workers and 12 winged ants, queen dead since 2027-01-01, summer day 69 of year 3 (flight due by daylight); food 3.0 became 11 pieces and honeydew; medians over the first 5 minutes against the hour before: tick 5.84 to 2.42 ms, draw 5.39 to 6.37 ms, CPU 21.9 to 21.3 percent, memory 217 to 194 MB; backup `/home/pi/farm-data.backup-2027-01-02-sign` |

## Install the service

1. Stop the hand-started farm (it saves on SIGTERM): `pkill -f "^python3 main.py --settings"` (the `^` keeps pkill from matching the shell that runs it)
2. Install (renders the unit, launcher and autostart entry; starts nothing): `bash /home/pi/modules/scripts/appliance-install.sh`
3. Start it: `systemctl --user start antfarm`
4. Remove it again: `bash /home/pi/modules/scripts/appliance-uninstall.sh`

Defaults: `CODE_DIR=/home/pi/farm-live`, `DATA_DIR=/home/pi/farm-data`, `SETTINGS=/home/pi/modules/settings.local.json` (override in the environment).

## Stop, start, logs (service)

- Stop and keep it stopped: `systemctl --user stop antfarm`. Esc quits the farm, but the service starts it again after 10 s.
- Start: `systemctl --user start antfarm`; state: `systemctl --user status antfarm`.
- Logs: `tail /home/pi/farm-data/farm.log` (kept) and `journalctl --user -u antfarm` (this boot only).
- Memory cap: `MemoryMax=400M`; past it the farm is killed and restarted.

## Update it

1. Back up the data: `cp -a /home/pi/farm-data /home/pi/farm-data.backup-$(date +%F)`
2. Stop it cleanly (it saves on SIGTERM): `systemctl --user stop antfarm` (hand-started: `pkill -f "^python3 main.py --settings"`)
3. Check out the new commit: `cd /home/pi/farm-live && git checkout -q --detach COMMIT`
4. Start it: `systemctl --user start antfarm`. Hand-started, without the service:

```
cd /home/pi/farm-live && WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=/run/user/1000 SDL_VIDEODRIVER=wayland setsid nohup python3 main.py --settings /home/pi/modules/settings.local.json --data-dir /home/pi/farm-data > /home/pi/farm-data/live.log 2>&1 < /dev/null &
```

5. Check that it resumed: the newest line of `stats.jsonl` shows the same `m_ants` as before, not 1.

Use a reviewed commit, not one in the middle of a block. Newer code loads older saves (every saved field is additive and read with a default; tests load block 4, 5 and 6 saves).

## How it saves

- Every 300 sim seconds (5 minutes at speed 1) and once more on a clean stop (Esc or SIGTERM).
- `runner/savefile.py` writes `save.json.tmp`, forces it to disk, moves the old save to `save.prev.json`, then renames the new file into place. A power cut mid-write never leaves a half-written save; at most 5 minutes are lost.
- On start it loads `save.json`; if that fails it is renamed `save.bad.json` and `save.prev.json` is tried; if both fail, a new world starts. `--new-world` starts fresh on purpose.
- `stats.jsonl` rotates at 5 MB and keeps 3 older files (about 20 MB at most).
- The camera (zoom and view) is not saved; a restart starts on auto.
- A colony that ends writes one line to `colonies.jsonl` (the last 100 are kept) and a new world starts after the end card.

## Memory on the Pi (2 GB)

- The farm itself uses about 40 to 130 MB. VS Code's server (about 750 MB), each Claude session (200 to 260 MB) and an unattended `run-block.ps1` (about 160 MB) are the big users.
- zram swap (about 900 MB) plus a 512 MB swap file; earlyoom kills Chromium first.
- Ollama is stopped and disabled at boot (2026-12-08). Start it by hand when needed: `sudo systemctl start ollama`.
- Before opening Chromium demos: `free -m`, one demo at a time, `pkill -x chromium` after.

## Health

- `python3 tools/health.py /home/pi/farm-data --since <ISO time>` judges a multi-day run: memory slope and peak, objects slope, CPU, frame rate, gaps in `stats.jsonl`, crashes and unclean starts in `farm.log`. Exit 0 pass, 1 fail, 2 no stats or under 3 days.
- The memory footprint is `rss_mb + swap_mb`: RSS alone falls when the Pi swaps the farm out, which can hide a leak or fake a drop.
- Limits are the constants at the top of `tools/health.py`.
