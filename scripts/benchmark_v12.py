"""Real hardware benchmark for PyReels v1.2 (quality presets, pose cache speedup, frustum culling)."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np

from pyreels.town.layers import pose_at
from pyreels.backends import get_backend
from pyreels.perf import QUALITY_PRESETS, PoseCache, frustum_cull_sphere
from pyreels.render import look_at, perspective

RC_JSON = ROOT / "projects" / "town" / "rc.json"


def main() -> int:
    backend = get_backend("town")
    results: dict = {"presets": {}}

    for name, cfg in QUALITY_PRESETS.items():
        w, h = cfg["width"], cfg["height"]
        eng = backend.create_engine(w, h)
        proj = backend.load_project(eng, RC_JSON)
        try:
            # Warmup 1 frame
            eng.render_frame(*proj.evaluate(0.5), time_s=0.5)
            t0 = time.perf_counter()
            n_frames = 8
            for i in range(n_frames):
                t = 0.5 + i * 0.25
                eng.render_frame(*proj.evaluate(t), time_s=t)
            dt = time.perf_counter() - t0
            results["presets"][name] = {
                "resolution": [w, h],
                "frames": n_frames,
                "ms_per_frame": round((dt / n_frames) * 1000.0, 2),
                "fps": round(n_frames / dt, 2),
            }
            results["gl_renderer"] = eng.ctx.info.get("GL_RENDERER")
        finally:
            eng.ctx.release()

    # PoseCache micro-benchmark (1000 lookups across 30 unique frames)
    actor = {"action": "hold_flashlight", "pos": [0, 0, 0]}
    t0 = time.perf_counter()
    for i in range(600):
        pose_at(actor, (i % 30) / 30.0, 2.0)
    raw_ms = (time.perf_counter() - t0) * 1000.0

    cache = PoseCache()
    t0 = time.perf_counter()
    for i in range(600):
        tf = (i % 30) / 30.0
        cache.get_or_compute(("a", round(tf * 1000)), lambda tf=tf: pose_at(actor, tf, 2.0))
    cached_ms = (time.perf_counter() - t0) * 1000.0
    results["pose_cache"] = {
        "uncached_600_ms": round(raw_ms, 2),
        "cached_600_ms": round(cached_ms, 2),
        "speedup_x": round(raw_ms / max(0.01, cached_ms), 1),
        "stats": cache.stats(),
    }

    # Frustum culling throughput
    vp = perspective(48.0, 9.0 / 16.0, 0.14, 120.0) @ look_at([0, 2, 5], [0, 1.5, 0])
    visible = sum(1 for z in np.linspace(-20, 10, 500) if frustum_cull_sphere([0, 1.5, z], 0.5, vp))
    results["frustum_culling"] = {"tested": 500, "visible": visible}

    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
