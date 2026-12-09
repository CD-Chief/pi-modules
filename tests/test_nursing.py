import pytest

from modules.antfarm import config as C

from test_opening import fast, opened_colony


@pytest.mark.parametrize("seed", [1, 2])
def test_open_colony_raises_full_size_workers(monkeypatch, seed):
    fast(monkeypatch)
    monkeypatch.setattr(C, "OPEN_AGE_D", 1.0)
    w, col = opened_colony(seed)
    col.food = 0.5
    q = col.queen
    laid0, born0 = q.laid, col.born
    pupated = False
    for _ in range(int(60 * C.LIFE_DAY_S / 0.5)):
        col.food = max(col.food, 1.0)      # stand-in for foragers: keep food and intake up
        col.food_in_d = 1.0
        col.update(0.5)
        assert 0 <= col.food <= C.FOOD_MAX
        if any(b["stage"] == "pupa" and not b.get("small", True) for b in col.brood):
            pupated = True
    assert q.laid > laid0
    assert pupated
    big = [a for a in col.workers if not a.small]
    assert col.born > born0 and big
    assert all(a.role in ("idle", "nurse", "dig", "forage", "clean") for a in col.workers), \
        {a.role for a in col.workers}
