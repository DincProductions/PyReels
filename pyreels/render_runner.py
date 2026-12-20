"""Shared project rendering, real-frame timing estimation, and resumable chunked render."""
from __future__ import annotations

import hashlib
import json
import subprocess
import time
from pathlib import Path
from typing import Any

import imageio_ffmpeg
import numpy as np
from PIL import Image

from .errors import EXIT_RENDER, PyReelsError


def _project_hash(data: dict[str, Any], width: int, height: int, fps: int, clean: bool) -> str:
    blob = json.dumps({"project": data, "w": width, "h": height, "fps": fps, "clean": clean}, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def render_single_frame_rgb(
    project_path: Path,
    t: float,
    width: int,
    height: int,
    *,
    clean: bool = False,
    engine=None,
    proj=None,
    want_passes: bool = False,
) -> tuple[np.ndarray, dict[str, Any] | None]:
    """Render one frame (RGB uint8) of a 3D or motion_graphics project."""
    from .backends import get_backend

    backend = get_backend("town")
    raw = json.loads(Path(project_path).read_text(encoding="utf-8-sig"))
    mode = raw.get("mode", "3d")

    if mode == "2d":
        from .engine2d import render_2d_frame

        rgb = render_2d_frame(raw, t, width, height, base_dir=Path(project_path).resolve().parent, clean=clean)
        return rgb, None

    if mode == "motion_graphics" or all(s.get("set") == "none" for s in raw.get("shots", [])):
        from .layers2d import render_motion_graphics_frame

        rgb = render_motion_graphics_frame(raw, t, width, height, base_dir=Path(project_path).resolve().parent)
        return rgb, None

    if engine is None:
        engine = backend.create_engine(width, height)
    if proj is None:
        proj = backend.load_project(engine, Path(project_path))

    objects, cam, style, post = proj.evaluate(t)
    rgb = engine.render_frame(objects, cam, style, post, t)
    passes = engine.passes(objects, cam) if want_passes else None
    if raw.get("actors2d") or any(s.get("actors2d") for s in raw.get("shots", [])):
        from .hybrid25d import composite_hybrid_actors_2d

        rgb = composite_hybrid_actors_2d(rgb, raw, cam, t)
    if not clean:
        rgb = backend.apply_overlays(rgb, t, proj, clean)
    if raw.get("layers") or any(s.get("layers") for s in raw.get("shots", [])):
        from .layers2d import composite_project_layers

        rgb = composite_project_layers(rgb, raw, t, base_dir=Path(project_path).resolve().parent)
    if raw.get("subtitles") or any(s.get("subtitles") for s in raw.get("shots", [])):
        from .subtitles import composite_subtitles_2d

        rgb = composite_subtitles_2d(rgb, raw, t)
    return rgb, passes


def estimate_render(
    project_path: Path,
    *,
    target_width: int = 1080,
    target_height: int = 1920,
    fps: int = 30,
    probe_width: int = 270,
    samples: int = 3,
) -> dict[str, Any]:
    """Measure real per-frame render time on this machine and extrapolate to target resolution."""
    from .backends import get_backend

    backend = get_backend("town")
    raw = json.loads(Path(project_path).read_text(encoding="utf-8-sig"))
    from .limits import duration
    total_dur = duration(raw.get("shots", []))
    total_frames = max(1, int(round(total_dur * fps)))
    probe_height = max(16, int(round(probe_width * target_height / target_width)) // 2 * 2)

    is_2d = raw.get("mode") in ("2d", "motion_graphics") or all(s.get("set") == "none" for s in raw.get("shots", []))
    engine = None if is_2d else backend.create_engine(probe_width, probe_height)
    proj = None if is_2d else backend.load_project(engine, Path(project_path))

    times = [total_dur * (i + 0.5) / max(1, samples) for i in range(samples)]
    durations: list[float] = []
    try:
        for t in times:
            t0 = time.perf_counter()
            render_single_frame_rgb(project_path, t, probe_width, probe_height, engine=engine, proj=proj)
            durations.append(time.perf_counter() - t0)
    finally:
        if engine is not None:
            engine.ctx.release()

    avg_probe = sum(durations) / max(1, len(durations))
    # Empirical scaling: CPU scene setup stays constant (~35%), GPU fillrate scales with pixel ratio (~65%)
    pixel_ratio = (target_width * target_height) / float(probe_width * probe_height)
    scale_factor = 0.35 + 0.65 * (pixel_ratio ** 0.75)
    est_per_frame = avg_probe * scale_factor
    est_total = est_per_frame * total_frames

    return {
        "project": str(project_path),
        "total_duration_s": round(total_dur, 3),
        "fps": fps,
        "total_frames": total_frames,
        "probe_resolution": [probe_width, probe_height],
        "target_resolution": [target_width, target_height],
        "measured_probe_sec_per_frame": round(avg_probe, 4),
        "estimated_target_sec_per_frame": round(est_per_frame, 4),
        "estimated_total_seconds": round(est_total, 2),
        "recommended_chunks_300s": max(1, int((est_total // 240) + 1)),
    }


def render_project_resumable(
    project_path: Path,
    output_mp4: Path,
    *,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    clean: bool = False,
    cache_dir: Path | None = None,
    max_seconds: float | None = None,
    chunk_frames: int | None = None,
) -> dict[str, Any]:
    """Chunked, resumable frame-cached renderer with manifest.json."""
    from .backends import get_backend

    backend = get_backend("town")
    project_path = Path(project_path).resolve()
    output_mp4 = Path(output_mp4).resolve()
    raw = json.loads(project_path.read_text(encoding="utf-8-sig"))

    from .limits import duration
    total_dur = duration(raw.get("shots", []))
    total_frames = max(1, int(round(total_dur * fps)))
    from . import __version__
    dependencies={'version':__version__}
    for key in ('voice','audio','captions'):
        if raw.get(key):
            with (project_path.parent/raw[key]).open('rb') as f:
                dependencies[key]=hashlib.file_digest(f,'sha256').hexdigest()
    sig = _project_hash([raw,dependencies], width, height, fps, clean)

    cache_root = Path(cache_dir).resolve() if cache_dir else output_mp4.parent / f".pyreels_cache_{output_mp4.stem}"
    frames_dir = cache_root / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = cache_root / "manifest.json"

    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("signature") != sig:
            # Project changed: invalidate cached frames safely
            for f in frames_dir.glob("frame_*.png"):
                f.unlink(missing_ok=True)
            manifest = {}
    else:
        manifest = {}

    manifest.setdefault("signature", sig)
    manifest.setdefault("project", str(project_path))
    manifest.setdefault("width", width)
    manifest.setdefault("height", height)
    manifest.setdefault("fps", fps)
    manifest.setdefault("total_frames", total_frames)
    manifest.setdefault("completed_frames", 0)

    is_2d = raw.get("mode") in ("2d", "motion_graphics") or all(s.get("set") == "none" for s in raw.get("shots", []))
    engine = None if is_2d else backend.create_engine(width, height)
    proj = None if is_2d else backend.load_project(engine, Path(project_path))

    t_start = time.perf_counter()
    rendered_this_run = 0
    skipped_cached = 0
    paused = False

    try:
        for idx in range(total_frames):
            frame_file = frames_dir / f"frame_{idx:06d}.png"
            if frame_file.is_file() and frame_file.stat().st_size > 0:
                skipped_cached += 1
                continue

            if chunk_frames is not None and rendered_this_run >= chunk_frames:
                paused = True
                break
            if max_seconds is not None and rendered_this_run > 0 and (time.perf_counter() - t_start) >= max_seconds:
                paused = True
                break

            t = idx / float(fps)
            rgb, _ = render_single_frame_rgb(
                project_path, t, width, height, clean=clean, engine=engine, proj=proj
            )
            Image.fromarray(rgb).save(frame_file)
            rendered_this_run += 1
    except Exception as exc:  # noqa: BLE001
        raise PyReelsError(f"Render failed: {exc}", code="RENDER_ERROR", exit_code=EXIT_RENDER) from exc
    finally:
        if engine is not None:
            engine.ctx.release()

    completed = sum(1 for idx in range(total_frames) if (frames_dir / f"frame_{idx:06d}.png").is_file())
    manifest["completed_frames"] = completed
    manifest["status"] = "complete" if completed >= total_frames else "in_progress"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    elapsed = time.perf_counter() - t_start
    result: dict[str, Any] = {
        "status": manifest["status"],
        "project": str(project_path),
        "output": str(output_mp4),
        "cache_dir": str(cache_root),
        "manifest": str(manifest_path),
        "total_frames": total_frames,
        "completed_frames": completed,
        "rendered_this_run": rendered_this_run,
        "cached_frames_reused": skipped_cached,
        "elapsed_seconds": round(elapsed, 3),
        "resumable": True,
    }

    if completed >= total_frames:
        output_mp4.parent.mkdir(parents=True, exist_ok=True)
        ff = imageio_ffmpeg.get_ffmpeg_exe()
        cmd = [
            ff, "-y", "-v", "error", "-nostdin",
            "-framerate", str(fps),
            "-i", str(frames_dir / "frame_%06d.png"),
        ]
        audio_rel = raw.get("audio") or raw.get("voice")
        if audio_rel:
            audio_path = (project_path.parent / audio_rel).resolve()
            if audio_path.is_file():
                cmd += ["-i", str(audio_path), "-map","0:v:0","-map","1:a:0","-af","apad","-t",str(total_frames/fps), "-c:a", "aac", "-b:a", "192k"]
        cmd += [
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(output_mp4),
        ]
        subprocess.run(cmd, check=True)
        result["output_exists"] = output_mp4.is_file()
        result["output_bytes"] = output_mp4.stat().st_size if output_mp4.is_file() else 0
    else:
        result["paused"] = paused
        result["next_action"] = "Re-run the exact same 'pyreels render' command to continue from cached frames."

    return result
