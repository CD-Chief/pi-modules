import logging

import pytest

from runner import applog


def _clear_farm_log():
    log = logging.getLogger(applog.NAME)
    for h in list(log.handlers):
        h.close()
        log.removeHandler(h)
    log.propagate = True
    log.setLevel(logging.NOTSET)


@pytest.fixture(autouse=True)
def clear_farm_log():
    """The farm logger is process wide: start and end every test without handlers."""
    _clear_farm_log()
    yield
    _clear_farm_log()


@pytest.fixture(autouse=True)
def traits_off(monkeypatch):
    """Pinned tests keep today's constants; trait tests turn the roll on."""
    from modules.antfarm import config as C
    monkeypatch.setattr(C, "TRAITS_ON", False)


@pytest.fixture(autouse=True)
def hollows_off(monkeypatch):
    """Pinned tests keep their worlds; hollow tests place them themselves."""
    from modules.antfarm import config as C
    monkeypatch.setattr(C, "HOLLOWS_ON", False)


@pytest.fixture(autouse=True)
def worms_off(monkeypatch):
    """Pinned tests keep their worlds; worm tests turn them on themselves."""
    from modules.antfarm import config as C
    monkeypatch.setattr(C, "WORMS_ON", False)


@pytest.fixture(autouse=True)
def seasons_off(monkeypatch):
    """Pinned tests run in an endless summer; season tests turn the clock on."""
    from modules.antfarm import config as C
    monkeypatch.setattr(C, "SEASONS_ON", False)
