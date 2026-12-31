"""tools/lifecycle.py on small hand-made stats files (phase 3 block 7)."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import lifecycle as L  # noqa: E402


def run_rows(life=420, level=60, grow=None, hunger=None, brood=6, queen_dies=True,
             ends=True, second=True):
    rows = []
    born = hunger_n = 0
    for d in range(0, life + 1):
        w = min(level, d // 3) if grow is None else grow(d)
        born = max(born, w + d // 10)
        if hunger is not None:
            hunger_n = hunger(d)
        dead = queen_dies and d == life
        rows.append({"m_colony_n": 1, "m_queen_age_d": float(d), "m_queen_life_d": life + 0.5,
                     "m_queen": "dead" if dead else "colony", "m_workers": w,
                     "m_peak": w, "m_born": born, "m_deaths_hunger": hunger_n,
                     "m_dead_larvae": 2, "m_laid": born + 20, "m_eggs": brood,
                     "m_larvae": 0, "m_pupae": 0, "m_ended": 0})
    if ends:
        rows.append(dict(rows[-1], m_workers=0, m_ended=1))
    if second:
        rows.append({"m_colony_n": 2, "m_queen_age_d": 0.0, "m_queen": "flying"})
    for i, r in enumerate(rows):
        r["m_peak"] = max(x["m_peak"] for x in rows[:i + 1] if x.get("m_colony_n") == 1) \
            if r.get("m_colony_n") == 1 else 0
    return rows


def result(rows, tmp_path):
    p = tmp_path / "stats.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in rows))
    code = L.main(["lifecycle.py", str(p)])
    return code, {n: ok for n, ok, _ in L.checks(rows)}


def fails_only(rows, tmp_path, name):
    code, res = result(rows, tmp_path)
    assert code == 1
    assert not res[name], res
    return res


def test_good_run_passes(tmp_path, capsys):
    code, res = result(run_rows(), tmp_path)
    assert code == 0 and all(res.values()), res
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 8 and all(x.startswith("PASS ") for x in lines)


def test_never_grows(tmp_path):
    res = fails_only(run_rows(level=30), tmp_path, "grows")
    assert not res["levels off"]


def test_keeps_growing(tmp_path):
    res = fails_only(run_rows(grow=lambda d: 20 + d // 3), tmp_path, "levels off")
    assert res["grows"]


def test_hunger_spiral(tmp_path):
    res = fails_only(run_rows(hunger=lambda d: min(8, max(0, d - 300))),
                     tmp_path, "no hunger spiral")
    assert res["levels off"] and res["grows"]


def test_reaches_the_safety_limit(tmp_path):
    res = fails_only(run_rows(brood=L.COLONY_MAX - 60), tmp_path, "under the safety limit")
    assert res["levels off"]


def test_queen_never_dies(tmp_path):
    res = fails_only(run_rows(queen_dies=False), tmp_path, "the queen dies of age")
    assert res["no hunger spiral"]


def test_never_ends(tmp_path):
    res = fails_only(run_rows(ends=False), tmp_path, "the colony ends")
    assert res["a new world starts"]


def test_no_second_colony(tmp_path):
    res = fails_only(run_rows(second=False), tmp_path, "a new world starts")
    assert res["the colony ends"]


def test_window_under_60_days(tmp_path):
    res = fails_only(run_rows(life=300), tmp_path, "window")
    assert res["the queen dies of age"]


def test_rotated_parts_are_read_oldest_first(tmp_path):
    rows = run_rows()
    third = len(rows) // 3
    chunks = [rows[:third], rows[third:2 * third], rows[2 * third:]]
    for name, chunk in zip(("stats.2.jsonl", "stats.1.jsonl", "stats.jsonl"), chunks):
        (tmp_path / name).write_text("".join(json.dumps(r) + "\n" for r in chunk))
    assert L.load(str(tmp_path / "stats.jsonl")) == rows
    assert L.main(["lifecycle.py", str(tmp_path / "stats.jsonl")]) == 0


def test_levels_rule_is_30_percent(tmp_path):
    def rows(first):          # first half of the window, second half 80
        return run_rows(grow=lambda d: first if d < 335 else 80)
    code, res = result(rows(60), tmp_path)      # 25 percent apart
    assert res["levels off"]
    code, res = result(rows(52), tmp_path)      # 35 percent apart
    assert not res["levels off"]


def season_rows(crash=False, winter_eggs=False, regrow=True, spring=True):
    """run_rows with one winter from day 200 to 249."""
    rows = run_rows()
    for r in rows:
        if r.get("m_colony_n") != 1:
            continue
        d = int(r["m_queen_age_d"])
        r["m_season"] = "summer"
        if 200 <= d < 250:
            r["m_season"] = "winter"
            r["m_workers"] = 20 if crash and d > 220 else 50
            r["m_laid"] = 80 + (d - 200 if winter_eggs else 0)
        elif d >= 250:
            r["m_season"] = "spring" if spring else "winter"
            if not regrow:
                r["m_workers"] = 50
    return rows


def test_a_good_winter_passes(tmp_path):
    code, res = result(season_rows(), tmp_path)
    assert res["survives winter"] and res["yearly waves"] and len(res) == 10, res


def test_a_crash_in_winter(tmp_path):
    fails_only(season_rows(crash=True), tmp_path, "survives winter")


def test_laying_in_winter(tmp_path):
    fails_only(season_rows(winter_eggs=True), tmp_path, "yearly waves")


def test_no_regrowth(tmp_path):
    fails_only(season_rows(regrow=False), tmp_path, "yearly waves")


def test_no_complete_winter(tmp_path):
    res = fails_only(season_rows(spring=False), tmp_path, "survives winter")
    assert not res["yearly waves"]


def test_an_heir_counts_as_the_end(tmp_path):
    rows = run_rows(ends=False, second=False)
    for i in range(1, 30):              # a new queen, younger, with few workers
        rows.append(dict(rows[-1], m_queen="colony", m_queen_age_d=100.0 + i,
                         m_workers=0, m_heirs=1))
    code, res = result(rows, tmp_path)
    assert res["the colony ends"] and res["a new world starts"] and res["levels off"], res
    assert code == 0
    assert L.window(rows)[-1]["m_queen_age_d"] < 420
    for r in rows:
        r.pop("m_heirs", None)
    res = fails_only(rows, tmp_path, "the colony ends")
    assert not res["a new world starts"]
