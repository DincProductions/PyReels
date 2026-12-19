"""Phase G tests: quality presets, PoseCache, LOD selection, and frustum culling."""
from __future__ import annotations

import unittest

import numpy as np

from pyreels.perf import PoseCache, frustum_cull_sphere, get_quality_preset, select_lod
from pyreels.render import look_at, perspective


class TestPerformanceV12(unittest.TestCase):
    def test_quality_presets_and_pose_cache(self):
        lo = get_quality_preset("low")
        hi = get_quality_preset("high")
        self.assertLess(lo["width"], hi["width"])
        self.assertEqual((hi["width"], hi["height"]), (1080, 1920))

        cache = PoseCache(max_entries=32)
        calls = 0

        def compute():
            nonlocal calls
            calls += 1
            return {"hip_y": -0.1}

        for _ in range(5):
            v = cache.get_or_compute(("hero", 100), compute)
            self.assertEqual(v["hip_y"], -0.1)
        self.assertEqual(calls, 1)
        self.assertEqual(cache.stats()["hits"], 4)

    def test_lod_and_frustum_culling(self):
        self.assertEqual(select_lod([0, 2, 4], [0, 1, 0]), 0)
        self.assertEqual(select_lod([0, 2, 10], [0, 1, 0]), 1)
        self.assertEqual(select_lod([0, 2, 25], [0, 1, 0]), 2)

        vp = perspective(48.0, 9.0 / 16.0, 0.14, 100.0) @ look_at([0, 2, 5], [0, 1.5, 0])
        self.assertTrue(frustum_cull_sphere([0, 1.5, 0], 0.5, vp))
        self.assertFalse(frustum_cull_sphere([0, 1.5, 15], 0.5, vp))  # behind camera


if __name__ == "__main__":
    unittest.main()
