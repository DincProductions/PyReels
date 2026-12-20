"""Tests for PyReels v1.5 Viral YouTube Shorts 2D Templates & CLI integration."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pyreels.engine2d import render_2d_frame
from pyreels.schema import validate_project
from pyreels.shorts_templates import build_shorts_template, list_shorts_templates

ROOT = Path(__file__).resolve().parents[1]


class TestShortsTemplatesV15(unittest.TestCase):
    def test_all_6_templates_validate_and_render(self):
        tpls = list_shorts_templates()
        self.assertGreaterEqual(len(tpls), 6)
        for meta in tpls:
            proj = build_shorts_template(meta["name"], title="TEST HOOK")
            rep = validate_project(proj, check_files=False)
            self.assertTrue(rep["valid"], f"Template {meta['name']} invalid: {rep['errors']}")
            rgb = render_2d_frame(proj, 1.0, 180, 320)
            self.assertEqual(rgb.shape, (320, 180, 3))
            self.assertGreater(int(rgb.max()), 50)

    def test_cli_template_list_and_create(self):
        proc = subprocess.run(
            [sys.executable, "-m", "pyreels", "template", "list", "--json"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertTrue(data["ok"])
        self.assertGreaterEqual(data["count"], 6)

        with tempfile.TemporaryDirectory() as tmp:
            out_json = Path(tmp) / "quiz.json"
            proc2 = subprocess.run(
                [sys.executable, "-m", "pyreels", "template", "create", "quiz_countdown", "-o", str(out_json), "--json"],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(proc2.returncode, 0, proc2.stderr)
            self.assertTrue(out_json.is_file())
            loaded = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(loaded["mode"], "2d")


if __name__ == "__main__":
    unittest.main()
