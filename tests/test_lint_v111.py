"""Step 3 lint false-pass tests: HEAD_CROPPED, ACTOR_TOO_LARGE, ACTOR_TOO_SMALL, CAMERA_TOO_CLOSE, OVEREXPOSED, office set, AGENTS.md example."""
from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

from pyreels.lint import lint_project

ROOT = Path(__file__).resolve().parents[1]


def _lint_dict(project: dict) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "proj.json"
        p.write_text(json.dumps(project), encoding="utf-8")
        return lint_project(p, width=120, check_visual=True, shorts=True)


class TestLintFalsePassV111(unittest.TestCase):
    def test_head_cropped_detected(self):
        # Camera aimed low & close so actor's head/hair is chopped at the top edge
        proj = {
            "schema_version": "1.1",
            "width": 1080,
            "height": 1920,
            "fps": 30,
            "shots": [
                {
                    "set": "studio",
                    "duration": 2.0,
                    "camera": {"eye": [0, 1.2, 2.2], "target": [0, 1.0, 0], "fov": 40},
                    "actors": [{"id": "hero", "action": "idle", "pos": [0, 0, 0]}],
                }
            ],
        }
        rep = _lint_dict(proj)
        codes = {i["code"] for i in rep["issues"]}
        self.assertIn("HEAD_CROPPED", codes, rep["issues"])
        issue = next(i for i in rep["issues"] if i["code"] == "HEAD_CROPPED")
        self.assertIn("threshold", issue)
        self.assertIn("suggestion", issue)

    def test_camera_too_close_and_actor_too_large_detected(self):
        # Camera right inside the actor's face
        proj = {
            "schema_version": "1.1",
            "width": 1080,
            "height": 1920,
            "fps": 30,
            "shots": [
                {
                    "set": "studio",
                    "duration": 2.0,
                    "camera": {"eye": [0, 1.9, 0.55], "target": [0, 1.9, 0.0], "fov": 46},
                    "actors": [{"id": "hero", "action": "idle", "pos": [0, 0, 0]}],
                }
            ],
        }
        rep = _lint_dict(proj)
        codes = {i["code"] for i in rep["issues"]}
        self.assertFalse(rep["passed"])
        self.assertIn("CAMERA_TOO_CLOSE", codes, rep["issues"])
        self.assertIn("ACTOR_TOO_LARGE", codes, rep["issues"])

    def test_actor_too_small_detected(self):
        # Camera very far away so actor covers < 3% of frame
        proj = {
            "schema_version": "1.1",
            "width": 1080,
            "height": 1920,
            "fps": 30,
            "shots": [
                {
                    "set": "studio",
                    "duration": 2.0,
                    "camera": {"eye": [0, 2.0, 18.0], "target": [0, 1.4, 0.0], "fov": 50},
                    "actors": [{"id": "hero", "action": "idle", "pos": [0, 0, 0]}],
                }
            ],
        }
        rep = _lint_dict(proj)
        codes = {i["code"] for i in rep["issues"]}
        self.assertIn("ACTOR_TOO_SMALL", codes, rep["issues"])

    def test_overexposed_detected(self):
        # Deliberately blown-out custom set with extreme emission/lights
        proj = {
            "schema_version": "1.1",
            "width": 1080,
            "height": 1920,
            "fps": 30,
            "custom_sets": {
                "blast": {
                    "primitives": [
                        {"type": "box", "pos": [0, 1.5, -1.5], "size": [8, 8, 0.2], "color": [1, 1, 1], "emission": 8.0}
                    ],
                    "lighting": {"light_color": [5.0, 5.0, 5.0], "sky_horizon": [3.0, 3.0, 3.0]},
                }
            },
            "shots": [
                {
                    "set": "blast",
                    "duration": 2.0,
                    "camera": {"eye": [0, 1.8, 4.0], "target": [0, 1.5, 0], "fov": 48},
                    "actors": [{"id": "hero", "action": "idle", "pos": [0, 0, 0]}],
                }
            ],
        }
        rep = _lint_dict(proj)
        codes = {i["code"] for i in rep["issues"]}
        self.assertIn("OVEREXPOSED", codes, rep["issues"])

    def test_office_set_not_overexposed(self):
        proj = {
            "schema_version": "1.1",
            "width": 1080,
            "height": 1920,
            "fps": 30,
            "shots": [
                {
                    "set": "office",
                    "duration": 2.0,
                    "camera": {"eye": [0, 1.9, 4.0], "target": [0, 1.65, 0], "fov": 48},
                    "actors": [{"id": "hero", "action": "present", "pos": [0, 0, 0]}],
                }
            ],
        }
        rep = _lint_dict(proj)
        codes = {i["code"] for i in rep["issues"]}
        self.assertNotIn("OVEREXPOSED", codes, rep["issues"])
        self.assertTrue(rep["passed"], rep["issues"])

    def test_agents_md_example_passes_lint_cleanly(self):
        md = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        match = re.search(r"```json\s*(\{.*?\})\s*```", md, flags=re.DOTALL)
        self.assertIsNotNone(match, "No JSON example block found in AGENTS.md")
        example_proj = json.loads(match.group(1))
        rep = _lint_dict(example_proj)
        self.assertTrue(rep["passed"], f"AGENTS.md example failed lint: {rep['issues']}")
        self.assertEqual(rep["error_count"], 0, rep["issues"])
        self.assertEqual(rep["warning_count"], 0, rep["issues"])


if __name__ == "__main__":
    unittest.main()
