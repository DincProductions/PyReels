"""Named cinematic camera moves compiling into eye/target keyframe curves."""
from __future__ import annotations

import math
from typing import Any

import numpy as np

CAMERA_MOVE_ALIASES = {
    "tepeden": "top-down",
    "closeup": "close-up",
    "close_up": "close-up",
    "over_shoulder": "over-shoulder",
    "push_in": "push-in",
    "whip_pan": "whip-pan",
    "top_down": "top-down",
}


def _rot_y(vec: np.ndarray, yaw_rad: float) -> np.ndarray:
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    return np.array([vec[0] * c + vec[2] * s, vec[1], -vec[0] * s + vec[2] * c], dtype=float)


def compile_camera_move(
    move: str,
    duration: float,
    *,
    subject_pos: tuple[float, float, float] | list[float] = (0.0, 0.0, 0.0),
    subject_yaw_deg: float = 0.0,
    fov: float = 46.0,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compile a named camera move into explicit eye/target keyframe curves."""
    key = CAMERA_MOVE_ALIASES.get(str(move).strip().lower(), str(move).strip().lower())
    p = params or {}
    origin = np.asarray(subject_pos, dtype=float)
    yaw = math.radians(float(subject_yaw_deg))
    dur = max(0.05, float(duration))

    def world(local_xyz: list[float]) -> list[float]:
        return [round(float(v), 4) for v in (origin + _rot_y(np.asarray(local_xyz, dtype=float), yaw))]

    if key == "close-up":
        dist = float(p.get("distance", 2.95))
        height = float(p.get("height", 2.02))
        return {
            "move": "close-up",
            "eye": world([0.0, height, dist]),
            "target": world([0.0, 1.92, 0.0]),
            "fov": float(p.get("fov", fov)),
        }

    if key == "over-shoulder":
        side = float(p.get("side", 1.0))
        dist = float(p.get("distance", 3.65))
        return {
            "move": "over-shoulder",
            "eye": world([0.92 * side, 1.92, dist]),
            "target": world([-0.12 * side, 1.72, 0.0]),
            "fov": float(p.get("fov", fov)),
        }

    if key == "push-in":
        d0 = float(p.get("start_distance", 4.9))
        d1 = float(p.get("end_distance", 3.1))
        return {
            "move": "push-in",
            "eye": {
                "mode": "bezier",
                "keys": [
                    [0.0, world([0.0, 1.88, d0]), [0.25, 0.0, 0.75, 1.0]],
                    [round(dur, 4), world([0.0, 1.92, d1])],
                ],
            },
            "target": world([0.0, 1.68, 0.0]),
            "fov": float(p.get("fov", fov)),
        }

    if key == "whip-pan":
        ang = math.radians(float(p.get("angle_deg", 42.0)))
        dist = float(p.get("distance", 3.8))
        e0 = world([-math.sin(ang) * dist, 1.72, math.cos(ang) * dist])
        e1 = world([math.sin(ang) * dist, 1.72, math.cos(ang) * dist])
        return {
            "move": "whip-pan",
            "eye": {
                "mode": "bezier",
                "keys": [
                    [0.0, e0, [0.75, 0.0, 0.25, 1.0]],
                    [round(dur, 4), e1],
                ],
            },
            "target": world([0.0, 1.48, 0.0]),
            "fov": float(p.get("fov", fov)),
        }

    if key == "top-down":
        height = float(p.get("height", 6.2))
        return {
            "move": "top-down",
            "eye": world([0.0, height, 1.15]),
            "target": world([0.0, 1.0, 0.0]),
            "fov": float(p.get("fov", 52.0)),
        }

    if key == "wide":
        dist = float(p.get("distance", 5.8))
        height = float(p.get("height", 1.85))
        return {
            "move": "wide",
            "eye": world([0.0, height, dist]),
            "target": world([0.0, 1.35, 0.0]),
            "fov": float(p.get("fov", 50.0)),
        }

    if key == "orbit":
        ang = math.radians(float(p.get("angle_deg", 35.0)))
        dist = float(p.get("distance", 4.0))
        steps = 5
        keys = []
        for i in range(steps):
            u = i / float(steps - 1)
            a = -ang + 2.0 * ang * u
            keys.append([round(dur * u, 4), world([math.sin(a) * dist, 1.78, math.cos(a) * dist])])
        return {
            "move": "orbit",
            "eye": {"mode": "smooth", "keys": keys},
            "target": world([0.0, 1.48, 0.0]),
            "fov": float(p.get("fov", fov)),
        }

    if key == "static":
        dist = float(p.get("distance", 3.8))
        height = float(p.get("height", 1.78))
        return {
            "move": "static",
            "eye": world([0.0, height, dist]),
            "target": world([0.0, 1.45, 0.0]),
            "fov": float(p.get("fov", fov)),
        }

    raise ValueError(f"Unknown camera move '{move}'.")


def resolve_shot_camera(shot: dict[str, Any]) -> dict[str, Any]:
    """If a shot camera specifies 'move' without explicit 'eye', compile it automatically."""
    cam = dict(shot.get("camera") or {})
    if "move" in cam and "eye" not in cam:
        subject_pos = (0.0, 0.0, 0.0)
        subject_yaw = 0.0
        actors = shot.get("actors") or []
        focus_id = cam.get("focus_actor")
        target_actor = next((a for a in actors if a.get("id") == focus_id), actors[0] if actors else None)
        if target_actor:
            if isinstance(target_actor.get("pos"), list) and len(target_actor["pos"]) == 3:
                subject_pos = tuple(float(v) for v in target_actor["pos"])
            if isinstance(target_actor.get("yaw"), (int, float)):
                subject_yaw = float(target_actor["yaw"])
        compiled = compile_camera_move(
            cam["move"],
            float(shot.get("duration", 2.0)),
            subject_pos=subject_pos,
            subject_yaw_deg=subject_yaw,
            fov=float(cam.get("fov", 46.0)),
            params=cam.get("params"),
        )
        compiled.update({k: v for k, v in cam.items() if k not in ("eye", "target")})
        if "target" in cam:
            compiled["target"] = cam["target"]
        return compiled
    return cam
