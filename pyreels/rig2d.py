"""PyReels v1.5.1 Native 2D Character Rig — 7 Art Styles, 2D Two-Bone IK, Hair/Clothing & 13-Viseme Lip Sync."""
from __future__ import annotations

import math
from typing import Any

from PIL import ImageDraw

RIG2D_STYLES = (
    "stickman",
    "neon_stickman",
    "cartoon_blob",
    "flat_vector",
    "chibi",
    "blocky_2d",
    "anime_ghibli",
    "flat_cel_hybrid",
)

RIG2D_HAIR_STYLES = ("short_messy", "spiky", "braid", "bob", "blocky_cap", "bald")

RIG2D_ACTIONS = (
    "idle",
    "walk",
    "run",
    "jump",
    "wave",
    "point",
    "talk",
    "surprised",
    "celebrate",
    "think",
    "sad",
    "angry",
    "laugh",
    "shrug",
    "reach",
    "sit",
    "dance",
    "nod",
)

RIG2D_EXPRESSIONS = (
    "neutral",
    "happy",
    "sad",
    "angry",
    "surprised",
    "scared",
    "thinking",
    "laughing",
    "excited",
    "skeptical",
)

RIG2D_VISEMES = (
    "sil",
    "A",
    "E",
    "I",
    "O",
    "U",
    "MBP",
    "FV",
    "L",
    "SZ",
    "TD",
    "KG",
    "WQ",
)

RIG2D_ACCESSORIES = ("none", "glasses", "hat", "cap", "tie", "scarf", "crown", "headphones")


def _parse_rgba(val: Any, default: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    if val is None:
        return default
    if isinstance(val, str):
        s = val.strip().lstrip("#")
        if len(s) == 6:
            return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)
        if len(s) == 8:
            return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), int(s[6:8], 16))
        return default
    if isinstance(val, (list, tuple)) and len(val) >= 3:
        r, g, b = int(val[0]), int(val[1]), int(val[2])
        a = int(val[3]) if len(val) >= 4 else 255
        return (r, g, b, a)
    return default


def _darken(rgba: tuple[int, int, int, int], factor: float = 0.78) -> tuple[int, int, int, int]:
    return (
        max(0, int(rgba[0] * factor)),
        max(0, int(rgba[1] * factor)),
        max(0, int(rgba[2] * factor)),
        rgba[3],
    )


def _lighten(rgba: tuple[int, int, int, int], factor: float = 1.2) -> tuple[int, int, int, int]:
    return (
        min(255, int(rgba[0] * factor)),
        min(255, int(rgba[1] * factor)),
        min(255, int(rgba[2] * factor)),
        rgba[3],
    )


