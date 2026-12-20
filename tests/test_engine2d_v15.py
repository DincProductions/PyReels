"""Unit & integration tests for PyReels v1.5 Native 2D Engine (engine2d.py & rig2d.py)."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from pyreels.engine2d import (
    EASE2D_MODES,
    PARTICLE2D_TYPES,
    PRIMITIVE2D_TYPES,
    eval_prop,
    render_2d_frame,
)
from pyreels.preview import generate_preview
from pyreels.rig2d import (
    RIG2D_ACTIONS,
    RIG2D_EXPRESSIONS,
    RIG2D_STYLES,
    RIG2D_VISEMES,
    draw_rig2d,
    solve_2bone_ik_2d,
)
from pyreels.schema import validate_project


class TestEngine2DV15(unittest.TestCase):
    def test_2bone_ik_analytic_reach_and_clamping(self):
        joint, end = solve_2bone_ik_2d((0.0, 0.0), (0.6, 0.8), 0.7, 0.7, bend_dir=1.0)
        d1 = ((joint[0] - 0.0) ** 2 + (joint[1] - 0.0) ** 2) ** 0.5
        d2 = ((end[0] - joint[0]) ** 2 + (end[1] - joint[1]) ** 2) ** 0.5
        self.assertAlmostEqual(d1, 0.7, places=3)
        self.assertAlmostEqual(d2, 0.7, places=3)
        self.assertAlmostEqual(end[0], 0.6, places=3)
        self.assertAlmostEqual(end[1], 0.8, places=3)

    def test_all_rig2d_styles_actions_expressions_visemes_render(self):
        img = Image.new("RGBA", (320, 320), (20, 24, 34, 255))
        draw = ImageDraw.Draw(img, "RGBA")
        for style in RIG2D_STYLES:
            meta = draw_rig2d(
                draw,
                160.0,
                280.0,
                100.0,
                0.75,
                {"style": style, "action": "walk", "expression": "happy", "viseme": "A", "accessory": "glasses"},
            )
            self.assertIn("head_pos", meta)
            self.assertEqual(len(meta["bbox"]), 4)
        self.assertGreaterEqual(len(RIG2D_ACTIONS), 18)
        self.assertEqual(len(RIG2D_VISEMES), 13)
        self.assertGreaterEqual(len(RIG2D_EXPRESSIONS), 10)

    def test_keyframe_easing_modes(self):
        for mode in EASE2D_MODES:
            track = {"keys": [[0.0, 0.0], [1.0, 10.0]], "ease": mode}
            v0 = eval_prop(track, 0.0)
            v1 = eval_prop(track, 1.0)
            vm = eval_prop(track, 0.5)
            self.assertAlmostEqual(v0, 0.0, places=4)
            self.assertAlmostEqual(v1, 10.0, places=4)
            self.assertTrue(np.isfinite(vm))

    def test_render_2d_frame_all_primitives_and_particles(self):
        raw = {
            "schema_version": "1.1",
            "mode": "2d",
            "branding": False,
            "width": 270,
            "height": 480,
            "fps": 30,
            "shots": [
                {
                    "title": "All 2D Primitives",
                    "set": "none",
                    "duration": 3.0,
                    "background": {"top": "#0F172A", "bottom": "#1E293B", "grid": True, "stars": 20},
                    "camera2d": {"x": 0.5, "y": 0.5, "zoom": 1.05, "shake": 0.002},
                    "elements": [
                        {"type": "rect", "x": 0.2, "y": 0.2, "w": 0.15, "h": 0.08, "fill": "#38BDF8"},
                        {"type": "rounded_rect", "x": 0.5, "y": 0.2, "w": 0.2, "h": 0.08, "fill": "#34D399"},
                        {"type": "circle", "x": 0.8, "y": 0.2, "r": 0.05, "fill": "#F97316", "highlight": True, "physics": {"type": "bounce_arc", "ground_y": 0.25, "height": 0.1}},
                        {"type": "star", "x": 0.2, "y": 0.35, "r": 0.05, "fill": "#FACC15"},
                        {"type": "arrow", "points": [[0.3, 0.35], [0.7, 0.35]], "fill": "#F43F5E"},
                        {"type": "progress_bar", "x": 0.5, "y": 0.44, "progress": 0.65, "fill": "#22C55E", "label": "PROGRESS"},
                        {"type": "bar_chart", "x": 0.5, "y": 0.58, "h": 0.16, "items": [{"label": "A", "value": 90}, {"label": "B", "value": 50}]},
                        {"type": "counter_card", "x": 0.5, "y": 0.72, "value": 1234, "label": "USERS", "fill": "#38BDF8"},
                        {"type": "split_panel", "x": 0.5, "y": 0.84, "h": 0.08, "left_text": "L", "right_text": "R"},
                        {"id": "c1", "type": "rig2d", "style": "flat_vector", "x": 0.5, "y": 0.94, "size": 0.18, "action": "talk", "speaking": True},
                        {"type": "speech_bubble", "target_id": "c1", "text": "PyReels 1.5!"},
                    ],
                    "fx2d": [{"type": k, "count": 12} for k in PARTICLE2D_TYPES],
                }
            ],
        }
        rep = validate_project(raw, check_files=False)
        self.assertTrue(rep["valid"], rep["errors"])

        f0 = render_2d_frame(raw, 0.2, 270, 480)
        f1 = render_2d_frame(raw, 1.5, 270, 480)
        self.assertEqual(f0.shape, (480, 270, 3))
        self.assertEqual(f0.dtype, np.uint8)
        self.assertGreater(float(np.mean(np.abs(f1.astype(float) - f0.astype(float)))), 1.0)
        self.assertGreaterEqual(len(PRIMITIVE2D_TYPES), 16)

    def test_preview_pipeline_works_for_mode_2d_without_gpu(self):
        raw = {
            "schema_version": "1.1",
            "mode": "2d",
            "width": 1080,
            "height": 1920,
            "fps": 15,
            "shots": [
                {
                    "title": "2D Preview Test",
                    "set": "none",
                    "duration": 1.5,
                    "elements": [
                        {"type": "rig2d", "style": "stickman", "x": 0.5, "y": 0.8, "size": 0.26, "action": "celebrate"},
                    ],
                }
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "p2d.json"
            p.write_text(json.dumps(raw), encoding="utf-8")
            out = generate_preview(p, Path(tmp) / "prev", width=180, fps=6, sheet_frames=4, include_clip=False)
            self.assertTrue(Path(out["contact_sheet"]).is_file())
            self.assertTrue(Path(out["preview_html"]).is_file())


if __name__ == "__main__":
    unittest.main()
