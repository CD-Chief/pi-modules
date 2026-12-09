# Phase 7 block 4: real local weather from Open-Meteo, simulated when offline

Phase 7 (weather) in four blocks:
- Block 1 (done, reviewed): simulated weather in the sky, rain drops, wet soil, `--weather`.
- Block 2 (done, reviewed): ants shelter in rain, storm plug, weather events for the director.
- Block 3 (done, reviewed): rain washes the spoil mound, the phase 3 wear removed.
- Block 4 (this plan): the weather follows the real local weather (Open-Meteo, no key, rounded coordinates), mapped onto the same four states; when the network is gone it falls back to the simulated weather of block 1. Last block of phase 7.

## Why

- Goal: roadmap phase 7 "Follows the real local weather (free Open-Meteo forecast, no key, rounded coordinates from the local settings), loosely ... Falls back to simulated weather when offline", and its Done when "the sky roughly matches the weather outside ... pulling the network cable switches to simulated weather without errors" (owner, decisions 2026-12-07).
- Evidence: `Weather.targets(when)` already returns `(state, strength, cover, gloom, rain, wind)` from the simulated day plan; the sky, the colony (`set_weather`), the wash and the director all read only the `Weather` object. So a live source only has to supply state and strength (plus a coming-rain time for the cloud build-up); nothing downstream changes. `SkyClock.live` already says when the sky runs on the real clock. No network code exists yet; stdlib `urllib.request` and `threading` are enough (no new dependency).
- Alternative: fetch in the frame loop with a short timeout. A DNS stall or a dead route can block for seconds and freeze the display; a daemon thread that only writes one finished sample is safer and costs nothing between fetches.
- Risk: a network or parsing fault must never reach the frame loop. Every fetch error is caught in the thread and counted; the main thread only reads an immutable sample. Determinism: tests, headless `--ticks` runs, the CI soak and screenshots never use the network (live only on the real-clock live app). Privacy: coordinates are rounded to one decimal (about 11 km) before they leave the Pi and are never logged.
- How we will know: unit tests with a fake opener (good reply, timeout, HTTP error, bad JSON, missing keys), the WMO mapping table, stale fallback after `LIVE_STALE_S`, thread start and stop; a device check with the cable pulled.

## Goal

On the live farm the weather state follows the real weather outside within about 15 minutes; with no network it carries on with the simulated weather, and switches back when the network returns.

## Done when

- `runner/openmeteo.py` builds the request URL from coordinates rounded to 1 decimal, parses the reply into a `Sample`, and runs a daemon `Fetcher` thread that fetches every `FETCH_S` (900 s) after a success and `RETRY_S` (300 s) after a failure, with a 10 s timeout. It never raises into the caller; `stop()` ends it within a second.
- `Weather` takes an optional `live` source. When its latest sample is younger than `LIVE_STALE_S` (2400 s) by the sky clock, targets come from the sample (state and strength by the mapping below, look from `WEATHER_LOOK`, rain and wind by the existing formulas, cloud build-up before forecast rain) and `src` is `"live"`; otherwise targets come from the simulated day plan and `src` is `"sim"`. Easing is unchanged, so a switch eases over `WEATHER_EASE_S`.
- Live is used only when: `--weather` not given, the sky clock is live (no `--at`, speed 1), not a headless `--ticks` or `--screenshot` run, a location is set and is not the `0.0, 0.0` placeholder, and settings `weather.live` is not `false`. `--weather sim` forces the simulated weather on the live farm.
- Stats gain `wx_ok`, `wx_fail` (fetch counts) and `wx_age` (seconds since the last good sample, -1 with none). `weather_src` may be `"live"`.
- The `farm` log gets one line when the source changes (`weather live`, `weather offline (<ErrorName>)`), never per failure and never with coordinates or the URL.
- Light checks pass (pyflakes, py_compile, the named tests). No test touches the network.

## Steps