def solve_2bone_ik_2d(
    root: tuple[float, float],
    target: tuple[float, float],
    len1: float,
    len2: float,
    bend_dir: float = 1.0,
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Analytic 2D two-bone inverse kinematics solver.

    Returns ``(mid_joint, end_effector)`` in 2D canvas coordinates (y-down).
    ``bend_dir`` (+1 or -1) selects the knee/elbow pole direction.
    """
    rx, ry = root
    tx, ty = target
    dx = tx - rx
    dy = ty - ry
    dist = math.hypot(dx, dy)
    min_d = abs(len1 - len2) + 1e-4
    max_d = max(min_d + 1e-4, (len1 + len2) - 1e-4)

    if dist < 1e-6:
        dx, dy, dist = 0.0, 1.0, min_d
    clamped = max(min_d, min(max_d, dist))
    ux, uy = dx / dist, dy / dist

    cos_a = (len1 * len1 + clamped * clamped - len2 * len2) / max(1e-6, 2.0 * len1 * clamped)
    cos_a = max(-1.0, min(1.0, cos_a))
    sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a)) * (1.0 if bend_dir >= 0 else -1.0)

    # Rotate unit vector (ux, uy) by angle a
    vx = ux * cos_a - uy * sin_a
    vy = ux * sin_a + uy * cos_a

    jx = rx + vx * len1
    jy = ry + vy * len1
    ex = rx + ux * clamped
    ey = ry + uy * clamped
    return (jx, jy), (ex, ey)


def _draw_capsule(
    draw: ImageDraw.ImageDraw,
    p0: tuple[float, float],
    p1: tuple[float, float],
    width: float,
    fill: tuple[int, int, int, int],
    outline: tuple[int, int, int, int] | None = None,
    outline_w: float = 0.0,
) -> None:
    """Draw a smooth rounded limb segment (capsule) with optional outer stroke."""
    r = max(1.0, width * 0.5)
    if outline is not None and outline_w > 0:
        ow = width + outline_w * 2.0
        orad = ow * 0.5
        draw.line([p0, p1], fill=outline, width=max(1, int(round(ow))))
        draw.ellipse([p0[0] - orad, p0[1] - orad, p0[0] + orad, p0[1] + orad], fill=outline)
        draw.ellipse([p1[0] - orad, p1[1] - orad, p1[0] + orad, p1[1] + orad], fill=outline)
    draw.line([p0, p1], fill=fill, width=max(1, int(round(width))))
    draw.ellipse([p0[0] - r, p0[1] - r, p0[0] + r, p0[1] + r], fill=fill)
    draw.ellipse([p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r], fill=fill)


def evaluate_rig2d_pose(
    action: str,
    t: float,
    *,
    facing: float = 1.0,
    speed: float = 1.0,
    reach_target: tuple[float, float] | None = None,
) -> dict[str, Any]:
    """Compute normalized 2D rig skeleton targets (in local unit space, feet at y=0, head ~y=-1.75).

    All coordinates are local to the character's ground anchor ``(0, 0)`` with y pointing DOWN.
    """
    f = 1.0 if facing >= 0 else -1.0
    act = action if action in RIG2D_ACTIONS else "idle"
    w = t * speed

    # Base neutral skeleton proportions (in local units, ~1.85 tall)
    hip_x = 0.0
    hip_y = -0.82
    torso_len = 0.54
    torso_lean = 0.04 * f
    head_tilt = 0.0
    squash = 1.0

    # Default foot targets (ground y = 0)
    l_foot = (-0.16 * f, 0.0)
    r_foot = (0.16 * f, 0.0)
    # Default hand targets (relative to ground anchor)
    l_hand = (-0.28 * f, -0.82)
    r_hand = (0.28 * f, -0.82)

    breath = math.sin(w * 2.6) * 0.015

    if act == "idle":
        hip_y = -0.82 + breath
        l_hand = (-0.26 * f, -0.80 + breath)
        r_hand = (0.26 * f, -0.80 - breath * 0.5)
        head_tilt = math.sin(w * 1.3) * 0.04

    elif act == "walk":
        # Authentic 4-phase walk cycle: Contact -> Down -> Passing -> Up
        phase = w * 5.2
        c = math.cos(phase)
        s = math.sin(phase)
        # Double-frequency vertical hip bounce (lowest on Down, highest on Passing/Up)
        hip_y = -0.82 - abs(s) * 0.055 + 0.025
        torso_lean = 0.08 * f
        stride = 0.34
        lift = 0.16
        l_foot = (math.sin(phase) * stride * f, -max(0.0, math.cos(phase)) * lift)
        r_foot = (math.sin(phase + math.pi) * stride * f, -max(0.0, math.cos(phase + math.pi)) * lift)
        # Counter-swinging arms
        l_hand = (math.sin(phase + math.pi) * 0.32 * f, -0.82 + abs(c) * 0.05)
        r_hand = (math.sin(phase) * 0.32 * f, -0.82 + abs(c) * 0.05)
        head_tilt = math.sin(phase * 2.0) * 0.03

    elif act == "run":
        phase = w * 9.5
        hip_y = -0.80 - abs(math.sin(phase)) * 0.10
        torso_lean = 0.22 * f
        stride = 0.48
        lift = 0.26
        l_foot = (math.sin(phase) * stride * f, -max(0.0, math.cos(phase)) * lift)
        r_foot = (math.sin(phase + math.pi) * stride * f, -max(0.0, math.cos(phase + math.pi)) * lift)
        l_hand = (math.sin(phase + math.pi) * 0.42 * f, -0.98 + math.cos(phase) * 0.10)
        r_hand = (math.sin(phase) * 0.42 * f, -0.98 - math.cos(phase) * 0.10)
        head_tilt = 0.08 * f

    elif act == "jump":
        cycle = (w * 1.4) % 1.0
        if cycle < 0.18:
            # Anticipation crouch
            p = cycle / 0.18
            hip_y = -0.82 + 0.18 * math.sin(p * math.pi)
            squash = 1.0 - 0.12 * math.sin(p * math.pi)
            l_hand = (-0.30 * f, -0.72)
            r_hand = (0.30 * f, -0.72)
        elif cycle < 0.78:
            # Airborne arc
            p = (cycle - 0.18) / 0.60
            arc = 4.0 * p * (1.0 - p)
            hip_y = -0.82 - arc * 0.55
            squash = 1.0 + 0.12 * (1.0 - abs(2.0 * p - 1.0))
            l_foot = (-0.18 * f, -arc * 0.42)
            r_foot = (0.20 * f, -arc * 0.48)
            l_hand = (-0.42 * f, -1.45 - arc * 0.30)
            r_hand = (0.42 * f, -1.45 - arc * 0.30)
        else:
            # Landing squash
            p = (cycle - 0.78) / 0.22
            hip_y = -0.82 + 0.14 * math.sin(p * math.pi)
            squash = 1.0 - 0.14 * math.sin(p * math.pi)

    elif act == "wave":
        hip_y = -0.82 + breath
        wave_ang = math.sin(w * 9.0) * 0.18
        r_hand = (0.42 * f + wave_ang * f, -1.58 + abs(wave_ang) * 0.15)
        l_hand = (-0.26 * f, -0.82)
        head_tilt = 0.08 * f + math.sin(w * 4.5) * 0.04

    elif act == "point":
        hip_y = -0.82 + breath
        torso_lean = 0.10 * f
        r_hand = (0.68 * f, -1.28 + math.sin(w * 4.0) * 0.03)
        l_hand = (-0.24 * f, -0.82)

    elif act == "talk":
        hip_y = -0.82 + math.sin(w * 3.8) * 0.015
        g1 = math.sin(w * 5.2)
        g2 = math.cos(w * 4.1)
        l_hand = (-0.30 * f + g2 * 0.08 * f, -1.05 + g1 * 0.12)
        r_hand = (0.36 * f + g1 * 0.10 * f, -1.08 + g2 * 0.12)
        head_tilt = math.sin(w * 3.1) * 0.07

    elif act == "surprised":
        jolt = math.exp(-((w * 3.0) % 2.0) * 3.0)
        hip_y = -0.88 - jolt * 0.14
        squash = 1.0 + jolt * 0.12
        torso_lean = -0.10 * f
        l_hand = (-0.44 * f, -1.36 - jolt * 0.12)
        r_hand = (0.44 * f, -1.36 - jolt * 0.12)

    elif act == "celebrate":
        bounce = abs(math.sin(w * 7.5))
        hip_y = -0.82 - bounce * 0.18
        l_foot = (-0.18 * f, -bounce * 0.12)
        r_foot = (0.18 * f, -bounce * 0.12)
        l_hand = (-0.42 * f, -1.68 - bounce * 0.15)
        r_hand = (0.42 * f, -1.68 - bounce * 0.15)
        head_tilt = math.sin(w * 7.5) * 0.10

    elif act == "think":
        hip_y = -0.82 + breath
        torso_lean = 0.06 * f
        r_hand = (0.14 * f, -1.38)  # hand on chin
        l_hand = (-0.22 * f, -0.92)
        head_tilt = -0.10 * f + math.sin(w * 1.6) * 0.03

    elif act == "sad":
        hip_y = -0.78 + breath * 0.6
        torso_lean = 0.14 * f
        l_hand = (-0.18 * f, -0.68)
        r_hand = (0.18 * f, -0.68)
        head_tilt = 0.18 * f

    elif act == "angry":
        shake = math.sin(w * 18.0) * 0.02
        hip_y = -0.80 + shake
        torso_lean = 0.16 * f
        l_hand = (-0.36 * f, -0.98 + shake)
        r_hand = (0.40 * f, -1.04 - shake)
        head_tilt = 0.06 * f

    elif act == "laugh":
        b = abs(math.sin(w * 11.0))
        hip_y = -0.82 + b * 0.05
        torso_lean = -0.08 * f
        l_hand = (-0.16 * f, -0.94 + b * 0.04)
        r_hand = (0.16 * f, -0.94 + b * 0.04)
        head_tilt = -0.14 * f + b * 0.08

    elif act == "shrug":
        lift = 0.5 + 0.5 * math.sin(w * 3.5)
        hip_y = -0.82 - lift * 0.03
        l_hand = (-0.44 * f, -1.16 - lift * 0.12)
        r_hand = (0.44 * f, -1.16 - lift * 0.12)
        head_tilt = 0.10 * f * lift

    elif act == "reach":
        torso_lean = 0.16 * f
        if reach_target is not None:
            r_hand = reach_target
        else:
            r_hand = (0.64 * f, -1.10 + math.sin(w * 3.0) * 0.08)
        l_hand = (-0.28 * f, -0.88)

    elif act == "sit":
        hip_y = -0.52 + breath
        l_foot = (0.28 * f, 0.0)
        r_foot = (0.42 * f, 0.0)
        l_hand = (0.12 * f, -0.56)
        r_hand = (0.26 * f, -0.56)

    elif act == "dance":
        b = math.sin(w * 8.0)
        c = math.cos(w * 8.0)
        hip_x = b * 0.10
        hip_y = -0.82 - abs(c) * 0.08
        torso_lean = -b * 0.14
        l_foot = (-0.22 * f, -max(0.0, b) * 0.10)
        r_foot = (0.22 * f, -max(0.0, -b) * 0.10)
        l_hand = (-0.44 * f, -1.30 + b * 0.28)
        r_hand = (0.44 * f, -1.30 - b * 0.28)
        head_tilt = b * 0.12

    elif act == "nod":
        hip_y = -0.82 + breath
        head_tilt = (0.16 * abs(math.sin(w * 6.0))) * f
        l_hand = (-0.26 * f, -0.82)
        r_hand = (0.26 * f, -0.82)

    shoulder_x = hip_x + torso_lean
    shoulder_y = hip_y - torso_len * squash
    neck_x = shoulder_x + torso_lean * 0.15
    neck_y = shoulder_y - 0.10 * squash
    head_x = neck_x + math.sin(head_tilt) * 0.18
    head_y = neck_y - math.cos(head_tilt) * 0.22

    # 2D IK for legs (bend forward along facing)
    l_hip = (hip_x - 0.08 * f, hip_y)
    r_hip = (hip_x + 0.08 * f, hip_y)
    l_knee, l_ankle = solve_2bone_ik_2d(l_hip, l_foot, 0.44, 0.44, bend_dir=-f)
    r_knee, r_ankle = solve_2bone_ik_2d(r_hip, r_foot, 0.44, 0.44, bend_dir=-f)

    # 2D IK for arms (elbow bends backward)
    l_sh = (shoulder_x - 0.14 * f, shoulder_y + 0.04)
    r_sh = (shoulder_x + 0.14 * f, shoulder_y + 0.04)
    l_elbow, l_wrist = solve_2bone_ik_2d(l_sh, l_hand, 0.34, 0.32, bend_dir=f)
    r_elbow, r_wrist = solve_2bone_ik_2d(r_sh, r_hand, 0.34, 0.32, bend_dir=f)

    return {
        "hip": (hip_x, hip_y),
        "shoulder": (shoulder_x, shoulder_y),
        "neck": (neck_x, neck_y),
        "head": (head_x, head_y),
        "head_tilt": head_tilt,
        "squash": squash,
        "facing": f,
        "l_hip": l_hip,
        "r_hip": r_hip,
        "l_knee": l_knee,
        "r_knee": r_knee,
        "l_foot": l_ankle,
        "r_foot": r_ankle,
        "l_shoulder": l_sh,
        "r_shoulder": r_sh,
        "l_elbow": l_elbow,
        "r_elbow": r_elbow,
        "l_hand": l_wrist,
        "r_hand": r_wrist,
    }


def _pick_auto_viseme(t: float) -> str:
    seq = ("A", "E", "O", "MBP", "I", "U", "FV", "A", "SZ", "L", "O", "sil")
    idx = int(t * 9.0) % len(seq)
    return seq[idx]


def _draw_mouth_viseme(
    draw: ImageDraw.ImageDraw,
    mx: float,
    my: float,
    r: float,
    viseme: str,
    expression: str,
    outline: tuple[int, int, int, int],
    stroke_w: int,
) -> None:
    """Draw 13-viseme mouth or expression mouth."""
    mouth_dark = (52, 22, 28, 255)
    tongue = (224, 98, 112, 255)
    teeth = (248, 248, 252, 255)

    if viseme != "sil":
        if viseme == "A":
            draw.ellipse([mx - r * 0.28, my - r * 0.14, mx + r * 0.28, my + r * 0.26], fill=mouth_dark, outline=outline, width=stroke_w)
            draw.chord([mx - r * 0.20, my + r * 0.04, mx + r * 0.20, my + r * 0.25], 0, 180, fill=tongue)
        elif viseme in ("O", "U", "WQ"):
            rx = r * (0.20 if viseme == "O" else 0.14)
            ry = r * (0.22 if viseme == "O" else 0.15)
            draw.ellipse([mx - rx, my - ry * 0.7, mx + rx, my + ry], fill=mouth_dark, outline=outline, width=stroke_w)
        elif viseme in ("E", "I"):
            draw.rounded_rectangle([mx - r * 0.30, my - r * 0.10, mx + r * 0.30, my + r * 0.14], radius=max(2, int(r * 0.08)), fill=teeth, outline=outline, width=stroke_w)
        elif viseme == "MBP":
            draw.line([(mx - r * 0.24, my + r * 0.02), (mx + r * 0.24, my + r * 0.02)], fill=outline, width=max(stroke_w + 1, 2))
        elif viseme == "FV":
            draw.rectangle([mx - r * 0.22, my - r * 0.06, mx + r * 0.22, my + r * 0.04], fill=teeth, outline=outline, width=max(1, stroke_w - 1))
            draw.arc([mx - r * 0.22, my - r * 0.02, mx + r * 0.22, my + r * 0.16], 0, 180, fill=outline, width=stroke_w)
        else:  # L, SZ, TD, KG
            draw.rounded_rectangle([mx - r * 0.24, my - r * 0.08, mx + r * 0.24, my + r * 0.12], radius=max(2, int(r * 0.06)), fill=mouth_dark, outline=outline, width=stroke_w)
            draw.line([(mx - r * 0.18, my - r * 0.03), (mx + r * 0.18, my - r * 0.03)], fill=teeth, width=max(1, stroke_w))
        return

    # Silent expression mouths
    if expression in ("happy", "excited"):
        draw.arc([mx - r * 0.30, my - r * 0.16, mx + r * 0.30, my + r * 0.22], 15, 165, fill=outline, width=stroke_w)
    elif expression == "laughing":
        draw.chord([mx - r * 0.32, my - r * 0.14, mx + r * 0.32, my + r * 0.28], 0, 180, fill=mouth_dark, outline=outline, width=stroke_w)
    elif expression in ("sad", "scared"):
        draw.arc([mx - r * 0.26, my + r * 0.02, mx + r * 0.26, my + r * 0.28], 195, 345, fill=outline, width=stroke_w)
    elif expression == "surprised":
        draw.ellipse([mx - r * 0.16, my - r * 0.10, mx + r * 0.16, my + r * 0.22], fill=mouth_dark, outline=outline, width=stroke_w)
    elif expression == "angry":
        draw.line([(mx - r * 0.26, my + r * 0.08), (mx, my), (mx + r * 0.26, my + r * 0.08)], fill=outline, width=stroke_w)
    elif expression in ("thinking", "skeptical"):
        draw.line([(mx - r * 0.20, my + r * 0.06), (mx + r * 0.22, my - r * 0.02)], fill=outline, width=stroke_w)
    else:
        draw.line([(mx - r * 0.22, my + r * 0.04), (mx + r * 0.22, my + r * 0.04)], fill=outline, width=stroke_w)


def _draw_face(
    draw: ImageDraw.ImageDraw,
    hx: float,
    hy: float,
    hr: float,
    facing: float,
    style: str,
    expression: str,
    viseme: str,
    t: float,
    look_x: float,
    look_y: float,
    outline: tuple[int, int, int, int],
    stroke_w: int,
) -> None:
    """Draw expressive 2D eyes, eyebrows, optional blush, and 13-viseme mouth."""
    # Natural periodic blink (~every 3.4s)
    blink_cycle = (t * 0.29 + 0.17) % 1.0
    blinking = blink_cycle > 0.955

    face_cx = hx + facing * hr * 0.18
    eye_y = hy - hr * 0.08
    eye_sep = hr * 0.30
    ex_l = face_cx - eye_sep * 0.5
    ex_r = face_cx + eye_sep * 0.5

    eye_r = hr * (0.20 if style == "chibi" else 0.13)
    if expression == "surprised":
        eye_r *= 1.25

    for ex in (ex_l, ex_r):
        if blinking or expression == "laughing":
            draw.arc([ex - eye_r, eye_y - eye_r * 0.5, ex + eye_r, eye_y + eye_r * 0.6], 195, 345, fill=outline, width=stroke_w)
        else:
            if style == "anime_ghibli":
                # Expressive almond anime eye with curved lash & dual warm speculars
                draw.ellipse([ex - eye_r * 1.05, eye_y - eye_r * 1.15, ex + eye_r * 1.05, eye_y + eye_r * 1.05], fill=(255, 255, 255, 255), outline=outline, width=max(1, stroke_w - 1))
                ir = eye_r * 0.68
                px = ex + max(-1.0, min(1.0, look_x)) * eye_r * 0.28 + facing * eye_r * 0.10
                py = eye_y + max(-1.0, min(1.0, look_y)) * eye_r * 0.22
                draw.ellipse([px - ir * 0.85, py - ir, px + ir * 0.85, py + ir], fill=(64, 38, 28, 255))
                draw.ellipse([px - ir * 0.45, py - ir * 0.45, px + ir * 0.45, py + ir * 0.45], fill=(24, 14, 12, 255))
                # Dual speculars
                sr = max(1.5, ir * 0.34)
                draw.ellipse([px - ir * 0.35 - sr, py - ir * 0.45 - sr, px - ir * 0.35 + sr, py - ir * 0.45 + sr], fill=(255, 252, 244, 255))
                sr2 = max(1.0, sr * 0.55)
                draw.ellipse([px + ir * 0.30 - sr2, py + ir * 0.32 - sr2, px + ir * 0.30 + sr2, py + ir * 0.32 + sr2], fill=(255, 240, 210, 230))
                # Upper curved lash
                draw.arc([ex - eye_r * 1.15, eye_y - eye_r * 1.25, ex + eye_r * 1.15, eye_y + eye_r * 0.4], 195, 345, fill=outline, width=max(2, stroke_w))
            elif style == "blocky_2d":
                # Clean Roblox/voxel decal vertical oval eyes
                draw.ellipse([ex - eye_r * 0.55, eye_y - eye_r * 0.95, ex + eye_r * 0.55, eye_y + eye_r * 0.95], fill=outline)
                sr = max(1.2, eye_r * 0.24)
                draw.ellipse([ex - eye_r * 0.15 - sr, eye_y - eye_r * 0.40 - sr, ex - eye_r * 0.15 + sr, eye_y - eye_r * 0.40 + sr], fill=(255, 255, 255, 240))
            elif style in ("chibi", "cartoon_blob", "flat_vector"):
                draw.ellipse([ex - eye_r, eye_y - eye_r * 1.1, ex + eye_r, eye_y + eye_r * 1.1], fill=(255, 255, 255, 255), outline=outline, width=max(1, stroke_w - 1))
                pr = eye_r * 0.55
                px = ex + max(-1.0, min(1.0, look_x)) * eye_r * 0.30 + facing * eye_r * 0.12
                py = eye_y + max(-1.0, min(1.0, look_y)) * eye_r * 0.25
                draw.ellipse([px - pr, py - pr, px + pr, py + pr], fill=outline)
                # Specular sparkle
                sr = max(1.5, pr * 0.35)
                draw.ellipse([px - pr * 0.45 - sr, py - pr * 0.45 - sr, px - pr * 0.45 + sr, py - pr * 0.45 + sr], fill=(255, 255, 255, 255))
            else:
                # Stickman crisp dot eyes
                pr = max(2.0, eye_r * 0.85)
                px = ex + max(-1.0, min(1.0, look_x)) * eye_r * 0.3
                py = eye_y + max(-1.0, min(1.0, look_y)) * eye_r * 0.25
                draw.ellipse([px - pr, py - pr, px + pr, py + pr], fill=outline)

    # Eyebrows
    brow_y = eye_y - eye_r * 1.55
    bw = eye_r * 1.25
    if expression == "angry":
        draw.line([(ex_l - bw, brow_y - eye_r * 0.4), (ex_l + bw * 0.8, brow_y + eye_r * 0.35)], fill=outline, width=stroke_w)
        draw.line([(ex_r - bw * 0.8, brow_y + eye_r * 0.35), (ex_r + bw, brow_y - eye_r * 0.4)], fill=outline, width=stroke_w)
    elif expression in ("sad", "scared"):
        draw.line([(ex_l - bw, brow_y + eye_r * 0.35), (ex_l + bw * 0.8, brow_y - eye_r * 0.35)], fill=outline, width=stroke_w)
        draw.line([(ex_r - bw * 0.8, brow_y - eye_r * 0.35), (ex_r + bw, brow_y + eye_r * 0.35)], fill=outline, width=stroke_w)
    elif expression in ("surprised", "excited"):
        draw.arc([ex_l - bw, brow_y - eye_r * 0.9, ex_l + bw, brow_y + eye_r * 0.2], 200, 340, fill=outline, width=stroke_w)
        draw.arc([ex_r - bw, brow_y - eye_r * 0.9, ex_r + bw, brow_y + eye_r * 0.2], 200, 340, fill=outline, width=stroke_w)
    elif expression in ("thinking", "skeptical"):
        draw.line([(ex_l - bw, brow_y), (ex_l + bw, brow_y)], fill=outline, width=stroke_w)
        draw.arc([ex_r - bw, brow_y - eye_r * 0.8, ex_r + bw, brow_y + eye_r * 0.2], 200, 340, fill=outline, width=stroke_w)
    else:
        draw.line([(ex_l - bw * 0.8, brow_y), (ex_l + bw * 0.8, brow_y)], fill=outline, width=max(1, stroke_w - 1))
        draw.line([(ex_r - bw * 0.8, brow_y), (ex_r + bw * 0.8, brow_y)], fill=outline, width=max(1, stroke_w - 1))

    # Rosy cheeks for chibi / cartoon_blob / blocky_2d / anime_ghibli
    if style in ("chibi", "cartoon_blob", "blocky_2d", "anime_ghibli") and expression in ("happy", "excited", "laughing", "neutral", "surprised"):
        blush = (255, 130, 150, 115)
        br = hr * 0.15
        draw.ellipse([ex_l - eye_r * 1.0 - br, eye_y + eye_r * 0.85 - br * 0.55, ex_l - eye_r * 1.0 + br, eye_y + eye_r * 0.85 + br * 0.55], fill=blush)
        draw.ellipse([ex_r + eye_r * 1.0 - br, eye_y + eye_r * 0.85 - br * 0.55, ex_r + eye_r * 1.0 + br, eye_y + eye_r * 0.85 + br * 0.55], fill=blush)

    # Mouth
    _draw_mouth_viseme(draw, face_cx, hy + hr * 0.34, hr, viseme, expression, outline, stroke_w)


def _draw_accessory(
    draw: ImageDraw.ImageDraw,
    accessory: str,
    hx: float,
    hy: float,
    hr: float,
    sx: float,
    sy: float,
    facing: float,
    accent: tuple[int, int, int, int],
    outline: tuple[int, int, int, int],
    stroke_w: int,
) -> None:
    if accessory == "glasses":
        face_cx = hx + facing * hr * 0.18
        ey = hy - hr * 0.08
        sep = hr * 0.30
        gr = hr * 0.22
        draw.ellipse([face_cx - sep * 0.5 - gr, ey - gr * 0.85, face_cx - sep * 0.5 + gr, ey + gr * 0.85], outline=outline, width=stroke_w)
        draw.ellipse([face_cx + sep * 0.5 - gr, ey - gr * 0.85, face_cx + sep * 0.5 + gr, ey + gr * 0.85], outline=outline, width=stroke_w)
        draw.line([(face_cx - sep * 0.5 + gr, ey), (face_cx + sep * 0.5 - gr, ey)], fill=outline, width=stroke_w)
    elif accessory == "crown":
        y0 = hy - hr * 0.92
        pts = [
            (hx - hr * 0.55, y0),
            (hx - hr * 0.62, y0 - hr * 0.52),
            (hx - hr * 0.22, y0 - hr * 0.22),
            (hx, y0 - hr * 0.65),
            (hx + hr * 0.22, y0 - hr * 0.22),
            (hx + hr * 0.62, y0 - hr * 0.52),
            (hx + hr * 0.55, y0),
        ]
        draw.polygon(pts, fill=(255, 212, 59, 255), outline=outline, width=stroke_w)
    elif accessory in ("hat", "cap"):
        y0 = hy - hr * 0.72
        draw.chord([hx - hr * 1.02, y0 - hr * 0.75, hx + hr * 1.02, y0 + hr * 0.65], 180, 360, fill=accent, outline=outline, width=stroke_w)
        brim_x1 = hx + facing * hr * 1.45
        brim_x0 = hx - facing * hr * 1.05
        draw.line([(min(brim_x0, brim_x1), y0), (max(brim_x0, brim_x1), y0)], fill=outline, width=max(stroke_w + 2, 3))
    elif accessory == "tie":
        pts = [
            (sx, sy + hr * 0.15),
            (sx - hr * 0.18, sy + hr * 0.65),
            (sx, sy + hr * 0.98),
            (sx + hr * 0.18, sy + hr * 0.65),
        ]
        draw.polygon(pts, fill=accent, outline=outline, width=max(1, stroke_w - 1))
    elif accessory == "scarf":
        draw.rounded_rectangle([sx - hr * 0.55, sy - hr * 0.18, sx + hr * 0.55, sy + hr * 0.22], radius=max(2, int(hr * 0.15)), fill=accent, outline=outline, width=max(1, stroke_w - 1))
        draw.polygon(
            [(sx - facing * hr * 0.25, sy + hr * 0.18), (sx - facing * hr * 0.55, sy + hr * 0.85), (sx - facing * hr * 0.10, sy + hr * 0.82)],
            fill=accent,
            outline=outline,
            width=max(1, stroke_w - 1),
        )
    elif accessory == "headphones":
        draw.arc([hx - hr * 1.12, hy - hr * 1.15, hx + hr * 1.12, hy + hr * 0.85], 180, 360, fill=outline, width=max(stroke_w + 2, 4))
        draw.rounded_rectangle([hx - hr * 1.24, hy - hr * 0.35, hx - hr * 0.88, hy + hr * 0.28], radius=max(2, int(hr * 0.14)), fill=accent, outline=outline, width=stroke_w)
        draw.rounded_rectangle([hx + hr * 0.88, hy - hr * 0.35, hx + hr * 1.24, hy + hr * 0.28], radius=max(2, int(hr * 0.14)), fill=accent, outline=outline, width=stroke_w)


def draw_rig2d(
    draw: ImageDraw.ImageDraw,
    anchor_x: float,
    anchor_y: float,
    unit_px: float,
    t: float,
    spec: dict[str, Any],
) -> dict[str, Any]:
    """Render a 2D skeletal character onto ``draw`` at ground anchor ``(anchor_x, anchor_y)``.

    ``unit_px`` is the pixel height of 1.0 skeleton unit (a full standing character is ~1.9 units tall).
    Returns anchor metadata (``head_pos``, ``bbox``) for speech bubbles and camera tracking.
    """
    style = str(spec.get("style", "blocky_2d")).lower()
    if style == "roblox":
        style = "blocky_2d"
    if style not in RIG2D_STYLES:
        style = "blocky_2d"

    action = str(spec.get("action", "idle")).lower()
    expression = str(spec.get("expression", "neutral")).lower()
    facing = -1.0 if float(spec.get("facing", 1.0)) < 0 else 1.0
    speed = float(spec.get("speed", 1.0))
    speaking = bool(spec.get("speaking", False)) or action == "talk"
    viseme = str(spec.get("viseme", ""))
    if not viseme:
        viseme = _pick_auto_viseme(t) if speaking else "sil"
    look_x = float(spec.get("look_x", 0.0))
    look_y = float(spec.get("look_y", 0.0))
    accessory = str(spec.get("accessory", "none")).lower()

    # Palette
    skin = _parse_rgba(spec.get("skin"), (255, 218, 185, 255))
    shirt = _parse_rgba(spec.get("shirt", spec.get("color")), (56, 189, 248, 255))
    pants = _parse_rgba(spec.get("pants"), (38, 50, 72, 255))
    hair = _parse_rgba(spec.get("hair"), (44, 34, 30, 255))
    outline = _parse_rgba(spec.get("outline"), (20, 24, 34, 255))
    accent = _parse_rgba(spec.get("accent"), (250, 108, 92, 255))
    shoe_col = _parse_rgba(spec.get("shoes"), (28, 32, 42, 255))

    pose = evaluate_rig2d_pose(action, t, facing=facing, speed=speed)
    extra_squash = float(spec.get("squash", 1.0))
    sx_scale = 1.0 / max(0.5, math.sqrt(max(0.25, extra_squash)))
    sy_scale = max(0.5, extra_squash)

    def to_px(pt: tuple[float, float]) -> tuple[float, float]:
        return (anchor_x + pt[0] * unit_px * sx_scale, anchor_y + pt[1] * unit_px * sy_scale)

    hip = to_px(pose["hip"])
    sh = to_px(pose["shoulder"])
    head = to_px(pose["head"])
    l_hip, r_hip = to_px(pose["l_hip"]), to_px(pose["r_hip"])
    l_knee, r_knee = to_px(pose["l_knee"]), to_px(pose["r_knee"])
    l_foot, r_foot = to_px(pose["l_foot"]), to_px(pose["r_foot"])
    l_sh, r_sh = to_px(pose["l_shoulder"]), to_px(pose["r_shoulder"])
    l_elb, r_elb = to_px(pose["l_elbow"]), to_px(pose["r_elbow"])
    l_hnd, r_hnd = to_px(pose["l_hand"]), to_px(pose["r_hand"])

    stroke_w = max(2, int(round(unit_px * (0.020 if style == "anime_ghibli" else 0.028))))
    head_r = unit_px * (
        0.34 if style == "chibi"
        else 0.28 if style == "blocky_2d"
        else 0.24 if style == "cartoon_blob"
        else 0.21 if style == "anime_ghibli"
        else 0.22
    )
    if style == "anime_ghibli" and spec.get("outline") is None:
        outline = (62, 42, 34, 255)  # warm dark-brown Painterly Anime ink line

    # Ground contact shadow
    sh_rx = unit_px * 0.34
    sh_ry = unit_px * 0.075
    draw.ellipse([anchor_x - sh_rx, anchor_y - sh_ry, anchor_x + sh_rx, anchor_y + sh_ry], fill=(10, 14, 22, 85))

    if style == "flat_cel_hybrid":
        from .flat_cel_hybrid import draw_flat_cel_hybrid_2d

        return draw_flat_cel_hybrid_2d(draw, anchor_x, anchor_y, unit_px * 1.85, t, spec)

    if style == "blocky_2d":
        from .cel2d import draw_roblox_cel2d

        return draw_roblox_cel2d(draw, anchor_x, anchor_y, unit_px, t, spec)

    if style == "anime_ghibli":
        from .anime2d import draw_anime_hero_2d

        return draw_anime_hero_2d(draw, anchor_x, anchor_y, unit_px, t, spec)

    if style == "neon_stickman":
        # Glowing vector explainer stickman (inspired by dark-mode AI explainers)
        lw = max(3.0, unit_px * 0.056)
        core = _parse_rgba(spec.get("color", spec.get("shirt")), (248, 252, 255, 255))
        glow1 = (core[0], core[1], core[2], 45)
        glow2 = (core[0], core[1], core[2], 95)
        segs = [
            (l_hip, l_knee), (l_knee, l_foot), (r_hip, r_knee), (r_knee, r_foot),
            (hip, sh), (l_sh, l_elb), (l_elb, l_hnd), (r_sh, r_elb), (r_elb, r_hnd),
        ]
        for gw, gcol in ((lw * 2.6, glow1), (lw * 1.6, glow2), (lw, core)):
            for p0, p1 in segs:
                _draw_capsule(draw, p0, p1, gw, gcol)
            draw.ellipse([head[0] - head_r, head[1] - head_r, head[0] + head_r, head[1] + head_r], outline=gcol, width=max(2, int(gw * 0.75)))
        if spec.get("show_face", False):
            _draw_face(draw, head[0], head[1], head_r, facing, "stickman", expression, viseme, t, look_x, look_y, core, stroke_w)

    elif style == "stickman":
        lw = max(3.0, unit_px * 0.062)
        back_col = _darken(outline, 0.72) if outline[0] > 40 else (42, 48, 62, 255)
        _draw_capsule(draw, l_hip, l_knee, lw, back_col)
        _draw_capsule(draw, l_knee, l_foot, lw, back_col)
        _draw_capsule(draw, l_sh, l_elb, lw * 0.92, back_col)
        _draw_capsule(draw, l_elb, l_hnd, lw * 0.92, back_col)
        _draw_capsule(draw, hip, sh, lw * 1.15, outline)
        _draw_capsule(draw, r_hip, r_knee, lw, outline)
        _draw_capsule(draw, r_knee, r_foot, lw, outline)
        _draw_capsule(draw, r_sh, r_elb, lw * 0.92, outline)
        _draw_capsule(draw, r_elb, r_hnd, lw * 0.92, outline)
        head_fill = _parse_rgba(spec.get("head_fill"), (248, 250, 255, 255))
        draw.ellipse([head[0] - head_r, head[1] - head_r, head[0] + head_r, head[1] + head_r], fill=head_fill, outline=outline, width=max(stroke_w + 1, 3))
        _draw_face(draw, head[0], head[1], head_r, facing, style, expression, viseme, t, look_x, look_y, outline, stroke_w)
        _draw_accessory(draw, accessory, head[0], head[1], head_r, sh[0], sh[1], facing, accent, outline, stroke_w)

    elif style == "blocky_2d":
        # Studio-grade Roblox-style 2D character (R15/R6 silhouette, hoodie/outfit, spiky hair, crisp decal face)
        leg_w = unit_px * 0.21
        arm_w = unit_px * 0.175
        ow = max(2, int(round(stroke_w * 0.95)))
        back_pants = _darken(pants, 0.76)
        back_shirt = _darken(shirt, 0.78)
        shirt_hi = _lighten(shirt, 1.18)

        # Optional back hair braid/long hair for female Roblox avatars
        h_style = str(spec.get("hair_style", "spiky")).lower()
        if h_style in ("braid", "long"):
            bx = head[0] - facing * head_r * 0.52
            draw.rounded_rectangle(
                [bx - head_r * 0.34, head[1] - head_r * 0.25, bx + head_r * 0.34, sh[1] + unit_px * 0.42],
                radius=max(4, int(head_r * 0.28)),
                fill=_darken(hair, 0.80),
                outline=outline,
                width=ow,
            )

        # Back arm & back leg
        _draw_capsule(draw, l_sh, l_elb, arm_w, back_shirt, outline, ow)
        _draw_capsule(draw, l_elb, l_hnd, arm_w * 0.94, _darken(skin, 0.90), outline, ow)
        _draw_capsule(draw, l_hip, l_knee, leg_w, back_pants, outline, ow)
        _draw_capsule(draw, l_knee, l_foot, leg_w, back_pants, outline, ow)
        # Back sneaker
        lx0 = min(l_foot[0] - leg_w * 0.55 * facing, l_foot[0] + leg_w * 0.72 * facing)
        lx1 = max(l_foot[0] - leg_w * 0.55 * facing, l_foot[0] + leg_w * 0.72 * facing)
        draw.rounded_rectangle([lx0, l_foot[1] - leg_w * 0.32, lx1, l_foot[1] + leg_w * 0.22], radius=max(3, int(leg_w * 0.2)), fill=_darken(shoe_col, 0.8), outline=outline, width=ow)

        # Rounded-block Roblox torso (hoodie with cel-shadow, sunlit rim, drawstrings & front pocket)
        tw = unit_px * 0.295
        t_box = [sh[0] - tw, sh[1] - unit_px * 0.05, sh[0] + tw, hip[1] + unit_px * 0.08]
        draw.rounded_rectangle(t_box, radius=max(5, int(unit_px * 0.075)), fill=shirt, outline=outline, width=max(2, int(ow * 1.25)))
        # Trailing-side cel shadow
        sh_x0 = min(sh[0], sh[0] - facing * tw)
        sh_x1 = max(sh[0], sh[0] - facing * tw)
        draw.rounded_rectangle([sh_x0, sh[1] - unit_px * 0.04, sh_x1, hip[1] + unit_px * 0.07], radius=max(4, int(unit_px * 0.06)), fill=_darken(shirt, 0.86))
        # Sunlit bevel highlight on leading shoulder edge
        rim_x = sh[0] + facing * tw * 0.84
        draw.line([(rim_x, sh[1] + unit_px * 0.02), (rim_x, hip[1] - unit_px * 0.02)], fill=shirt_hi, width=max(2, ow))
        # Hoodie neck collar + white drawstrings + front kangaroo pocket
        draw.arc([sh[0] - tw * 0.52, sh[1] - unit_px * 0.10, sh[0] + tw * 0.52, sh[1] + unit_px * 0.14], 0, 180, fill=_darken(shirt, 0.72), width=max(2, ow + 1))
        ds_x = sh[0] + facing * tw * 0.14
        draw.line([(ds_x - unit_px * 0.055, sh[1] + unit_px * 0.04), (ds_x - unit_px * 0.065, sh[1] + unit_px * 0.24)], fill=(248, 250, 255, 255), width=max(2, stroke_w))
        draw.line([(ds_x + unit_px * 0.055, sh[1] + unit_px * 0.04), (ds_x + unit_px * 0.065, sh[1] + unit_px * 0.24)], fill=(248, 250, 255, 255), width=max(2, stroke_w))
        draw.rounded_rectangle([sh[0] - tw * 0.56, hip[1] - unit_px * 0.15, sh[0] + tw * 0.56, hip[1] + unit_px * 0.04], radius=max(4, int(unit_px * 0.04)), fill=_darken(shirt, 0.82), outline=outline, width=max(1, ow))

        # Front leg + sneaker
        _draw_capsule(draw, r_hip, r_knee, leg_w, pants, outline, ow)
        _draw_capsule(draw, r_knee, r_foot, leg_w, pants, outline, ow)
        rx0 = min(r_foot[0] - leg_w * 0.55 * facing, r_foot[0] + leg_w * 0.76 * facing)
        rx1 = max(r_foot[0] - leg_w * 0.55 * facing, r_foot[0] + leg_w * 0.76 * facing)
        draw.rounded_rectangle([rx0, r_foot[1] - leg_w * 0.32, rx1, r_foot[1] + leg_w * 0.22], radius=max(3, int(leg_w * 0.2)), fill=shoe_col, outline=outline, width=ow)

        # Classic Roblox rounded-cylinder head with soft chin shading
        hr_box = [head[0] - head_r * 0.98, head[1] - head_r * 0.94, head[0] + head_r * 0.98, head[1] + head_r * 0.94]
        draw.rounded_rectangle(hr_box, radius=max(7, int(head_r * 0.36)), fill=skin, outline=outline, width=max(2, int(ow * 1.25)))
        # Subtle chin shadow strip
        draw.rounded_rectangle([head[0] - head_r * 0.82, head[1] + head_r * 0.66, head[0] + head_r * 0.82, head[1] + head_r * 0.88], radius=max(3, int(head_r * 0.14)), fill=_darken(skin, 0.92))

        # Layered Roblox spiky / stylized hair cap + glossy sheen
        if h_style != "bald":
            hcap = [head[0] - head_r * 1.08, head[1] - head_r * 1.08, head[0] + head_r * 1.08, head[1] - head_r * 0.26]
            draw.rounded_rectangle(hcap, radius=max(6, int(head_r * 0.30)), fill=hair, outline=outline, width=ow)
            # Side hair frame
            shx0 = min(head[0] - facing * head_r * 1.06, head[0] - facing * head_r * 0.68)
            shx1 = max(head[0] - facing * head_r * 1.06, head[0] - facing * head_r * 0.68)
            draw.rounded_rectangle(
                [shx0, head[1] - head_r * 0.52, shx1, head[1] + head_r * 0.22],
                radius=max(3, int(head_r * 0.16)),
                fill=hair,
                outline=outline,
                width=max(1, ow - 1),
            )
            # Signature spiky Roblox hair tufts on top & front fringe
            for sx_off, sh_h in ((-0.48, 0.36), (-0.08, 0.46), (0.34, 0.40)):
                tx = head[0] + sx_off * head_r
                ty = head[1] - head_r * 0.96
                draw.polygon(
                    [(tx - head_r * 0.26, ty + head_r * 0.22), (tx + facing * head_r * 0.26, ty - head_r * sh_h), (tx + head_r * 0.26, ty + head_r * 0.24)],
                    fill=hair,
                    outline=outline,
                    width=max(1, ow - 1),
                )
            # Glossy hair highlight arc
            draw.arc([head[0] - head_r * 0.70, head[1] - head_r * 0.92, head[0] + head_r * 0.70, head[1] - head_r * 0.34], 205, 325, fill=_lighten(hair, 1.48), width=max(2, stroke_w))

        _draw_face(draw, head[0], head[1], head_r, facing, style, expression, viseme, t, look_x, look_y, outline, stroke_w)
        if spec.get("mustache"):
            mcx = head[0] + facing * head_r * 0.18
            mcy = head[1] + head_r * 0.22
            draw.ellipse([mcx - head_r * 0.32, mcy - head_r * 0.10, mcx + head_r * 0.04, mcy + head_r * 0.10], fill=hair, outline=outline, width=1)
            draw.ellipse([mcx - head_r * 0.04, mcy - head_r * 0.10, mcx + head_r * 0.32, mcy + head_r * 0.10], fill=hair, outline=outline, width=1)
        _draw_accessory(draw, accessory, head[0], head[1], head_r, sh[0], sh[1], facing, accent, outline, stroke_w)
        # Front arm (sleeve + rounded block hand)
        _draw_capsule(draw, r_sh, r_elb, arm_w, shirt, outline, ow)
        _draw_capsule(draw, r_elb, r_hnd, arm_w * 0.92, skin, outline, ow)

    else:
        # Volumetric 2D cutout styles: cartoon_blob, flat_vector, chibi, anime_ghibli
        leg_w = unit_px * (0.14 if style == "cartoon_blob" else 0.105 if style == "anime_ghibli" else 0.12 if style == "flat_vector" else 0.13)
        arm_w = unit_px * (0.12 if style == "cartoon_blob" else 0.088 if style == "anime_ghibli" else 0.10 if style == "flat_vector" else 0.11)
        ow = stroke_w * (1.15 if style in ("cartoon_blob", "chibi") else 0.65)
        back_pants = _darken(pants, 0.78)
        back_shirt = _darken(shirt, 0.80)

        # Back hair braid / long hair behind torso for anime_ghibli
        hair_style = str(spec.get("hair_style", "braid" if style == "anime_ghibli" else "short_messy")).lower()
        if style == "anime_ghibli" and hair_style in ("braid", "bob"):
            bx = head[0] - facing * head_r * 0.45
            draw.rounded_rectangle([bx - head_r * 0.48, head[1] - head_r * 0.2, bx + head_r * 0.48, sh[1] + unit_px * 0.48], radius=max(4, int(head_r * 0.35)), fill=_darken(hair, 0.82), outline=outline, width=max(1, int(ow)))

        # Back arm & back leg
        _draw_capsule(draw, l_sh, l_elb, arm_w, back_shirt, outline, ow)
        _draw_capsule(draw, l_elb, l_hnd, arm_w * 0.9, _darken(skin, 0.90), outline, ow)
        _draw_capsule(draw, l_hip, l_knee, leg_w, back_pants, outline, ow)
        _draw_capsule(draw, l_knee, l_foot, leg_w * 0.9, back_pants, outline, ow)
        lx0 = min(l_foot[0] - leg_w * 0.6 * facing, l_foot[0] + leg_w * 0.85 * facing)
        lx1 = max(l_foot[0] - leg_w * 0.6 * facing, l_foot[0] + leg_w * 0.85 * facing)
        draw.ellipse([lx0, l_foot[1] - leg_w * 0.45, lx1, l_foot[1] + leg_w * 0.25], fill=_darken(shoe_col, 0.8), outline=outline, width=max(1, int(ow)))

        # Torso (layered shape)
        if style == "cartoon_blob":
            _draw_capsule(draw, hip, sh, unit_px * 0.38, shirt, outline, ow)
            draw.ellipse([hip[0] - unit_px * 0.10, (hip[1] + sh[1]) * 0.5 - unit_px * 0.16, hip[0] + unit_px * 0.10, (hip[1] + sh[1]) * 0.5 + unit_px * 0.16], fill=_lighten(shirt, 1.15))
        else:
            tw_top = unit_px * (0.19 if style == "anime_ghibli" else 0.22 if style == "flat_vector" else 0.20)
            tw_bot = unit_px * (0.24 if style == "anime_ghibli" else 0.18 if style == "flat_vector" else 0.22)
            torso_pts = [
                (sh[0] - tw_top, sh[1] - unit_px * 0.04),
                (sh[0] + tw_top, sh[1] - unit_px * 0.04),
                (hip[0] + tw_bot, hip[1] + unit_px * 0.08),
                (hip[0] - tw_bot, hip[1] + unit_px * 0.08),
            ]
            draw.polygon(torso_pts, fill=shirt, outline=outline, width=max(1, int(round(ow * 1.4))))
            mid_top = (sh[0], sh[1] - unit_px * 0.04)
            mid_bot = (hip[0], hip[1] + unit_px * 0.08)
            shade_pts = [
                mid_top,
                (sh[0] - facing * tw_top, sh[1] - unit_px * 0.04),
                (hip[0] - facing * tw_bot, hip[1] + unit_px * 0.08),
                mid_bot,
            ]
            draw.polygon(shade_pts, fill=_darken(shirt, 0.88))
            if style == "anime_ghibli":
                # Diagonal sash / scarf accent (cel-shaded warmth)
                sash_pts = [
                    (sh[0] - facing * tw_top * 0.8, sh[1]),
                    (sh[0] - facing * tw_top * 0.2, sh[1]),
                    (hip[0] + facing * tw_bot * 0.85, hip[1] + unit_px * 0.06),
                    (hip[0] + facing * tw_bot * 0.30, hip[1] + unit_px * 0.06),
                ]
                draw.polygon(sash_pts, fill=accent, outline=outline, width=max(1, int(ow)))
            _draw_capsule(draw, sh, (head[0], head[1] + head_r * 0.65), unit_px * 0.10, _darken(skin, 0.92), outline, ow * 0.6)

        # Front leg + shoe
        _draw_capsule(draw, r_hip, r_knee, leg_w, pants, outline, ow)
        _draw_capsule(draw, r_knee, r_foot, leg_w * 0.9, pants, outline, ow)
        x0 = min(r_foot[0] - leg_w * 0.5, r_foot[0] + leg_w * 0.9 * facing)
        x1 = max(r_foot[0] - leg_w * 0.5, r_foot[0] + leg_w * 0.9 * facing)
        draw.rounded_rectangle([x0, r_foot[1] - leg_w * 0.45, x1, r_foot[1] + leg_w * 0.22], radius=max(2, int(leg_w * 0.28)), fill=shoe_col, outline=outline, width=max(1, int(ow)))

        # Head
        draw.ellipse([head[0] - head_r, head[1] - head_r, head[0] + head_r, head[1] + head_r], fill=skin, outline=outline, width=max(2, int(round(ow * 1.3))))
        # Stylized hair cap + sheen
        if style in ("flat_vector", "chibi", "anime_ghibli") and hair_style != "bald":
            draw.chord([head[0] - head_r * 1.06, head[1] - head_r * 1.14, head[0] + head_r * 1.06, head[1] + head_r * 0.35], 175, 365, fill=hair, outline=outline, width=max(1, int(ow)))
            # Glossy anime/vector hair highlight arc
            draw.arc([head[0] - head_r * 0.72, head[1] - head_r * 0.88, head[0] + head_r * 0.72, head[1] - head_r * 0.15], 210, 315, fill=_lighten(hair, 1.45), width=max(2, stroke_w))
            tx = head[0] + facing * head_r * 0.28
            ty = head[1] - head_r * 0.95
            draw.polygon([(tx - head_r * 0.24, ty + head_r * 0.20), (tx + facing * head_r * 0.28, ty - head_r * 0.28), (tx + head_r * 0.20, ty + head_r * 0.25)], fill=hair)

        _draw_face(draw, head[0], head[1], head_r, facing, style, expression, viseme, t, look_x, look_y, outline, stroke_w)
        # Optional mustache (inspired by stylized cartoon characters)
        if spec.get("mustache"):
            mcx = head[0] + facing * head_r * 0.18
            mcy = head[1] + head_r * 0.22
            draw.ellipse([mcx - head_r * 0.34, mcy - head_r * 0.10, mcx + head_r * 0.04, mcy + head_r * 0.10], fill=hair, outline=outline, width=1)
            draw.ellipse([mcx - head_r * 0.04, mcy - head_r * 0.10, mcx + head_r * 0.34, mcy + head_r * 0.10], fill=hair, outline=outline, width=1)

        _draw_accessory(draw, accessory, head[0], head[1], head_r, sh[0], sh[1], facing, accent, outline, stroke_w)

        # Front arm (drawn on top of torso)
        _draw_capsule(draw, r_sh, r_elb, arm_w, shirt, outline, ow)
        _draw_capsule(draw, r_elb, r_hnd, arm_w * 0.88, skin, outline, ow)

    return {
        "head_pos": (float(head[0]), float(head[1])),
        "head_radius": float(head_r),
        "anchor": (float(anchor_x), float(anchor_y)),
        "bbox": [
            float(anchor_x - unit_px * 0.55),
            float(head[1] - head_r * 1.2),
            float(anchor_x + unit_px * 0.55),
            float(anchor_y + unit_px * 0.1),
        ],
    }
