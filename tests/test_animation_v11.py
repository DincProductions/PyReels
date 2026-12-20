"""Stage 3 tests: named camera moves, generalized acting presets/transitions, XPBD cache, generic glTF skeleton."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np

from pyreels.animation import ACTING_PRESETS, apply_acting_preset, sample, weights
from pyreels.camera_moves import compile_camera_move, resolve_shot_camera
from pyreels.gltf import Asset
from pyreels.physics import XPBD, XPBDCache
from pyreels.skeleton import GenericSkeleton

ROOT = Path(__file__).resolve().parents[1]
PIP_GLB = ROOT / "pyreels" / "town" / "pip.glb"


class TestAnimationV11(unittest.TestCase):
    def test_named_camera_moves_compile_and_sample(self):
        for mv in ("close-up", "over-shoulder", "push-in", "whip-pan", "top-down", "tepeden", "wide", "orbit", "static"):
            cam = compile_camera_move(mv, duration=3.0, subject_pos=(1.0, 0.0, -2.0))
            self.assertIn("eye", cam)
            self.assertIn("target", cam)
            e0 = sample(cam["eye"], 0.0)
            e1 = sample(cam["eye"], 3.0)
            self.assertEqual(len(e0), 3)
            self.assertEqual(len(e1), 3)
        # Push-in moves closer to subject
        push = compile_camera_move("push-in", duration=2.0)
        self.assertGreater(sample(push["eye"], 0.0)[2], sample(push["eye"], 2.0)[2])
        # Shot resolver compiles camera.move when eye omitted
        resolved = resolve_shot_camera({"duration": 2.0, "camera": {"move": "close-up"}, "actors": [{"id": "a", "pos": [2, 0, 0]}]})
        self.assertAlmostEqual(resolved["target"][0], 2.0, places=3)

    def test_acting_presets_and_generalized_transitions(self):
        for name in ACTING_PRESETS:
            spec = apply_acting_preset({"id": "hero", "preset": name}, duration=4.0)
            self.assertIn("controller", spec)
            self.assertIn("mood", spec)
            w_start = dict(weights(spec["controller"], 0.0))
            w_end = dict(weights(spec["controller"], 3.9))
            self.assertGreater(sum(w_start.values()), 0.99)
            self.assertGreater(sum(w_end.values()), 0.99)
            self.assertNotEqual(set(w_start.keys()), set(w_end.keys()))

        # Custom transitions without preset
        custom = apply_acting_preset(
            {"id": "x", "action": "idle", "transitions": [{"at": 1.0, "to": "celebrate", "fade": 0.2}]},
            duration=3.0,
        )
        self.assertIn("idle", dict(weights(custom["controller"], 0.2)))
        self.assertIn("celebrate", dict(weights(custom["controller"], 2.0)))

    def test_xpbd_bake_cache_seek_and_socket_pin(self):
        sim = XPBD.strand(n=6, step=0.05)
        cache = XPBDCache.bake(
            sim,
            num_frames=16,
            fps=30.0,
            pin_indices=[0],
            pin_fn=lambda t: [[0.2 * t, 0.0, 0.0]],
            socket="head",
        )
        p0 = cache.sample(0.0)
        p_mid = cache.sample(0.25)
        self.assertEqual(p0.shape, (6, 3))
        self.assertAlmostEqual(float(p_mid[0, 0]), 0.05, places=2)
        # Seekable roundtrip via disk save/load + socket transform
        with tempfile.TemporaryDirectory() as tmp:
            fp = Path(tmp) / "cloth.npz"
            cache.save(fp)
            loaded = XPBDCache.load(fp)
            self.assertEqual(loaded.socket, "head")
            np.testing.assert_allclose(loaded.sample(0.25), p_mid, atol=1e-5)
            mat = np.eye(4, dtype="f4")
            mat[:3, 3] = [1.0, 2.0, 3.0]
            shifted = loaded.sample(0.25, socket_matrix=mat)
            np.testing.assert_allclose(shifted[0], p_mid[0] + np.array([1.0, 2.0, 3.0]), atol=1e-5)

    def test_generic_skeleton_from_gltf_and_dict(self):
        skel = GenericSkeleton.from_gltf(PIP_GLB)
        self.assertGreater(len(skel.joints), 0)
        asset = Asset(PIP_GLB)
        pos = skel.sample_world_positions(asset, 0.0)
        self.assertGreater(len(pos), 0)
        # Custom rig roundtrip
        custom = GenericSkeleton.from_dict({
            "name": "humanoid_test",
            "joints": [
                {"index": 0, "name": "mixamorig:Hips", "parent": None},
                {"index": 1, "name": "mixamorig:Head", "parent": 0},
                {"index": 2, "name": "mixamorig:LeftArm", "parent": 0},
            ],
        })
        cmap = custom.canonical_map()
        self.assertEqual(cmap["Hips"], "mixamorig:Hips")
        self.assertEqual(cmap["Head"], "mixamorig:Head")
        self.assertEqual(cmap["LeftArm"], "mixamorig:LeftArm")


if __name__ == "__main__":
    unittest.main()
