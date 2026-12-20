"""PyReels v1.5.1 Pure Flat 2D Frame-by-Frame Cel-Drawn Default Roblox Characters (No 2.5D Extrusion, No 3D IK).

Supports classic default Roblox presets out of the box:
- ``noob``: Iconic yellow head/arms, blue torso, green legs, classic Roblox smile
- ``bacon``: Classic Bacon Hair default avatar (spiky brown hair, charcoal/blue jacket, jeans)
- ``acorn``: Classic female default avatar (brown ponytail/hair, pink/teal top, jeans)
- ``guest``: Classic Roblox Guest (black cap, black hoodie with red emblem, dark pants)
"""
from __future__ import annotations

import math
from typing import Any

from PIL import ImageDraw

from .rig2d import _darken, _lighten, _parse_rgba

ROBLOX_PRESETS: dict[str, dict[str, Any]] = {
    "noob": {
        "skin": "#FACC15",
        "arm_color": "#FACC15",
        "shirt": "#2563EB",
        "pants": "#22C55E",
        "shoes": "#22C55E",
        "hair_style": "bald",
        "hair": "#5C3A21",
        "sleeve_frac": 0.0,
        "pants_frac": 1.0,
        "toe_cap": False,
        "emblem": None,
    },
    "bacon": {
        "skin": "#FAD5AE",
        "arm_color": "#FAD5AE",
        "shirt": "#334155",
        "inner_shirt": "#38BDF8",
        "pants": "#1E293B",
        "shoes": "#0F172A",
        "hair_style": "bacon",
        "hair": "#6B4226",
        "sleeve_frac": 0.48,
        "pants_frac": 0.84,
        "toe_cap": True,
        "emblem": None,
    },
    "acorn": {
        "skin": "#FAD5AE",
        "arm_color": "#FAD5AE",
        "shirt": "#EC4899",
        "inner_shirt": "#FFFFFF",
        "pants": "#1E3A8A",
        "shoes": "#1E293B",
        "hair_style": "acorn",
        "hair": "#5A3825",
        "sleeve_frac": 0.45,
        "pants_frac": 0.84,
        "toe_cap": True,
        "emblem": None,
    },
    "guest": {
        "skin": "#F8FAFC",
        "arm_color": "#1E293B",
        "shirt": "#1E293B",
        "pants": "#0F172A",
        "shoes": "#0F172A",
        "hair_style": "cap",
        "hair": "#0F172A",
        "sleeve_frac": 0.82,
        "pants_frac": 0.88,
        "toe_cap": True,
        "emblem": "#EF4444",
    },
}


def _rot_pt(px: float, py: float, cx: float, cy: float, rad: float) -> tuple[float, float]:
    dx, dy = px - cx, py - cy
    c, s = math.cos(rad), math.sin(rad)
    return (cx + dx * c - dy * s, cy + dx * s + dy * c)


