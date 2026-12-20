"""Stage 2 tests: story.json compiler, templates, beat duration, Turkish planner, Shorts lint rules."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pyreels.town.automation import constrain_plan_output, plan
from pyreels.lint import lint_project
from pyreels.story import compile_story, estimate_line_duration

ROOT = Path(__file__).resolve().parents[1]


class TestStoryAndPlanningV11(unittest.TestCase):
    def test_word_count_duration_estimation(self):
        short_d = estimate_line_duration("Wait a second!")
        long_d = estimate_line_duration("In my town everyone has a secret rule that nobody dares to break at midnight.")
        self.assertGreater(long_d, short_d)
        self.assertGreaterEqual(short_d, 1.6)

    def test_all_four_templates_compile_and_validate(self):
        for tpl in ("story", "facts", "sketch", "quiz", "hikâye", "bilgi", "skeç"):
            story = {
                "title": "Test Short",
                "template": tpl,
                "scenes": [
                    {"beat": "hook", "line": "Stop scrolling right now!", "mood": "shock"},
                    {"beat": "body", "line": "Here is the surprising twist in our story.", "mood": "focus", "partner": "bob"},
                    {"beat": "cta", "line": "Follow for part two!", "mood": "happy"},
                ],
            }
            proj = compile_story(story)
            self.assertEqual(proj["schema_version"], "1.1")
            self.assertEqual(len(proj["shots"]), 3)
            self.assertLessEqual(proj["shots"][0]["duration"], 3.0)

    def test_cli_compile_command_json(self):
        story = {
            "title": "CLI Compile Test",
            "template": "quiz",
            "scenes": [
                {"line": "Can you guess what happens next?", "mood": "shock"},
                {"line": "Three, two, one, think fast!", "mood": "focus"},
                {"line": "Comment your answer below!", "mood": "happy"},
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            s_path = Path(tmp) / "story.json"
            o_path = Path(tmp) / "project.json"
            s_path.write_text(json.dumps(story), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-m", "pyreels", "compile", str(s_path), "-o", str(o_path), "--json"],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out = json.loads(proc.stdout)
            self.assertTrue(out["ok"])
            self.assertTrue(o_path.is_file())
            self.assertEqual(out["shot_count"], 3)

    def test_turkish_automation_plan_and_constraints(self):
        script = "Hücrede panik içinde şok olsun ve tepeden bak\nAtölyede sevinsin ve yakın çekim"
        proj = plan(script)
        self.assertEqual(proj["shots"][0]["set"], "cell")
        self.assertEqual(proj["shots"][0]["actors"][0]["action"], "panic")
        self.assertEqual(proj["shots"][0]["camera"]["move"], "top-down")
        self.assertEqual(proj["shots"][1]["set"], "shop")
        self.assertEqual(proj["shots"][1]["actors"][0]["action"], "celebrate")
        with self.assertRaises(ValueError):
            constrain_plan_output([{"text": "x", "action": "idle", "set": "studio", "seconds": 2, "evil_cmd": "rm"}])

    def test_shorts_lint_rules_aspect_duration_and_hook(self):
        bad_shorts = {
            "schema_version": "1.1",
            "mode": "motion_graphics",
            "width": 1920,
            "height": 1080,
            "fps": 30,
            "shots": [
                {"set": "none", "duration": 65.0, "subtitle": "Too long and landscape", "layers": [{"type": "title", "text": "X", "y": 0.02}]}
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad_shorts.json"
            p.write_text(json.dumps(bad_shorts), encoding="utf-8")
            report = lint_project(p, check_visual=False, shorts=True)
            rules = {i["rule"] for i in report["issues"]}
            self.assertFalse(report["passed"])
            self.assertIn("shorts.aspect_ratio", rules)
            self.assertIn("shorts.max_duration", rules)
            self.assertIn("shorts.hook_3s", rules)
            self.assertIn("shorts.safe_area", rules)


if __name__ == "__main__":
    unittest.main()
