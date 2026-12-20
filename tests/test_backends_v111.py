"""Step 5 backend registry tests: verify core decoupling from projects.town."""
from __future__ import annotations

import unittest
from pathlib import Path

from pyreels.backends import get_backend, list_backends, register_backend

ROOT = Path(__file__).resolve().parents[1]


class TestBackendRegistryV111(unittest.TestCase):
    def test_default_town_backend_registered(self):
        self.assertIn("town", list_backends())
        b = get_backend("town")
        self.assertEqual(b.name, "town")
        actions, gear, groups, mood = b.get_action_metadata()
        self.assertGreaterEqual(len(actions), 40)

    def test_custom_backend_registration(self):
        class DummyBackend:
            name = "dummy_test"

        register_backend("dummy_test", DummyBackend())
        self.assertIn("dummy_test", list_backends())
        self.assertEqual(get_backend("dummy_test").name, "dummy_test")

    def test_no_direct_projects_town_imports_in_core_modules(self):
        pyreels_dir = ROOT / "pyreels"
        offenders: list[str] = []
        for p in pyreels_dir.glob("*.py"):
            if p.name == "compat.py":
                continue
            text = p.read_text(encoding="utf-8")
            if "projects.town" in text or "pyreels.town" in text:
                offenders.append(p.name)
        self.assertEqual(offenders, [], f"Direct town imports found in core modules: {offenders}")


if __name__ == "__main__":
    unittest.main()
