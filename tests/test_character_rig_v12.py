"""Phase B tests: Character System 2.0 & Universal Skeleton / Rigging 2.0."""
from __future__ import annotations

import math
import tempfile
import unittest
from pathlib import Path

import numpy as np

from pyreels.character import (
    CHARACTER_PRESETS,
    CHARACTER_STYLES,
    CharacterSpec,
    build_character,
    load_character,
    save_character,
    validate_character,
)
from pyreels.rig import (
    RootMotion,
    UniversalSkeleton,
    build_skeleton_debug_objects,
    mat_slerp,
    quat_slerp,
    solve_fabrik,
    solve_foot_placement,
    solve_look_at,
    solve_two_bone_ik,
)


class TestCharacterSystem20(unittest.TestCase):
    def test_all_five_styles_and_proportions(self):
        for style in CHARACTER_STYLES:
            cfg = {"character": {"name": f"Char_{style}", "style": style, "height": 1.1, "muscle_density": 0.7, "shoulder_width": 1.15}}
            if style == "gltf":
                cfg["character"]["gltf_src"] = "pip.glb"
            spec = build_character(cfg)
            self.assertEqual(spec.style, style)
            self.assertTrue(spec.character_id.startswith("chr_"))
            mods = spec.proportion_modifiers()
            self.assertEqual(mods["style"], style)
            self.assertGreater(mods["torso_scale"][0], 1.0)

    def test_json_save_load_identity_and_validation(self):
        spec = build_character({
            "character": {
                "name": "Maya",
                "style": "semi_realistic",
                "height": 0.96,
                "weight": 0.92,
                "head_shape": "oval",
                "jaw_structure": "soft",
                "brow_shape": "thin",
                "haircut": "ponytail",
                "outer_layer": "jacket",
                "footwear": "boots",
                "hat": "beanie",
                "glasses": True,
            }
        })
        with tempfile.TemporaryDirectory() as tmp:
            fp = save_character(spec, Path(tmp) / "maya.character.json")
            reloaded = load_character(fp)
            self.assertEqual(reloaded.character_id, spec.character_id)
            self.assertEqual(reloaded.style, "semi_realistic")
            self.assertEqual(reloaded.haircut, "ponytail")
            self.assertEqual(reloaded.hat, "beanie")
            val = validate_character(reloaded.to_dict())
            self.assertTrue(val["valid"], val["errors"])

        bad = validate_character({"style": "voxel_invalid", "anatomy": {"height": 5.0}})
        self.assertFalse(bad["valid"])
        self.assertGreaterEqual(len(bad["errors"]), 2)


class TestUniversalRigging20(unittest.TestCase):
    def test_26_bone_hierarchy_and_fk_constraints(self):
        skel = UniversalSkeleton()
        val = skel.validate_hierarchy()
        self.assertTrue(val["valid"], val)
        self.assertGreaterEqual(val["bone_count"], 24)
        for req in ("pelvis", "spine", "chest", "neck", "head", "jaw", "l_eye", "r_eye", "l_hand", "r_hand", "l_foot", "r_foot"):
            self.assertIn(req, skel.bones)

        # Verify knee constraint blocks hyperextension (< 0 rad)
        world = skel.evaluate_fk({"l_shin": (-1.5, 0.0, 0.0)}, clamp_constraints=True)
        world_zero = skel.evaluate_fk({"l_shin": (0.0, 0.0, 0.0)}, clamp_constraints=True)
        np.testing.assert_allclose(world["l_foot"], world_zero["l_foot"], atol=1e-5)

    def test_two_bone_ik_and_fabrik_convergence(self):
        mid, end = solve_two_bone_ik([0, 1.5, 0], [0.3, 1.1, 0.4], [0.5, -1.0, -0.4], 0.38, 0.39)
        self.assertAlmostEqual(float(np.linalg.norm(mid - np.array([0, 1.5, 0]))), 0.38, places=4)
        self.assertAlmostEqual(float(np.linalg.norm(end - mid)), 0.39, places=4)
        self.assertAlmostEqual(float(np.linalg.norm(end - np.array([0.3, 1.1, 0.4]))), 0.0, places=3)

        chain = [[0, 0, 0], [0, 0.4, 0], [0, 0.8, 0], [0, 1.2, 0]]
        solved = solve_fabrik(chain, [0.5, 0.7, 0.3], iterations=20)
        self.assertLess(float(np.linalg.norm(solved[-1] - np.array([0.5, 0.7, 0.3]))), 0.005)
        for i in range(3):
            self.assertAlmostEqual(float(np.linalg.norm(solved[i + 1] - solved[i])), 0.4, places=3)

    def test_foot_placement_look_at_slerp_root_motion_and_debug_draw(self):
        # Sloped floor y = 0.2 * z
        fp = solve_foot_placement([0.18, 0.05, 1.0], lambda x, z: 0.2 * z)
        self.assertGreaterEqual(fp["ankle"][1], 0.2 + 0.14 - 1e-4)
        self.assertLess(fp["pitch"], 0.0)

        gaze = solve_look_at([0, 2.0, 0], [1.0, 2.2, 2.0])
        self.assertGreater(gaze["head_yaw"], 0.0)
        self.assertGreater(gaze["eye_x"], 0.0)

        q_mid = quat_slerp([0, 0, 0, 1], [0, math.sin(math.pi / 4), 0, math.cos(math.pi / 4)], 0.5)
        self.assertAlmostEqual(float(np.linalg.norm(q_mid)), 1.0, places=5)

        rm = RootMotion(np.array([0.0, 0.0, 1.0]), math.pi / 2)
        p1, y1 = rm.apply(np.zeros(3), 0.0)
        np.testing.assert_allclose(p1, [0.0, 0.0, 1.0], atol=1e-5)
        self.assertAlmostEqual(y1, math.pi / 2, places=5)

        skel = UniversalSkeleton()
        world = skel.evaluate_fk()
        debug_objs = build_skeleton_debug_objects(world, skel)
        self.assertGreater(len(debug_objs), 40)


if __name__ == "__main__":
    unittest.main()