def _draw_flat_2d_block(
    draw: ImageDraw.ImageDraw,
    pivot: tuple[float, float],
    w: float,
    h: float,
    angle_deg: float,
    *,
    anchor_top: bool = True,
    bands: list[tuple[float, float, tuple[int, int, int, int]]] | None = None,
    fill: tuple[int, int, int, int] = (255, 214, 68, 255),
    outline: tuple[int, int, int, int] = (18, 20, 26, 255),
    ow: int = 3,
    toe_cap: bool = False,
) -> tuple[float, float]:
    """Draw a pure flat 2D rotated cartoon block (zero 2.5D/3D side extrusion)."""
    rad = math.radians(angle_deg)
    px, py = pivot
    y0 = 0.0 if anchor_top else -h * 0.5
    y1 = h if anchor_top else h * 0.5
    hw = w * 0.5

    def to_world(lx: float, ly: float) -> tuple[float, float]:
        return _rot_pt(px + lx, py + ly, px, py, rad)

    tl = to_world(-hw, y0)
    tr = to_world(hw, y0)
    br = to_world(hw, y1)
    bl = to_world(-hw, y1)

    if bands:
        for frac0, frac1, bcol in bands:
            if frac1 <= frac0 + 1e-4:
                continue
            by0 = y0 + (y1 - y0) * frac0
            by1 = y0 + (y1 - y0) * frac1
            btl = to_world(-hw, by0)
            btr = to_world(hw, by0)
            bbr = to_world(hw, by1)
            bbl = to_world(-hw, by1)
            draw.polygon([btl, btr, bbr, bbl], fill=bcol)
            if frac0 > 0.01:
                draw.line([btl, btr], fill=outline, width=max(1, ow - 1))
    else:
        draw.polygon([tl, tr, br, bl], fill=fill)

    if toe_cap:
        tc_y0 = y0 + (y1 - y0) * 0.78
        tc_y1 = y0 + (y1 - y0) * 0.96
        t_pts = [
            to_world(-hw * 0.72, tc_y1),
            to_world(-hw * 0.52, tc_y0),
            to_world(0.0, tc_y0 - (y1 - y0) * 0.03),
            to_world(hw * 0.52, tc_y0),
            to_world(hw * 0.72, tc_y1),
        ]
        draw.polygon(t_pts, fill=(248, 250, 255, 255), outline=outline, width=max(1, ow - 1))

    # Crisp flat 2D highlight line on left edge
    hi_p0 = to_world(-hw * 0.76, y0 + (y1 - y0) * 0.08)
    hi_p1 = to_world(-hw * 0.76, y0 + (y1 - y0) * 0.88)
    draw.line([hi_p0, hi_p1], fill=(255, 255, 255, 75), width=max(1, ow - 1))

    # Clean flat 2D black outline
    draw.polygon([tl, tr, br, bl], outline=outline, width=ow)
    return to_world(0.0, y1)


