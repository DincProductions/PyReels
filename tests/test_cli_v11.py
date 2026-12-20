"""Stage 1 tests: unified CLI, doctor, capabilities, schema, validate, estimate, preview, lint, resumable render."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RC_JSON = ROOT / "pyreels" / "town" / "rc.json"


def run_cli(*args: str) -> tuple[int, dict, str]:
    proc = subprocess.run(
        [sys.executable, "-m", "pyreels.cli", *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=120,
    )
    payload = {}
    if proc.stdout.strip():
        payload = json.loads(proc.stdout)
    elif proc.stderr.strip():
        try:
            payload = json.loads(proc.stderr)
        except json.JSONDecodeError:
            payload = {}
    return proc.returncode, payload, proc.stderr


class TestCliV11(unittest.TestCase):
    def test_doctor_json(self):
        code, data, _ = run_cli("doctor", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(data["api_version"], "1.1")
        self.assertTrue(data["ok"])
        self.assertIn("opengl", data)
        self.assertIn("ffmpeg", data)
        self.assertIn("optional_packages", data)

    def test_capabilities_json(self):
        code, data, _ = run_cli("capabilities", "--json")
        self.assertEqual(code, 0)
        self.assertGreaterEqual(len(data["actions"]), 40)
        self.assertIn("panic", data["actions"])
        self.assertIn("push-in", data["camera_moves"])
        self.assertIn("room", data["sets"])

    def test_schema_json(self):
        code, data, _ = run_cli("schema", "--json")
        self.assertEqual(code, 0)
        schema = data["schema"]
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertIn("shots", schema["properties"])

    def test_validate_legacy_rc_json_passes_with_migration(self):
        code, data, _ = run_cli("validate", str(RC_JSON), "--json")
        self.assertEqual(code, 0, data)
        self.assertTrue(data["valid"])
        self.assertTrue(len(data["migration_notes"]) >= 1)

    def test_validate_reports_all_errors_suggestions_and_path_allowlist(self):
        bad = {
            "schema_version": "1.1",
            "audio": "../outside_secret.wav",
            "shots": [
                {
                    "set": "studoi",
                    "duration": -2,
                    "camera": {"eye": [0, 2, 4], "target": [0, 1, 0], "fov": 200},
                    "actors": [{"id": "a", "action": "panik", "mood": "shok", "hair": "baldd"}],
                }
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.json"
            p.write_text(json.dumps(bad), encoding="utf-8")
            code, data, _ = run_cli("validate", str(p), "--json")
            self.assertEqual(code, 2)
            self.assertFalse(data["valid"])
            paths = {e["path"] for e in data["errors"]}
            self.assertIn("/audio", paths)
            self.assertIn("/shots/0/set", paths)
            self.assertIn("/shots/0/duration", paths)
            self.assertIn("/shots/0/camera/fov", paths)
            self.assertIn("/shots/0/actors/0/action", paths)
            self.assertIn("/shots/0/actors/0/mood", paths)
            act_err = next(e for e in data["errors"] if e["path"] == "/shots/0/actors/0/action")
            self.assertIn("panic", act_err.get("did_you_mean", []))

    def test_estimate_preview_lint_and_resumable_render(self):
        mini = {
            "schema_version": "1.1",
            "width": 1080,
            "height": 1920,
            "fps": 12,
            "shots": [
                {
                    "title": "HOOK",
                    "subtitle": "Short test shot",
                    "set": "studio",
                    "duration": 0.34,
                    "camera": {"eye": [0, 1.9, 4.2], "target": [0, 1.65, 0], "fov": 48},
                    "actors": [{"id": "josh", "action": "idle", "mood": "happy", "pos": [0, 0, 0]}],
                }
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            proj = tmp_dir / "mini.json"
            proj.write_text(json.dumps(mini), encoding="utf-8")

            # Estimate
            code, est, _ = run_cli("estimate", str(proj), "--samples", "2", "--probe-width", "120", "--json")
            self.assertEqual(code, 0, est)
            self.assertGreater(est["measured_probe_sec_per_frame"], 0)

            # Preview
            prev_dir = tmp_dir / "prev"
            code, prev, _ = run_cli("preview", str(proj), "-o", str(prev_dir), "--width", "144", "--tiles", "2", "--fps", "5", "--json")
            self.assertEqual(code, 0, prev)
            self.assertTrue(Path(prev["contact_sheet"]).is_file())
            self.assertTrue(Path(prev["preview_html"]).is_file())
            self.assertTrue(Path(prev["preview_clip"]).is_file())

            # Lint
            code, lint, _ = run_cli("lint", str(proj), "--width", "120", "--json")
            self.assertEqual(code, 0, lint)
            self.assertTrue(lint["passed"])
            self.assertEqual(len(lint["metrics"]["shots"]), 1)
            self.assertGreater(lint["metrics"]["shots"][0]["actor_coverage"], 0.01)

            # Resumable render in 2 chunks (2 frames + 2 frames = 4 frames total)
            out_mp4 = tmp_dir / "out.mp4"
            cache_dir = tmp_dir / "cache"
            code1, r1, _ = run_cli(
                "render", str(proj), "-o", str(out_mp4),
                "--width", "144", "--height", "256", "--fps", "12",
                "--cache-dir", str(cache_dir), "--chunk-frames", "2", "--json",
            )
            self.assertEqual(code1, 0, r1)
            self.assertEqual(r1["status"], "in_progress")
            self.assertEqual(r1["completed_frames"], 2)

            code2, r2, _ = run_cli(
                "render", str(proj), "-o", str(out_mp4),
                "--width", "144", "--height", "256", "--fps", "12",
                "--cache-dir", str(cache_dir), "--chunk-frames", "5", "--json",
            )
            self.assertEqual(code2, 0, r2)
            self.assertEqual(r2["status"], "complete")
            self.assertEqual(r2["cached_frames_reused"], 2)
            self.assertTrue(out_mp4.is_file())
            self.assertGreater(out_mp4.stat().st_size, 500)


if __name__ == "__main__":
    unittest.main()
