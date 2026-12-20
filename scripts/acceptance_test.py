"""Automated clean-room acceptance test following ONLY AGENTS.md:
doctor -> capabilities -> write 20s project -> validate -> preview -> lint -> (if GPU/GL) render.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_step(args: list[str]) -> tuple[int, dict, float]:
    t0 = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, "-m", "pyreels", *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=240,
    )
    dt = time.perf_counter() - t0
    raw = proc.stdout.strip() or proc.stderr.strip()
    data = json.loads(raw) if raw else {}
    return proc.returncode, data, round(dt, 3)


def main() -> int:
    report: dict = {"steps": []}
    with tempfile.TemporaryDirectory(prefix="pyreels_accept_") as tmp:
        tmp_dir = Path(tmp)

        # 1. doctor
        code, doc, dt = run_step(["doctor", "--json"])
        report["steps"].append({"step": "doctor", "exit_code": code, "elapsed_s": dt, "gl_mode": doc.get("opengl", {}).get("mode"), "gl_renderer": doc.get("opengl", {}).get("renderer")})
        assert code == 0 and doc.get("ok"), f"doctor failed: {doc}"

        # 2. capabilities
        code, cap, dt = run_step(["capabilities", "--json"])
        report["steps"].append({"step": "capabilities", "exit_code": code, "elapsed_s": dt, "action_count": len(cap.get("actions", {}))})
        assert code == 0 and cap.get("ok"), f"capabilities failed: {cap}"

        # 3. Write a 20-second vertical Shorts project using discovered capabilities
        project = {
            "schema_version": "1.1",
            "mode": "3d",
            "width": 1080,
            "height": 1920,
            "fps": 15,
            "shots": [
                {
                    "title": "HOOK",
                    "subtitle": "Everyone froze when the alarm rang.",
                    "set": "studio",
                    "duration": 3.0,
                    "camera": {"move": "push-in", "fov": 48},
                    "actors": [{"id": "hero", "action": "panic", "mood": "shock", "costume": "streetwear", "pos": [0, 0, 0]}],
                },
                {
                    "title": "RISING",
                    "subtitle": "Ten seconds left to choose.",
                    "set": "room",
                    "duration": 10.0,
                    "camera": {"move": "over-shoulder", "fov": 50},
                    "actors": [{"id": "hero", "preset": "shock_to_focus", "costume": "streetwear", "pos": [0, 0, 0]}],
                },
                {
                    "title": "PAYOFF",
                    "subtitle": "Follow for Part 2!",
                    "set": "violet",
                    "duration": 7.0,
                    "camera": {"move": "close-up", "fov": 50},
                    "actors": [{"id": "hero", "action": "present", "mood": "smirk", "costume": "streetwear", "pos": [0, 0, 0]}],
                },
            ],
        }
        proj_path = tmp_dir / "short_20s.json"
        proj_path.write_text(json.dumps(project, indent=2), encoding="utf-8")

        # 4. validate
        code, val, dt = run_step(["validate", str(proj_path), "--json"])
        report["steps"].append({"step": "validate", "exit_code": code, "elapsed_s": dt, "valid": val.get("valid"), "duration_s": val.get("total_duration_s")})
        assert code == 0 and val.get("valid"), f"validate failed: {val}"

        # 5. preview (contact sheet + low-res mp4 + serverless preview.html)
        prev_dir = tmp_dir / "preview"
        code, prev, dt = run_step(["preview", str(proj_path), "-o", str(prev_dir), "--width", "180", "--fps", "6", "--tiles", "6", "--json"])
        report["steps"].append({
            "step": "preview",
            "exit_code": code,
            "elapsed_s": dt,
            "contact_sheet_exists": Path(prev.get("contact_sheet", "")).is_file(),
            "preview_html_exists": Path(prev.get("preview_html", "")).is_file(),
            "preview_clip_exists": Path(prev.get("preview_clip", "")).is_file(),
        })
        assert code == 0 and prev.get("ok"), f"preview failed: {prev}"

        # 6. lint
        code, lnt, dt = run_step(["lint", str(proj_path), "--width", "144", "--json"])
        report["steps"].append({"step": "lint", "exit_code": code, "elapsed_s": dt, "passed": lnt.get("passed"), "warnings": lnt.get("warning_count")})
        assert code == 0 and lnt.get("passed"), f"lint failed: {lnt}"

        # 7. render (if hardware GPU available, render 20s MP4 at 270x480@15fps to prove resumable render end-to-end)
        if doc.get("opengl", {}).get("mode") == "hardware_gpu":
            out_mp4 = tmp_dir / "short_20s.mp4"
            code, ren, dt = run_step([
                "render", str(proj_path), "-o", str(out_mp4),
                "--width", "270", "--height", "480", "--fps", "15", "--json",
            ])
            report["steps"].append({
                "step": "render",
                "exit_code": code,
                "elapsed_s": dt,
                "status": ren.get("status"),
                "total_frames": ren.get("total_frames"),
                "output_bytes": ren.get("output_bytes"),
            })
            assert code == 0 and ren.get("status") == "complete" and out_mp4.is_file(), f"render failed: {ren}"
        else:
            report["steps"].append({"step": "render", "skipped": True, "reason": "No hardware GPU detected."})

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
