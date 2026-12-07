"""Fixed timestep clock."""


class Clock:
    def __init__(self, tps=10, speed=1.0, max_ticks_per_frame=5000):
        self.tps = tps
        self.speed = speed
        self.max_ticks_per_frame = max_ticks_per_frame
        self.acc = 0.0

    def ticks_due(self, real_dt):
        self.acc += real_dt * self.speed
        step = 1.0 / self.tps
        n = int(self.acc / step + 1e-9)
        if n > self.max_ticks_per_frame:
            n = self.max_ticks_per_frame
            self.acc = 0.0
            return n
        self.acc -= n * step
        if self.acc < 0:
            self.acc = 0.0
        return n
