"""Clean-venv packaging acceptance check:
1. Create a fresh temporary venv (--system-site-packages to reuse heavy binary wheels if already installed).
2. Run `pip install --no-deps .` from the repo root.
3. From a working directory OUTSIDE the repo, run:
   doctor, capabilities, schema, validate, preview, lint
   and verify every command exits with code 0 and valid JSON.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _venv_bin(venv_dir: Path, name: str) -> Path:
    if os.name == "nt":
        for ext in (".exe", ".cmd", ".bat", ""):
            p = venv_dir / "Scripts" / f"{name}{ext}"
            if p.is_file():
                return p
        return venv_dir / "Scripts" / f"{name}.exe"
    return venv_dir / "bin" / name


def run_install_check(repo_root: Path = ROOT, cli_name: str = "pyreels") -> dict:
    with tempfile.TemporaryDirectory(prefix="pyreels_install_check_") as tmp:
        tmp_path = Path(tmp)
        venv_dir = tmp_path / "venv"
        outside_dir = tmp_path / "outside_workdir"
        outside_dir.mkdir(parents=True, exist_ok=True)

        # Create clean venv (system-site-packages avoids re-downloading numpy/scipy/opencv/moderngl in CI/local)
        builder = venv.EnvBuilder(system_site_packages=True, with_pip=True)
        builder.create(str(venv_dir))
        py_exe = _venv_bin(venv_dir, "python")

        # Install package from repo_root without reinstalling system deps
        install_proc = subprocess.run(
            [str(py_exe), "-m", "pip", "install", "--no-deps", str(repo_root)],
            cwd=str(outside_dir),
            capture_output=True,
            text=True,
            timeout=180,
        )
        if install_proc.returncode != 0:
            raise RuntimeError(
                f"pip install failed (exit {install_proc.returncode}):\n{install_proc.stdout}\n{install_proc.stderr}"
            )

        cli_exe = _venv_bin(venv_dir, cli_name)
        if not cli_exe.is_file():
            raise RuntimeError(f"Installed CLI script not found: {cli_exe}")

        # Write a minimal valid project OUTSIDE the repo
        proj = {
            "schema_version": "1.1",
            "mode": "3d",
            "width": 1080,
            "height": 1920,
            "fps": 12,
            "shots": [
                {
                    "title": "INSTALL CHECK",
                    "subtitle": "Out-of-repo smoke test",
                    "set": "studio",
                    "duration": 0.5,
                    "camera": {"eye": [0, 1.9, 4.2], "target": [0, 1.65, 0], "fov": 48},
                    "actors": [{"id": "hero", "action": "idle", "mood": "happy", "pos": [0, 0, 0]}],
                }
            ],
        }
        proj_path = outside_dir / "outside_project.json"
        proj_path.write_text(json.dumps(proj, indent=2), encoding="utf-8")
        prev_dir = outside_dir / "preview_out"

        commands = [
            ("doctor", [str(cli_exe), "doctor", "--json"]),
            ("capabilities", [str(cli_exe), "capabilities", "--json"]),
            ("schema", [str(cli_exe), "schema", "--json"]),
            ("validate", [str(cli_exe), "validate", str(proj_path), "--json"]),
            ("preview", [str(cli_exe), "preview", str(proj_path), "-o", str(prev_dir), "--width", "144", "--tiles", "2", "--no-clip", "--json"]),
            ("lint", [str(cli_exe), "lint", str(proj_path), "--width", "120", "--json"]),
        ]

        results = {}
        env = {**os.environ}
        env.pop("PYTHONPATH", None)

        for name, cmd in commands:
            proc = subprocess.run(
                cmd,
                cwd=str(outside_dir),
                env=env,
                capture_output=True,
                text=True,
                timeout=120,
            )
            if proc.returncode != 0:
                raise RuntimeError(
                    f"Command '{name}' failed from outside repo (exit {proc.returncode}):\n"
                    f"STDOUT: {proc.stdout}\nSTDERR: {proc.stderr}"
                )
            data = json.loads(proc.stdout)
            if not data.get("ok"):
                raise RuntimeError(f"Command '{name}' returned ok=false: {data}")
            results[name] = {"exit_code": proc.returncode, "ok": True}

        return {
            "ok": True,
            "cli": cli_name,
            "outside_dir": str(outside_dir),
            "commands": results,
        }


def main() -> int:
    cli = sys.argv[1] if len(sys.argv) > 1 else "pyreels"
    res = run_install_check(ROOT, cli_name=cli)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
