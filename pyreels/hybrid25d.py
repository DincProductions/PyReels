"""PyReels v1.5.1 2D-over-3D Hybrid Compositor (Flat Cel Hybrid Style: Flat 2D Cels in Real ModernGL 3D Rooms).

Projects 3D world floor coordinates ``[x, y, z]`` through the exact ModernGL camera
matrices (``perspective`` + ``look_at``) so flat 2D characters remain strictly pinned to
the 3D floor plane across camera pans, tilts, zooms, and floor-anchored character scaling.
"""
from __future__ import annotations

from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from .engine2d import eval_prop, eval_str_prop
from .render import look_at, perspective
from .flat_cel_hybrid import draw_flat_cel_hybrid_2d


def project_world_to_screen(
    world_pos: tuple[float, float, float] | list[float],
    cam: dict[str, Any],
    width: int,
    height: int,
) -> tuple[float, float, float] | None:
    """Project a 3D world point to ``(screen_x, screen_y, clip_w)`` in pixels (y-down).

    Returns ``None`` if the point is behind the camera near plane.
    """
    fov = float(cam.get("fov", 46.0))
    eye = np.asarray(cam["eye"], dtype="f4")
    target = np.asarray(cam["target"], dtype="f4")
    up = np.asarray(cam.get("up", (0.0, 1.0, 0.0)), dtype="f4")

    proj = perspective(fov, width / float(height), 0.14, 240.0)
    view = look_at(eye, target, up)
    vp = proj @ view

    p = np.array([float(world_pos[0]), float(world_pos[1]), float(world_pos[2]), 1.0], dtype="f4")
    clip = vp @ p
    w = float(clip[3])
    if w <= 0.05:
        return None
    ndc_x = float(clip[0]) / w
    ndc_y = float(clip[1]) / w
    sx = (ndc_x * 0.5 + 0.5) * width
    sy = (1.0 - (ndc_y * 0.5 + 0.5)) * height
    return sx, sy, w


def _active_shot_window(raw: dict[str, Any], t: float) -> tuple[dict[str, Any], float]:
    shots = raw.get("shots") or []
    cur = 0.0
    for s in shots:
        d = max(0.01, float(s.get("duration", 1.0)))
        if t < cur + d:
            return s, max(0.0, t - cur)
        cur += d
    if shots:
        last = shots[-1]
        return last, max(0.0, float(last.get("duration", 1.0)))
    return {}, max(0.0, t)


def composite_hybrid_actors_2d(
    rgb: np.ndarray,
    raw: dict[str, Any],
    cam: dict[str, Any],
    t: float,
) -> np.ndarray:
    """Composite world-anchored flat 2D characters (``actors2d``) onto a ModernGL 3D RGB frame."""
    shot, local_t = _active_shot_window(raw, t)
    actors2d = list(shot.get("actors2d") or raw.get("actors2d") or [])
    if not actors2d:
        return rgb

    h, w = rgb.shape[:2]
    ss = 2 if w >= 540 else 2  # always 2x supersample flat 2D ink lines for razor-sharp edges
    rw, rh = w * ss, h * ss

    # Project each actor's 3D floor position & head top so we can depth-sort back-to-front
    draw_list: list[tuple[float, float, float, float, dict[str, Any]]] = []
    for a in actors2d:
        start = float(a.get("start", 0.0))
        end = float(a.get("end", 9999.0))
        if not (start <= local_t <= end):
            continue

        pos_cfg = a.get("pos", [0.0, 0.0, 0.0])
        if isinstance(pos_cfg, list) and len(pos_cfg) == 3 and all(isinstance(v, (int, float)) for v in pos_cfg):
            wx, wy, wz = float(pos_cfg[0]), float(pos_cfg[1]), float(pos_cfg[2])
        else:
            wx = eval_prop(a.get("x"), local_t, 0.0)
            wy = eval_prop(a.get("y"), local_t, 0.0)
            wz = eval_prop(a.get("z"), local_t, 0.0)

        scale = max(0.10, eval_prop(a.get("scale"), local_t, 1.0))
        base_h = float(a.get("height", 1.72))

        p_foot = project_world_to_screen((wx, wy, wz), cam, rw, rh)
        p_head = project_world_to_screen((wx, wy + base_h * scale, wz), cam, rw, rh)
        if p_foot is None or p_head is None:
            continue

        fx, fy, depth_w = p_foot
        _, hy, _ = p_head
        px_height = max(24.0, fy - hy)

        spec = dict(a)
        spec["action"] = eval_str_prop(a.get("action"), local_t, "idle")
        spec["expression"] = eval_str_prop(a.get("expression"), local_t, "neutral")
        spec["facing"] = eval_prop(a.get("facing"), local_t, 1.0)
        spec["look_x"] = eval_prop(a.get("look_x"), local_t, 0.0)
        spec["look_y"] = eval_prop(a.get("look_y"), local_t, 0.0)
        draw_list.append((depth_w, fx, fy, px_height, spec))

    if not draw_list:
        return rgb

    # Painter's algorithm: farthest 3D depth drawn first
    draw_list.sort(key=lambda item: item[0], reverse=True)

    overlay = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay, "RGBA")
    for _, fx, fy, px_h, spec in draw_list:
        style = str(spec.get("style", "flat_cel_hybrid")).lower()
        if style == "flat_cel_hybrid":
            draw_flat_cel_hybrid_2d(odraw, fx, fy, px_h, local_t, spec)
        else:
            from .rig2d import draw_rig2d

            draw_rig2d(odraw, fx, fy, px_h * 0.56, local_t, spec)

    overlay_1x = overlay.resize((w, h), Image.Resampling.LANCZOS)
    base = Image.fromarray(rgb, mode="RGB").convert("RGBA")
    comp = Image.alpha_composite(base, overlay_1x)
    return np.array(comp.convert("RGB"), dtype=np.uint8)
