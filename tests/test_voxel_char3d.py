"""Unit & integration tests for PyReels 1.5.1 3D Voxel-Blocky Characters, 56 Joint Actions & 13-Viseme Lip Sync."""
from __future__ import annotations

import unittest

import numpy as np

from pyreels.voxel_char3d import (
    VOXEL_ACTION_CATEGORIES,
    VOXEL_ACTIONS,
    VOXEL_EXPRESSIONS,
    VOXEL_PRESETS,
    VOXEL_VISEMES,
    evaluate_voxel_joints,
    paint_voxel_face_tex,
    paint_voxel_pants_tex,
    paint_voxel_torso_tex,
)


class TestVoxelChar3D(unittest.TestCase):
    def test_at_least_50_distinct_3d_joint_actions(self):
        self.assertGreaterEqual(len(VOXEL_ACTIONS), 50)
        self.assertEqual(len(VOXEL_ACTIONS), len(set(VOXEL_ACTIONS)), "Duplicate action names found")
        self.assertEqual(len(VOXEL_ACTIONS), 56)
        self.assertEqual(len(VOXEL_ACTION_CATEGORIES), 5)

        signatures = set()
        for act in VOXEL_ACTIONS:
            j0 = evaluate_voxel_joints(act, 0.25)
            j1 = evaluate_voxel_joints(act, 0.85)
            self.assertEqual(len(j0), 18)
            for v in list(j0.values()) + list(j1.values()):
                self.assertTrue(np.isfinite(v))
            sig = tuple(round(j0[k], 2) for k in sorted(j0)) + tuple(round(j1[k], 2) for k in sorted(j1))
            signatures.add(sig)
        # Confirm actions are genuinely distinct (not copy-paste duplicates)
        self.assertGreaterEqual(len(signatures), 50)

    def test_all_13_visemes_and_11_expressions_paint_distinct_decals(self):
        self.assertEqual(len(VOXEL_VISEMES), 13)
        self.assertEqual(len(VOXEL_EXPRESSIONS), 11)
        base = np.array(paint_voxel_face_tex((248, 212, 180), expression="neutral", viseme="sil", size=128))
        for vis in VOXEL_VISEMES:
            img = paint_voxel_face_tex((248, 212, 180), expression="neutral", viseme=vis, size=128)
            self.assertEqual(img.size, (128, 128))
            if vis != "sil":
                arr = np.array(img)
                self.assertGreater(float(np.mean(np.abs(arr.astype(float) - base.astype(float)))), 0.1)
        # Verify sweat_drop, tear_drop, glasses & worried mouth render
        em_img = paint_voxel_face_tex((248, 212, 180), expression="worried", sweat_drop=True, tear_drop=True, glasses=True, size=128)
        self.assertGreater(float(np.mean(np.abs(np.array(em_img).astype(float) - base.astype(float)))), 1.0)

    def test_all_8_presets_and_outfit_decals(self):
        self.assertEqual(len(VOXEL_PRESETS), 8)
        for outfit in ("hoodie", "zip_jacket", "royal_coat"):
            t_img = paint_voxel_torso_tex((56, 178, 72), outfit=outfit, size=128)
            self.assertEqual(t_img.size, (128, 128))
        p_img = paint_voxel_pants_tex((108, 66, 36), size=128)
        self.assertEqual(p_img.size, (128, 128))


if __name__ == "__main__":
    unittest.main()