1. Open-Meteo client: `runner/openmeteo.py`, `tests/test_openmeteo.py`. One commit.
   - `round_coord(v)`: `round(v, 1)`. `url(lat, lon)`: `https://api.open-meteo.com/v1/forecast?latitude=<r>&longitude=<r>&current=weather_code,cloud_cover,precipitation,wind_speed_10m,wind_gusts_10m&hourly=weather_code,precipitation&forecast_hours=3&timeformat=unixtime&wind_speed_unit=kmh`.
   - `Sample` (a `namedtuple`): `t` (unix time the sample was taken, from the reply's `current.time`), `code` (int), `cloud` (0..100), `precip` (mm), `wind` (km/h), `gust` (km/h), `rain_at` (unix time of the first coming hour whose code is a rain code, or `None`). `parse(data)` returns a `Sample` or raises `ValueError` on any missing or wrong-typed key (`None` values count as missing, except `rain_at`).
   - `RAIN_CODES = {51..57 drizzle, 61..67 rain, 80..82 showers, 95, 96, 99 thunder}` as a frozenset, listed in full.
   - `Fetcher(lat, lon, opener=None, wall=time.time, fetch_s=900, retry_s=300, timeout=10)`: `opener(url, timeout)` returns bytes; the default wraps `urllib.request.urlopen` with a `User-Agent` of `pi-modules` and reads at most 64 KB. `fetch_once()` does one fetch and parse, stores `self.sample`, bumps `ok` or `fail`, sets `self.error` to the exception class name (or `None`), and returns True or False; it catches `Exception` (URLError, socket timeout, HTTP errors, JSON and `ValueError`). `start()` launches a daemon thread (`name="openmeteo"`) that runs `fetch_once` at once, then waits `fetch_s` or `retry_s` on a `threading.Event`; `stop()` sets the event and joins for 1 s. `latest()` returns the last good `Sample` or `None`. Reads and writes of `sample`, `ok`, `fail`, `error` are single attribute assignments (no lock needed); the sample is immutable.
   - Tests (fake opener, no network, no real waits): URL rounds 51.4789 to 51.5 and -0.0123 to -0.0 or 0.0 (either, as Python rounds), and holds no more digits; parse of a recorded-shape reply (write a small dict in the test); `rain_at` picks the first rain hour and is `None` with none; missing `current`, a `None` value and a string code each raise `ValueError`; `fetch_once` with a raising opener (URLError, `TimeoutError`, `OSError`) and with bad bytes counts `fail`, keeps the earlier sample, names the error; thread: `start()` then a fake opener that sets an Event, `stop()` returns within 2 s and the thread is not alive; with `fetch_s=0.01` it fetches more than once.
   - Check: `python3 -m pytest -q tests/test_openmeteo.py`, `python3 -m pyflakes runner/openmeteo.py tests/test_openmeteo.py`.

2. Mapping and live targets: `modules/antfarm/weather.py`, `modules/antfarm/config.py`, `tests/test_weather.py`. One commit.
   - Config: `LIVE_STALE_S = 2400.0`; `LIVE_CLOUDY_PCT = 60`; `LIVE_WIND_KMH = 30.0`, `LIVE_GUST_KMH = 45.0`; `LIVE_THUNDER = (95, 96, 99)`; `LIVE_DRIZZLE = (51, 53, 55, 56, 57)`.
   - `live_state(sample)` returns `(state, strength)`:
     - code in `RAIN_CODES` (import from `runner.openmeteo`): rain; thunder strength 1.0; drizzle `0.3`; else `clamp(0.3 + precip / 4, 0.3, 1.0)`.
     - else wind if `wind >= LIVE_WIND_KMH` or `gust >= LIVE_GUST_KMH`: strength `clamp(max((wind - 20) / 30, (gust - 30) / 40), 0.5, 1.0)`.
     - else cloudy if code in 2, 3, 45, 48, 71 to 77, 85, 86 (snow shows as cloudy) or `cloud >= LIVE_CLOUDY_PCT`; else clear. Strength 0.
     - Rounded to 2 places, like the day plan.
   - `Weather(seed, fixed=None, live=None)`. `targets(when)`: if not fixed and `live` and `live.latest()` is a sample with `0 <= when.timestamp() - sample.t < LIVE_STALE_S` (a sample from the future by under 900 s also counts, clock skew), use `live_state`; the pre-rain build-up uses `sample.rain_at` as the start in place of the next segment (same `PRE_RAIN_S` formula, only when the state is cloudy); set `self.src = "live"`. Otherwise the existing simulated path, `self.src = "sim"` (or `"fixed"`). Factor the look, rain, wind and build-up lines into one helper both paths use, so the formulas stay in one place.
   - `stats()` adds `wx_ok`, `wx_fail` (from `live.ok`, `live.fail`, else 0) and `wx_age` (whole seconds since `sample.t` at the last update, -1 with no sample or no live source).
   - Tests (a fake live object with `latest()`, `ok`, `fail`): the mapping table (clear 0 with cloud 20, cloudy by code 3, cloudy by cloud 70, fog 45, snow 73 cloudy, drizzle 53 at 0.3, rain 63 with precip 2 at 0.8, heavy precip capped at 1.0, thunder 95 at 1.0 so block 2's storm plug fires, wind 35 km/h, gust 50 km/h, rain beats wind); live sample used and `src` live; a sample 2401 s old falls back to the day plan and `src` sim, and back to live when a fresh sample arrives, values easing (no jump); fixed wins over live; build-up from `rain_at`; stats keys; old tests unchanged.
   - Check: `python3 -m pytest -q tests/test_weather.py tests/test_sky.py`, pyflakes on both files.

3. Wiring: `main.py`, `runner/settings.py`, `settings.example.json`, `modules/antfarm/__init__.py`, `tests/test_modules.py` (or a new `tests/test_live_weather.py`), `tests/test_settings.py`. One commit.
   - `main.py`: `--weather` choices gain `"sim"` (help: "hold this weather, or sim to skip the live weather"); `settings["weather_fixed"]` is `None` for `"sim"`; `settings["weather_live"]` is True only when `args.weather is None`, `args.ticks is None`, `not args.screenshot`, `args.at is None`, `args.sky_speed == 1.0` and `settings["weather"]["live"]` is true.
   - `runner/settings.py`: `DEFAULTS["weather"] = {"live": True}`; `_check` makes a non-dict `weather` the default and a non-bool `live` True (one stderr line, as for touch). `settings.example.json` gains `"weather": {"live": true}`.
   - `AntFarm.start()`: when `settings.get("weather_live")`, the location is set and not `(0.0, 0.0)`, and the sky clock is live, build `openmeteo.Fetcher(lat, lon)` once (kept across new worlds like the `Weather` object) and `start()` it, and pass it as `live`. A factory hook `settings.get("live_factory")` (tests only, not in any settings file) replaces `Fetcher` so tests inject a fake. New `AntFarm.stop()` stops the fetcher (the runner already calls `module.stop()` in its `finally`).
   - Source-change log: in `_feed_weather`, when `weather.src` differs from the last seen value and a live source exists, `logging.getLogger("farm").info("weather live")` or `info("weather offline (%s)", fetcher.error or "stale")`. Nothing else logs.
   - Tests: settings defaults and bad values; `start()` with a fake factory and a location builds and starts it, and `stop()` stops it; no fetcher with no location, the placeholder location, `weather_live` False, or a non-live clock (`sky_at` set); stats carry `wx_ok`, `wx_fail`, `wx_age`; the log gets one line per source change and none for repeats (use `caplog` with the `farm` logger); `main.parse_args(["--weather", "sim"])` accepted.
   - Check: `python3 -m pytest -q tests/test_settings.py tests/test_modules.py tests/test_weather.py tests/test_openmeteo.py tests/test_telemetry.py` (plus the new test file if made), pyflakes on the changed files, `python3 -m py_compile main.py`.

4. Docs: `docs/owner-todo.md`, `docs/decisions.md`, `docs/status.md`, `README.md` (settings section, if it lists settings). One commit.
   - Owner to-do "Phase 7 block 4: live weather on the device": set the real `location` in `settings.local.json` if still the placeholder; restart the farm; after 1 minute `tail -n 1 data/antfarm/stats.jsonl` shows `"weather_src": "live"` and `wx_ok` at least 1, and the state roughly matches the window; pull the network cable (or `nmcli radio wifi off` if on Wi-Fi, owner runs it), wait 45 minutes, see `"weather_src": "sim"`, no traceback in `data/farm.log`, one `weather offline` line; plug back in, within 5 minutes `live` again. Turning live off: `"weather": {"live": false}`.
   - Decisions rows (provisional, overnight): Open-Meteo fields and mapping thresholds; fetch 15 min, retry 5 min, timeout 10 s, stale 40 min; coordinates to 1 decimal; live only on the real-clock live app; `--weather sim`.
   - Screenshots: none (no new look; live and simulated draw the same states).
   - Check: none beyond a reread.

## Data model

- `runner/openmeteo.py` `Sample(t, code, cloud, precip, wind, gust, rain_at)`; not saved.
- Settings (additive): `weather: {"live": bool}`, default true. Module settings keys (from `main.py` only): `weather_live` (bool), `live_factory` (tests only).
- Stats records gain `wx_ok`, `wx_fail` (ints), `wx_age` (int s, -1 with none); `weather_src` may be `"live"`. Additive.
- Save file: no change.

## Effects on other areas

- Runner: `main.py` flag and gating; `runner/settings.py` default; `module.stop()` is already called. The runner still knows nothing about ants; `openmeteo.py` is generic and lives beside `sun.py`.
- Autostart and the systemd service: the service starts before the network may be up; the first fetch fails, the weather is simulated, and the retry 5 minutes later goes live. No `network-online.target` dependency is added.
- CPU and memory: one small HTTPS request every 15 minutes in a sleeping thread; the reply is under 2 KB. `MemoryMax=400M` unaffected. The health tool's object count should not move (one sample object replaced each fetch).
- CI: the soak and the full suite run headless with `--ticks`, so live is off; no network in tests.
- Colony, sky, director, wash: unchanged; they read the same `Weather` values. A real shower on the live farm now drives shelter, plug and wash for real.

## Skills and rules the builder must load and keep

- `.claude/skills/build/SKILL.md` (the build step).
- CLAUDE.md: work on `dev`; light checks only; no em dashes; no attribution in commits; secrets and personal data never logged or committed (the location stays in git-ignored `settings.local.json`; never print, log or put coordinates in a test fixture taken from it).
- No new dependency: stdlib `urllib`, `json`, `threading` only.
- No test opens a socket: every test that builds a `Fetcher` passes a fake opener; `AntFarm` tests use `live_factory`.

## Out of scope

- Phase 8 (threats, alarm, defence).
- A snow or fog look (snow and fog show as cloudy).
- Using the hourly forecast to stay live while offline.
- A visible "live" badge on screen.

## Left out on purpose

- Forecast while offline: the roadmap asks for the simulated fallback; a cached forecast would hide the switch the Done when checks.
- Cloud cover percent driving the cloud count directly: the states already set the look, and a direct value would rebuild clouds on every fetch.
- `network-online.target` in the service: the retry covers a late network, and the farm must start without one.
- A lock around the sample: one attribute assignment of an immutable tuple is atomic under the GIL.
- Exact coordinates: one decimal is enough for weather and keeps the location vague.

## Decisions

- Live weather numbers: fetch every 15 min, retry 5 min after a failure, 10 s timeout, stale (back to simulated) after 40 min without a good sample. Provisional (overnight).
- Mapping: WMO rain codes give rain (drizzle 0.3, thunder 1.0, else 0.3 + mm/4 capped at 1.0); wind from 30 km/h mean or 45 km/h gusts; cloudy from cloud cover 60 percent or cloudy, fog and snow codes. Provisional (overnight).
- Coordinates rounded to 1 decimal before the request; never logged. Provisional (overnight).
- Live only on the real-clock live app; `--weather sim` and `weather.live: false` turn it off. Provisional (overnight).
- No design demo: no new look. Last block of phase 7; next is phase 8 (the majors question is asked at its planning).

## Next steps

Review round 1: no blocking findings. Phase 7 is done on `dev`. Next: phase 8.

```
/clear
```
```
/model opus
```
```
/plan-next phase 8
```
```
pwsh scripts/run-block.ps1 -Phase "phase 8" -MaxBlocks 1 -OpusEffort medium
```
```
mkdir -p .run-block; setsid nohup pwsh scripts/run-block.ps1 -Phase "phase 8" -MaxBlocks 1 -NoQuestions -OpusEffort medium > .run-block/phase-8.log 2>&1 &
```
