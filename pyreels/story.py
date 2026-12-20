"""Two-tier story compiler: story.json -> PyReels 1.1 project.json with beat templates & auto duration."""
from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path
from typing import Any

import imageio_ffmpeg

from .errors import EXIT_VALIDATION, SCHEMA_VERSION, PyReelsError
from .schema import check_safe_path, validate_project

TEMPLATE_ALIASES = {
    "story": "story",
    "hikaye": "story",
    "hikâye": "story",
    "facts": "facts",
    "bilgi": "facts",
    "gercekler": "facts",
    "gerçekler": "facts",
    "sketch": "sketch",
    "skec": "sketch",
    "skeç": "sketch",
    "diyalog": "sketch",
    "quiz": "quiz",
}

TEMPLATE_DEFAULTS: dict[str, dict[str, Any]] = {
    "story": {
        "hook_camera": "push-in",
        "body_camera": "over-shoulder",
        "cta_camera": "close-up",
        "default_set": "studio",
        "default_action": "think",
    },
    "facts": {
        "hook_camera": "push-in",
        "body_camera": "static",
        "cta_camera": "close-up",
        "default_set": "violet",
        "default_action": "present",
    },
    "sketch": {
        "hook_camera": "wide",
        "body_camera": "over-shoulder",
        "cta_camera": "close-up",
        "default_set": "room",
        "default_action": "shrug",
    },
    "quiz": {
        "hook_camera": "push-in",
        "body_camera": "static",
        "cta_camera": "close-up",
        "default_set": "violet",
        "default_action": "think",
    },
}

MOOD_TO_ACTION = {
    "shock": "panic",
    "worried": "think",
    "focus": "present",
    "happy": "celebrate",
    "smirk": "present",
    "tired": "exhausted",
    "exert": "dash",
    "neutral": "idle",
}


def measure_audio_duration(audio_path: Path) -> float:
    """Measure exact audio duration in seconds using ffmpeg PCM decode."""
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    pcm = subprocess.check_output(
        [ff, "-v", "error", "-nostdin", "-i", str(audio_path), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]
    )
    samples = len(pcm) // 4
    return max(0.2, samples / 16000.0)


def estimate_line_duration(text: str, *, words_per_sec: float = 2.6, min_s: float = 1.6, max_s: float = 12.0) -> float:
    words = [w for w in str(text or "").strip().split() if w]
    if not words:
        return min_s
    raw = len(words) / max(1.0, words_per_sec) + 0.45
    return round(max(min_s, min(max_s, raw)), 2)


def _camera_for_move(move: str, duration: float, fov: float = 46.0) -> dict[str, Any]:
    """Compile a named camera move into valid eye/target curves + move metadata."""
    # Inline basic compilation (full Stage 3 module pyreels.camera_moves will also handle this at runtime)
    if move == "close-up":
        return {"move": move, "eye": [0.0, 1.95, 2.25], "target": [0.0, 1.82, 0.0], "fov": fov}
    if move == "over-shoulder":
        return {"move": move, "eye": [0.95, 1.85, 2.9], "target": [-0.15, 1.55, 0.0], "fov": fov}
    if move == "push-in":
        return {
            "move": move,
            "eye": [[0.0, [0.0, 1.8, 4.6]], [round(duration, 3), [0.0, 1.85, 2.55]]],
            "target": [0.0, 1.55, 0.0],
            "fov": fov,
        }
    if move == "whip-pan":
        return {
            "move": move,
            "eye": [[0.0, [-1.8, 1.75, 3.8]], [round(duration, 3), [1.8, 1.75, 3.8]]],
            "target": [0.0, 1.5, 0.0],
            "fov": fov,
        }
    if move in ("top-down", "tepeden"):
        return {"move": "top-down", "eye": [0.0, 6.2, 1.2], "target": [0.0, 1.0, 0.0], "fov": 52.0}
    if move == "wide":
        return {"move": move, "eye": [0.0, 1.85, 5.8], "target": [0.0, 1.35, 0.0], "fov": 50.0}
    if move == "orbit":
        return {
            "move": move,
            "eye": [[0.0, [-1.4, 1.8, 4.0]], [round(duration, 3), [1.4, 1.8, 4.0]]],
            "target": [0.0, 1.5, 0.0],
            "fov": fov,
        }
    return {"move": "static", "eye": [0.0, 1.8, 3.8], "target": [0.0, 1.45, 0.0], "fov": fov}


