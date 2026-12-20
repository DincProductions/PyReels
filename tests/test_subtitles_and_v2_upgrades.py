"""Tests for Chromium-grade 2D subtitles, 7 2D character styles, v2.0 PBR materials & 3D env kits."""
from __future__ import annotations

import unittest

import numpy as np

from pyreels.engine2d import render_2d_frame
from pyreels.materials_v2 import PBR_MATERIAL_KINDS, apply_stylized_post_outline, generate_pbr_material
from pyreels.modeling3d import ENVIRONMENT_KITS_3D, build_3d_environment_kit
from pyreels.rig2d import RIG2D_STYLES
from pyreels.subtitles import SUBTITLE_PRESETS, render_subtitle_overlay


class TestSubtitlesAndV2Upgrades(unittest.TestCase):
    def test_all_7_chromium_grade_subtitle_presets(self):
        self.assertEqual(len(SUBTITLE_PRESETS), 7)
        for preset in SUBTITLE_PRESETS:
            ov = render_subtitle_overlay(
                {
                    "preset": preset,
                    "text": "PyReels makes viral shorts fast!",
                    "start": 0.0,
                    "end": 3.0,
                },
                1.2,
                540,
                960,
            )
            self.assertEqual(ov.size, (540, 960))
            self.assertEqual(ov.mode, "RGBA")
            arr = np.array(ov)
            # Non-empty alpha pixels rendered
            self.assertGreater(int((arr[:, :, 3] > 20).sum()), 1500, f"Preset {preset} rendered empty")

    def test_all_8_2d_character_styles_with_subtitles(self):
        self.assertEqual(len(RIG2D_STYLES), 8)
        for style in RIG2D_STYLES:
            raw = {
                "schema_version": "1.1",
                "mode": "2d",
                "branding": False,
                "width": 270,
                "height": 480,
                "fps": 30,
                "shots": [
                    {
                        "title": style,
                        "set": "none",
                        "duration": 2.0,
                        "background": {"top": "#0F172A", "bottom": "#1E293B"},
                        "elements": [
                            {"type": "rig2d", "style": style, "x": 0.5, "y": 0.72, "size": 0.28, "action": "wave", "expression": "excited", "mustache": style == "cartoon_blob"},
                        ],
                        "subtitles": [
                            {"preset": "hormozi_pop", "text": f"STYLE {style.upper()} READY!", "start": 0.0, "end": 2.0}
                        ],
                    }
                ],
            }
            rgb = render_2d_frame(raw, 0.8, 270, 480)
            self.assertEqual(rgb.shape, (480, 270, 3))
            self.assertGreater(int(rgb.max()), 100)

    def test_v2_procedural_pbr_materials_and_stylized_outline(self):
        for kind in PBR_MATERIAL_KINDS:
            mats = generate_pbr_material(kind, size=64, seed=7)
            self.assertEqual(mats["albedo"].size, (64, 64))
            self.assertEqual(mats["roughness"].size, (64, 64))
            self.assertEqual(mats["normal"].size, (64, 64))

        rgb = np.full((64, 64, 3), 200, dtype=np.uint8)
        depth = np.ones((64, 64), dtype=np.float32) * 5.0
        depth[20:44, 20:44] = 2.0
        out = apply_stylized_post_outline(rgb, depth, edge_threshold=0.5, outline_color=(10, 10, 10), toon_levels=4)
        self.assertEqual(out.shape, (64, 64, 3))
        # Edge pixels should be darkened to outline_color
        self.assertEqual(int(out[20, 30, 0]), 10)

    def test_v2_modular_3d_environment_kits(self):
        self.assertEqual(len(ENVIRONMENT_KITS_3D), 4)
        for kit_name in ENVIRONMENT_KITS_3D:
            kit = build_3d_environment_kit(kit_name)
            mesh = kit["mesh"]
            self.assertEqual(mesh.dtype, np.float32)
            self.assertEqual(mesh.shape[1], 8)
            self.assertGreater(len(mesh), 300)
            self.assertTrue(np.all(np.isfinite(mesh)))


if __name__ == "__main__":
    unittest.main()