# ---------------------------------------------------------------------------
# Hand-Crafted 2D Frame-by-Frame Animation Cel Key-Poses (Stepped "On Twos")
# (body_tilt_deg, bob_y, squash_x, squash_y, l_arm_deg, r_arm_deg, l_leg_deg, r_leg_deg, head_deg)
# ---------------------------------------------------------------------------
CEL_SEQUENCES: dict[str, list[tuple[float, float, float, float, float, float, float, float, float]]] = {
    "idle": [
        (0.0, 0.00, 1.00, 1.00, 10.0, -10.0, 4.0, -4.0, 0.0),
        (1.0, 0.02, 1.02, 0.98, 14.0, -12.0, 5.0, -5.0, 2.0),
        (0.0, 0.00, 1.00, 1.00, 10.0, -10.0, 4.0, -4.0, 0.0),
        (-1.0, -0.01, 0.99, 1.01, 8.0, -8.0, 3.0, -3.0, -2.0),
    ],
    "walk": [
        (4.0, 0.00, 1.00, 1.00, 36.0, -32.0, -24.0, 26.0, 2.0),
        (2.0, -0.05, 0.98, 1.02, 10.0, -8.0, -5.0, 6.0, 0.0),
        (4.0, 0.00, 1.00, 1.00, -32.0, 36.0, 26.0, -24.0, -2.0),
        (2.0, -0.05, 0.98, 1.02, -8.0, 10.0, 6.0, -5.0, 0.0),
    ],
    "run": [
        (9.0, -0.02, 0.98, 1.02, 54.0, -52.0, -38.0, 40.0, 4.0),
        (7.0, -0.12, 0.95, 1.05, 16.0, -16.0, -10.0, 12.0, 2.0),
        (9.0, -0.02, 0.98, 1.02, -52.0, 54.0, 40.0, -38.0, -3.0),
        (7.0, -0.12, 0.95, 1.05, -16.0, 16.0, 12.0, -10.0, 0.0),
    ],
    "jump": [
        (0.0, 0.08, 1.08, 0.92, 24.0, -24.0, 14.0, -14.0, 4.0),
        (-5.0, -0.24, 0.95, 1.06, 126.0, -118.0, 22.0, -24.0, -5.0),
        (-3.0, -0.28, 0.96, 1.04, 132.0, -122.0, 20.0, -22.0, -3.0),
        (0.0, 0.06, 1.07, 0.93, 30.0, -30.0, 12.0, -12.0, 2.0),
    ],
    "celebrate": [
        (-6.0, -0.16, 0.96, 1.04, 128.0, -124.0, 22.0, -22.0, -5.0),
        (0.0, 0.04, 1.05, 0.95, 92.0, -92.0, 8.0, -8.0, 0.0),
        (6.0, -0.16, 0.96, 1.04, 124.0, -128.0, 22.0, -22.0, 5.0),
        (0.0, 0.04, 1.05, 0.95, 92.0, -92.0, 8.0, -8.0, 0.0),
    ],
    "wave": [
        (-2.0, 0.00, 1.00, 1.00, 12.0, -138.0, 6.0, -6.0, 4.0),
        (-2.0, -0.02, 0.99, 1.01, 12.0, -114.0, 6.0, -6.0, 7.0),
        (-2.0, 0.00, 1.00, 1.00, 12.0, -142.0, 6.0, -6.0, 4.0),
        (-1.0, -0.02, 0.99, 1.01, 12.0, -116.0, 6.0, -6.0, 6.0),
    ],
    "talk": [
        (0.0, 0.00, 1.00, 1.00, 22.0, -44.0, 6.0, -6.0, 3.0),
        (2.0, -0.02, 1.01, 0.99, 40.0, -18.0, 6.0, -6.0, -3.0),
        (-2.0, 0.00, 1.00, 1.00, 16.0, -56.0, 6.0, -6.0, 4.0),
        (0.0, -0.02, 1.01, 0.99, 32.0, -30.0, 6.0, -6.0, -2.0),
    ],
    "surprised": [
        (-5.0, -0.12, 0.95, 1.06, 104.0, -104.0, 18.0, -18.0, -5.0),
        (-3.0, -0.06, 0.98, 1.02, 94.0, -94.0, 14.0, -14.0, -2.0),
    ],
    "point": [
        (4.0, 0.00, 1.00, 1.00, 14.0, -88.0, 8.0, -10.0, 3.0),
        (5.0, -0.02, 1.00, 1.01, 14.0, -94.0, 8.0, -10.0, 5.0),
    ],
    "think": [
        (-3.0, 0.00, 1.00, 1.00, 18.0, -124.0, 6.0, -6.0, -7.0),
        (-3.0, 0.01, 1.01, 0.99, 20.0, -120.0, 6.0, -6.0, -9.0),
    ],
    "dance": [
        (-8.0, -0.08, 0.98, 1.03, 120.0, -40.0, 20.0, -12.0, -7.0),
        (0.0, 0.03, 1.04, 0.96, 54.0, -54.0, 8.0, -8.0, 0.0),
        (8.0, -0.08, 0.98, 1.03, 40.0, -120.0, 12.0, -20.0, 7.0),
        (0.0, 0.03, 1.04, 0.96, 54.0, -54.0, 8.0, -8.0, 0.0),
    ],
    "nod": [
        (0.0, 0.00, 1.00, 1.00, 12.0, -12.0, 6.0, -6.0, 0.0),
        (2.0, 0.02, 1.01, 0.99, 14.0, -14.0, 6.0, -6.0, 10.0),
        (0.0, 0.00, 1.00, 1.00, 12.0, -12.0, 6.0, -6.0, 0.0),
    ],
    "sad": [
        (5.0, 0.04, 1.02, 0.98, 6.0, -6.0, 4.0, -4.0, 10.0),
        (6.0, 0.05, 1.02, 0.98, 4.0, -4.0, 4.0, -4.0, 12.0),
    ],
    "angry": [
        (5.0, 0.02, 1.03, 0.97, 48.0, -48.0, 14.0, -14.0, 4.0),
        (3.0, -0.02, 1.02, 0.98, 58.0, -58.0, 16.0, -16.0, -2.0),
    ],
    "laugh": [
        (-5.0, 0.03, 1.04, 0.96, 38.0, -38.0, 10.0, -10.0, -8.0),
        (-2.0, -0.03, 0.98, 1.02, 48.0, -48.0, 10.0, -10.0, -3.0),
    ],
    "shrug": [
        (0.0, -0.02, 1.02, 0.98, 72.0, -72.0, 8.0, -8.0, 7.0),
        (0.0, 0.00, 1.00, 1.00, 66.0, -66.0, 8.0, -8.0, 5.0),
    ],
}


