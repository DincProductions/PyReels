"""Backend registry decoupling pyreels core modules from specific project implementations."""
from __future__ import annotations

from typing import Any

_BACKENDS: dict[str, Any] = {}
_DEFAULT_LOADED = False


def register_backend(name: str, backend: Any) -> None:
    """Register a scene/renderer backend under a short name (e.g. 'town')."""
    if not name or not isinstance(name, str):
        raise ValueError("Backend name must be a non-empty string.")
    _BACKENDS[name] = backend


def _ensure_default() -> None:
    global _DEFAULT_LOADED
    if not _DEFAULT_LOADED:
        _DEFAULT_LOADED = True
        if "town" not in _BACKENDS:
            from .town import TownBackend

            _BACKENDS["town"] = TownBackend()


def get_backend(name: str = "town") -> Any:
    """Retrieve a registered backend by name (lazily registers 'town' by default)."""
    _ensure_default()
    if name not in _BACKENDS:
        raise KeyError(f"Unknown PyReels backend '{name}'. Available: {sorted(_BACKENDS)}")
    return _BACKENDS[name]


def list_backends() -> list[str]:
    _ensure_default()
    return sorted(_BACKENDS.keys())
