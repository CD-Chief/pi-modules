import pytest

from modules import load_module


def test_unknown_module_lists_available():
    with pytest.raises(ValueError, match="nope"):
        load_module("nope", {})
