"""Tests for Flat Cel Hybrid 2D-over-3D Hybrid Mode (flat_cel_hybrid.py, hybrid25d.py, quick_1word subtitles)."""
from __future__ import annotations

import unittest

import numpy as np
from PIL import Image, ImageDraw

from pyreels.hybrid25d import composite_hybrid_actors_2d, project_world_to_screen
from pyreels.flat_cel_hybrid import FLAT_CEL_ACTIONS, FLAT_CEL_EXPRESSIONS, FLAT_CEL_HAIR_STYLES, draw_flat_cel_hybrid_2d
from pyreels.subtitles import render_subtitle_overlay


class TestFlatCelHybridV15(unittest.TestCase):
    def test_flat_cel_hybrid_floor_anchored_scaling_pins_feet(self):
        img = Image.new("RGBA", (360, 640), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img, "RGBA")
        m_full = draw_flat_cel_hybrid_2d(draw, 180.0, 520.0, 300.0, 0.5, {"action": "guilty_shrug", "expression": "guilty", "sweat_drop": True})
        m_tiny = draw_flat_cel_hybrid_2d(draw, 180.0, 520.0, 84.0, 0.5, {"action": "shocked_spread", "expression": "fearful"})
        # Exact same floor anchor regardless of scale!
        self.assertEqual(m_full["anchor"], (180.0, 520.0))
        self.assertEqual(m_tiny["anchor"], (180.0, 520.0))
        # Tiny head is much lower (closer to floor) than full-size head
        self.assertGreater(m_tiny["head_pos"][1], m_full["head_pos"][1] + 140.0)
        self.assertGreaterEqual(len(FLAT_CEL_ACTIONS), 10)
        self.assertGreaterEqual(len(FLAT_CEL_EXPRESSIONS), 9)
        self.assertEqual(len(FLAT_CEL_HAIR_STYLES), 4)

    def test_world_to_screen_projection_and_hybrid_composite(self):
        cam = {"eye": [0.0, 1.4, 4.2], "target": [0.0, 0.9, 0.0], "fov": 45.0}
        p = project_world_to_screen((0.0, 0.0, 0.0), cam, 1080, 1920)
        self.assertIsNotNone(p)
        sx, sy, w = p
        self.assertAlmostEqual(sx, 540.0, delta=2.0)
        self.assertGreater(sy, 960.0)
        self.assertGreater(w, 1.0)

        bg = np.full((480, 270, 3), 180, dtype=np.uint8)
        raw = {
            "shots": [
                {
                    "duration": 3.0,
                    "actors2d": [
                        {"style": "flat_cel_hybrid", "pos": [-0.3, 0.0, 0.0], "scale": 1.0, "action": "point", "expression": "angry"},
                        {"style": "flat_cel_hybrid", "pos": [0.3, 0.0, 0.0], "scale": 0.5, "action": "shocked_spread", "expression": "shocked"},
                    ],
                }
            ]
        }
        out = composite_hybrid_actors_2d(bg, raw, cam, 1.0)
        self.assertEqual(out.shape, bg.shape)
        self.assertGreater(float(np.mean(np.abs(out.astype(float) - bg.astype(float)))), 2.0)

    def test_quick_1word_capcut_subtitle_preset(self):
        ov1 = render_subtitle_overlay({"preset": "quick_1word", "text": "HE LIED AND INSTANTLY SHRANK!", "start": 0.0, "end": 3.0}, 0.2, 540, 960)
        ov2 = render_subtitle_overlay({"preset": "quick_1word", "text": "HE LIED AND INSTANTLY SHRANK!", "start": 0.0, "end": 3.0}, 2.5, 540, 960)
        a1, a2 = np.array(ov1), np.array(ov2)
        self.assertGreater(int((a1[:, :, 3] > 20).sum()), 500)
        self.assertGreater(float(np.mean(np.abs(a1.astype(float) - a2.astype(float)))), 1.0)


if __name__ == "__main__":
    unittest.main()
