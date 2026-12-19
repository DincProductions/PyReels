"""Build PyReels_v1_1_1_lite.zip (< 5 MB) and verify clean-room extract -> lite unittest -> venv pip install -> outside-repo AGENTS.md flow."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
import venv
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_ZIP = ROOT.parent / "PyReels_v1_2_lite.zip"


def build_lite_zip() -> tuple[Path, float, int]:
    skip_dirs = {"assets-demo", "__pycache__", ".git", ".pytest_cache", "build", "dist", ".venv", "preview"}
    count = 0
    with zipfile.ZipFile(OUT_ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in sorted(ROOT.rglob("*")):
            if p.is_dir():
                continue
            if any(part in skip_dirs or part.endswith(".egg-info") or part.startswith(".pyreels_cache") for part in p.parts):
                continue
            if p.suffix in (".pyc", ".pyo", ".zip", ".mp4"):
                continue
            if p.name == "dialogue.wav":
                continue
            zf.write(p, p.relative_to(ROOT))
            count += 1
    size_mb = round(OUT_ZIP.stat().st_size / (1024 * 1024), 2)
    return OUT_ZIP, size_mb, count


def _venv_bin(venv_dir: Path, name: str) -> Path:
    if os.name == "nt":
        for ext in (".exe", ".cmd", ".bat", ""):
            p = venv_dir / "Scripts" / f"{name}{ext}"
            if p.is_file():
                return p
        return venv_dir / "Scripts" / f"{name}.exe"
    return venv_dir / "bin" / name


def main() -> int:
    zip_path, size_mb, file_count = build_lite_zip()
    assert size_mb < 5.0, f"Lite zip too large: {size_mb} MB"

    report: dict = {
        "lite_zip": str(zip_path),
        "size_mb": size_mb,
        "file_count": file_count,
        "steps": [],
    }

    with tempfile.TemporaryDirectory(prefix="pyreels_lite_e2e_") as tmp:
        tmp_path = Path(tmp)
        extracted = tmp_path / "extracted"
        venv_dir = tmp_path / "venv"
        outside = tmp_path / "outside_workdir"
        extracted.mkdir()
        outside.mkdir()

        # 1. Extract lite zip
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(extracted)

        # 2. Run unittest discover -v inside extracted lite package (assets-demo absent)
        t0 = time.perf_counter()
        env_lite = {**os.environ, "PYREELS_SKIP_VENV_INSTALL": "1"}
        env_lite.pop("PYTHONPATH", None)
        ut = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-v"],
            cwd=str(extracted),
            env=env_lite,
            capture_output=True,
            text=True,
            timeout=180,
        )
        ut_dt = round(time.perf_counter() - t0, 2)
        summary_lines = [ln for ln in (ut.stdout + "\n" + ut.stderr).splitlines() if ln.startswith(("Ran ", "OK", "FAILED"))]
        report["lite_unittest"] = {
            "exit_code": ut.returncode,
            "elapsed_s": ut_dt,
            "summary": summary_lines[-2:] if summary_lines else [],
        }
        assert ut.returncode == 0, f"Lite unittest failed:\n{ut.stdout}\n{ut.stderr}"

        # 3. Create clean venv and pip install extracted lite package
        builder = venv.EnvBuilder(system_site_packages=True, with_pip=True)
        builder.create(str(venv_dir))
        py_exe = _venv_bin(venv_dir, "python")
        inst = subprocess.run(
            [str(py_exe), "-m", "pip", "install", "--no-deps", str(extracted)],
            cwd=str(outside),
            capture_output=True,
            text=True,
            timeout=180,
        )
        assert inst.returncode == 0, f"pip install failed:\n{inst.stdout}\n{inst.stderr}"
        cli_exe = _venv_bin(venv_dir, "pyreels")
        assert cli_exe.is_file(), f"pyreels CLI not found at {cli_exe}"

        # 4. Run AGENTS.md workflow from OUTSIDE the extracted repo
        env_out = {**os.environ}
        env_out.pop("PYTHONPATH", None)

        def run_cli(label: str, args: list[str]) -> dict:
            ts0 = time.perf_counter()
            proc = subprocess.run(
                [str(cli_exe), *args],
                cwd=str(outside),
                env=env_out,
                capture_output=True,
                text=True,
                timeout=240,
            )
            dt = round(time.perf_counter() - ts0, 3)
            data = json.loads(proc.stdout) if proc.stdout.strip() else {}
            report["steps"].append({"step": label, "exit_code": proc.returncode, "elapsed_s": dt, "ok": data.get("ok")})
            assert proc.returncode == 0 and data.get("ok"), f"{label} failed (code {proc.returncode}): {proc.stdout}\n{proc.stderr}"
            return data

        doc = run_cli("doctor", ["doctor", "--json"])
        cap = run_cli("capabilities", ["capabilities", "--json"])

        # Extract the exact 20s project JSON from AGENTS.md
        md = (extracted / "AGENTS.md").read_text(encoding="utf-8")
        m = re.search(r"```json\s*(\{.*?\})\s*```", md, flags=re.DOTALL)
        assert m, "AGENTS.md JSON example missing"
        proj_path = outside / "agents_20s.json"
        proj_path.write_text(m.group(1), encoding="utf-8")

        val = run_cli("validate", ["validate", str(proj_path), "--json"])
        prev_dir = outside / "preview_out"
        prev = run_cli("preview", ["preview", str(proj_path), "-o", str(prev_dir), "--width", "180", "--fps", "6", "--tiles", "6", "--json"])
        lnt = run_cli("lint", ["lint", str(proj_path), "--width", "144", "--json"])

        if doc.get("opengl", {}).get("mode") == "hardware_gpu":
            out_mp4 = outside / "agents_20s.mp4"
            ren = run_cli("render", ["render", str(proj_path), "-o", str(out_mp4), "--width", "270", "--height", "480", "--fps", "12", "--json"])
            report["render_output_bytes"] = ren.get("output_bytes")
            report["render_total_frames"] = ren.get("total_frames")

        report["gl_renderer"] = doc.get("opengl", {}).get("renderer")
        report["action_count"] = len(cap.get("actions", {}))
        report["lint_errors"] = lnt.get("error_count")
        report["lint_warnings"] = lnt.get("warning_count")

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
