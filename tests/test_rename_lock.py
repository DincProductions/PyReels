"""Step 2 rename lock tests: verify no stray `pyengine` strings, shim DeprecationWarning, and branding toggle."""
from __future__ import annotations

import importlib
import json
import subprocess
import sys
import unittest
import warnings
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[1]

# Only these paths are allowed to mention the legacy name `pyengine`
ALLOWED_LEGACY_PATHS = {
    "pyengine.py",
    "pyreels/compat.py",
    "pyproject.toml",
    "CHANGELOG.md",
    "docs/AGENT_LOG.md",
    "docs/MIGRATION_GUIDE.md",
    "PLAN.md",
    "PLAN_1_1_1.md",
    "PLAN_1_2.md",
    "tests/test_rename_lock.py",
}

SKIP_DIRS = {".git", "__pycache__", "assets-demo", "build", "dist", ".venv"}
TEXT_EXTS = {".py", ".md", ".yml", ".yaml", ".bat", ".txt", ".json", ".toml", ".glsl"}


class TestRenameLockV111(unittest.TestCase):
    def test_no_stray_pyengine_references(self):
        stray: list[str] = []
        for p in ROOT.rglob("*"):
            if p.is_dir():
                continue
            if any(part in SKIP_DIRS or part.endswith(".egg-info") for part in p.parts):
                continue
            if p.suffix.lower() not in TEXT_EXTS:
                continue
            rel = p.relative_to(ROOT).as_posix()
            if rel in ALLOWED_LEGACY_PATHS:
                continue
            try:
                content = p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            if "pyengine" in content.lower():
                stray.append(rel)
        self.assertEqual(stray, [], f"Found unexpected legacy 'pyengine' references in: {stray}")

    def test_legacy_pyengine_shim_warns_and_forwards(self):
        # Clear cached shim so DeprecationWarning is observed cleanly
        sys.modules.pop("pyengine", None)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            mod = importlib.import_module("pyengine")
            self.assertTrue(any(issubclass(w.category, DeprecationWarning) for w in caught))
            import pyreels

            self.assertEqual(mod.__version__, pyreels.__version__)
            # Submodule redirect check
            schema_mod = importlib.import_module("pyengine.schema")
            self.assertTrue(hasattr(schema_mod, "validate_project"))

    def test_legacy_pyengine_cli_forwards_with_warning(self):
        proc = subprocess.run(
            [sys.executable, "-m", "pyengine", "capabilities", "--json"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("deprecated", proc.stderr.lower())
        data = json.loads(proc.stdout)
        self.assertEqual(data["tool"], "pyreels")
        self.assertTrue(data["ok"])

    def test_branding_toggle_and_version_badge(self):
        import pyreels
        from pyreels.town.director import overlays

        self.assertEqual(pyreels.__version__, "1.5.1")
        shot = {"title": "DEMO", "index": "01", "set": "studio", "duration": 2.0}
        frame = np.zeros((320, 180, 3), dtype=np.uint8)

        scene_on = SimpleNamespace(current=(0.0, shot), lines=[], data={"branding": True})
        out_on = overlays(frame.copy(), 0.5, scene_on, False)
        self.assertGreater(int(out_on.max()), 100)

        scene_off = SimpleNamespace(current=(0.0, shot), lines=[], data={"branding": False})
        out_off = overlays(frame.copy(), 0.5, scene_off, False)
        np.testing.assert_array_equal(out_off, frame)


if __name__ == "__main__":
    unittest.main()
