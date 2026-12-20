"""Legacy backward-compatibility layer for the renamed `pyengine` package and CLI.

PyEngine was renamed to PyReels in 1.1.1 and moved into `pyreels.compat` in 1.5.1.
"""
from __future__ import annotations

import importlib
import importlib.abc
import importlib.util
import sys
import warnings

import pyreels as _pyreels

__version__ = _pyreels.__version__


class _LegacyRedirectLoader(importlib.abc.Loader):
    def __init__(self, target_name: str) -> None:
        self.target_name = target_name

    def create_module(self, spec):
        return importlib.import_module(self.target_name)

    def exec_module(self, module):
        pass


class _LegacyRedirectFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname: str, path=None, target=None):
        if fullname.startswith("pyengine.") and fullname != "pyengine.__main__":
            target_name = "pyreels." + fullname[len("pyengine."):]
            if importlib.util.find_spec(target_name) is not None:
                return importlib.util.spec_from_loader(fullname, _LegacyRedirectLoader(target_name))
        if fullname == "projects.town" or fullname.startswith("projects.town."):
            target_name = "pyreels.town" + fullname[len("projects.town"):]
            if importlib.util.find_spec(target_name) is not None:
                return importlib.util.spec_from_loader(fullname, _LegacyRedirectLoader(target_name))
        return None


def install_legacy_redirects(*, warn: bool = True) -> None:
    """Emit a DeprecationWarning and install meta_path redirects for legacy imports."""
    if warn:
        warnings.warn(
            "The 'pyengine' package has been renamed to 'pyreels' (and moved to 'pyreels.compat' in 1.5.1). "
            "Please update your imports to 'import pyreels' and CLI calls to 'pyreels'.",
            DeprecationWarning,
            stacklevel=3,
        )
    if not any(isinstance(f, _LegacyRedirectFinder) for f in sys.meta_path):
        sys.meta_path.insert(0, _LegacyRedirectFinder())


def cli_main(argv=None) -> int:
    sys.stderr.write(
        "WARNING: 'pyengine' CLI is deprecated and renamed to 'pyreels'. "
        "Forwarding to 'pyreels'...\n"
    )
    sys.stderr.flush()
    from pyreels.cli import main as _reels_main

    return _reels_main(argv)
