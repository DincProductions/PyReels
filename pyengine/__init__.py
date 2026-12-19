"""Backward-compatibility shim for legacy `pyengine` imports and CLI.

PyEngine was renamed to PyReels in 1.1.1. Import `pyreels` and use the `pyreels` CLI instead.
"""
from __future__ import annotations

import importlib
import importlib.abc
import importlib.util
import sys
import warnings

import pyreels as _pyreels

warnings.warn(
    "The 'pyengine' package has been renamed to 'pyreels' in 1.1.1. "
    "Please update your imports to 'import pyreels' and CLI calls to 'pyreels'.",
    DeprecationWarning,
    stacklevel=2,
)

__version__ = _pyreels.__version__


class _PyEngineRedirectLoader(importlib.abc.Loader):
    def __init__(self, target_name: str) -> None:
        self.target_name = target_name

    def create_module(self, spec):
        return importlib.import_module(self.target_name)

    def exec_module(self, module):
        pass


class _PyEngineRedirectFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname: str, path=None, target=None):
        if fullname.startswith("pyengine.") and fullname != "pyengine.__main__":
            target_name = "pyreels." + fullname[len("pyengine."):]
            if importlib.util.find_spec(target_name) is not None:
                return importlib.util.spec_from_loader(fullname, _PyEngineRedirectLoader(target_name))
        return None


if not any(isinstance(f, _PyEngineRedirectFinder) for f in sys.meta_path):
    sys.meta_path.insert(0, _PyEngineRedirectFinder())


def __getattr__(name: str):
    return getattr(_pyreels, name)


def __dir__():
    return sorted(set(globals()) | set(dir(_pyreels)))


def cli_main(argv=None) -> int:
    sys.stderr.write(
        "WARNING: 'pyengine' CLI is deprecated and renamed to 'pyreels' (1.1.1). "
        "Forwarding to 'pyreels'...\n"
    )
    sys.stderr.flush()
    from pyreels.cli import main as _reels_main

    return _reels_main(argv)
