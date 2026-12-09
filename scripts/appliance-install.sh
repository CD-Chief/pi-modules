#!/bin/bash
# Install the farm as a systemd user service started from the desktop autostart.
# Env: CODE_DIR, DATA_DIR, SETTINGS; NO_SYSTEMCTL=1 skips systemctl. Starts nothing.
set -eu
CODE_DIR="${CODE_DIR:-/home/pi/farm-live}"
DATA_DIR="${DATA_DIR:-/home/pi/farm-data}"
SETTINGS="${SETTINGS:-/home/pi/modules/settings.local.json}"
DEPLOY="$(cd "$(dirname "$0")/.." && pwd)/deploy"

if [ ! -f "$CODE_DIR/main.py" ]; then
    echo "appliance-install: no main.py in $CODE_DIR" >&2
    exit 1
fi

UNIT_DIR="$HOME/.config/systemd/user"
LAUNCH_DIR="$HOME/.local/share/antfarm"
AUTO_DIR="$HOME/.config/autostart"
LAUNCHER="$LAUNCH_DIR/session-start.sh"
mkdir -p "$UNIT_DIR" "$LAUNCH_DIR" "$AUTO_DIR"

sed -e "s|@CODE_DIR@|$CODE_DIR|g" -e "s|@DATA_DIR@|$DATA_DIR|g" -e "s|@SETTINGS@|$SETTINGS|g" \
    "$DEPLOY/antfarm.service" > "$UNIT_DIR/antfarm.service"
cp "$DEPLOY/session-start.sh" "$LAUNCHER"
chmod 755 "$LAUNCHER"
sed -e "s|@LAUNCHER@|$LAUNCHER|g" "$DEPLOY/antfarm.desktop" > "$AUTO_DIR/antfarm.desktop"

if [ "${NO_SYSTEMCTL:-0}" != "1" ]; then
    systemctl --user daemon-reload
fi
echo "Installed. Start now with: systemctl --user start antfarm"
