"""Phase F tests: all 10 new AI Agent CLI subcommands + 14-rule Animation QC & deterministic auto-fix."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pyreels.anim_qc import auto_fix_project, run_animation_qc

ROOT = Path(__file__).resolve().parents[1]
VOICE_MP3 = ROOT / "pyreels" / "town" / "elevenlabs_vo.mp3"
PIP_GLB = ROOT / "pyreels" / "town" / "pip.glb"


def run_cli(*args: str) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, "-m", "pyreels", *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=90,
    )
    raw = proc.stdout.strip() or proc.stderr.strip()
    return proc.returncode, json.loads(raw) if raw else {}


class TestAgentCliAndQcV12(unittest.TestCase):
    def test_character_rig_animation_and_lipsync_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            # character create / inspect / validate
            cfile = t / "alex.character.json"
            code, d = run_cli("character", "create", "--name", "Alex", "--style", "semi_realistic", "--preset", "survivor", "-o", str(cfile), "--json")
            self.assertEqual(code, 0, d)
            self.assertTrue(cfile.is_file())

            code, d = run_cli("character", "inspect", str(cfile), "--json")
            self.assertEqual(code, 0, d)
            self.assertEqual(d["character"]["style"], "semi_realistic")

            code, d = run_cli("character", "validate", str(cfile), "--json")
            self.assertEqual(code, 0, d)
            self.assertTrue(d["valid"])

            # animation list & preview
            code, d = run_cli("animation", "list", "--json")
            self.assertEqual(code, 0, d)
            self.assertGreaterEqual(d["count"], 100)

            code, d = run_cli("animation", "preview", "hold_flashlight", "-o", str(t / "anim_prev"), "--no-clip", "--width", "120", "--duration", "0.5", "--json")
            self.assertEqual(code, 0, d)
            self.assertTrue(Path(d["contact_sheet"]).is_file())

            # rig inspect & validate (Universal + glTF)
            code, d = run_cli("rig", "inspect", "--json")
            self.assertEqual(code, 0, d)
            self.assertGreaterEqual(d["bone_count"], 24)
            code, d = run_cli("rig", "validate", "--gltf", str(PIP_GLB), "--json")
            self.assertEqual(code, 0, d)
            self.assertTrue(d["valid"])

            # lipsync generate & inspect
            if VOICE_MP3.is_file():
                ls_file = t / "vo_lipsync.json"
                code, d = run_cli("lipsync", "generate", str(VOICE_MP3), "-o", str(ls_file), "--json")
                self.assertEqual(code, 0, d)
                self.assertTrue(ls_file.is_file())
                code, d = run_cli("lipsync", "inspect", str(ls_file), "--json")
                self.assertEqual(code, 0, d)
                self.assertGreater(d["summary"]["frame_count"], 30)

    def test_animation_qc_detects_defects_and_autofix_resolves(self):
        broken = {
            "schema_version": "1.1",
            "shots": [
                {
                    "set": "studio",
                    "duration": 1.0,
                    "camera": {"eye": [0, 1.9, 4.2], "target": [0, 1.65, 0], "fov": 48},
                    "props": [{"id": "box", "attached_to": "a", "grip_offset": [0.9, 0.0, 0.0]}],
                    "actors": [
                        {
                            "id": "a",
                            "action": "idle",
                            "pos": [0.0, 1.2, 0.0],  # FLOATING_CHARACTER
                            "pose": {"l_elbow": 4.5},  # INVALID_JOINT_ROTATION
                            "facial": {"smile": 3.0},  # EXCESSIVE_FACIAL_DEFORM
                            "look": [2.5, 0.0],        # UNNATURAL_EYE_MOVEMENT
                            "speech": [[0.1, 0.8]],    # MISSING_LIP_SYNC
                        },
                        {
                            "id": "b",
                            "action": "idle",
                            "pos": [0.1, 1.2, 0.0],    # CHARACTER_INTERSECTION with a
                        },
                    ],
                }
            ],
        }
        rep = run_animation_qc(broken)
        codes = {i["code"] for i in rep["issues"]}
        self.assertFalse(rep["passed"])
        for expected in ("FLOATING_CHARACTER", "INVALID_JOINT_ROTATION", "EXCESSIVE_FACIAL_DEFORM", "UNNATURAL_EYE_MOVEMENT", "MISSING_LIP_SYNC", "HAND_OBJECT_MISALIGNMENT", "CHARACTER_INTERSECTION"):
            self.assertIn(expected, codes, f"Missing QC rule {expected}; got {codes}")

        fixed, applied = auto_fix_project(broken)
        self.assertGreaterEqual(len(applied), 4)
        rep2 = run_animation_qc(fixed)
        self.assertTrue(rep2["passed"], rep2["issues"])


if __name__ == "__main__":
    unittest.main()
