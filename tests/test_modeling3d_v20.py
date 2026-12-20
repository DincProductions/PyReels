"""Tests for PyReels v2.0 Phase 1 Kickoff — 3D Procedural Modeling & 10-Prop Asset Library."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

import numpy as np

from pyreels.modeling3d import (
    ASSETS_3D_CATALOG,
    build_3d_asset,
    extrude_polygon,
    lathe,
    list_3d_assets,
    terrain_grid,
    transform_mesh,
    tube_along_path,
)

ROOT = Path(__file__).resolve().parents[1]


class TestModeling3DV20(unittest.TestCase):
    def _assert_valid_vbo(self, verts: np.ndarray) -> None:
        self.assertEqual(verts.dtype, np.float32)
        self.assertEqual(verts.ndim, 2)
        self.assertEqual(verts.shape[1], 8)
        self.assertGreater(len(verts), 0)
        self.assertEqual(len(verts) % 3, 0)
        self.assertTrue(np.all(np.isfinite(verts)))
        # Normals should be unit-length
        nlen = np.linalg.norm(verts[:, 3:6], axis=1)
        self.assertTrue(np.allclose(nlen, 1.0, atol=1e-2))

    def test_procedural_generators(self):
        self._assert_valid_vbo(lathe([(0.2, 0.0), (0.35, 0.5), (0.15, 1.0)], segments=12))
        self._assert_valid_vbo(extrude_polygon([(0, 0), (1, 0), (1, 1), (0.5, 1.4), (0, 1)], depth=0.4))
        self._assert_valid_vbo(tube_along_path([(0, 0, 0), (0, 1, 0), (0.6, 1.5, 0.2), (1.2, 1.4, 0.2)], radius=0.05))
        self._assert_valid_vbo(terrain_grid(width=8.0, depth=8.0, nx=8, nz=8, amplitude=0.4))

    def test_transform_mesh_preserves_unit_normals(self):
        m = lathe([(0.2, 0.0), (0.3, 0.8)], segments=10)
        t = transform_mesh(m, translate=(1.0, 2.0, -3.0), scale=(1.5, 0.8, 2.0), rotate_y_deg=45.0)
        self._assert_valid_vbo(t)

    def test_all_14_builtin_3d_assets(self):
        items = list_3d_assets()
        self.assertEqual(len(items), 14)
        for name in ASSETS_3D_CATALOG:
            mesh = build_3d_asset(name)
            self._assert_valid_vbo(mesh)

    def test_cli_assets3d_list_and_inspect(self):
        proc = subprocess.run(
            [sys.executable, "-m", "pyreels", "assets3d", "list", "--json"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertTrue(data["ok"])
        self.assertEqual(data["count"], 14)

        proc2 = subprocess.run(
            [sys.executable, "-m", "pyreels", "assets3d", "inspect", "streetlamp", "--json"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(proc2.returncode, 0, proc2.stderr)
        d2 = json.loads(proc2.stdout)
        self.assertTrue(d2["ok"])
        self.assertGreater(d2["triangle_count"], 100)


if __name__ == "__main__":
    unittest.main()