def _draw_cel_face(
    draw: ImageDraw.ImageDraw,
    hx: float,
    hy: float,
    hw: float,
    hh: float,
    head_rad: float,
    expression: str,
    viseme: str,
    t: float,
    outline: tuple[int, int, int, int],
    ow: int,
    classic_smile: bool = False,
) -> None:
    """Draw classic flat 2D Roblox decal face (pill eyes, classic smile / happy tongue mouth / visemes)."""
    def pt(lx: float, ly: float) -> tuple[float, float]:
        return _rot_pt(hx + lx, hy + ly, hx, hy, head_rad)

    blink = ((t * 0.27 + 0.19) % 1.0) > 0.955
    eye_dx = hw * 0.21
    eye_y = -hh * 0.10
    ew = max(2.2, hw * 0.072)
    eh = max(3.2, hh * 0.125)

    for sx in (-eye_dx, eye_dx):
        ex, ey = pt(sx, eye_y)
        if blink or expression == "laughing":
            draw.arc([ex - ew * 1.4, ey - eh * 0.6, ex + ew * 1.4, ey + eh * 0.8], 195, 345, fill=outline, width=max(2, ow))
        else:
            draw.ellipse([ex - ew, ey - eh, ex + ew, ey + eh], fill=outline)
            sr = max(1.2, ew * 0.34)
            draw.ellipse([ex - ew * 0.25 - sr, ey - eh * 0.36 - sr, ex - ew * 0.25 + sr, ey - eh * 0.36 + sr], fill=(255, 255, 255, 235))

    if expression == "angry":
        draw.line([pt(-eye_dx - ew * 1.5, eye_y - eh * 1.6), pt(-eye_dx + ew * 1.2, eye_y - eh * 0.9)], fill=outline, width=max(2, ow))
        draw.line([pt(eye_dx - ew * 1.2, eye_y - eh * 0.9), pt(eye_dx + ew * 1.5, eye_y - eh * 1.6)], fill=outline, width=max(2, ow))
    elif expression in ("sad", "scared"):
        draw.line([pt(-eye_dx - ew * 1.5, eye_y - eh * 0.9), pt(-eye_dx + ew * 1.2, eye_y - eh * 1.6)], fill=outline, width=max(2, ow))
        draw.line([pt(eye_dx - ew * 1.2, eye_y - eh * 1.6), pt(eye_dx + ew * 1.5, eye_y - eh * 0.9)], fill=outline, width=max(2, ow))

    mx, my = pt(0.0, hh * 0.18)
    mw = hw * 0.27
    mh = hh * 0.21
    if viseme in ("O", "U", "WQ") or expression == "surprised":
        draw.ellipse([mx - mw * 0.52, my - mh * 0.62, mx + mw * 0.52, my + mh * 0.62], fill=outline)
        draw.ellipse([mx - mw * 0.30, my + mh * 0.05, mx + mw * 0.30, my + mh * 0.48], fill=(239, 68, 68, 255))
    elif viseme in ("A", "E", "I"):
        draw.chord([mx - mw, my - mh * 0.85, mx + mw, my + mh * 0.95], 0, 180, fill=outline)
        draw.chord([mx - mw * 0.56, my - mh * 0.02, mx + mw * 0.56, my + mh * 0.80], 0, 180, fill=(239, 68, 68, 255))
    elif expression in ("sad", "scared", "angry"):
        draw.arc([mx - mw * 0.75, my - mh * 0.1, mx + mw * 0.75, my + mh * 0.9], 195, 345, fill=outline, width=max(2, ow))
    elif viseme == "MBP":
        draw.line([(mx - mw * 0.68, my), (mx + mw * 0.68, my)], fill=outline, width=max(2, ow))
    elif classic_smile and expression in ("happy", "neutral"):
        # Iconic default Roblox curved smile!
        draw.arc([mx - mw * 0.85, my - mh * 0.75, mx + mw * 0.85, my + mh * 0.65], 15, 165, fill=outline, width=max(2, ow))
    elif expression in ("excited", "laughing", "happy"):
        draw.chord([mx - mw, my - mh * 0.85, mx + mw, my + mh * 0.95], 0, 180, fill=outline)
        draw.chord([mx - mw * 0.56, my - mh * 0.02, mx + mw * 0.56, my + mh * 0.80], 0, 180, fill=(239, 68, 68, 255))
    else:
        draw.arc([mx - mw * 0.75, my - mh * 0.45, mx + mw * 0.75, my + mh * 0.55], 15, 165, fill=outline, width=max(2, ow))


