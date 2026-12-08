"""Interface every module implements. All methods default to no-ops."""


class Module:
    # Sim seconds between calls to save(); None means never. Only the runner calls save().
    save_interval = None

    def start(self):
        pass

    def update(self, dt):
        """Advance one tick; dt is sim seconds."""

    def draw(self, surface):
        """Draw onto the 800x480 screen surface.

        Return False to say the surface did not change since the last call, so
        the runner can skip the display flip. Any other return value (including
        None) means it changed.
        """

    def handle_touch(self, x, y):
        """Tap at screen pixels (called on release, for every tap gesture)."""

    def handle_gesture(self, kind, *args):
        """A gesture from the runner, in screen pixels. kind and args:
        "tap" x, y; "double_tap" x, y; "drag" dx, dy; "pinch" factor, cx, cy (pinch mode
        only); "release" (no args) when a press that dragged or pinched ends."""

    def stats(self):
        return {}

    def save(self):
        """Write the module's state to its save file. Called by the runner every
        save_interval sim seconds and on a clean exit."""

    def stop(self):
        pass
