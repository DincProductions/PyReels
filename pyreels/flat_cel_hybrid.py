"""PyReels v1.5.1 Flat Cel Hybrid Flat 2D Illustrated Cel Character Modeler (2D-over-3D Hybrid Style).

Faithfully reproduces the viral '2D flat stickman cel in a shaded 3D room' aesthetic:
- 100% flat 2D vector fills (zero 3D shading, bevels, or gradients on the character)
- Oversized pure-white circular head (~1/3 total height) with crisp black outline
- Graphic flat hair silhouettes (spiky_swept, bob_bangs, side_part, bald)
- Minimalist high-readability face: dot eyes with directional gaze, thick expressive
  eyebrow bars, pantomime mouth shapes, and optional animated comic sweat drop
- Flat saturated geometric clothing (T-shirt + shorts or A-line skirt)
- Thin uniform black stick arms & legs with flat oval feet strictly pinned to the floor
- Soft directional + contact ground shadow tying the flat 2D cel to the 3D floor plane
"""
from __future__ import annotations

import math
from typing import Any

from PIL import ImageDraw

from .rig2d import _parse_rgba

FLAT_CEL_HAIR_STYLES = ("spiky_swept", "bob_bangs", "side_part", "bald")

FLAT_CEL_EXPRESSIONS = (
    "neutral",
    "happy",
    "smug",
    "guilty",
    "nervous",
    "shocked",
    "fearful",
    "angry",
    "sad",
)

FLAT_CEL_ACTIONS = (
    "idle",
    "walk",
    "point",
    "guilty_shrug",
    "shocked_spread",
    "hands_on_hips",
    "look_down",
    "hold_mug",
    "celebrate",
    "wave",
    "talk",
)


def _quad_curve_pts(
    p0: tuple[float, float],
    ctrl: tuple[float, float],
    p1: tuple[float, float],
    steps: int = 10,
) -> list[tuple[float, float]]:
    pts = []
    for i in range(steps + 1):
        u = i / float(steps)
        iu = 1.0 - u
        x = iu * iu * p0[0] + 2.0 * iu * u * ctrl[0] + u * u * p1[0]
        y = iu * iu * p0[1] + 2.0 * iu * u * ctrl[1] + u * u * p1[1]
        pts.append((x, y))
    return pts


def _draw_stick_limb(
    draw: ImageDraw.ImageDraw,
    p0: tuple[float, float],
    ctrl: tuple[float, float],
    p1: tuple[float, float],
    width: int,
    color: tuple[int, int, int, int],
    draw_hand: bool = True,
) -> None:
    pts = _quad_curve_pts(p0, ctrl, p1, steps=10)
    draw.line(pts, fill=color, width=width, joint="curve")
    r = max(2.0, width * 0.55)
    draw.ellipse([p0[0] - r, p0[1] - r, p0[0] + r, p0[1] + r], fill=color)
    if draw_hand:
        hr = max(2.8, width * 0.95)
        draw.ellipse([p1[0] - hr, p1[1] - hr, p1[0] + hr, p1[1] + hr], fill=color)