def compile_story(story: dict[str, Any], base_dir: Path | None = None) -> dict[str, Any]:
    """Compile high-level story.json dict into a validated PyReels 1.1 project dict."""
    if not isinstance(story, dict):
        raise PyReelsError("story.json root must be an object.", code="STORY_INVALID", exit_code=EXIT_VALIDATION)

    raw_template = str(story.get("template", "story")).strip().lower()
    template = TEMPLATE_ALIASES.get(raw_template)
    if not template:
        raise PyReelsError(
            f"Unknown story template '{raw_template}'.",
            code="STORY_INVALID",
            exit_code=EXIT_VALIDATION,
            hint="Use one of: story (hikâye), facts (bilgi), sketch (skeç), quiz.",
        )
    tpl = TEMPLATE_DEFAULTS[template]
    scenes = story.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise PyReelsError("story.json must have a non-empty 'scenes' list.", code="STORY_INVALID", exit_code=EXIT_VALIDATION)

    root_dir = Path(base_dir).resolve() if base_dir else Path.cwd().resolve()
    mode = story.get("mode", "3d")
    project: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "mode": mode,
        "width": int(story.get("width", 1080)),
        "height": int(story.get("height", 1920)),
        "fps": int(story.get("fps", 30)),
        "shots": [],
    }

    total_audio_dur: float | None = None
    for key in ("audio", "voice"):
        if story.get(key):
            ok, reason, resolved = check_safe_path(story[key], root_dir)
            if not ok:
                raise PyReelsError(reason or f"Invalid path in '{key}'.", code="PATH_DENIED", exit_code=EXIT_VALIDATION)
            project[key] = story[key]
            if resolved and resolved.is_file() and total_audio_dur is None:
                total_audio_dur = measure_audio_duration(resolved)

    for field in ('lip_sync','transcript'):
        if field in story:project[field]=story[field]
    # First pass: estimate weights/durations per scene
    est_durations: list[float] = []
    for idx, sc in enumerate(scenes):
        if not isinstance(sc, dict):
            raise PyReelsError(f"Scene {idx} must be an object.", code="STORY_INVALID", exit_code=EXIT_VALIDATION)
        if sc.get("audio"):
            ok, reason, resolved = check_safe_path(sc["audio"], root_dir)
            if not ok:
                raise PyReelsError(reason or "Invalid scene audio path.", code="PATH_DENIED", exit_code=EXIT_VALIDATION)
            if resolved and resolved.is_file():
                est_durations.append(round(measure_audio_duration(resolved), 2))
                continue
        if isinstance(sc.get("duration"), (int, float)) and sc["duration"] > 0:
            est_durations.append(float(sc["duration"]))
        else:
            line = sc.get("line") or sc.get("dialogue") or sc.get("text") or ""
            d = estimate_line_duration(line)
            # Enforce Shorts hook <= 3.0s on first scene when not explicitly overridden
            if idx == 0 and sc.get("beat", "hook") == "hook":
                d = min(d, 3.0)
            est_durations.append(d)

    # If a global voice/audio exists and scenes have no explicit durations, scale proportionally to match audio
    if total_audio_dur is not None and all("duration" not in sc for sc in scenes):
        s_sum = sum(est_durations) or 1.0
        est_durations = [round(max(0.5, d * total_audio_dur / s_sum), 2) for d in est_durations]

    # Cap total duration <= 59.5s if Shorts auto-fit requested
    if story.get("fit_shorts", True) and sum(est_durations) > 59.5:
        factor = 59.5 / sum(est_durations)
        est_durations = [round(max(0.5, d * factor), 2) for d in est_durations]

    for idx, (sc, dur) in enumerate(zip(scenes, est_durations)):
        beat = sc.get("beat") or ("hook" if idx == 0 else ("cta" if idx == len(scenes) - 1 and len(scenes) > 2 else "body"))
        line = sc.get("line") or sc.get("dialogue") or sc.get("text") or ""
        mood = sc.get("mood", "shock" if beat == "hook" else ("happy" if beat == "cta" else "focus"))
        action = sc.get("action") or MOOD_TO_ACTION.get(mood, tpl["default_action"])
        set_name = sc.get("set") or ("none" if mode == "motion_graphics" else tpl["default_set"])
        cam_move = sc.get("camera") or (
            tpl["hook_camera"] if beat == "hook" else (tpl["cta_camera"] if beat == "cta" else tpl["body_camera"])
        )
        emphasis = sc.get("emphasis") or []
        title = sc.get("title") or (f"FACT #{idx}" if template == "facts" and beat == "body" else beat.upper())

        layers: list[dict[str, Any]] = []
        if line:
            layers.append(
                {
                    "type": "karaoke_caption",
                    "text": line,
                    "emphasis": emphasis if isinstance(emphasis, list) else [str(emphasis)],
                    "start": 0.0,
                    "end": dur,
                    "y": 0.72,
                }
            )
        if beat == "hook" and story.get("title"):
            layers.append({"type": "title", "text": str(story["title"]), "start": 0.0, "end": min(dur, 2.5), "y": 0.18})
        if template == "quiz" and beat == "body":
            layers.append({"type": "counter", "from": 3, "to": 0, "suffix": "s", "start": 0.0, "end": dur, "y": 0.22})
        if template == "facts" and beat == "body":
            layers.append({"type": "lower_third", "title": title, "subtitle": line[:48], "start": 0.0, "end": dur})

        actors = []
        if mode != "motion_graphics" and set_name != "none":
            speaker = sc.get("speaker") or "hero"
            actor_entry: dict[str, Any] = {
                "id": speaker,
                "action": action,
                "mood": [[0, mood]],
                "pos": sc.get("pos", [0, 0, 0]),
            }
            if sc.get("costume"):
                actor_entry["costume"] = sc["costume"]
            for field in ('character','speech','speak','speech_intensity'):
                if field in sc:actor_entry[field]=sc[field]
            actors.append(actor_entry)
            if template == "sketch" and sc.get("partner"):
                actors.append(
                    {
                        "id": str(sc["partner"]),
                        "action": "listen",
                        "mood": [[0, "neutral"]],
                        "pos": [1.1, 0, -0.3],
                        "yaw": -25,
                    }
                )

        shot: dict[str, Any] = {
            "index": f"{idx + 1:02d}",
            "title": title,
            "subtitle": line,
            "beat": beat,
            "set": set_name,
            "duration": dur,
            "camera": _camera_for_move(cam_move, dur),
            "actors": actors,
        }
        if layers:
            shot["layers"] = layers
        project["shots"].append(shot)

    return project


def compile_story_file(story_path: Path, output_path: Path) -> dict[str, Any]:
    story_path = Path(story_path).resolve()
    output_path = Path(output_path).resolve()
    raw = json.loads(story_path.read_text(encoding="utf-8-sig"))
    project = compile_story(raw, base_dir=story_path.parent)
    report = validate_project(project, output_path.parent, check_files=False)
    if not report["valid"]:
        raise PyReelsError(
            "Compiled project failed validation.",
            code="COMPILE_VALIDATION_FAILED",
            exit_code=EXIT_VALIDATION,
            details=report["errors"],
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "story": str(story_path),
        "output": str(output_path),
        "template": raw.get("template", "story"),
        "shot_count": len(project["shots"]),
        "total_duration_s": round(sum(s["duration"] for s in project["shots"]), 3),
        "validation": report,
    }
