from runner.loop import Clock


def run(clock, seconds, fps=10):
    return sum(clock.ticks_due(1.0 / fps) for _ in range(int(seconds * fps)))


def test_speed_one():
    assert run(Clock(tps=10, speed=1), 1) == 10


def test_speed_hundred():
    assert run(Clock(tps=10, speed=100), 1) == 1000


def test_cap():
    c = Clock(tps=10, speed=1000, max_ticks_per_frame=50)
    assert c.ticks_due(1.0) == 50
    assert c.acc == 0.0


def test_remainder_carried():
    c = Clock(tps=10, speed=1)
    assert c.ticks_due(0.15) == 1
    assert c.ticks_due(0.05) == 1