def _draw_flat_cel_hair(
    draw: ImageDraw.ImageDraw,
    hx: float,
    hy: float,
    hr: float,
    facing: float,
    hair_style: str,
    hair_col: tuple[int, int, int, int],
    outline: tuple[int, int, int, int],
    ow: int,
) -> None:
    if hair_style == "bald":
        return

    if hair_style == "spiky_swept":
        # Graphic triangular swept spiky hair (Leo style)
        f = facing
        pts = [
            (hx - hr * 0.98, hy - hr * 0.22),
            (hx - hr * 1.12, hy - hr * 0.62),
            (hx - hr * 0.65, hy - hr * 0.68),
            (hx - hr * 0.72 * f, hy - hr * 1.24),
            (hx - hr * 0.12 * f, hy - hr * 0.96),
            (hx + hr * 0.28 * f, hy - hr * 1.32),
            (hx + hr * 0.58 * f, hy - hr * 0.94),
            (hx + hr * 1.08 * f, hy - hr * 0.98),
            (hx + hr * 0.96 * f, hy - hr * 0.42),
            (hx + hr * 0.96, hy - hr * 0.22),
            (hx + hr * 0.55, hy - hr * 0.54),
            (hx, hy - hr * 0.44),
            (hx - hr * 0.55, hy - hr * 0.54),
        ]
        # Clean top hair cap + bold graphic spikes
        draw.chord([hx - hr * 1.03, hy - hr * 1.05, hx + hr * 1.03, hy + hr * 0.15], 195, 345, fill=hair_col, outline=outline, width=ow)
        spikes = [
            [(hx - hr * 0.78, hy - hr * 0.68), (hx - hr * 0.35 + f * hr * 0.28, hy - hr * 1.34), (hx + hr * 0.05, hy - hr * 0.78)],
            [(hx - hr * 0.22, hy - hr * 0.78), (hx + hr * 0.28 + f * hr * 0.35, hy - hr * 1.38), (hx + hr * 0.58, hy - hr * 0.72)],
            [(hx + hr * 0.30, hy - hr * 0.68), (hx + hr * 0.88 + f * hr * 0.22, hy - hr * 1.10), (hx + hr * 0.92, hy - hr * 0.40)],
        ]
        for sp in spikes:
            draw.polygon(sp, fill=hair_col, outline=outline, width=ow)
        # Re-fill inner cap smoothly so spike bases blend seamlessly
        draw.chord([hx - hr * 0.98, hy - hr * 0.98, hx + hr * 0.98, hy + hr * 0.08], 198, 342, fill=hair_col)

    elif hair_style == "bob_bangs":
        # Straight graphic bob with clean bangs (Maya style)
        # Left & right straight bob sides framing the circular head
        for side in (-1.0, 1.0):
            pts = [
                (hx + side * hr * 0.78, hy - hr * 0.62),
                (hx + side * hr * 1.16, hy - hr * 0.52),
                (hx + side * hr * 1.24, hy + hr * 0.98),
                (hx + side * hr * 0.78, hy + hr * 0.86),
            ]
            draw.polygon(pts, fill=hair_col, outline=outline, width=ow)
        # Smooth crown + straight forehead bangs
        draw.chord([hx - hr * 1.12, hy - hr * 1.14, hx + hr * 1.12, hy + hr * 0.22], 185, 355, fill=hair_col, outline=outline, width=ow)
        draw.rectangle([hx - hr * 0.88, hy - hr * 0.68, hx + hr * 0.88, hy - hr * 0.36], fill=hair_col)
        draw.line([(hx - hr * 0.86, hy - hr * 0.36), (hx + hr * 0.86, hy - hr * 0.36)], fill=outline, width=ow)

    elif hair_style == "side_part":
        draw.chord([hx - hr * 1.05, hy - hr * 1.08, hx + hr * 1.05, hy + hr * 0.12], 190, 350, fill=hair_col, outline=outline, width=ow)
        swoop = [
            (hx - hr * 0.85, hy - hr * 0.65),
            (hx + facing * hr * 0.35, hy - hr * 1.22),
            (hx + facing * hr * 1.05, hy - hr * 0.62),
            (hx + facing * hr * 0.25, hy - hr * 0.52),
        ]
        draw.polygon(swoop, fill=hair_col, outline=outline, width=ow)


