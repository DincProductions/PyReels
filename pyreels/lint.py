"""Automated visual, framing (AOV mask), depth, exposure, audio, subtitle, and Shorts compliance linter."""
from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path
from typing import Any

import imageio_ffmpeg
import numpy as np

from .render_runner import render_single_frame_rgb

# Explicit lint thresholds (exposed in JSON issues)
THRESHOLDS = {
    "HEAD_CROPPED": 0.015,           # max ratio of top-edge band occupied by actor
    "ACTOR_TOO_LARGE": 0.65,         # max actor frame coverage
    "ACTOR_TOO_SMALL": 0.03,         # min actor frame coverage
    "ACTOR_MISSING": 0.005,          # min coverage to consider actor present
    "CAMERA_TOO_CLOSE": 0.75,        # min meters from camera to actor surface
    "CAMERA_GEOMETRY_INTERSECTION": 0.15,  # max ratio of pixels < 0.25m
    "OVEREXPOSED_LUMA": 205.0,       # max mean frame luminance (0-255)
    "OVEREXPOSED_BLOWN": 0.18,       # max ratio of blown pixels (luma >= 248)
    "UNDEREXPOSED_LUMA": 18.0,       # min mean frame luminance
}


def _analyze_audio(audio_path: Path) -> dict[str, Any]:
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    pcm = subprocess.check_output(
        [ff, "-v", "error", "-nostdin", "-i", str(audio_path), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]
    )
    x = np.frombuffer(pcm, dtype="<f4")
    if len(x) == 0:
        return {"duration_s": 0.0, "rms_dbfs": -99.0, "approx_lufs": -99.0, "silence_ratio": 1.0}
    rms = float(np.sqrt(np.mean(x ** 2)))
    rms_db = 20.0 * math.log10(max(rms, 1e-6))
    approx_lufs = rms_db - 0.7
    win = 1600
    blocks = x[: (len(x) // win) * win].reshape(-1, win)
    block_rms = np.sqrt(np.mean(blocks ** 2, axis=1)) if len(blocks) else np.array([rms])
    silence_ratio = float(np.mean(block_rms < 0.005))
    return {
        "duration_s": round(len(x) / 16000.0, 3),
        "rms_dbfs": round(rms_db, 2),
        "approx_lufs": round(approx_lufs, 2),
        "silence_ratio": round(silence_ratio, 3),
    }


def lint_project(
    project_path: Path,
    *,
    width: int = 180,
    check_visual: bool = True,
    shorts: bool = True,
) -> dict[str, Any]:
    """Run framing/AOV, head-crop, depth, exposure, subtitle, audio, and Shorts lint rules."""
    from .backends import get_backend

    backend = get_backend("town")
    project_path = Path(project_path).resolve()
    raw = json.loads(project_path.read_text(encoding="utf-8-sig"))
    shots = raw.get("shots", [])
    proj_w = int(raw.get("width", 1080))
    proj_h = int(raw.get("height", 1920))
    height = max(16, int(round(width * proj_h / float(proj_w))) // 2 * 2)

    issues: list[dict[str, Any]] = []
    seen_shot_codes: set[tuple[int | None, str]] = set()
    metrics: dict[str, Any] = {}

    def add(
        severity: str,
        rule: str,
        message: str,
        *,
        code: str | None = None,
        shot: int | None = None,
        value: Any = None,
        threshold: Any = None,
        suggestion: str | None = None,
    ) -> None:
        tag = code or rule.upper().replace(".", "_")
        if (shot, tag) in seen_shot_codes:
            return
        seen_shot_codes.add((shot, tag))
        item: dict[str, Any] = {
            "code": tag,
            "severity": severity,
            "rule": rule,
            "message": message,
        }
        if shot is not None:
            item["shot"] = shot
        if value is not None:
            item["value"] = value
        if threshold is not None:
            item["threshold"] = threshold
        if suggestion:
            item["suggestion"] = suggestion
        issues.append(item)

    # 1. Duration & Shorts rules
    total_dur = sum(float(s.get("duration", 0)) for s in shots)
    metrics["total_duration_s"] = round(total_dur, 3)
    if total_dur>300 and not shorts:
        add('error','project.max_duration','Maximum duration is 300 seconds.',code='DURATION_LIMIT',threshold=300,value=total_dur)
    if shorts:
        aspect = proj_w / float(proj_h)
        metrics["aspect_ratio"] = round(aspect, 4)
        if abs(aspect - (9.0 / 16.0)) > 0.02:
            add(
                "error",
                "shorts.aspect_ratio",
                f"Expected 9:16 vertical aspect ratio (0.5625), got {proj_w}x{proj_h} ({aspect:.3f}).",
                code="ASPECT_RATIO_INVALID",
                value=round(aspect, 4),
                threshold=0.5625,
                suggestion="width=1080, height=1920 (9:16) ayarla",
            )
        if total_dur > 60.0:
            add(
                "error" if total_dur > 300 else "warning",
                "shorts.max_duration",
                f"Total duration {total_dur:.2f}s exceeds the recommended 60s. Hard limit 300s.",
                code="DURATION_LIMIT" if total_dur>300 else "LONG_FORMAT",
                value=round(total_dur, 2),
                threshold=300.0 if total_dur>300 else 60.0,
                suggestion="plan sürelerini toplam <= 60 sn olacak şekilde kısalt",
            )
        if shots:
            first_dur = float(shots[0].get("duration", 0))
            if first_dur > 3.5:
                add(
                    "warning",
                    "shorts.hook_3s",
                    f"First shot lasts {first_dur:.2f}s (> 3.5s). Shorts perform better with a hook cut inside the first 3 seconds.",
                    code="HOOK_TOO_LONG",
                    shot=0,
                    value=first_dur,
                    threshold=3.5,
                    suggestion="ilk planın süresini <= 3.0 sn yap",
                )

    # 2. Subtitle & safe-area checks
    for si, s in enumerate(shots):
        sub = s.get("subtitle") or ""
        if len(sub) > 84:
            add(
                "warning",
                "subtitle.overflow",
                f"Shot {si} subtitle has {len(sub)} chars (>84); may overflow vertical safe area.",
                code="SUBTITLE_OVERFLOW",
                shot=si,
                value=len(sub),
                threshold=84,
                suggestion="altyazıyı kısalt veya iki plana böl",
            )
        for layer in s.get("layers", []) or []:
            if isinstance(layer, dict) and layer.get("type") in ("karaoke_caption", "title", "lower_third"):
                y = layer.get("y")
                if isinstance(y, (int, float)) and (y < 0.12 or y > 0.82):
                    add(
                        "warning",
                        "shorts.safe_area",
                        f"2D layer '{layer['type']}' y={y} falls outside vertical Shorts safe zone [0.12, 0.82].",
                        code="SAFE_AREA_VIOLATION",
                        shot=si,
                        value=y,
                        threshold=[0.12, 0.82],
                        suggestion="2B katman y değerini [0.12, 0.82] aralığına al",
                    )

    # 3. Audio checks
    audio_rel = raw.get("audio") or raw.get("voice")
    if audio_rel:
        audio_path = (project_path.parent / audio_rel).resolve()
        if audio_path.is_file():
            astat = _analyze_audio(audio_path)
            metrics["audio"] = astat
            if astat["silence_ratio"] > 0.65:
                add(
                    "warning",
                    "audio.silence",
                    f"Audio is {astat['silence_ratio']*100:.0f}% silent.",
                    code="AUDIO_MOSTLY_SILENT",
                    value=astat["silence_ratio"],
                    threshold=0.65,
                    suggestion="sessiz bölümleri kırp veya ses dosyasını kontrol et",
                )
            if astat["rms_dbfs"] < -36.0:
                add(
                    "warning",
                    "audio.too_quiet",
                    f"Audio level is very low ({astat['rms_dbfs']} dBFS).",
                    code="AUDIO_TOO_QUIET",
                    value=astat["rms_dbfs"],
                    threshold=-36.0,
                    suggestion="ses kazancını arttır (-14 LUFS hedefle)",
                )
            if shorts and abs(astat["approx_lufs"] - (-14.0)) > 6.0:
                add(
                    "warning",
                    "shorts.lufs_target",
                    f"Estimated loudness {astat['approx_lufs']} LUFS deviates >6 dB from -14 LUFS Shorts target.",
                    code="LUFS_OUT_OF_RANGE",
                    value=astat["approx_lufs"],
                    threshold=-14.0,
                    suggestion="sesi -14 LUFS civarına normalize et",
                )
        else:
            add("error", "audio.missing", f"Referenced audio file not found: {audio_rel}", code="AUDIO_MISSING")

    # 4. Visual AOV mask, head-crop, depth, and exposure checks (multi-sample per shot)
    is_2d = raw.get("mode") in ("2d", "motion_graphics") or all(s.get("set") == "none" for s in shots)
    shot_metrics: list[dict[str, Any]] = []
    if check_visual and not is_2d and shots and total_dur<=300:
        engine = backend.create_engine(width, height)
        proj = backend.load_project(engine, Path(project_path))
        try:
            acc = 0.0
            top_band_h = max(2, int(round(height * 0.02)))
            for si, s in enumerate(shots):
                dur = float(s.get("duration", 0))
                sample_fracs = (0.15, 0.50, 0.85) if dur >= 0.4 else (0.50,)
                has_actors = bool(s.get("actors")) or bool(s.get("assets"))

                cov_list: list[float] = []
                min_actor_depths: list[float] = []
                top_crop_ratios: list[float] = []
                mean_lumas: list[float] = []
                blown_ratios: list[float] = []
                centers: list[tuple[float, float]] = []

                for frac in sample_fracs:
                    ts = acc + dur * frac
                    rgb, passes = render_single_frame_rgb(
                        project_path, ts, width, height, clean=True, engine=engine, proj=proj, want_passes=True
                    )
                    if passes is None:
                        continue

                    # Brightness / overexposure check on rendered RGB
                    luma = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]
                    mean_luma = float(np.mean(luma))
                    blown_ratio = float(np.mean(luma >= 248.0))
                    mean_lumas.append(mean_luma)
                    blown_ratios.append(blown_ratio)

                    if mean_luma > THRESHOLDS["OVEREXPOSED_LUMA"] or blown_ratio > THRESHOLDS["OVEREXPOSED_BLOWN"]:
                        add(
                            "error",
                            "exposure.overexposed",
                            f"Shot {si} (t={ts:.2f}s): frame overexposed (mean_luma={mean_luma:.1f}, blown={blown_ratio*100:.1f}%).",
                            code="OVEREXPOSED",
                            shot=si,
                            value={"mean_luma": round(mean_luma, 1), "blown_ratio": round(blown_ratio, 3)},
                            threshold={"mean_luma": THRESHOLDS["OVEREXPOSED_LUMA"], "blown_ratio": THRESHOLDS["OVEREXPOSED_BLOWN"]},
                            suggestion="ışığı azalt veya post.exposure düşür",
                        )
                    elif mean_luma < THRESHOLDS["UNDEREXPOSED_LUMA"]:
                        add(
                            "warning",
                            "exposure.underexposed",
                            f"Shot {si} (t={ts:.2f}s): frame too dark (mean_luma={mean_luma:.1f}).",
                            code="UNDEREXPOSED",
                            shot=si,
                            value=round(mean_luma, 1),
                            threshold=THRESHOLDS["UNDEREXPOSED_LUMA"],
                            suggestion="ışığı arttır veya post.exposure yükselt",
                        )

                    mask = passes["mask"]
                    depth = passes["depth"]
                    fg = mask > 0
                    coverage = float(np.mean(fg))
                    cov_list.append(coverage)

                    if has_actors:
                        if coverage < THRESHOLDS["ACTOR_MISSING"]:
                            add(
                                "error",
                                "framing.actor_missing",
                                f"Shot {si} (t={ts:.2f}s): actor/asset not visible in frame (coverage {coverage:.4f}).",
                                code="ACTOR_MISSING",
                                shot=si,
                                value=round(coverage, 4),
                                threshold=THRESHOLDS["ACTOR_MISSING"],
                                suggestion="camera.target değerini aktör pozisyonuna yönelt veya aktör pos kontrol et",
                            )
                        else:
                            ys, xs = np.where(fg)
                            cx = float(xs.mean() / width)
                            cy = float(ys.mean() / height)
                            centers.append((cx, cy))

                            # Head / upper-body crop check: actor touching top 2% band of frame
                            top_band = fg[:top_band_h, :]
                            top_crop_ratio = float(np.mean(top_band))
                            top_crop_ratios.append(top_crop_ratio)
                            if top_crop_ratio > THRESHOLDS["HEAD_CROPPED"]:
                                add(
                                    "error",
                                    "framing.head_cropped",
                                    f"Shot {si} (t={ts:.2f}s): actor head/upper body cropped at top edge ({top_crop_ratio*100:.1f}% of top band).",
                                    code="HEAD_CROPPED",
                                    shot=si,
                                    value=round(top_crop_ratio, 4),
                                    threshold=THRESHOLDS["HEAD_CROPPED"],
                                    suggestion="camera.eye uzaklaştır veya yukarı kaldır, fov arttır",
                                )

                            if coverage > THRESHOLDS["ACTOR_TOO_LARGE"]:
                                add(
                                    "error",
                                    "framing.actor_too_large",
                                    f"Shot {si} (t={ts:.2f}s): actor fills {coverage*100:.1f}% of frame (>{THRESHOLDS['ACTOR_TOO_LARGE']*100:.0f}%).",
                                    code="ACTOR_TOO_LARGE",
                                    shot=si,
                                    value=round(coverage, 4),
                                    threshold=THRESHOLDS["ACTOR_TOO_LARGE"],
                                    suggestion="camera.eye uzaklaştır veya fov arttır",
                                )
                            elif coverage < THRESHOLDS["ACTOR_TOO_SMALL"]:
                                add(
                                    "warning",
                                    "framing.actor_too_small",
                                    f"Shot {si} (t={ts:.2f}s): actor covers only {coverage*100:.2f}% of frame (<{THRESHOLDS['ACTOR_TOO_SMALL']*100:.0f}%).",
                                    code="ACTOR_TOO_SMALL",
                                    shot=si,
                                    value=round(coverage, 4),
                                    threshold=THRESHOLDS["ACTOR_TOO_SMALL"],
                                    suggestion="camera.eye yaklaştır veya close-up/push-in kullan",
                                )

                            if cx < 0.15 or cx > 0.85:
                                add(
                                    "warning",
                                    "framing.off_center",
                                    f"Shot {si} (t={ts:.2f}s): actor center x={cx:.2f} is far off-center.",
                                    code="OFF_CENTER",
                                    shot=si,
                                    value=round(cx, 3),
                                    threshold=[0.15, 0.85],
                                    suggestion="camera.target x değerini aktöre hizala",
                                )
                            if cy < 0.12 or cy > 0.88:
                                add(
                                    "warning",
                                    "framing.vertical_edge",
                                    f"Shot {si} (t={ts:.2f}s): actor center y={cy:.2f} is close to vertical edge.",
                                    code="VERTICAL_EDGE",
                                    shot=si,
                                    value=round(cy, 3),
                                    threshold=[0.12, 0.88],
                                    suggestion="camera.target y değerini aktör gövdesine (1.4-1.7m) hizala",
                                )

                            # Camera-actor minimum distance check via AOV depth on actor mask
                            actor_depths = depth[fg & (depth > 0)]
                            if len(actor_depths) > 0:
                                min_ad = float(np.percentile(actor_depths, 2))
                                min_actor_depths.append(min_ad)
                                if min_ad < THRESHOLDS["CAMERA_TOO_CLOSE"]:
                                    add(
                                        "error",
                                        "camera.too_close",
                                        f"Shot {si} (t={ts:.2f}s): camera is {min_ad:.2f}m from actor (<{THRESHOLDS['CAMERA_TOO_CLOSE']}m).",
                                        code="CAMERA_TOO_CLOSE",
                                        shot=si,
                                        value=round(min_ad, 3),
                                        threshold=THRESHOLDS["CAMERA_TOO_CLOSE"],
                                        suggestion="camera.eye uzaklaştır veya hareket mesafesini/push-in end_distance değerini arttır",
                                    )

                    # Camera-geometry intersection check using full depth buffer
                    valid_d = depth[depth > 0]
                    if len(valid_d) > 0:
                        near_pct = float(np.mean(valid_d < 0.25))
                        if near_pct > THRESHOLDS["CAMERA_GEOMETRY_INTERSECTION"]:
                            add(
                                "error",
                                "camera.geometry_intersection",
                                f"Shot {si} (t={ts:.2f}s): {near_pct*100:.1f}% of pixels are <0.25m from camera (wall/geometry intersection).",
                                code="CAMERA_GEOMETRY_INTERSECTION",
                                shot=si,
                                value=round(near_pct, 3),
                                threshold=THRESHOLDS["CAMERA_GEOMETRY_INTERSECTION"],
                                suggestion="camera.eye pozisyonunu duvar/geometri dışına taşı",
                            )

                s_info: dict[str, Any] = {
                    "shot": si,
                    "time_s": round(acc + dur * 0.5, 3),
                    "actor_coverage": round(float(np.mean(cov_list)), 4) if cov_list else 0.0,
                    "max_actor_coverage": round(max(cov_list), 4) if cov_list else 0.0,
                    "max_top_crop_ratio": round(max(top_crop_ratios), 4) if top_crop_ratios else 0.0,
                    "min_actor_depth_m": round(min(min_actor_depths), 3) if min_actor_depths else None,
                    "mean_luma": round(float(np.mean(mean_lumas)), 1) if mean_lumas else None,
                    "max_blown_ratio": round(max(blown_ratios), 4) if blown_ratios else 0.0,
                }
                if centers:
                    s_info["actor_center"] = [
                        round(float(np.mean([c[0] for c in centers])), 3),
                        round(float(np.mean([c[1] for c in centers])), 3),
                    ]
                shot_metrics.append(s_info)
                acc += dur
        finally:
            engine.ctx.release()

    metrics["shots"] = shot_metrics
    error_count = sum(1 for i in issues if i["severity"] == "error")
    warning_count = sum(1 for i in issues if i["severity"] == "warning")

    return {
        "project": str(project_path),
        "passed": error_count == 0,
        "error_count": error_count,
        "warning_count": warning_count,
        "issues": issues,
        "metrics": metrics,
    }
