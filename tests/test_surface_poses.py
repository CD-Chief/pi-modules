"""Phase 12 block 3: creature pose sprites, frames, aphid shift and drop."""
from modules.antfarm import config as C
from modules.antfarm import sprites as S


def test_pose_grids_same_size_and_differ():
    for kind, poses in S.CREATURE_POSE_GRIDS.items():
        base = poses["base"]
        for name, g in poses.items():
            assert (len(g), len(g[0])) == (len(base), len(base[0])), (kind, name)
            if name != "base":
                assert g != base, (kind, name)


def test_frame_sprites():
    bank = S.SpriteBank()
    a = bank.creature("beetle", 1.0, False, False, "walk")
    b = bank.creature("beetle", 1.0, False, False)
    assert a is not b and a.get_width() == C.CREATURE_WIDTHS["beetle"] == 32
    assert bank.creature("beetle", 1.0, False, False, "walk") is a


def test_left_is_mirror():
    """Nearest-neighbour scaling is not exactly symmetric, so compare the opaque mass of each
    half: the left sprite has the right one's halves swapped."""
    bank = S.SpriteBank()
    r = bank.creature("woodlouse", 1.0, False, False, "walk")
    l = bank.creature("woodlouse", 1.0, True, False, "walk")
    w, h = r.get_size()
    assert l.get_size() == (w, h)

    def mass(s, x0, x1):
        return sum(s.get_at((x, y)) != (255, 0, 255, 255) for x in range(x0, x1) for y in range(h))
    half = w // 2
    assert abs(mass(r, 0, half) - mass(l, w - half, w)) <= 4
    assert abs(mass(r, w - half, w) - mass(l, 0, half)) <= 4


def test_no_frame_keeps_size():
    bank = S.SpriteBank()
    for kind in S.CREATURE_TEXT:
        g = S.parse(S.CREATURE_TEXT[kind])
        w = C.CREATURE_WIDTHS[kind]
        assert bank.creature(kind).get_size() == (w, max(1, round(len(g) * w / len(g[0]))))
