from modules.antfarm import config as C

from test_opening import fast, opened_colony


def foragers(monkeypatch, seed=1):
    fast(monkeypatch)
    w, col = opened_colony(seed)
    # Long runs at 20 s days: no deaths of age, or the finds stop.
    monkeypatch.setattr(C, "WORKER_LIFE_D", (1e6, 1e6))
    col.food = 0.0
    col.finds = 0
    for a in col.workers:
        a.role, a.role_t, a.task, a.carrying = "forage", 1e9, "", None
        a.life_d = 1e6
    return w, col


def run(w, col, seconds, log):
    cx = (col.nest.x0 + col.nest.x1) // 2
    held = {id(a): a.carrying for a in col.workers}
    for _ in range(int(seconds / 0.5)):
        col.update(0.5)
        assert 0 <= col.food <= C.FOOD_MAX
        for a in col.workers:
            assert abs(a.x - cx) <= C.FORAGE_RANGE + 6
            # Food finds only: new workers may clean and carry refuse inside.
            if a.carrying in ("crop", "prey") and held.get(id(a)) is None:
                assert a.y < w.surface[a.x]
                log.append(a.carrying)
            held[id(a)] = a.carrying


def test_foragers_bring_food(monkeypatch):
    w, col = foragers(monkeypatch)
    log = []
    run(w, col, 600, log)
    # Food rises (new workers may nurse and spend some of it; starved larvae give some back).
    assert col.finds > 0 and 0 < col.food <= col.finds * C.FOOD_LOAD + col.food_back + 1e-9
    assert len(log) >= col.finds


def test_supply_caps_finds(monkeypatch):
    monkeypatch.setattr(C, "FINDS_PER_DAY", 2)
    w, col = foragers(monkeypatch)
    col.supply = 0.0
    log = []
    days = 20
    run(w, col, days * C.LIFE_DAY_S, log)
    assert 0 < len(log) <= C.FINDS_PER_DAY * days + C.FINDS_PER_DAY


def test_prey_share(monkeypatch):
    w, col = foragers(monkeypatch, seed=2)
    log = []
    while len(log) < 200:
        run(w, col, 200, log)
    share = log[:200].count("prey") / 200
    assert 0.1 <= share <= 0.4
    assert set(log) <= {"prey", "crop"}


def test_full_store_lowers_forage(monkeypatch):
    w, col = foragers(monkeypatch)
    assert col.decide()["forage"] == 1.0
    col.food = C.FOOD_MAX
    assert col.decide()["forage"] == 0
