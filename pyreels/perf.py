"""Performance & Optimization — Quality presets (low/medium/high), Pose/Skeleton LRU cache, LOD & Frustum Culling."""
from __future__ import annotations

from collections import OrderedDict
from typing import Any, Callable

import numpy as np

QUALITY_PRESETS: dict[str, dict[str, Any]] = {
    "low": {
        "width": 540,
        "height": 960,
        "fps": 24,
        "shadow_size": 1024,
        "lod_bias": 1,
        "crf": 23,
    },
    "medium": {
        "width": 720,
        "height": 1280,
        "fps": 30,
        "shadow_size": 1536,
        "lod_bias": 0,
        "crf": 19,
    },
    "high": {
        "width": 1080,
        "height": 1920,
        "fps": 30,
        "shadow_size": 2048,
        "lod_bias": 0,
        "crf": 17,
    },
}


def get_quality_preset(name: str = "high") -> dict[str, Any]:
    key = str(name).lower()
    if key not in QUALITY_PRESETS:
        raise ValueError(f"Unknown quality preset '{name}'. Choose from: {sorted(QUALITY_PRESETS)}")
    return dict(QUALITY_PRESETS[key])


class PoseCache:
    """Bounded LRU cache for skeleton/pose evaluations (quantized to 1ms)."""

    def __init__(self, max_entries: int = 2048) -> None:
        self.max_entries = max(16, int(max_entries))
        self._store: OrderedDict[tuple, Any] = OrderedDict()
        self.hits = 0
        self.misses = 0

    def get_or_compute(self, key: tuple, fn: Callable[[], Any]) -> Any:
        if key in self._store:
            self.hits += 1
            self._store.move_to_end(key)
            return self._store[key]
        self.misses += 1
        val = fn()
        self._store[key] = val
        if len(self._store) > self.max_entries:
            self._store.popitem(last=False)
        return val

    def stats(self) -> dict[str, Any]:
        total = self.hits + self.misses
        return {
            "entries": len(self._store),
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": round(self.hits / max(1, total), 4),
        }


def select_lod(camera_pos: np.ndarray | list[float], object_pos: np.ndarray | list[float], *, lod_bias: int = 0) -> int:
    """Select character/asset LOD level (0=high <6m, 1=medium 6-15m, 2=low >15m)."""
    d = float(np.linalg.norm(np.asarray(camera_pos, dtype=float) - np.asarray(object_pos, dtype=float)))
    base = 0 if d < 6.0 else (1 if d < 15.0 else 2)
    return max(0, min(2, base + int(lod_bias)))


def frustum_cull_sphere(center: np.ndarray | list[float], radius: float, view_proj: np.ndarray) -> bool:
    """Return True if bounding sphere is potentially visible inside the clip frustum."""
    p = np.array([center[0], center[1], center[2], 1.0], dtype="f4")
    clip = view_proj @ p
    w = float(clip[3])
    r = float(radius)
    if w + r <= 0.0:
        return False
    margin = w + r * 1.5
    return abs(float(clip[0])) <= margin and abs(float(clip[1])) <= margin and float(clip[2]) <= margin
