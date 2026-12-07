"""Interface every module implements. All methods default to no-ops."""


class Module:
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
        """Tap at screen pixels."""

    def stats(self):
        return {}

    def stop(self):
        pass