def _draw_flat_cel_face(
    draw: ImageDraw.ImageDraw,
    hx: float,
    hy: float,
    hr: float,
    facing: float,
    expression: str,
    look_x: float,
    look_y: float,
    t: float,
    outline: tuple[int, int, int, int],
    ow: int,
    sweat_drop: bool = False,
) -> None:
    """Minimalist high-readability cartoon face with thick expressive eyebrow bars."""
    fcx = hx + facing * hr * 0.14
    ey = hy + hr * 0.04
    sep = hr * 0.38
    er = max(2.6, hr * 0.088)
    blink = ((t * 0.26 + 0.31) % 1.0) > 0.96

    gx = max(-1.0, min(1.0, look_x)) * hr * 0.10
    gy = max(-1.0, min(1.0, look_y)) * hr * 0.10

    ex_l = fcx - sep * 0.5 + gx
    ex_r = fcx + sep * 0.5 + gx
    ey_g = ey + gy

    # Eyes
    for ex in (ex_l, ex_r):
        if blink:
            draw.line([(ex - er * 1.3, ey_g), (ex + er * 1.3, ey_g)], fill=outline, width=max(2, ow))
        elif expression == "shocked":
            # Wide white eyes with tiny pinpoint pupils!
            wr = er * 1.9
            draw.ellipse([ex - wr, ey_g - wr * 1.15, ex + wr, ey_g + wr * 1.15], fill=(255, 255, 255, 255), outline=outline, width=max(2, ow))
            pr = max(1.8, er * 0.55)
            draw.ellipse([ex - pr, ey_g - pr, ex + pr, ey_g + pr], fill=outline)
        else:
            draw.ellipse([ex - er * 0.85, ey_g - er * 1.15, ex + er * 0.85, ey_g + er * 1.15], fill=outline)

    # Thick expressive black eyebrow bars (the hallmark of Flat Cel Hybrid emotion readability!)
    brow_w = max(3, int(round(hr * 0.11)))
    blen = hr * 0.22
    by = ey_g - hr * 0.24
    if expression == "angry":
        draw.line([(ex_l - blen, by - hr * 0.08), (ex_l + blen * 0.8, by + hr * 0.10)], fill=outline, width=brow_w)
        draw.line([(ex_r - blen * 0.8, by + hr * 0.10), (ex_r + blen, by - hr * 0.08)], fill=outline, width=brow_w)
    elif expression in ("guilty", "nervous", "fearful", "sad"):
        draw.line([(ex_l - blen, by + hr * 0.08), (ex_l + blen * 0.8, by - hr * 0.08)], fill=outline, width=brow_w)
        draw.line([(ex_r - blen * 0.8, by - hr * 0.08), (ex_r + blen, by + hr * 0.08)], fill=outline, width=brow_w)
    elif expression == "shocked":
        draw.arc([ex_l - blen, by - hr * 0.22, ex_l + blen, by + hr * 0.04], 195, 345, fill=outline, width=brow_w)
        draw.arc([ex_r - blen, by - hr * 0.22, ex_r + blen, by + hr * 0.04], 195, 345, fill=outline, width=brow_w)
    elif expression == "smug":
        draw.line([(ex_l - blen, by + hr * 0.02), (ex_l + blen, by - hr * 0.04)], fill=outline, width=brow_w)
        draw.arc([ex_r - blen, by - hr * 0.16, ex_r + blen, by + hr * 0.06], 195, 345, fill=outline, width=brow_w)
    else:
        draw.line([(ex_l - blen * 0.85, by), (ex_l + blen * 0.85, by)], fill=outline, width=max(2, brow_w - 1))
        draw.line([(ex_r - blen * 0.85, by), (ex_r + blen * 0.85, by)], fill=outline, width=max(2, brow_w - 1))

    # Minimal curved line nose
    nx = fcx + facing * hr * 0.06 + gx * 0.4
    ny = ey_g + hr * 0.16
    draw.arc([nx - hr * 0.06, ny - hr * 0.06, nx + hr * 0.06, ny + hr * 0.08], 270 if facing > 0 else 90, 90 if facing > 0 else 270, fill=outline, width=max(2, ow - 1))

    # Pantomime Expression Mouth (crisp, never noisy)
    mx = fcx + gx * 0.3
    my = hy + hr * 0.44 + gy * 0.3
    mw = hr * 0.26
    if expression == "happy":
        draw.arc([mx - mw, my - hr * 0.14, mx + mw, my + hr * 0.16], 10, 170, fill=outline, width=max(2, ow))
    elif expression == "smug":
        draw.arc([mx - mw * 0.8, my - hr * 0.12, mx + mw * 1.1, my + hr * 0.14], 20, 150, fill=outline, width=max(2, ow))
    elif expression in ("shocked", "fearful"):
        draw.ellipse([mx - mw * 0.62, my - hr * 0.16, mx + mw * 0.62, my + hr * 0.22], fill=(24, 20, 24, 255), outline=outline, width=max(2, ow))
    elif expression in ("guilty", "nervous"):
        # Wavy nervous grimace / clenched teeth pill
        draw.rounded_rectangle([mx - mw * 0.85, my - hr * 0.08, mx + mw * 0.85, my + hr * 0.12], radius=max(3, int(hr * 0.08)), fill=(255, 255, 255, 255), outline=outline, width=max(2, ow))
        draw.line([(mx - mw * 0.80, my + hr * 0.02), (mx + mw * 0.80, my + hr * 0.02)], fill=outline, width=max(1, ow - 1))
    elif expression == "angry":
        draw.polygon([(mx - mw * 0.85, my + hr * 0.12), (mx, my - hr * 0.06), (mx + mw * 0.85, my + hr * 0.12)], fill=(24, 20, 24, 255), outline=outline, width=max(2, ow))
    elif expression == "sad":
        draw.arc([mx - mw * 0.8, my - hr * 0.02, mx + mw * 0.8, my + hr * 0.22], 195, 345, fill=outline, width=max(2, ow))
    else:
        draw.line([(mx - mw * 0.65, my), (mx + mw * 0.65, my)], fill=outline, width=max(2, ow))

    # Optional 2D comic sweat drop near temple!
    if sweat_drop:
        bob = math.sin(t * 6.0) * hr * 0.05
        sx = hx - facing * hr * 0.78
        sy = hy - hr * 0.18 + bob
        sr = hr * 0.14
        pts = [(sx, sy - sr * 1.5), (sx - sr * 0.85, sy + sr * 0.2), (sx, sy + sr * 1.0), (sx + sr * 0.85, sy + sr * 0.2)]
        draw.polygon(pts, fill=(96, 204, 255, 255), outline=outline, width=max(2, ow - 1))
        draw.ellipse([sx - sr * 0.35, sy - sr * 0.15, sx - sr * 0.05, sy + sr * 0.25], fill=(255, 255, 255, 240))


