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
```

From a desktop session on the Pi, fullscreen needs:
`WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=/run/user/1000 SDL_VIDEODRIVER=wayland python3 main.py`.
Escape or closing the window exits. Other options: `--module`, `--tps`, `--fps`, `--ticks`, `--settings`, `--data-dir`.

## Settings

Local settings live in `settings.local.json` (git-ignored). Copy `settings.example.json` and
fill in your location. Missing file means defaults.

## Tuning data

Every run appends one JSON line per stats interval to `<data_dir>/<module>/stats.jsonl`
(rotated at 5 MB, 3 old files kept). Module keys are prefixed `m_`.

## Checks

```
python3 -m pytest -q tests
python3 -m pyflakes main.py runner modules tests tools
```
