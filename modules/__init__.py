"""Module loading."""
import importlib
import os


def available_modules():
    here = os.path.dirname(__file__)
    return sorted(
        d for d in os.listdir(here)
        if os.path.isfile(os.path.join(here, d, "__init__.py"))
    )


def load_module(name, settings):
    if name not in available_modules():
        raise ValueError(
            f"Unknown module '{name}'. Available: {', '.join(available_modules()) or 'none'}"
        )
    return importlib.import_module(f"modules.{name}").create(settings)
