import numpy as np

from modules.antfarm import blend as B
from modules.antfarm import config as C


def test_same_seed_same_fields():
    a, b = B.make_fields(5), B.make_fields(5)
    assert all((x == y).all() for x, y in zip(a, b))


def test_other_seed_differs():
    a, b = B.make_fields(5), B.make_fields(6)
    assert not (a[0] == b[0]).all() and not (a[2] == b[2]).all()


def test_offsets_within_warp():
    wx, wy, tex = B.make_fields(3)
    assert wx.shape == (480, 800) and tex.shape == (480, 800)
    assert max(abs(wx).max(), abs(wy).max()) <= 2 * C.BLEND_WARP + 1e-6
    assert tex.max() <= 2
