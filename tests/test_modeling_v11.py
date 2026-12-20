"""Stage 4 tests: parametric character generator, upgraded glTF 2.0, JSON set builder, 2D layers & motion graphics mode."""
from __future__ import annotations

import base64
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

from pyreels.character import CHARACTER_PRESETS, build_character
from pyreels.gltf import Asset, inspect_gltf
from pyreels.layers2d import render_motion_graphics_frame
from pyreels.set_builder import build_set_from_spec, general_sets

ROOT = Path(__file__).resolve().parents[1]


def _make_gltf_with_extensions(folder: Path, *, required_ext: list[str] | None = None, used_ext: list[str] | None = None) -> Path:
    verts = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], dtype="<f4")
    uv0 = np.array([[0, 0], [1, 0], [0, 1]], dtype="<f4")
    uv1 = np.array([[0.2, 0.2], [0.8, 0.2], [0.2, 0.8]], dtype="<f4")
    raw = verts.tobytes() + uv0.tobytes() + uv1.tobytes()
    uri = "data:application/octet-stream;base64," + base64.b64encode(raw).decode("ascii")
    doc = {
        "asset": {"version": "2.0"},
        "extensionsUsed": used_ext or ["KHR_texture_transform", "KHR_materials_unlit"],
        "extensionsRequired": required_ext or ["KHR_texture_transform"],
        "buffers": [{"uri": uri, "byteLength": len(raw)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": verts.nbytes},
            {"buffer": 0, "byteOffset": verts.nbytes, "byteLength": uv0.nbytes},
            {"buffer": 0, "byteOffset": verts.nbytes + uv0.nbytes, "byteLength": uv1.nbytes},
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3"},
            {"bufferView": 1, "componentType": 5126, "count": 3, "type": "VEC2"},
            {"bufferView": 2, "componentType": 5126, "count": 3, "type": "VEC2"},
        ],
        "materials": [
            {
                "alphaMode": "BLEND",
                "pbrMetallicRoughness": {
                    "baseColorFactor": [1.0, 0.5, 0.2, 0.75],
                    "baseColorTexture": {
                        "index": 0,
                        "texCoord": 1,
                        "extensions": {"KHR_texture_transform": {"offset": [0.1, 0.2], "scale": [2.0, 2.0]}},
                    },
                },
                "extensions": {"KHR_materials_unlit": {}},
            }
        ],
        "meshes": [
            {
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "TEXCOORD_0": 1, "TEXCOORD_1": 2},
                        "material": 0,
                    }
                ]
            }
        ],
        "nodes": [{"mesh": 0}],
        "scenes": [{"nodes": [0]}],
    }
    p = folder / "ext_test.gltf"
    p.write_text(json.dumps(doc), encoding="utf-8")
    return p


class TestModelingV11(unittest.TestCase):
    def test_parametric_character_generator(self):
        for preset in CHARACTER_PRESETS:
            spec = build_character({"costume": preset})
            self.assertGreater(spec.scale_multiplier, 0.8)
        custom = build_character({
            "character": {
                "build": "heavy",
                "shirt": "#ff2244",
                "haircut": "curls",
                "glasses": True,
                "pack": True,
            }
        })
        self.assertEqual(custom.build, "heavy")
        self.assertAlmostEqual(custom.scale_multiplier, 1.12, places=2)
        self.assertEqual(custom.costume.haircut, "curls")
        self.assertTrue(custom.costume.glasses)
        self.assertTrue(custom.pack)
        self.assertGreater(custom.costume.shirt[0], 0.9)

    def test_gltf_multi_uv_khr_transform_and_unsupported_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = _make_gltf_with_extensions(Path(tmp))
            info = inspect_gltf(p)
            self.assertTrue(info["valid"], info)
            asset = Asset(p)
            geos = list(asset.geometry(0.0))
            self.assertEqual(len(geos), 1)
            _, verts, _, _ = geos[0]
            # TEXCOORD_1 (0.2, 0.2) * scale(2,2) + offset(0.1,0.2) = (0.5, 0.6)
            np.testing.assert_allclose(verts[0, 6:8], [0.5, 0.6], atol=1e-4)

            bad = _make_gltf_with_extensions(Path(tmp), required_ext=["KHR_draco_mesh_compression"])
            info_bad = inspect_gltf(bad)
            self.assertFalse(info_bad["valid"])
            self.assertTrue(any("KHR_draco_mesh_compression" in e for e in info_bad["errors"]))

    def test_set_builder_and_general_sets(self):
        g = general_sets()
        for name in ("room", "oda", "street", "sokak", "office", "ofis", "nature", "doğa", "none"):
            self.assertIn(name, g)
            objs, style = g[name]
            self.assertIn("light_dir", style)
            if name != "none":
                self.assertGreater(len(objs), 3)
        custom_objs, custom_style = build_set_from_spec({
            "primitives": [{"type": "box", "pos": [0, 0, 0], "size": [4, 0.2, 4], "color": [0.5, 0.5, 0.5]}]
        })
        self.assertEqual(len(custom_objs), 1)
        self.assertIn("light_dir", custom_style)

    def test_2d_layers_and_motion_graphics_mode(self):
        mg = {
            "schema_version": "1.1",
            "mode": "motion_graphics",
            "width": 1080,
            "height": 1920,
            "fps": 12,
            "shots": [
                {
                    "title": "FACT 1",
                    "set": "none",
                    "duration": 0.5,
                    "layers": [
                        {"type": "title", "text": "3 MIND-BLOWING FACTS", "start": 0, "end": 0.5},
                        {"type": "counter", "from": 0, "to": 100, "suffix": "%", "start": 0, "end": 0.5},
                        {"type": "karaoke_caption", "text": "PyReels works without 3D actors too", "emphasis": ["PyReels"], "start": 0, "end": 0.5},
                        {"type": "lower_third", "title": "PyReels 1.1", "subtitle": "Motion Graphics Mode", "start": 0, "end": 0.5},
                    ],
                }
            ],
        }
        frame = render_motion_graphics_frame(mg, 0.25, 270, 480)
        self.assertEqual(frame.shape, (480, 270, 3))
        self.assertEqual(frame.dtype, np.uint8)
        # Verify CLI validate + preview work cleanly in motion_graphics mode
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "mg.json"
            p.write_text(json.dumps(mg), encoding="utf-8")
            prev_dir = Path(tmp) / "prev"
            proc = subprocess.run(
                [sys.executable, "-m", "pyreels", "preview", str(p), "-o", str(prev_dir), "--width", "180", "--tiles", "2", "--no-clip", "--json"],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out = json.loads(proc.stdout)
            self.assertTrue(out["ok"])
            self.assertTrue(Path(out["contact_sheet"]).is_file())
            self.assertTrue(Path(out["preview_html"]).is_file())


if __name__ == "__main__":
    unittest.main()
