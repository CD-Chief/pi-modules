"""Interface every module implements. All methods default to no-ops."""


class Module:
    def start(self):
        pass

    def update(self, dt):
        """Advance one tick; dt is sim seconds."""

    def draw(self, surface):
        """Draw onto the 800x480 screen surface."""

    def handle_touch(self, x, y):
        """Tap at screen pixels."""

    def stats(self):
        return {}

    def stop(self):
        pass