def draw_roblox_cel2d(
    draw: ImageDraw.ImageDraw,
    anchor_x: float,
    anchor_y: float,
    unit_px: float,
    t: float,
    spec: dict[str, Any],
) -> dict[str, Any]:
    """Render a pure flat 2D frame-by-frame default Roblox character (Noob, Bacon, Acorn, Guest)."""
    preset_name = str(spec.get("preset", "noob")).lower()
    preset = ROBLOX_PRESETS.get(preset_name, ROBLOX_PRESETS["noob"])

    action = str(spec.get("action", "idle")).lower()
    expression = str(spec.get("expression", "happy")).lower()
    facing = -1.0 if float(spec.get("facing", 1.0)) < 0 else 1.0
    speed = float(spec.get("speed", 1.0))
    cel_fps = max(2.0, float(spec.get("cel_fps", 7.0)))
    speaking = bool(spec.get("speaking", False)) or action == "talk"
    viseme = str(spec.get("viseme", ""))
    if not viseme and speaking:
        vseq = ("A", "E", "O", "MBP", "I", "A", "sil")
        viseme = vseq[int(t * 8.0) % len(vseq)]
    elif not viseme:
        viseme = "sil"

    skin = _parse_rgba(spec.get("skin"), _parse_rgba(preset["skin"], (250, 204, 21, 255)))
    arm_skin = _parse_rgba(spec.get("arm_color"), _parse_rgba(preset["arm_color"], skin))
    shirt = _parse_rgba(spec.get("shirt", spec.get("color")), _parse_rgba(preset["shirt"], (37, 99, 235, 255)))
    pants = _parse_rgba(spec.get("pants"), _parse_rgba(preset["pants"], (34, 197, 94, 255)))
    hair = _parse_rgba(spec.get("hair"), _parse_rgba(preset["hair"], (107, 66, 38, 255)))
    outline = _parse_rgba(spec.get("outline"), (18, 20, 26, 255))
    shoe_col = _parse_rgba(spec.get("shoes"), _parse_rgba(preset["shoes"], pants))
    hair_style = str(spec.get("hair_style", preset["hair_style"])).lower()
    sleeve_frac = float(spec.get("sleeve_frac", preset["sleeve_frac"]))
    pants_frac = float(spec.get("pants_frac", preset["pants_frac"]))
    toe_cap = bool(spec.get("toe_cap", preset["toe_cap"]))

    seq = CEL_SEQUENCES.get(action, CEL_SEQUENCES["idle"])
    cel_idx = int(t * speed * cel_fps) % len(seq)
    body_tilt, bob_y, sx, sy, l_arm_d, r_arm_d, l_leg_d, r_leg_d, head_d = seq[cel_idx]

    if facing < 0:
        body_tilt = -body_tilt
        head_d = -head_d
        l_arm_d, r_arm_d = -r_arm_d, -l_arm_d
        l_leg_d, r_leg_d = -r_leg_d, -l_leg_d

    ow = max(2, int(round(unit_px * 0.025)))

    # Pure flat 2D classic Roblox R6/R15 proportions
    torso_w = unit_px * 0.56 * sx
    torso_h = unit_px * 0.58 * sy
    arm_w = unit_px * 0.24 * sx
    arm_h = unit_px * 0.54 * sy
    leg_w = unit_px * 0.26 * sx
    leg_h = unit_px * 0.56 * sy
    head_w = unit_px * 0.46 * sx
    head_h = unit_px * 0.44 * sy

    # Soft ground shadow
    draw.ellipse([anchor_x - unit_px * 0.36, anchor_y - unit_px * 0.06, anchor_x + unit_px * 0.36, anchor_y + unit_px * 0.06], fill=(12, 16, 24, 70))

    cx = anchor_x
    cy = anchor_y - leg_h - torso_h * 0.48 + bob_y * unit_px
    body_rad = math.radians(body_tilt)

    def body_pt(lx: float, ly: float) -> tuple[float, float]:
        return _rot_pt(cx + lx, cy + ly, cx, cy, body_rad)

    l_hip_p = body_pt(-torso_w * 0.26, torso_h * 0.48)
    r_hip_p = body_pt(torso_w * 0.26, torso_h * 0.48)
    l_sh_p = body_pt(-torso_w * 0.52, -torso_h * 0.42)
    r_sh_p = body_pt(torso_w * 0.52, -torso_h * 0.42)
    head_c = body_pt(0.0, -torso_h * 0.50 - head_h * 0.52)

    arm_bands = [(0.0, sleeve_frac, shirt), (sleeve_frac, 1.0, arm_skin)] if sleeve_frac > 0.01 else None
    leg_bands = [(0.0, pants_frac, pants), (pants_frac, 1.0, shoe_col)] if pants_frac < 0.99 else None

    # 1. Pure flat 2D Legs (straight classic Roblox blocks)
    _draw_flat_2d_block(draw, l_hip_p, leg_w, leg_h, body_tilt + l_leg_d, anchor_top=True, bands=leg_bands, fill=pants, outline=outline, ow=ow, toe_cap=toe_cap)
    _draw_flat_2d_block(draw, r_hip_p, leg_w, leg_h, body_tilt + r_leg_d, anchor_top=True, bands=leg_bands, fill=pants, outline=outline, ow=ow, toe_cap=toe_cap)

    # 2. Back arm
    _draw_flat_2d_block(draw, l_sh_p, arm_w, arm_h, body_tilt + l_arm_d, anchor_top=True, bands=arm_bands, fill=arm_skin, outline=outline, ow=ow)

    # 3. Pure flat 2D Torso
    _draw_flat_2d_block(draw, (cx, cy), torso_w, torso_h, body_tilt, anchor_top=False, fill=shirt, outline=outline, ow=ow)
    # Optional inner T-shirt panel (for Bacon Hair / Acorn jacket look)
    if preset.get("inner_shirt"):
        ic = _parse_rgba(preset["inner_shirt"], (56, 189, 248, 255))
        _draw_flat_2d_block(draw, (cx, cy), torso_w * 0.36, torso_h * 0.96, body_tilt, anchor_top=False, fill=ic, outline=outline, ow=max(1, ow - 1))
    # Optional Guest red Roblox emblem
    if preset.get("emblem"):
        ec = _parse_rgba(preset["emblem"], (239, 68, 68, 255))
        _draw_flat_2d_block(draw, (cx, cy), torso_w * 0.30, torso_w * 0.30, body_tilt + 12.0, anchor_top=False, fill=ec, outline=outline, ow=max(1, ow - 1))

    # 4. Front arm
    _draw_flat_2d_block(draw, r_sh_p, arm_w, arm_h, body_tilt + r_arm_d, anchor_top=True, bands=arm_bands, fill=arm_skin, outline=outline, ow=ow)

    # 5. Pure flat 2D Classic Rounded-Square Roblox Head
    tot_head_deg = body_tilt + head_d
    tot_head_rad = math.radians(tot_head_deg)
    hx, hy = head_c
    # Draw flat 2D rounded head polygon
    _draw_flat_2d_block(draw, head_c, head_w, head_h, tot_head_deg, anchor_top=False, fill=skin, outline=outline, ow=ow)

    # 6. Default Roblox Hair Styles (Pure Flat 2D!)
    if hair_style == "bacon":
        # Iconic Bacon Hair spiky strips!
        h_top = _rot_pt(hx, hy - head_h * 0.44, hx, hy, tot_head_rad)
        _draw_flat_2d_block(draw, h_top, head_w * 1.10, head_h * 0.30, tot_head_deg, anchor_top=False, fill=hair, outline=outline, ow=ow)
        for sx_off, sp_h in ((-0.42, 0.32), (-0.14, 0.42), (0.14, 0.38), (0.42, 0.30)):
            p_base_l = _rot_pt(hx + (sx_off - 0.16) * head_w, hy - head_h * 0.50, hx, hy, tot_head_rad)
            p_base_r = _rot_pt(hx + (sx_off + 0.16) * head_w, hy - head_h * 0.50, hx, hy, tot_head_rad)
            p_tip = _rot_pt(hx + (sx_off + 0.08 * facing) * head_w, hy - head_h * (0.50 + sp_h), hx, hy, tot_head_rad)
            draw.polygon([p_base_l, p_tip, p_base_r], fill=hair, outline=outline, width=max(1, ow - 1))
        for side in (-1.0, 1.0):
            sp = _rot_pt(hx + side * head_w * 0.50, hy - head_h * 0.22, hx, hy, tot_head_rad)
            _draw_flat_2d_block(draw, sp, head_w * 0.16, head_h * 0.52, tot_head_deg, anchor_top=True, fill=hair, outline=outline, ow=max(1, ow - 1))
    elif hair_style == "acorn":
        h_top = _rot_pt(hx, hy - head_h * 0.40, hx, hy, tot_head_rad)
        _draw_flat_2d_block(draw, h_top, head_w * 1.12, head_h * 0.34, tot_head_deg, anchor_top=False, fill=hair, outline=outline, ow=ow)
        for side in (-1.0, 1.0):
            sp = _rot_pt(hx + side * head_w * 0.52, hy - head_h * 0.24, hx, hy, tot_head_rad)
            _draw_flat_2d_block(draw, sp, head_w * 0.18, head_h * 0.78, tot_head_deg, anchor_top=True, fill=hair, outline=outline, ow=max(1, ow - 1))
    elif hair_style == "cap":
        h_top = _rot_pt(hx, hy - head_h * 0.44, hx, hy, tot_head_rad)
        _draw_flat_2d_block(draw, h_top, head_w * 1.08, head_h * 0.32, tot_head_deg, anchor_top=False, fill=hair, outline=outline, ow=ow)
        brim = _rot_pt(hx + facing * head_w * 0.35, hy - head_h * 0.30, hx, hy, tot_head_rad)
        _draw_flat_2d_block(draw, brim, head_w * 0.72, head_h * 0.10, tot_head_deg, anchor_top=False, fill=(239, 68, 68, 255), outline=outline, ow=max(1, ow - 1))

    # 7. Flat 2D Roblox Face
    _draw_cel_face(draw, hx, hy, head_w, head_h, tot_head_rad, expression, viseme, t, outline, ow, classic_smile=(preset_name == "noob"))

    return {
        "head_pos": (float(hx), float(hy)),
        "head_radius": float(head_h * 0.60),
        "anchor": (float(anchor_x), float(anchor_y)),
        "bbox": [
            float(anchor_x - unit_px * 0.65),
            float(hy - head_h * 0.85),
            float(anchor_x + unit_px * 0.65),
            float(anchor_y + unit_px * 0.10),
        ],
    }