def draw_flat_cel_hybrid_2d(
    draw: ImageDraw.ImageDraw,
    foot_x: float,
    foot_y: float,
    total_height_px: float,
    t: float,
    spec: dict[str, Any],
) -> dict[str, Any]:
    """Render a 100% flat 2D Flat Cel Hybrid stickman character with feet strictly pinned to ``(foot_x, foot_y)``.

    ``total_height_px`` is the full head-to-foot pixel height of the character (so scaling
    shrinks/grows cleanly from the exact floor plane without ever floating or sinking!).
    """
    H = max(24.0, float(total_height_px))
    facing = -1.0 if float(spec.get("facing", 1.0)) < 0 else 1.0
    action = str(spec.get("action", "idle")).lower()
    expression = str(spec.get("expression", "neutral")).lower()
    hair_style = str(spec.get("hair_style", "spiky_swept")).lower()
    bottom_style = str(spec.get("bottom", "shorts")).lower()  # "shorts" | "skirt"
    sweat_drop = bool(spec.get("sweat_drop", False))
    look_x = float(spec.get("look_x", 0.0))
    look_y = float(spec.get("look_y", 0.0))

    head_fill = _parse_rgba(spec.get("skin", spec.get("head_fill")), (255, 255, 255, 255))
    shirt = _parse_rgba(spec.get("shirt", spec.get("color")), (232, 93, 74, 255))  # coral-red default
    pants = _parse_rgba(spec.get("pants"), (30, 58, 95, 255))
    hair_col = _parse_rgba(spec.get("hair"), (20, 22, 26, 255))
    outline = _parse_rgba(spec.get("outline"), (16, 18, 22, 255))

    ow = max(2, int(round(H * 0.015)))
    limb_w = max(2, int(round(H * 0.022)))

    # Authentic Flat Cel Hybrid proportions:
    # Head = ~32% of height, Torso+Bottom = ~28%, Thin Stick Legs = ~40%
    hr = H * 0.165
    leg_len = H * 0.38
    torso_h = H * 0.27
    torso_w_top = H * 0.175
    torso_w_bot = H * (0.23 if bottom_style == "skirt" else 0.19)

    # Subtle living breathing / acting offsets (feet ALWAYS stay locked to foot_y!)
    breath = math.sin(t * 2.8) * H * 0.006
    hip_y = foot_y - leg_len + breath
    sh_y = hip_y - torso_h
    head_y = sh_y - hr * 0.98
    lean_x = 0.0

    # Default foot & hand positions
    l_foot = (foot_x - H * 0.075, foot_y)
    r_foot = (foot_x + H * 0.075, foot_y)
    l_sh = (foot_x - torso_w_top * 0.46, sh_y + torso_h * 0.16)
    r_sh = (foot_x + torso_w_top * 0.46, sh_y + torso_h * 0.16)

    l_hand = (foot_x - H * 0.18, hip_y + H * 0.04)
    r_hand = (foot_x + H * 0.18, hip_y + H * 0.04)
    l_ctrl = (foot_x - H * 0.15, sh_y + torso_h * 0.65)
    r_ctrl = (foot_x + H * 0.15, sh_y + torso_h * 0.65)

    if action == "walk":
        ph = t * 6.5
        stride = H * 0.12
        lift = H * 0.04
        l_foot = (foot_x + math.sin(ph) * stride * facing, foot_y - max(0.0, math.cos(ph)) * lift)
        r_foot = (foot_x + math.sin(ph + math.pi) * stride * facing, foot_y - max(0.0, math.cos(ph + math.pi)) * lift)
        l_hand = (foot_x + math.sin(ph + math.pi) * H * 0.14 * facing, hip_y + H * 0.02)
        r_hand = (foot_x + math.sin(ph) * H * 0.14 * facing, hip_y + H * 0.02)
        hip_y -= abs(math.sin(ph)) * H * 0.018
        sh_y = hip_y - torso_h
        head_y = sh_y - hr * 0.98

    elif action == "point":
        lean_x = facing * H * 0.03
        if facing >= 0:
            r_hand = (foot_x + H * 0.34, sh_y + torso_h * 0.10)
            r_ctrl = (foot_x + H * 0.22, sh_y + torso_h * 0.18)
            l_hand = (foot_x - H * 0.15, hip_y + H * 0.02)
        else:
            l_hand = (foot_x - H * 0.34, sh_y + torso_h * 0.10)
            l_ctrl = (foot_x - H * 0.22, sh_y + torso_h * 0.18)
            r_hand = (foot_x + H * 0.15, hip_y + H * 0.02)

    elif action == "hands_on_hips":
        l_hand = (foot_x - torso_w_bot * 0.44, hip_y - torso_h * 0.08)
        l_ctrl = (foot_x - H * 0.24, sh_y + torso_h * 0.55)
        r_hand = (foot_x + torso_w_bot * 0.44, hip_y - torso_h * 0.08)
        r_ctrl = (foot_x + H * 0.24, sh_y + torso_h * 0.55)

    elif action == "guilty_shrug":
        j = math.sin(t * 4.0) * H * 0.012
        l_hand = (foot_x - H * 0.24, sh_y + torso_h * 0.35 + j)
        l_ctrl = (foot_x - H * 0.20, hip_y - H * 0.02)
        r_hand = (foot_x + H * 0.24, sh_y + torso_h * 0.35 - j)
        r_ctrl = (foot_x + H * 0.20, hip_y - H * 0.02)

    elif action == "shocked_spread":
        shk = math.sin(t * 16.0) * H * 0.008
        l_hand = (foot_x - H * 0.28 + shk, sh_y - H * 0.05)
        l_ctrl = (foot_x - H * 0.20, sh_y + torso_h * 0.35)
        r_hand = (foot_x + H * 0.28 - shk, sh_y - H * 0.05)
        r_ctrl = (foot_x + H * 0.20, sh_y + torso_h * 0.35)

    elif action == "look_down":
        look_y = 0.85
        l_hand = (foot_x - H * 0.20, hip_y - H * 0.02)
        r_hand = (foot_x + H * 0.20, hip_y - H * 0.02)

    elif action == "hold_mug":
        if facing >= 0:
            r_hand = (foot_x + H * 0.24, sh_y + torso_h * 0.42)
            r_ctrl = (foot_x + H * 0.16, sh_y + torso_h * 0.62)
        else:
            l_hand = (foot_x - H * 0.24, sh_y + torso_h * 0.42)
            l_ctrl = (foot_x - H * 0.16, sh_y + torso_h * 0.62)

    elif action == "wave":
        w_off = math.sin(t * 9.0) * H * 0.05
        r_hand = (foot_x + H * 0.24 + w_off, sh_y - H * 0.14)
        r_ctrl = (foot_x + H * 0.22, sh_y + torso_h * 0.20)

    elif action == "celebrate":
        b = abs(math.sin(t * 7.0)) * H * 0.03
        l_hand = (foot_x - H * 0.24, sh_y - H * 0.16 - b)
        r_hand = (foot_x + H * 0.24, sh_y - H * 0.16 - b)

    elif action == "talk":
        g1 = math.sin(t * 5.5) * H * 0.04
        g2 = math.cos(t * 4.5) * H * 0.04
        l_hand = (foot_x - H * 0.20, sh_y + torso_h * 0.50 + g1)
        r_hand = (foot_x + H * 0.22, sh_y + torso_h * 0.45 + g2)

    # 1. Soft 3D Floor Contact & Directional Shadow (ties 2D cel into 3D room lighting!)
    shadow_dx = float(spec.get("shadow_dx", 0.18)) * H
    draw.ellipse([foot_x - H * 0.16 + shadow_dx * 0.35, foot_y - H * 0.032, foot_x + H * 0.16 + shadow_dx * 0.85, foot_y + H * 0.036], fill=(10, 12, 18, 65))
    draw.ellipse([foot_x - H * 0.12, foot_y - H * 0.022, foot_x + H * 0.12, foot_y + H * 0.022], fill=(10, 12, 18, 95))

    # 2. Thin Uniform Black Stick Legs + Flat Solid-Black Oval Feet pinned to foot_y
    l_hip = (foot_x - torso_w_bot * 0.22 + lean_x * 0.3, hip_y - H * 0.01)
    r_hip = (foot_x + torso_w_bot * 0.22 + lean_x * 0.3, hip_y - H * 0.01)
    _draw_stick_limb(draw, l_hip, ((l_hip[0] + l_foot[0]) * 0.5, (l_hip[1] + l_foot[1]) * 0.5), l_foot, limb_w, outline, draw_hand=False)
    _draw_stick_limb(draw, r_hip, ((r_hip[0] + r_foot[0]) * 0.5, (r_hip[1] + r_foot[1]) * 0.5), r_foot, limb_w, outline, draw_hand=False)

    # Flat solid-black oval feet resting strictly on foot_y
    fw = H * 0.048
    fh = H * 0.022
    for fx, fy in (l_foot, r_foot):
        draw.ellipse([fx - fw * 0.7, fy - fh * 1.4, fx + fw * 1.3 * (1 if facing >= 0 else -1) if False else fx + fw * 1.1, fy + fh * 0.3], fill=outline)

    # 3. Thin Uniform Black Stick Arms
    l_sh = (foot_x - torso_w_top * 0.46 + lean_x, sh_y + torso_h * 0.16)
    r_sh = (foot_x + torso_w_top * 0.46 + lean_x, sh_y + torso_h * 0.16)
    _draw_stick_limb(draw, l_sh, l_ctrl, l_hand, limb_w, outline, draw_hand=True)
    _draw_stick_limb(draw, r_sh, r_ctrl, r_hand, limb_w, outline, draw_hand=True)

    # Optional handheld cobalt-blue 2D/3D mug prop!
    if action == "hold_mug":
        mh = r_hand if facing >= 0 else l_hand
        mw, mhh = H * 0.065, H * 0.075
        draw.rounded_rectangle([mh[0] - mw * 0.5, mh[1] - mhh * 0.7, mh[0] + mw * 0.5, mh[1] + mhh * 0.3], radius=max(2, int(mw * 0.15)), fill=(37, 99, 235, 255), outline=outline, width=max(2, ow - 1))

    # 4. Flat Geometric Clothing (T-Shirt + Shorts or A-line Skirt — ZERO 3D shading!)
    shirt_y_bot = hip_y - torso_h * 0.24
    shirt_pts = [
        (foot_x - torso_w_top * 0.5 + lean_x, sh_y),
        (foot_x + torso_w_top * 0.5 + lean_x, sh_y),
        (foot_x + torso_w_bot * 0.48 + lean_x * 0.5, shirt_y_bot),
        (foot_x - torso_w_bot * 0.48 + lean_x * 0.5, shirt_y_bot),
    ]
    draw.polygon(shirt_pts, fill=shirt, outline=outline, width=ow)

    # Bottom (navy shorts or dark-purple A-line skirt)
    if bottom_style == "skirt":
        bot_pts = [
            (foot_x - torso_w_bot * 0.48 + lean_x * 0.5, shirt_y_bot),
            (foot_x + torso_w_bot * 0.48 + lean_x * 0.5, shirt_y_bot),
            (foot_x + torso_w_bot * 0.64 + lean_x * 0.2, hip_y + H * 0.04),
            (foot_x - torso_w_bot * 0.64 + lean_x * 0.2, hip_y + H * 0.04),
        ]
        draw.polygon(bot_pts, fill=pants, outline=outline, width=ow)
    else:
        bot_pts = [
            (foot_x - torso_w_bot * 0.48 + lean_x * 0.5, shirt_y_bot),
            (foot_x + torso_w_bot * 0.48 + lean_x * 0.5, shirt_y_bot),
            (foot_x + torso_w_bot * 0.50 + lean_x * 0.2, hip_y + H * 0.02),
            (foot_x + H * 0.015 + lean_x * 0.2, hip_y + H * 0.02),
            (foot_x + lean_x * 0.3, hip_y - H * 0.02),
            (foot_x - H * 0.015 + lean_x * 0.2, hip_y + H * 0.02),
            (foot_x - torso_w_bot * 0.50 + lean_x * 0.2, hip_y + H * 0.02),
        ]
        draw.polygon(bot_pts, fill=pants, outline=outline, width=ow)

    # 5. Oversized Pure-White Circular Head
    hx = foot_x + lean_x * 1.15
    hy = head_y
    draw.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=head_fill, outline=outline, width=ow)

    # 6. Flat Graphic Hair + High-Readability Minimalist Face
    _draw_flat_cel_hair(draw, hx, hy, hr, facing, hair_style, hair_col, outline, ow)
    _draw_flat_cel_face(draw, hx, hy, hr, facing, expression, look_x, look_y, t, outline, ow, sweat_drop=sweat_drop)

    return {
        "head_pos": (float(hx), float(hy)),
        "head_radius": float(hr),
        "anchor": (float(foot_x), float(foot_y)),
        "bbox": [float(foot_x - H * 0.32), float(hy - hr * 1.4), float(foot_x + H * 0.32), float(foot_y + H * 0.04)],
    }
