"""PyReels v1.5 Native 2D Animation Engine (mode: '2d') — Vector Scene Graph, 2D Camera, Parallax, Rig2D, Physics & FX."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .layers2d import _load_font, composite_project_layers
from .rig2d import RIG2D_ACTIONS, RIG2D_EXPRESSIONS, RIG2D_STYLES, draw_rig2d

PRIMITIVE2D_TYPES = (
    "rect",
    "rounded_rect",
    "circle",
    "ellipse",
    "line",
    "polyline",
    "polygon",
    "arrow",
    "star",
    "speech_bubble",
    "text",
    "progress_bar",
    "bar_chart",
    "counter_card",
    "split_panel",
    "image",
    "rig2d",
)

PARTICLE2D_TYPES = (
    "confetti",
    "sparks",
    "speed_lines",
    "burst",
    "rain",
    "snow",
    "orbs",
    "sakura",
    "fireflies",
    "sunbeams",
    "steam",
    "leaves",
)

EASE2D_MODES = (
    "linear",
    "ease_in",
    "ease_out",
    "ease_in_out",
    "elastic",
    "overshoot",
    "bounce",
    "step",
)


def _ease(u: float, mode: str = "ease_in_out") -> float:
    u = max(0.0, min(1.0, float(u)))
    if mode == "linear":
        return u
    if mode == "step":
        return 0.0 if u < 1.0 else 1.0
    if mode == "ease_in":
        return u * u * u
    if mode == "ease_out":
        return 1.0 - (1.0 - u) ** 3
    if mode == "ease_in_out":
        return u * u * (3.0 - 2.0 * u)
    if mode == "overshoot":
        c1 = 1.70158
        c3 = c1 + 1.0
        return 1.0 + c3 * ((u - 1.0) ** 3) + c1 * ((u - 1.0) ** 2)
    if mode == "elastic":
        if u <= 0.0 or u >= 1.0:
            return u
        return (2.0 ** (-10.0 * u)) * math.sin((u * 10.0 - 0.75) * (2.0 * math.pi / 3.0)) + 1.0
    if mode == "bounce":
        n1, d1 = 7.5625, 2.75
        if u < 1.0 / d1:
            return n1 * u * u
        if u < 2.0 / d1:
            u -= 1.5 / d1
            return n1 * u * u + 0.75
        if u < 2.5 / d1:
            u -= 2.25 / d1
            return n1 * u * u + 0.9375
        u -= 2.625 / d1
        return n1 * u * u + 0.984375
    return u


def eval_prop(val: Any, t: float, default: float = 0.0) -> float:
    """Evaluate a static float or keyframed track ``{"keys": [[t0, v0], ...], "ease": ...}``."""
    if val is None:
        return float(default)
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, dict) and "keys" in val:
        keys = val.get("keys") or []
        ease_mode = str(val.get("ease", "ease_in_out"))
    elif isinstance(val, list) and val and isinstance(val[0], (list, tuple)) and len(val[0]) >= 2:
        keys = val
        ease_mode = "ease_in_out"
    else:
        return float(default)

    if not keys:
        return float(default)
    if t <= float(keys[0][0]):
        return float(keys[0][1])
    if t >= float(keys[-1][0]):
        return float(keys[-1][1])

    for i in range(len(keys) - 1):
        t0, v0 = float(keys[i][0]), float(keys[i][1])
        t1, v1 = float(keys[i + 1][0]), float(keys[i + 1][1])
        if t0 <= t <= t1:
            span = max(1e-6, t1 - t0)
            u = (t - t0) / span
            e = str(keys[i + 1][2]) if len(keys[i + 1]) >= 3 else ease_mode
            return float(v0 + (v1 - v0) * _ease(u, e))
    return float(keys[-1][1])


def eval_str_prop(val: Any, t: float, default: str = "") -> str:
    """Evaluate a static string or stepped keyframe track ``[[t0, "idle"], [t1, "wave"]]``."""
    if val is None:
        return default
    if isinstance(val, str):
        return val
    keys = val.get("keys", []) if isinstance(val, dict) else (val if isinstance(val, list) else [])
    cur = default
    for k in keys:
        if isinstance(k, (list, tuple)) and len(k) >= 2 and t >= float(k[0]):
            cur = str(k[1])
    return cur


def _parse_rgba(val: Any, default: tuple[int, int, int, int] = (255, 255, 255, 255), opacity: float = 1.0) -> tuple[int, int, int, int]:
    if val is None:
        r, g, b, a = default
    elif isinstance(val, str):
        s = val.strip().lstrip("#")
        if len(s) == 6:
            r, g, b, a = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255
        elif len(s) == 8:
            r, g, b, a = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), int(s[6:8], 16)
        else:
            r, g, b, a = default
    elif isinstance(val, (list, tuple)) and len(val) >= 3:
        r, g, b = int(val[0]), int(val[1]), int(val[2])
        a = int(val[3]) if len(val) >= 4 else 255
    else:
        r, g, b, a = default
    a_out = max(0, min(255, int(round(a * max(0.0, min(1.0, opacity))))))
    return (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)), a_out)


def _eval_physics(phys: dict[str, Any] | None, t: float, base_x: float, base_y: float) -> tuple[float, float, float]:
    """Return ``(x, y, squash)`` with optional 2D physics modifier applied."""
    if not isinstance(phys, dict):
        return base_x, base_y, 1.0
    kind = str(phys.get("type", "")).lower()
    if kind == "bounce_arc":
        t0 = float(phys.get("start", 0.0))
        dt = max(0.0, t - t0)
        ground_y = float(phys.get("ground_y", base_y))
        height = float(phys.get("height", 0.25))
        period = max(0.15, float(phys.get("period", 0.85)))
        damping = max(0.1, min(0.95, float(phys.get("damping", 0.65))))
        vx = float(phys.get("vx", 0.0))
        x = base_x + vx * dt
        bounce_idx = int(dt // period)
        local_u = (dt % period) / period
        cur_h = height * (damping ** bounce_idx)
        if cur_h < 0.004:
            return x, ground_y, 1.0
        arc = 4.0 * local_u * (1.0 - local_u)
        y = ground_y - cur_h * arc
        # Impact squash near ground contact, stretch at fast descent/ascent
        if local_u < 0.08 or local_u > 0.92:
            squash = 1.0 - min(0.32, cur_h * 1.1)
        else:
            squash = 1.0 + min(0.22, abs(1.0 - 2.0 * local_u) * cur_h * 0.7)
        return x, y, squash

    if kind == "orbit_2d":
        rx = float(phys.get("rx", 0.08))
        ry = float(phys.get("ry", 0.05))
        speed = float(phys.get("speed", 2.0))
        phase = float(phys.get("phase", 0.0))
        return base_x + math.cos(t * speed + phase) * rx, base_y + math.sin(t * speed + phase) * ry, 1.0

    if kind == "float_bob":
        amp = float(phys.get("amp", 0.02))
        speed = float(phys.get("speed", 2.5))
        phase = float(phys.get("phase", 0.0))
        return base_x, base_y + math.sin(t * speed + phase) * amp, 1.0

    return base_x, base_y, 1.0


def _make_background(shot: dict[str, Any], raw: dict[str, Any], w: int, h: int, t: float, cam_x: float = 0.5) -> Image.Image:
    """Create vertical gradient or painterly Painterly Anime/anime background."""
    bg_spec = shot.get("background") if isinstance(shot.get("background"), dict) else {}
    if str(bg_spec.get("style", "")).lower() in ("ghibli", "anime") or bg_spec.get("theme"):
        from .anime2d import render_ghibli_background

        return render_ghibli_background(bg_spec, w, h, t, cam_x=cam_x)

    top_col = _parse_rgba(bg_spec.get("top", shot.get("bg_top", raw.get("bg_top"))), (16, 20, 34, 255))
    bot_col = _parse_rgba(bg_spec.get("bottom", shot.get("bg_bottom", raw.get("bg_bottom"))), (32, 42, 68, 255))

    y = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    r = np.broadcast_to((top_col[0] * (1.0 - y) + bot_col[0] * y), (h, w))
    g = np.broadcast_to((top_col[1] * (1.0 - y) + bot_col[1] * y), (h, w))
    b = np.broadcast_to((top_col[2] * (1.0 - y) + bot_col[2] * y), (h, w))
    arr = np.stack([r, g, b], axis=-1).clip(0, 255).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    if bg_spec.get("grid"):
        step = max(24, int(w * float(bg_spec.get("grid_step", 0.08))))
        gc = _parse_rgba(bg_spec.get("grid_color"), (255, 255, 255, 22))
        for gx in range(0, w, step):
            draw.line([(gx, 0), (gx, h)], fill=gc, width=1)
        for gy in range(0, h, step):
            draw.line([(0, gy), (w, gy)], fill=gc, width=1)

    if bg_spec.get("stars"):
        n_stars = int(bg_spec.get("stars", 36))
        rng = np.random.default_rng(int(bg_spec.get("seed", 42)))
        xs = rng.uniform(0.0, w, size=n_stars)
        ys = rng.uniform(0.0, h * 0.65, size=n_stars)
        rs = rng.uniform(1.0, max(2.2, w * 0.004), size=n_stars)
        phases = rng.uniform(0.0, math.tau, size=n_stars)
        for i in range(n_stars):
            tw = 0.55 + 0.45 * math.sin(t * 2.5 + float(phases[i]))
            sa = int(220 * tw)
            sr = float(rs[i])
            draw.ellipse([xs[i] - sr, ys[i] - sr, xs[i] + sr, ys[i] + sr], fill=(255, 252, 230, sa))

    return img


def _draw_particles(draw: ImageDraw.ImageDraw, fx: dict[str, Any], t: float, w: int, h: int) -> None:
    """Deterministic 2D particle, anime atmospheric FX, and comic FX renderer."""
    from .anime2d import draw_anime_fx

    if draw_anime_fx(draw, fx, t, w, h):
        return
    start = float(fx.get("start", 0.0))
    end = float(fx.get("end", 9999.0))
    if not (start <= t <= end):
        return
    dt = max(0.0, t - start)
    kind = str(fx.get("type", "confetti")).lower()
    count = max(1, min(160, int(fx.get("count", 36))))
    seed = int(fx.get("seed", 101))
    opacity = eval_prop(fx.get("opacity"), t, 1.0)
    rng = np.random.default_rng(seed)

    if kind == "confetti":
        palette = [
            (255, 99, 132),
            (54, 162, 235),
            (255, 206, 86),
            (75, 222, 162),
            (184, 118, 255),
        ]
        xs = rng.uniform(0.05, 0.95, size=count)
        y0s = rng.uniform(-0.25, 0.25, size=count)
        vys = rng.uniform(0.18, 0.42, size=count)
        sways = rng.uniform(1.5, 4.5, size=count)
        sizes = rng.uniform(0.010, 0.022, size=count)
        for i in range(count):
            px = (float(xs[i]) + math.sin(dt * float(sways[i]) + i) * 0.04) * w
            py = ((float(y0s[i]) + float(vys[i]) * dt) % 1.15) * h
            sz = float(sizes[i]) * w
            c = palette[i % len(palette)]
            col = (c[0], c[1], c[2], int(230 * opacity))
            ang = dt * 4.0 + i
            dx, dy = math.cos(ang) * sz, math.sin(ang) * sz * 0.55
            draw.polygon([(px - dx, py - dy), (px + dy, py - dx), (px + dx, py + dy), (px - dy, py + dx)], fill=col)

    elif kind == "sparks":
        cx = eval_prop(fx.get("x"), t, 0.5) * w
        cy = eval_prop(fx.get("y"), t, 0.5) * h
        col = _parse_rgba(fx.get("color"), (255, 220, 96, 255), opacity)
        angs = rng.uniform(0.0, math.tau, size=count)
        spds = rng.uniform(0.12, 0.45, size=count)
        for i in range(count):
            dist = float(spds[i]) * dt * min(w, h)
            life = max(0.0, 1.0 - dt / max(0.25, float(fx.get("life", 0.9))))
            if life <= 0.0:
                continue
            x1 = cx + math.cos(float(angs[i])) * dist
            y1 = cy + math.sin(float(angs[i])) * dist + 0.12 * dt * dt * h
            x0 = cx + math.cos(float(angs[i])) * max(0.0, dist - w * 0.03)
            y0 = cy + math.sin(float(angs[i])) * max(0.0, dist - w * 0.03) + 0.12 * dt * dt * h
            scol = (col[0], col[1], col[2], int(col[3] * life))
            draw.line([(x0, y0), (x1, y1)], fill=scol, width=max(2, int(w * 0.004)))

    elif kind == "speed_lines":
        cx = eval_prop(fx.get("x"), t, 0.5) * w
        cy = eval_prop(fx.get("y"), t, 0.5) * h
        col = _parse_rgba(fx.get("color"), (255, 255, 255, 165), opacity)
        max_r = math.hypot(w, h) * 0.72
        inner_r = min(w, h) * float(fx.get("inner_radius", 0.28))
        flicker = int(t * 18.0)
        rng_f = np.random.default_rng(seed + flicker)
        angs = rng_f.uniform(0.0, math.tau, size=count)
        for ang in angs:
            r0 = inner_r * rng_f.uniform(0.85, 1.25)
            x0, y0 = cx + math.cos(float(ang)) * r0, cy + math.sin(float(ang)) * r0
            x1, y1 = cx + math.cos(float(ang)) * max_r, cy + math.sin(float(ang)) * max_r
            draw.line([(x0, y0), (x1, y1)], fill=col, width=max(1, int(w * 0.003)))

    elif kind == "burst":
        cx = eval_prop(fx.get("x"), t, 0.5) * w
        cy = eval_prop(fx.get("y"), t, 0.5) * h
        col = _parse_rgba(fx.get("color"), (255, 214, 68, 235), opacity)
        outline = _parse_rgba(fx.get("outline"), (20, 24, 34, 255), opacity)
        spikes = max(6, min(24, int(fx.get("spikes", 12))))
        r_outer = min(w, h) * float(fx.get("radius", 0.16)) * (0.85 + 0.15 * math.sin(dt * 12.0))
        r_inner = r_outer * 0.52
        pts = []
        for i in range(spikes * 2):
            ang = (i / (spikes * 2)) * math.tau + dt * 0.6
            rad = r_outer if i % 2 == 0 else r_inner
            pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
        draw.polygon(pts, fill=col, outline=outline, width=max(2, int(w * 0.004)))

    elif kind in ("rain", "snow"):
        xs = rng.uniform(0.0, 1.0, size=count)
        y0s = rng.uniform(0.0, 1.0, size=count)
        spds = rng.uniform(0.45 if kind == "rain" else 0.08, 0.95 if kind == "rain" else 0.20, size=count)
        col = _parse_rgba(fx.get("color"), (180, 220, 255, 160) if kind == "rain" else (245, 250, 255, 200), opacity)
        for i in range(count):
            px = ((float(xs[i]) + (0.04 * math.sin(dt * 2.0 + i) if kind == "snow" else -0.08 * dt)) % 1.0) * w
            py = ((float(y0s[i]) + float(spds[i]) * dt) % 1.0) * h
            if kind == "rain":
                draw.line([(px, py), (px - w * 0.012, py + h * 0.032)], fill=col, width=max(1, int(w * 0.0025)))
            else:
                sr = max(2.0, w * 0.006 * rng.uniform(0.6, 1.4))
                draw.ellipse([px - sr, py - sr, px + sr, py + sr], fill=col)

    elif kind == "orbs":
        xs = rng.uniform(0.05, 0.95, size=count)
        ys = rng.uniform(0.05, 0.95, size=count)
        rs = rng.uniform(0.015, 0.065, size=count)
        col = _parse_rgba(fx.get("color"), (96, 240, 220, 55), opacity)
        for i in range(count):
            px = (float(xs[i]) + math.sin(dt * 0.5 + i) * 0.03) * w
            py = (float(ys[i]) + math.cos(dt * 0.4 + i * 1.3) * 0.03) * h
            rad = float(rs[i]) * min(w, h)
            draw.ellipse([px - rad, py - rad, px + rad, py + rad], fill=col)


def _draw_element(
    img: Image.Image,
    draw: ImageDraw.ImageDraw,
    el: dict[str, Any],
    t: float,
    w: int,
    h: int,
    cam_x: float,
    cam_y: float,
    cam_zoom: float,
    base_dir: Path | None,
    rig_anchors: dict[str, dict[str, Any]],
) -> None:
    """Draw one 2D scene element with camera transform, parallax, easing, and squash-and-stretch."""
    start = float(el.get("start", 0.0))
    end = float(el.get("end", 9999.0))
    if not (start <= t <= end):
        return

    opacity = eval_prop(el.get("opacity"), t, 1.0)
    if opacity <= 0.01:
        return

    parallax = float(el.get("parallax", 1.0))
    raw_x = eval_prop(el.get("x"), t, 0.5)
    raw_y = eval_prop(el.get("y"), t, 0.5)
    raw_x, raw_y, phys_squash = _eval_physics(el.get("physics"), t, raw_x, raw_y)

    # World -> Screen with 2D camera zoom & multi-layer parallax
    zoom_eff = 1.0 + (cam_zoom - 1.0) * parallax
    sx = (0.5 + (raw_x - 0.5 - (cam_x - 0.5) * parallax) * zoom_eff) * w
    sy = (0.5 + (raw_y - 0.5 - (cam_y - 0.5) * parallax) * zoom_eff) * h

    scale = eval_prop(el.get("scale"), t, 1.0) * zoom_eff
    squash = eval_prop(el.get("squash"), t, 1.0) * phys_squash
    fill = _parse_rgba(el.get("fill", el.get("color")), (80, 210, 240, 255), opacity)
    outline = _parse_rgba(el.get("outline"), (20, 24, 34, 255), opacity) if el.get("outline") else None
    stroke_w = max(1, int(round(float(el.get("stroke_width", 0.004)) * w * scale)))

    kind = str(el.get("type", "rect")).lower()

    if kind == "rig2d":
        unit_px = float(el.get("size", 0.24)) * min(w, h) * scale
        spec = dict(el)
        spec["action"] = eval_str_prop(el.get("action"), t, "idle")
        spec["expression"] = eval_str_prop(el.get("expression"), t, "neutral")
        spec["viseme"] = eval_str_prop(el.get("viseme"), t, "")
        spec["facing"] = eval_prop(el.get("facing"), t, 1.0)
        spec["squash"] = squash
        meta = draw_rig2d(draw, sx, sy, unit_px, t - start, spec)
        if el.get("id"):
            rig_anchors[str(el["id"])] = meta
        return

    if kind in ("rect", "rounded_rect"):
        rw = eval_prop(el.get("w"), t, 0.20) * w * scale
        rh = eval_prop(el.get("h"), t, 0.12) * h * scale
        box = [sx - rw * 0.5, sy - rh * 0.5, sx + rw * 0.5, sy + rh * 0.5]
        if kind == "rounded_rect":
            rad = max(2, int(round(float(el.get("radius", 0.02)) * min(w, h) * scale)))
            draw.rounded_rectangle(box, radius=rad, fill=fill, outline=outline, width=stroke_w if outline else 0)
        else:
            draw.rectangle(box, fill=fill, outline=outline, width=stroke_w if outline else 0)
        return

    if kind in ("circle", "ellipse"):
        rx = eval_prop(el.get("r", el.get("rx")), t, 0.06) * min(w, h) * scale / math.sqrt(max(0.25, squash))
        ry = eval_prop(el.get("r", el.get("ry")), t, 0.06) * min(w, h) * scale * squash
        draw.ellipse([sx - rx, sy - ry, sx + rx, sy + ry], fill=fill, outline=outline, width=stroke_w if outline else 0)
        if el.get("highlight"):
            hr = min(rx, ry) * 0.30
            draw.ellipse([sx - rx * 0.35 - hr, sy - ry * 0.35 - hr, sx - rx * 0.35 + hr, sy - ry * 0.35 + hr], fill=(255, 255, 255, int(130 * opacity)))
        return

    if kind == "star":
        pts_n = max(4, int(el.get("points", 5)))
        r_out = eval_prop(el.get("r"), t, 0.07) * min(w, h) * scale
        r_in = r_out * float(el.get("inner_ratio", 0.45))
        rot = math.radians(eval_prop(el.get("rotation"), t, 0.0))
        pts = []
        for i in range(pts_n * 2):
            ang = rot - math.pi * 0.5 + (i / (pts_n * 2)) * math.tau
            rad = r_out if i % 2 == 0 else r_in
            pts.append((sx + math.cos(ang) * rad, sy + math.sin(ang) * rad))
        draw.polygon(pts, fill=fill, outline=outline, width=stroke_w if outline else 0)
        return

    if kind in ("line", "polyline", "polygon", "arrow"):
        raw_pts = el.get("points") or [[0.3, 0.5], [0.7, 0.5]]
        pts = [
            (
                (0.5 + (float(p[0]) - 0.5 - (cam_x - 0.5) * parallax) * zoom_eff) * w,
                (0.5 + (float(p[1]) - 0.5 - (cam_y - 0.5) * parallax) * zoom_eff) * h,
            )
            for p in raw_pts
        ]
        if kind == "polygon":
            draw.polygon(pts, fill=fill, outline=outline, width=stroke_w if outline else 0)
        else:
            draw.line(pts, fill=fill, width=max(2, stroke_w))
            if kind == "arrow" and len(pts) >= 2:
                p0, p1 = pts[-2], pts[-1]
                ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
                hl = max(10.0, min(w, h) * 0.032 * scale)
                a1 = (p1[0] - hl * math.cos(ang - 0.45), p1[1] - hl * math.sin(ang - 0.45))
                a2 = (p1[0] - hl * math.cos(ang + 0.45), p1[1] - hl * math.sin(ang + 0.45))
                draw.polygon([p1, a1, a2], fill=fill)
        return

    if kind == "speech_bubble":
        # Can attach to a rig2d character by target_id!
        target_id = el.get("target_id")
        if target_id and str(target_id) in rig_anchors:
            hx, hy = rig_anchors[str(target_id)]["head_pos"]
            hr = rig_anchors[str(target_id)]["head_radius"]
            sx = hx + float(el.get("offset_x", 0.0)) * w
            sy = hy - hr * 1.9 + float(el.get("offset_y", 0.0)) * h

        text = eval_str_prop(el.get("text"), t, "Hello!")
        font_px = max(12, int(round(float(el.get("font_size", 0.038)) * w * scale)))
        font = _load_font(font_px)
        bb = draw.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        pad_x, pad_y = int(font_px * 0.75), int(font_px * 0.52)
        bw = max(tw + pad_x * 2, int(w * float(el.get("min_w", 0.24))))
        bh = th + pad_y * 2
        bx0, by0 = sx - bw * 0.5, sy - bh * 0.5
        bx1, by1 = sx + bw * 0.5, sy + bh * 0.5
        bg = _parse_rgba(el.get("fill"), (252, 253, 255, 245), opacity)
        out_c = _parse_rgba(el.get("outline"), (20, 24, 34, 255), opacity)
        txt_c = _parse_rgba(el.get("text_color"), (18, 22, 32, 255), opacity)
        rad = max(8, int(bh * 0.30))
        # Tail pointer
        tail_x = sx + float(el.get("tail_dx", 0.0)) * w
        tail_pts = [(sx - bw * 0.10, by1 - 2), (sx + bw * 0.10, by1 - 2), (tail_x, by1 + bh * 0.35)]
        draw.polygon(tail_pts, fill=bg, outline=out_c, width=max(2, stroke_w))
        draw.rounded_rectangle([bx0, by0, bx1, by1], radius=rad, fill=bg, outline=out_c, width=max(2, stroke_w))
        draw.text((sx - tw * 0.5, sy - th * 0.5 - bb[1] * 0.3), text, font=font, fill=txt_c)
        return

    if kind == "text":
        text = eval_str_prop(el.get("text"), t, "")
        font_px = max(12, int(round(float(el.get("font_size", 0.055)) * w * scale)))
        font = _load_font(font_px)
        bb = draw.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        tx, ty = sx - tw * 0.5, sy - th * 0.5
        if el.get("shadow", True):
            off = max(2, int(font_px * 0.07))
            draw.text((tx + off, ty + off), text, font=font, fill=(0, 0, 0, int(170 * opacity)))
        if outline is not None:
            draw.text((tx, ty), text, font=font, fill=fill, stroke_width=max(1, stroke_w), stroke_fill=outline)
        else:
            draw.text((tx, ty), text, font=font, fill=fill)
        return

    if kind == "progress_bar":
        bw = eval_prop(el.get("w"), t, 0.72) * w * scale
        bh = eval_prop(el.get("h"), t, 0.026) * h * scale
        prog = max(0.0, min(1.0, eval_prop(el.get("progress"), t, 0.5)))
        bg = _parse_rgba(el.get("bg_color"), (28, 34, 48, 220), opacity)
        rad = max(3, int(bh * 0.45))
        x0, y0, x1, y1 = sx - bw * 0.5, sy - bh * 0.5, sx + bw * 0.5, sy + bh * 0.5
        draw.rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=bg, outline=outline, width=max(1, stroke_w) if outline else 0)
        fw = max(bh * 0.6, bw * prog) if prog > 0.005 else 0.0
        if fw > 0:
            draw.rounded_rectangle([x0, y0, min(x1, x0 + fw), y1], radius=rad, fill=fill)
        if el.get("label"):
            lbl = str(el["label"])
            font = _load_font(max(12, int(bh * 0.82)))
            draw.text((x0, y0 - bh * 1.15), lbl, font=font, fill=(245, 248, 255, int(240 * opacity)))
        return

    if kind == "bar_chart":
        bw = eval_prop(el.get("w"), t, 0.80) * w * scale
        bh = eval_prop(el.get("h"), t, 0.42) * h * scale
        items = el.get("items") or []
        if not items:
            return
        max_val = max(1e-5, float(el.get("max_value", max(float(it.get("value", 1.0)) for it in items))))
        reveal_t = max(0.2, float(el.get("reveal_duration", 1.8)))
        u = _ease(min(1.0, (t - start) / reveal_t), "ease_out")
        row_h = bh / max(1, len(items))
        bar_h = row_h * 0.58
        x0 = sx - bw * 0.5
        y0 = sy - bh * 0.5
        font = _load_font(max(12, int(bar_h * 0.46)))
        val_font = _load_font(max(12, int(bar_h * 0.48)))
        for idx, it in enumerate(items):
            ry = y0 + idx * row_h
            val = float(it.get("value", 0.0)) * u
            frac = max(0.02, min(1.0, val / max_val))
            bcol = _parse_rgba(it.get("color"), (64, 212, 245, 255), opacity)
            # Track
            draw.rounded_rectangle([x0, ry + bar_h * 0.45, x0 + bw, ry + bar_h * 1.45], radius=max(4, int(bar_h * 0.25)), fill=(255, 255, 255, int(26 * opacity)))
            # Filled bar
            draw.rounded_rectangle([x0, ry + bar_h * 0.45, x0 + bw * frac, ry + bar_h * 1.45], radius=max(4, int(bar_h * 0.25)), fill=bcol)
            # Label & value
            lbl = str(it.get("label", f"#{idx + 1}"))
            suffix = str(el.get("suffix", ""))
            vtxt = f"{int(round(val)):,}{suffix}"
            draw.text((x0 + 4, ry - bar_h * 0.05), lbl, font=font, fill=(242, 246, 255, int(245 * opacity)))
            vbb = draw.textbbox((0, 0), vtxt, font=val_font)
            vw = vbb[2] - vbb[0]
            draw.text((x0 + bw - vw - 6, ry + bar_h * 0.62), vtxt, font=val_font, fill=(255, 255, 255, int(250 * opacity)))
        return

    if kind == "counter_card":
        cw = eval_prop(el.get("w"), t, 0.68) * w * scale
        ch = eval_prop(el.get("h"), t, 0.14) * h * scale
        val = eval_prop(el.get("value"), t, 0.0)
        prefix = str(el.get("prefix", ""))
        suffix = str(el.get("suffix", ""))
        label = str(el.get("label", ""))
        bg = _parse_rgba(el.get("bg_color"), (18, 24, 38, 225), opacity)
        rad = max(8, int(ch * 0.22))
        draw.rounded_rectangle([sx - cw * 0.5, sy - ch * 0.5, sx + cw * 0.5, sy + ch * 0.5], radius=rad, fill=bg, outline=outline or fill, width=max(2, stroke_w))
        vtxt = f"{prefix}{int(round(val)):,}{suffix}"
        vfont = _load_font(max(16, int(ch * 0.46)))
        lfont = _load_font(max(12, int(ch * 0.22)))
        vbb = draw.textbbox((0, 0), vtxt, font=vfont)
        draw.text((sx - (vbb[2] - vbb[0]) * 0.5, sy - ch * 0.34), vtxt, font=vfont, fill=fill)
        if label:
            lbb = draw.textbbox((0, 0), label, font=lfont)
            draw.text((sx - (lbb[2] - lbb[0]) * 0.5, sy + ch * 0.16), label, font=lfont, fill=(210, 220, 236, int(235 * opacity)))
        return

    if kind == "split_panel":
        # Two-column or two-row comparison card
        pw = eval_prop(el.get("w"), t, 0.88) * w * scale
        ph = eval_prop(el.get("h"), t, 0.28) * h * scale
        gap = w * 0.025
        left_col = _parse_rgba(el.get("left_color"), (46, 134, 222, 230), opacity)
        right_col = _parse_rgba(el.get("right_color"), (238, 82, 83, 230), opacity)
        rad = max(8, int(ph * 0.10))
        hw = (pw - gap) * 0.5
        draw.rounded_rectangle([sx - pw * 0.5, sy - ph * 0.5, sx - gap * 0.5, sy + ph * 0.5], radius=rad, fill=left_col, outline=outline, width=stroke_w if outline else 0)
        draw.rounded_rectangle([sx + gap * 0.5, sy - ph * 0.5, sx + pw * 0.5, sy + ph * 0.5], radius=rad, fill=right_col, outline=outline, width=stroke_w if outline else 0)
        fnt = _load_font(max(14, int(ph * 0.16)))
        lt = str(el.get("left_text", "A"))
        rt = str(el.get("right_text", "B"))
        lbb = draw.textbbox((0, 0), lt, font=fnt)
        rbb = draw.textbbox((0, 0), rt, font=fnt)
        draw.text((sx - pw * 0.5 + hw * 0.5 - (lbb[2] - lbb[0]) * 0.5, sy - (lbb[3] - lbb[1]) * 0.5), lt, font=fnt, fill=(255, 255, 255, int(250 * opacity)))
        draw.text((sx + gap * 0.5 + hw * 0.5 - (rbb[2] - rbb[0]) * 0.5, sy - (rbb[3] - rbb[1]) * 0.5), rt, font=fnt, fill=(255, 255, 255, int(250 * opacity)))
        return

    if kind == "image" and el.get("src"):
        p = Path(str(el["src"]))
        if not p.is_absolute() and base_dir is not None:
            p = (base_dir / p).resolve()
        if p.is_file():
            im = Image.open(p).convert("RGBA")
            tw = max(4, int(round(eval_prop(el.get("w"), t, 0.35) * w * scale)))
            th = max(4, int(round(eval_prop(el.get("h"), t, 0.35) * h * scale)))
            im = im.resize((tw, th), Image.Resampling.LANCZOS)
            if opacity < 0.999:
                a_ch = im.split()[3].point(lambda v: int(v * opacity))
                im.putalpha(a_ch)
            img_rgba = img.convert("RGBA")
            img_rgba.alpha_composite(im, (int(sx - tw * 0.5), int(sy - th * 0.5)))
            img.paste(img_rgba.convert("RGB"))


def _active_shot_at(raw: dict[str, Any], t: float) -> tuple[dict[str, Any], float]:
    """Return ``(active_shot, local_t)`` for global timeline time ``t``."""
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


def render_2d_frame(
    raw: dict[str, Any],
    t: float,
    width: int,
    height: int,
    *,
    base_dir: Path | None = None,
    clean: bool = False,
) -> np.ndarray:
    """Render one RGB uint8 frame of a native 2D PyReels v1.5 project (zero GPU required)."""
    shot, local_t = _active_shot_at(raw, t)

    # Supersampling: 2x for HD/final renders (>= 540px wide), 1x for fast low-res previews
    ss_cfg = raw.get("supersample", "auto")
    if ss_cfg == "auto":
        ss = 2 if width >= 540 else 1
    else:
        ss = max(1, min(2, int(ss_cfg)))

    rw, rh = width * ss, height * ss
    # 2D Camera evaluation
    cam = shot.get("camera2d") if isinstance(shot.get("camera2d"), dict) else {}
    cam_x = eval_prop(cam.get("x"), local_t, 0.5)
    cam_y = eval_prop(cam.get("y"), local_t, 0.5)
    cam_zoom = max(0.25, eval_prop(cam.get("zoom"), local_t, 1.0))
    shake = eval_prop(cam.get("shake"), local_t, 0.0)
    if shake > 1e-4:
        cam_x += math.sin(local_t * 47.0) * shake
        cam_y += math.cos(local_t * 53.0) * shake

    img = _make_background(shot, raw, rw, rh, local_t, cam_x=cam_x)
    draw = ImageDraw.Draw(img, "RGBA")

    # Optional camera follow (tracks an element's keyframed position)
    follow_id = cam.get("follow")
    elements = list(shot.get("elements") or raw.get("elements") or [])
    if follow_id:
        for el in elements:
            if str(el.get("id", "")) == str(follow_id):
                cam_x = eval_prop(el.get("x"), local_t, cam_x)
                cam_y = eval_prop(el.get("y"), local_t, cam_y) - 0.12
                break

    # Background 2D Particles & FX (layer == "back")
    all_fx = list(shot.get("fx2d") or raw.get("fx2d") or [])
    for fx in all_fx:
        if str(fx.get("layer", "front")).lower() == "back":
            _draw_particles(draw, fx, local_t, rw, rh)

    # Sort elements by z-order (preserving declaration order on ties)
    indexed = sorted(enumerate(elements), key=lambda pair: (float(pair[1].get("z", 0.0)), pair[0]))
    rig_anchors: dict[str, dict[str, Any]] = {}

    for _, el in indexed:
        _draw_element(img, draw, el, local_t, rw, rh, cam_x, cam_y, cam_zoom, base_dir, rig_anchors)

    # Foreground 2D Particles & FX
    for fx in all_fx:
        if str(fx.get("layer", "front")).lower() != "back":
            _draw_particles(draw, fx, local_t, rw, rh)

    # Downsample 2x -> 1x with Lanczos anti-aliasing
    if ss > 1:
        img = img.resize((width, height), Image.Resampling.LANCZOS)

    rgb = np.array(img.convert("RGB"), dtype=np.uint8)

    # Optional painterly anime warm sunlit bloom & watercolor film grade
    if shot.get("ghibli_grade") or raw.get("ghibli_grade"):
        from .anime2d import apply_ghibli_film_grade

        rgb = apply_ghibli_film_grade(rgb)

    # Composite any 2D overlay layers (karaoke captions, titles, lower thirds)
    if raw.get("layers") or shot.get("layers"):
        rgb = composite_project_layers(rgb, raw, t, base_dir=base_dir)

    # Composite Chromium-grade styled subtitles (global or per-shot)
    if raw.get("subtitles") or shot.get("subtitles"):
        from .subtitles import composite_subtitles_2d

        rgb = composite_subtitles_2d(rgb, raw, t)

    # Optional PyReels version badge (respects branding: false)
    if not clean and raw.get("branding", True):
        from . import __version__

        badge_img = Image.fromarray(rgb, mode="RGB").convert("RGBA")
        bdraw = ImageDraw.Draw(badge_img, "RGBA")
        fnt = _load_font(max(11, int(width * 0.022)))
        tag = f"PYREELS / {__version__}"
        bb = bdraw.textbbox((0, 0), tag, font=fnt)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        pad = max(6, int(width * 0.012))
        bdraw.rounded_rectangle([pad, pad, pad + tw + pad * 2, pad + th + pad], radius=max(4, pad // 2), fill=(12, 16, 26, 175))
        bdraw.text((pad * 2, pad + pad // 3), tag, font=fnt, fill=(86, 235, 206, 240))
        rgb = np.array(badge_img.convert("RGB"), dtype=np.uint8)

    return rgb
