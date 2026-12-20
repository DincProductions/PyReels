"""Step 1 packaging tests: verify pyproject includes pyreels.town + clean venv outside-repo CLI check."""
from __future__ import annotations

import os
import tomllib
import unittest
from pathlib import Path

from scripts.install_check import run_install_check

ROOT = Path(__file__).resolve().parents[1]


class TestPackagingV111(unittest.TestCase):
    def test_pyproject_includes_projects_and_package_data(self):
        data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        find_inc = data["tool"]["setuptools"]["packages"]["find"]["include"]
        self.assertTrue(any("pyreels" in p for p in find_inc), find_inc)
        self.assertEqual(data["project"]["license"], "MIT")
        self.assertIn("LICENSE", data["project"]["license-files"])
        self.assertTrue((ROOT / "LICENSE").is_file())
        self.assertTrue((ROOT / "THIRD_PARTY.md").is_file())
        pkg_data = data["tool"]["setuptools"]["package-data"]
        self.assertIn("pyreels.town", pkg_data)
        self.assertIn("*.json", pkg_data["pyreels.town"])
        self.assertIn("glsl/*.glsl", pkg_data["pyreels.town"])

    @unittest.skipIf(os.getenv("PYREELS_SKIP_VENV_INSTALL") == "1", "Skipped by env override")
    def test_clean_venv_install_and_outside_repo_cli(self):
        data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        scripts = data["project"]["scripts"]
        cli_name = "pyreels" if "pyreels" in scripts else "pyreels"
        res = run_install_check(ROOT, cli_name=cli_name)
        self.assertTrue(res["ok"])
        for cmd in ("doctor", "capabilities", "schema", "validate", "preview", "lint"):
            self.assertEqual(res["commands"][cmd]["exit_code"], 0)


if __name__ == "__main__":
    unittest.main()
