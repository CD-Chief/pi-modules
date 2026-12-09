#!/bin/sh
# Run by the desktop autostart entry: hand the session's display to systemd, start the farm.
systemctl --user import-environment WAYLAND_DISPLAY XDG_RUNTIME_DIR
systemctl --user start antfarm.service
