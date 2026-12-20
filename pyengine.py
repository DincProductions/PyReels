"""Single-file compatibility shim forwarding `import pyengine` and `python -m pyengine` to `pyreels.compat`."""
from __future__ import annotations

import pyreels as _pyreels
from pyreels.compat import cli_main, install_legacy_redirects

install_legacy_redirects(warn=True)

__version__ = _pyreels.__version__
__path__ = []  # allow submodule resolution via meta_path redirect


def __getattr__(name: str):
    return getattr(_pyreels, name)


def __dir__():
    return sorted(set(globals()) | set(dir(_pyreels)))


if __name__ == "__main__":
    raise SystemExit(cli_main())
