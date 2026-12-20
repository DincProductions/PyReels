"""Tests for PyReels Painterly Anime & Anime 2D Engine (anime2d.py + ghibli_anime template)."""
from __future__ import annotations

import unittest

import numpy as np

from pyreels.anime2d import ANIME_FX_TYPES, GHIBLI_THEMES, apply_ghibli_film_grade, render_ghibli_background
from pyreels.engine2d import render_2d_frame
from pyreels.schema import validate_project
from pyreels.shorts_templates import build_shorts_template


class TestAnime2DPainterly(unittest.TestCase):
    def test_all_ghibli_themes_render_rich_backgrounds(self):
        self.assertEqual(len(GHIBLI_THEMES), 4)
        for theme in GHIBLI_THEMES:
            img = render_ghibli_background({"theme": theme, "village": True, "trees": True}, 270, 480, 1.2, cam_x=0.52)
            self.assertEqual(img.size, (270, 480))
            arr = np.array(img)
            self.assertGreater(float(arr.std()), 20.0)

    def test_ghibli_anime_template_validates_and_renders_with_all_fx(self):
        proj = build_shorts_template("ghibli_anime")
        rep = validate_project(proj, check_files=False)
        self.assertTrue(rep["valid"], rep["errors"])

        f_summer = render_2d_frame(proj, 1.0, 270, 480)
        f_golden = render_2d_frame(proj, 4.5, 270, 480)
        f_twilight = render_2d_frame(proj, 8.2, 270, 480)
        for f in (f_summer, f_golden, f_twilight):
            self.assertEqual(f.shape, (480, 270, 3))
            self.assertEqual(f.dtype, np.uint8)
        # Confirm distinct color moods between summer_day and twilight_sakura
        self.assertGreater(float(np.mean(np.abs(f_summer.astype(float) - f_twilight.astype(float)))), 20.0)
        self.assertEqual(len(ANIME_FX_TYPES), 5)

    def test_ghibli_film_grade_preserves_shape_and_range(self):
        raw = np.full((64, 64, 3), 180, dtype=np.uint8)
        raw[10:20, 10:20] = 250
        graded = apply_ghibli_film_grade(raw)
        self.assertEqual(graded.shape, raw.shape)
        self.assertEqual(graded.dtype, np.uint8)


if __name__ == "__main__":
    unittest.main()
