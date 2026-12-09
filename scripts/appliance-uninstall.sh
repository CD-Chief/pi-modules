#!/bin/bash
# Remove the farm's user service, launcher and autostart entry. NO_SYSTEMCTL=1 skips systemctl.
set -eu
if [ "${NO_SYSTEMCTL:-0}" != "1" ]; then
    systemctl --user stop antfarm.service || true
fi
rm -f "$HOME/.config/systemd/user/antfarm.service" \
      "$HOME/.local/share/antfarm/session-start.sh" \
      "$HOME/.config/autostart/antfarm.desktop"
if [ "${NO_SYSTEMCTL:-0}" != "1" ]; then
    systemctl --user daemon-reload
fi
echo "Removed."
