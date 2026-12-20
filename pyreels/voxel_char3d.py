"""PyReels 1.5.1 — 3D Voxel-Blocky Character Modeler, 56 Articulated Joint Actions & 13-Viseme Decal Lip Sync.

Built for ModernGL 3D rendering:
- Compact 1:3.5 beveled-blocky 3D characters with painted hoodie drawstrings, stitched zip-jackets,
  royal coats, stitched denim pants, crowns, caps, blocky hair, beards, and capes.
- 56 distinct 3D articulated joint animations across Locomotion, Celebration/Summoning,
  Social/Dialogue, Emotional Acting, and Combat/Action.
- Full 13-viseme decal facial lip-sync (sil, A, E, I, O, U, MBP, FV, L, SZ, TD, KG, WQ)
  with eye blinking, gaze, rosy cheeks, and expressive eyebrows.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from .modeling3d import box_mesh, lathe, merge_meshes, transform_mesh

# ---------------------------------------------------------------------------
# 1. Built-in 3D Voxel-Blocky Character Presets
# ---------------------------------------------------------------------------
VOXEL_PRESETS: dict[str, dict[str, Any]] = {
    "hero_hoodie": {
        "outfit": "hoodie",
        "skin": (248, 212, 180),
        "torso_color": (56, 178, 72),
        "pants_color": (108, 66, 36),
        "hair_color": (132, 78, 38),
        "hair_style": "blocky_fringe",
        "accessory": "none",
        "beard": False,
        "cape": None,
    },
    "king_royal": {
        "outfit": "royal_coat",
        "skin": (245, 206, 174),
        "torso_color": (218, 162, 34),
        "pants_color": (92, 42, 128),
        "hair_color": (218, 222, 228),
        "hair_style": "royal_trim",
        "accessory": "crown_royal",
        "beard": True,
        "cape": (118, 38, 146),
    },
    "guard_cap": {
        "outfit": "zip_jacket",
        "skin": (244, 204, 170),
        "torso_color": (26, 30, 38),
        "pants_color": (20, 24, 32),
        "hair_color": (46, 38, 34),
        "hair_style": "bald",
        "accessory": "cap_guard",
        "beard": False,
        "cape": None,
    },
    "student_jacket": {
        "outfit": "zip_jacket",
        "skin": (248, 214, 182),
        "torso_color": (44, 118, 224),
        "pants_color": (34, 52, 86),
        "hair_color": (26, 26, 30),
        "hair_style": "blocky_fringe",
        "accessory": "none",
        "beard": False,
        "cape": None,
    },
    "knight_armor": {
        "outfit": "zip_jacket",
        "skin": (244, 208, 178),
        "torso_color": (148, 158, 172),
        "pants_color": (82, 90, 104),
        "hair_color": (56, 40, 28),
        "hair_style": "blocky_fringe",
        "accessory": "crown_royal",
        "beard": False,
        "cape": (176, 34, 42),
    },
    "villager": {
        "outfit": "hoodie",
        "skin": (246, 210, 178),
        "torso_color": (228, 192, 52),
        "pants_color": (54, 78, 128),
        "hair_color": (88, 54, 32),
        "hair_style": "blocky_fringe",
        "accessory": "none",
        "beard": False,
        "cape": None,
    },
    "elder_glasses": {
        "outfit": "zip_jacket",
        "skin": (248, 210, 180),
        "torso_color": (124, 86, 56),
        "pants_color": (42, 44, 52),
        "hair_color": (224, 226, 232),
        "hair_style": "side_tufts",
        "accessory": "glasses_round",
        "beard": True,
        "cape": None,
    },
    "tall_creature": {
        "outfit": "hoodie",
        "skin": (54, 62, 50),
        "torso_color": (46, 54, 42),
        "pants_color": (36, 42, 34),
        "hair_color": (42, 48, 38),
        "hair_style": "bald",
        "accessory": "none",
        "beard": False,
        "cape": None,
        "tall_factor": 1.45,
    },
}

VOXEL_VISEMES = ("sil", "A", "E", "I", "O", "U", "MBP", "FV", "L", "SZ", "TD", "KG", "WQ")
VOXEL_EXPRESSIONS = ("neutral", "happy", "smug", "angry", "sad", "shocked", "fearful", "thinking", "excited", "stern", "worried")


def _rgb(val: Any, default: tuple[int, int, int]) -> tuple[int, int, int]:
    if val is None:
        return default
    if isinstance(val, str):
        s = val.strip().lstrip("#")
        if len(s) == 6:
            return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
        return default
    if isinstance(val, (list, tuple)) and len(val) >= 3:
        if all(isinstance(v, float) and v <= 1.0 for v in val[:3]):
            return (int(val[0] * 255), int(val[1] * 255), int(val[2] * 255))
        return (int(val[0]), int(val[1]), int(val[2]))
    return default


def _darken(c: tuple[int, int, int], f: float = 0.78) -> tuple[int, int, int]:
    return (max(0, int(c[0] * f)), max(0, int(c[1] * f)), max(0, int(c[2] * f)))


def _lighten(c: tuple[int, int, int], f: float = 1.18) -> tuple[int, int, int]:
    return (min(255, int(c[0] * f)), min(255, int(c[1] * f)), min(255, int(c[2] * f)))


# ---------------------------------------------------------------------------
# 2. Procedural 2D Decal Textures (Face + 13 Visemes, Hoodie, Zip Jacket, Stitched Pants)
# ---------------------------------------------------------------------------
def paint_voxel_face_tex(
    skin: tuple[int, int, int],
    *,
    expression: str = "happy",
    viseme: str = "sil",
    blink: bool = False,
    look_x: float = 0.0,
    look_y: float = 0.0,
    beard: bool = False,
    hair_color: tuple[int, int, int] = (218, 222, 228),
    sweat_drop: bool = False,
    tear_drop: bool = False,
    glasses: bool = False,
    size: int = 256,
) -> Image.Image:
    """Paint a crisp 256x256 2D voxel-character face decal with 13-viseme lip sync & rosy cheeks."""
    img = Image.new("RGBA", (size, size), (*skin, 255))
    d = ImageDraw.Draw(img, "RGBA")
    s = float(size)
    ink = (22, 20, 24, 255)
    blush = (242, 134, 134, 155)

    gx = max(-1.0, min(1.0, look_x)) * s * 0.03
    gy = max(-1.0, min(1.0, look_y)) * s * 0.025
    ey = s * 0.48 + gy
    ex_l = s * 0.36 + gx
    ex_r = s * 0.64 + gx
    er = s * 0.048

    # Eyes
    for ex in (ex_l, ex_r):
        if blink:
            d.line([(ex - er * 1.1, ey), (ex + er * 1.1, ey)], fill=ink, width=max(4, int(s * 0.022)))
        elif expression in ("smug", "stern"):
            # Half-lidded cool/royal eyes (matching reference images 1 & 3!)
            d.chord([ex - er * 1.2, ey - er * 0.6, ex + er * 1.2, ey + er * 1.0], 0, 180, fill=ink)
            d.line([(ex - er * 1.3, ey + er * 0.1), (ex + er * 1.3, ey + er * 0.1)], fill=ink, width=max(3, int(s * 0.018)))
        elif expression == "shocked":
            wr = er * 1.45
            d.ellipse([ex - wr, ey - wr * 1.1, ex + wr, ey + wr * 1.1], fill=(255, 255, 255, 255), outline=ink, width=max(3, int(s * 0.016)))
            pr = er * 0.55
            d.ellipse([ex - pr, ey - pr, ex + pr, ey + pr], fill=ink)
        else:
            # Cute oval black eyes with crisp white sparkle
            d.ellipse([ex - er * 0.85, ey - er * 1.12, ex + er * 0.85, ey + er * 1.12], fill=ink)
            sr = er * 0.32
            d.ellipse([ex - er * 0.28 - sr, ey - er * 0.42 - sr, ex - er * 0.28 + sr, ey - er * 0.42 + sr], fill=(255, 255, 255, 245))

    # Expressive Eyebrows
    by = ey - s * 0.11
    bw = s * 0.068
    bth = max(5, int(s * 0.026))
    if expression == "angry":
        d.line([(ex_l - bw, by - s * 0.025), (ex_l + bw * 0.9, by + s * 0.035)], fill=ink, width=bth)
        d.line([(ex_r - bw * 0.9, by + s * 0.035), (ex_r + bw, by - s * 0.025)], fill=ink, width=bth)
    elif expression in ("sad", "fearful"):
        d.line([(ex_l - bw, by + s * 0.028), (ex_l + bw * 0.9, by - s * 0.025)], fill=ink, width=bth)
        d.line([(ex_r - bw * 0.9, by - s * 0.025), (ex_r + bw, by + s * 0.028)], fill=ink, width=bth)
    elif expression in ("smug", "thinking"):
        d.line([(ex_l - bw, by + s * 0.01), (ex_l + bw, by)], fill=ink, width=bth)
        d.line([(ex_r - bw, by - s * 0.018), (ex_r + bw, by - s * 0.032)], fill=ink, width=bth)
    elif expression in ("shocked", "excited"):
        d.arc([ex_l - bw, by - s * 0.06, ex_l + bw, by + s * 0.02], 195, 345, fill=ink, width=bth)
        d.arc([ex_r - bw, by - s * 0.06, ex_r + bw, by + s * 0.02], 195, 345, fill=ink, width=bth)
    else:
        d.line([(ex_l - bw * 0.85, by), (ex_l + bw * 0.85, by)], fill=ink, width=bth)
        d.line([(ex_r - bw * 0.85, by), (ex_r + bw * 0.85, by)], fill=ink, width=bth)

    # Signature Rosy Pink Oval Cheeks (matching all 3 reference screenshots!)
    for cx in (s * 0.25, s * 0.75):
        cy = ey + s * 0.115
        d.ellipse([cx - s * 0.062, cy - s * 0.032, cx + s * 0.062, cy + s * 0.032], fill=blush)

    # Mouth (13-Viseme Lip Sync + Expressions)
    mx = s * 0.50 + gx * 0.4
    my = s * 0.67 + gy * 0.3
    mw = s * 0.082
    mth = max(4, int(s * 0.022))
    mouth_dark = (58, 22, 28, 255)
    tongue = (224, 92, 108, 255)
    teeth = (250, 250, 252, 255)

    v = viseme if viseme in VOXEL_VISEMES else "sil"
    if v != "sil":
        if v == "A":
            d.ellipse([mx - mw * 1.15, my - mw * 0.65, mx + mw * 1.15, my + mw * 1.05], fill=mouth_dark, outline=ink, width=mth)
            d.chord([mx - mw * 0.75, my + mw * 0.15, mx + mw * 0.75, my + mw * 0.95], 0, 180, fill=tongue)
        elif v in ("O", "U", "WQ"):
            rx = mw * (0.78 if v == "O" else 0.54)
            ry = mw * (0.90 if v == "O" else 0.62)
            d.ellipse([mx - rx, my - ry * 0.7, mx + rx, my + ry], fill=mouth_dark, outline=ink, width=mth)
        elif v in ("E", "I"):
            d.rounded_rectangle([mx - mw * 1.25, my - mw * 0.38, mx + mw * 1.25, my + mw * 0.48], radius=8, fill=teeth, outline=ink, width=mth)
        elif v == "MBP":
            d.line([(mx - mw * 0.95, my), (mx + mw * 0.95, my)], fill=ink, width=mth + 2)
        elif v == "FV":
            d.rectangle([mx - mw * 0.9, my - mw * 0.28, mx + mw * 0.9, my + mw * 0.12], fill=teeth, outline=ink, width=max(2, mth - 1))
            d.arc([mx - mw * 0.9, my - mw * 0.12, mx + mw * 0.9, my + mw * 0.55], 0, 180, fill=ink, width=mth)
        else:  # L, SZ, TD, KG
            d.rounded_rectangle([mx - mw * 0.95, my - mw * 0.30, mx + mw * 0.95, my + mw * 0.45], radius=6, fill=mouth_dark, outline=ink, width=mth)
            d.line([(mx - mw * 0.7, my - mw * 0.10), (mx + mw * 0.7, my - mw * 0.10)], fill=teeth, width=max(2, mth - 1))
    else:
        if expression in ("happy", "excited", "smug"):
            d.arc([mx - mw * 0.95, my - mw * 0.70, mx + mw * 0.95, my + mw * 0.48], 15, 165, fill=ink, width=mth)
        elif expression in ("angry", "sad", "fearful"):
            d.arc([mx - mw * 0.80, my - mw * 0.10, mx + mw * 0.80, my + mw * 0.85], 195, 345, fill=ink, width=mth)
        elif expression == "worried":
            # Squiggly wavy worried mouth
            pts = [
                (mx - mw * 0.9, my + 4),
                (mx - mw * 0.45, my - 5),
                (mx, my + 5),
                (mx + mw * 0.45, my - 5),
                (mx + mw * 0.9, my + 4),
            ]
            d.line(pts, fill=ink, width=mth, joint="curve")
        elif expression == "shocked":
            d.ellipse([mx - mw * 0.55, my - mw * 0.55, mx + mw * 0.55, my + mw * 0.65], fill=mouth_dark, outline=ink, width=mth)
        else:
            d.line([(mx - mw * 0.65, my), (mx + mw * 0.65, my)], fill=ink, width=mth)

    # Optional white blocky mustache above beard (King / Elder preset)
    if beard:
        d.rounded_rectangle([s * 0.30, s * 0.60, s * 0.70, s * 0.70], radius=6, fill=(*hair_color, 255), outline=(*_darken(hair_color, 0.82), 255), width=2)

    # Optional round dark-rimmed glasses decal
    if glasses:
        gr = s * 0.105
        d.ellipse([ex_l - gr, ey - gr, ex_l + gr, ey + gr], outline=(28, 28, 34, 255), width=max(5, int(s * 0.024)))
        d.ellipse([ex_r - gr, ey - gr, ex_r + gr, ey + gr], outline=(28, 28, 34, 255), width=max(5, int(s * 0.024)))
        d.line([(ex_l + gr, ey), (ex_r - gr, ey)], fill=(28, 28, 34, 255), width=max(4, int(s * 0.02)))

    # Optional 2D cartoon sweat drop (temple) & tear drop (under eye)
    if sweat_drop:
        sx, sy, sr = s * 0.82, s * 0.30, s * 0.042
        d.polygon([(sx, sy - sr * 1.5), (sx - sr, sy + sr * 0.3), (sx, sy + sr * 1.1), (sx + sr, sy + sr * 0.3)], fill=(92, 198, 255, 245), outline=(28, 64, 118, 255), width=3)
    if tear_drop:
        tx, ty, tr = ex_r + s * 0.04, ey + s * 0.10, s * 0.032
        d.ellipse([tx - tr * 0.7, ty - tr, tx + tr * 0.7, ty + tr], fill=(168, 224, 255, 240), outline=(92, 148, 204, 230), width=2)

    return img.transpose(Image.Transpose.FLIP_TOP_BOTTOM)


def paint_voxel_torso_tex(
    torso_color: tuple[int, int, int],
    outfit: str = "hoodie",
    size: int = 256,
) -> Image.Image:
    """Paint crisp hoodie drawstrings/pocket OR stitched zip-jacket OR royal coat texture."""
    img = Image.new("RGBA", (size, size), (*torso_color, 255))
    d = ImageDraw.Draw(img, "RGBA")
    s = float(size)
    stitch = (232, 236, 244, 210)
    dark = (*_darken(torso_color, 0.72), 255)
    light = (*_lighten(torso_color, 1.15), 255)

    # Subtle top/bottom hem border
    d.rectangle([0, int(s * 0.94), size, size], fill=dark)

    if outfit == "hoodie":
        # Crisp white vertical hoodie drawstrings (Image 2!)
        for dx in (0.40, 0.60):
            x = int(s * dx)
            d.line([(x, int(s * 0.06)), (x, int(s * 0.42))], fill=(246, 248, 252, 255), width=max(4, int(s * 0.024)))
            d.ellipse([x - 4, int(s * 0.41), x + 4, int(s * 0.44)], fill=(220, 226, 234, 255))
        # Trapezoid kangaroo front pocket with crisp highlight border
        pkt = [(s * 0.28, s * 0.60), (s * 0.72, s * 0.60), (s * 0.80, s * 0.94), (s * 0.20, s * 0.94)]
        d.polygon(pkt, fill=(*_darken(torso_color, 0.90), 255), outline=light, width=3)
    elif outfit in ("zip_jacket", "royal_coat"):
        # White V-neck collar at top center (Images 1 & 3!)
        v_col = (244, 246, 250, 255) if outfit == "zip_jacket" else (112, 42, 138, 255)
        d.polygon([(s * 0.36, 0), (s * 0.64, 0), (s * 0.50, s * 0.20)], fill=v_col)
        # Dotted center zipper stitch line
        cx = int(s * 0.50)
        for y in range(int(s * 0.20), int(s * 0.94), int(s * 0.045)):
            d.line([(cx, y), (cx, y + int(s * 0.022))], fill=stitch, width=max(3, int(s * 0.016)))
        # Horizontal dotted pocket stitch lines
        for px0, px1 in ((0.16, 0.40), (0.60, 0.84)):
            for x in range(int(s * px0), int(s * px1), int(s * 0.045)):
                d.line([(x, int(s * 0.62)), (x + int(s * 0.022), int(s * 0.62))], fill=stitch, width=max(2, int(s * 0.014)))

    return img.transpose(Image.Transpose.FLIP_TOP_BOTTOM)


def paint_voxel_pants_tex(
    pants_color: tuple[int, int, int],
    size: int = 256,
) -> Image.Image:
    """Paint stitched denim/trouser leg texture with gold-tan dotted vertical seam & dark shoe sole."""
    img = Image.new("RGBA", (size, size), (*pants_color, 255))
    d = ImageDraw.Draw(img, "RGBA")
    s = float(size)
    stitch = (206, 174, 118, 220)
    # Vertical dotted stitch line
    sx = int(s * 0.78)
    for y in range(int(s * 0.06), int(s * 0.84), int(s * 0.055)):
        d.line([(sx, y), (sx, y + int(s * 0.028))], fill=stitch, width=max(3, int(s * 0.018)))
    # Bottom cuff & dark shoe sole (Images 1, 2 & 3!)
    d.rectangle([0, int(s * 0.84), size, int(s * 0.89)], fill=(*_darken(pants_color, 0.65), 255))
    d.rectangle([0, int(s * 0.89), size, size], fill=(28, 28, 32, 255))
    return img.transpose(Image.Transpose.FLIP_TOP_BOTTOM)


# ---------------------------------------------------------------------------
# 3. 56 Articulated 3D Joint Animations (5 Categories)
# Each action returns joint rotations (radians) & root offset:
#   pelvis_y, pelvis_pitch, pelvis_yaw, pelvis_roll,
#   torso_pitch, torso_yaw, torso_roll,
#   head_pitch, head_yaw, head_roll,
#   l_arm_pitch, l_arm_roll, r_arm_pitch, r_arm_roll,
#   l_leg_pitch, l_leg_roll, r_leg_pitch, r_leg_roll
# ---------------------------------------------------------------------------
VOXEL_ACTION_CATEGORIES: dict[str, tuple[str, ...]] = {
    "locomotion": (
        "idle", "walk", "walk_proud", "walk_sneak", "run", "sprint",
        "jump", "jump_joy", "land_crouch", "side_step_l", "side_step_r",
        "turn_left", "turn_right", "stumble",
    ),
    "celebration_summon": (
        "arms_raise_summon", "celebrate_bounce", "victory_fist", "clap",
        "cheer_wave", "spin_celebrate", "bow_royal", "salute",
        "hero_pose", "power_charge",
    ),
    "social_dialogue": (
        "talk_casual", "talk_excited", "talk_stern", "listen_nod",
        "listen_tilt", "wave_one_hand", "wave_both", "point_forward",
        "point_up", "point_accuse", "shrug", "beckon",
    ),
    "emotional_acting": (
        "angry_stomp", "angry_cross_arms", "shock_lean_back", "fear_tremble",
        "sad_slump", "cry_cover_face", "laugh_bounce", "smug_lean",
        "think_chin", "facepalm",
    ),
    "combat_action": (
        "sword_slash", "shield_block", "punch_combo", "kick_front",
        "dodge_back", "cast_spell", "command_order", "guard_stance",
        "pick_up_item", "carry_heavy",
    ),
}

VOXEL_ACTIONS: tuple[str, ...] = tuple(a for grp in VOXEL_ACTION_CATEGORIES.values() for a in grp)


def evaluate_voxel_joints(action: str, t: float, *, speed: float = 1.0) -> dict[str, float]:
    """Evaluate 18 articulated 3D joint channels for any of the 56 voxel-blocky actions."""
    act = action if action in VOXEL_ACTIONS else "idle"
    w = t * speed
    j: dict[str, float] = {
        "pelvis_y": 0.0,
        "pelvis_pitch": 0.0,
        "pelvis_yaw": 0.0,
        "pelvis_roll": 0.0,
        "torso_pitch": 0.0,
        "torso_yaw": 0.0,
        "torso_roll": 0.0,
        "head_pitch": 0.0,
        "head_yaw": 0.0,
        "head_roll": 0.0,
        "l_arm_pitch": 0.0,
        "l_arm_roll": 0.06,
        "r_arm_pitch": 0.0,
        "r_arm_roll": -0.06,
        "l_leg_pitch": 0.0,
        "l_leg_roll": 0.0,
        "r_leg_pitch": 0.0,
        "r_leg_roll": 0.0,
    }
    b = math.sin(w * 2.6)

    # --- Locomotion (14) ---
    if act == "idle":
        j["pelvis_y"] = b * 0.012
        j["l_arm_roll"] = 0.06 + b * 0.02
        j["r_arm_roll"] = -0.06 - b * 0.02
        j["head_yaw"] = math.sin(w * 1.1) * 0.08
    elif act == "walk":
        p = w * 5.8
        s = math.sin(p)
        j["pelvis_y"] = abs(s) * 0.045
        j["l_leg_pitch"] = s * 0.55
        j["r_leg_pitch"] = -s * 0.55
        j["l_arm_pitch"] = -s * 0.48
        j["r_arm_pitch"] = s * 0.48
        j["torso_yaw"] = s * 0.08
    elif act == "walk_proud":
        p = w * 4.8
        s = math.sin(p)
        j["pelvis_y"] = abs(s) * 0.05
        j["torso_pitch"] = -0.10
        j["head_pitch"] = -0.08
        j["l_leg_pitch"] = s * 0.50
        j["r_leg_pitch"] = -s * 0.50
        j["l_arm_pitch"] = -s * 0.35
        j["r_arm_pitch"] = s * 0.35
        j["l_arm_roll"] = 0.16
        j["r_arm_roll"] = -0.16
    elif act == "walk_sneak":
        p = w * 3.8
        s = math.sin(p)
        j["pelvis_y"] = -0.06 + abs(s) * 0.03
        j["torso_pitch"] = 0.24
        j["head_pitch"] = -0.16
        j["l_leg_pitch"] = s * 0.40
        j["r_leg_pitch"] = -s * 0.40
        j["l_arm_pitch"] = 0.45 - s * 0.20
        j["r_arm_pitch"] = 0.45 + s * 0.20
    elif act == "run":
        p = w * 9.5
        s = math.sin(p)
        j["pelvis_y"] = abs(s) * 0.09
        j["torso_pitch"] = 0.18
        j["l_leg_pitch"] = s * 0.82
        j["r_leg_pitch"] = -s * 0.82
        j["l_arm_pitch"] = -s * 0.88
        j["r_arm_pitch"] = s * 0.88
    elif act == "sprint":
        p = w * 13.0
        s = math.sin(p)
        j["pelvis_y"] = abs(s) * 0.12
        j["torso_pitch"] = 0.30
        j["l_leg_pitch"] = s * 1.05
        j["r_leg_pitch"] = -s * 1.05
        j["l_arm_pitch"] = -s * 1.15
        j["r_arm_pitch"] = s * 1.15
    elif act == "jump":
        u = (w * 1.2) % 1.0
        arc = 4.0 * u * (1.0 - u)
        j["pelvis_y"] = arc * 0.42
        j["l_arm_pitch"] = -arc * 2.2
        j["r_arm_pitch"] = -arc * 2.2
        j["l_leg_pitch"] = arc * 0.35
        j["r_leg_pitch"] = -arc * 0.35
    elif act == "jump_joy":
        u = (w * 1.6) % 1.0
        arc = 4.0 * u * (1.0 - u)
        j["pelvis_y"] = arc * 0.46
        j["l_arm_pitch"] = -2.6
        j["r_arm_pitch"] = -2.6
        j["l_arm_roll"] = 0.35
        j["r_arm_roll"] = -0.35
        j["l_leg_roll"] = arc * 0.32
        j["r_leg_roll"] = -arc * 0.32
    elif act == "land_crouch":
        c = 0.5 + 0.5 * math.sin(w * 3.0)
        j["pelvis_y"] = -0.14 * c
        j["torso_pitch"] = 0.32 * c
        j["l_arm_pitch"] = 0.55 * c
        j["r_arm_pitch"] = 0.55 * c
    elif act == "side_step_l":
        s = math.sin(w * 6.0)
        j["pelvis_roll"] = 0.08 * s
        j["l_leg_roll"] = 0.35 * abs(s)
        j["r_leg_roll"] = -0.15 * abs(s)
    elif act == "side_step_r":
        s = math.sin(w * 6.0)
        j["pelvis_roll"] = -0.08 * s
        j["r_leg_roll"] = -0.35 * abs(s)
        j["l_leg_roll"] = 0.15 * abs(s)
    elif act == "turn_left":
        j["pelvis_yaw"] = min(1.57, (w * 1.4) % 2.0)
        j["head_yaw"] = 0.35
    elif act == "turn_right":
        j["pelvis_yaw"] = -min(1.57, (w * 1.4) % 2.0)
        j["head_yaw"] = -0.35
    elif act == "stumble":
        s = math.sin(w * 11.0)
        j["torso_pitch"] = 0.36 + s * 0.14
        j["torso_roll"] = s * 0.22
        j["l_arm_pitch"] = -1.2 + s * 0.5
        j["r_arm_pitch"] = -0.9 - s * 0.5

    # --- Celebration & Summoning (10) ---
    elif act == "arms_raise_summon":
        # Exact pose from Reference Image 3!
        j["pelvis_y"] = abs(math.sin(w * 3.5)) * 0.04
        j["l_arm_pitch"] = -2.65
        j["r_arm_pitch"] = -2.65
        j["l_arm_roll"] = 0.28 + math.sin(w * 5.0) * 0.06
        j["r_arm_roll"] = -0.28 - math.sin(w * 5.0) * 0.06
        j["head_pitch"] = -0.08
    elif act == "celebrate_bounce":
        s = abs(math.sin(w * 7.0))
        j["pelvis_y"] = s * 0.18
        j["l_arm_pitch"] = -2.5 - s * 0.3
        j["r_arm_pitch"] = -2.5 - s * 0.3
        j["head_roll"] = math.sin(w * 7.0) * 0.14
    elif act == "victory_fist":
        p = 0.5 + 0.5 * math.sin(w * 6.5)
        j["r_arm_pitch"] = -2.1 - p * 0.55
        j["r_arm_roll"] = -0.22
        j["l_arm_pitch"] = 0.25
        j["torso_yaw"] = -0.18
    elif act == "clap":
        c = abs(math.sin(w * 9.0))
        j["l_arm_pitch"] = -1.15
        j["r_arm_pitch"] = -1.15
        j["l_arm_roll"] = -0.32 + c * 0.28
        j["r_arm_roll"] = 0.32 - c * 0.28
    elif act == "cheer_wave":
        s = math.sin(w * 8.0)
        j["l_arm_pitch"] = -2.6
        j["r_arm_pitch"] = -2.6
        j["l_arm_roll"] = 0.25 + s * 0.32
        j["r_arm_roll"] = -0.25 + s * 0.32
    elif act == "spin_celebrate":
        j["pelvis_yaw"] = w * 4.5
        j["pelvis_y"] = abs(math.sin(w * 4.5)) * 0.14
        j["l_arm_roll"] = 1.25
        j["r_arm_roll"] = -1.25
    elif act == "bow_royal":
        c = 0.5 - 0.5 * math.cos(min(math.pi, (w * 1.4) % math.tau))
        j["torso_pitch"] = 0.58 * c
        j["head_pitch"] = 0.24 * c
        j["r_arm_pitch"] = -0.55 * c
        j["r_arm_roll"] = 0.40 * c
    elif act == "salute":
        j["r_arm_pitch"] = -2.35
        j["r_arm_roll"] = 0.22
        j["torso_pitch"] = -0.05
    elif act == "hero_pose":
        j["torso_pitch"] = -0.10
        j["l_arm_roll"] = 0.42
        j["r_arm_roll"] = -0.42
        j["l_leg_roll"] = 0.14
        j["r_leg_roll"] = -0.14
    elif act == "power_charge":
        vib = math.sin(w * 28.0) * 0.03
        j["pelvis_y"] = -0.06 + vib
        j["torso_pitch"] = 0.15
        j["l_arm_pitch"] = -0.75 + vib
        j["r_arm_pitch"] = -0.75 - vib
        j["l_arm_roll"] = 0.45
        j["r_arm_roll"] = -0.45

    # --- Social & Dialogue (12) ---
    elif act == "talk_casual":
        j["r_arm_pitch"] = -0.65 + math.sin(w * 5.2) * 0.28
        j["l_arm_pitch"] = -0.35 + math.cos(w * 4.1) * 0.18
        j["head_yaw"] = math.sin(w * 2.5) * 0.14
        j["head_pitch"] = math.sin(w * 4.8) * 0.06
    elif act == "talk_excited":
        j["r_arm_pitch"] = -1.25 + math.sin(w * 8.0) * 0.45
        j["l_arm_pitch"] = -1.15 + math.cos(w * 7.2) * 0.45
        j["pelvis_y"] = abs(math.sin(w * 7.0)) * 0.05
        j["head_roll"] = math.sin(w * 6.0) * 0.10
    elif act == "talk_stern":
        j["r_arm_pitch"] = -1.10 + math.sin(w * 5.5) * 0.22
        j["torso_pitch"] = 0.08
        j["head_pitch"] = 0.06
    elif act == "listen_nod":
        j["head_pitch"] = abs(math.sin(w * 4.2)) * 0.26
        j["pelvis_y"] = b * 0.01
    elif act == "listen_tilt":
        j["head_roll"] = 0.22 + math.sin(w * 1.8) * 0.06
        j["head_yaw"] = 0.10
    elif act == "wave_one_hand":
        j["r_arm_pitch"] = -2.45
        j["r_arm_roll"] = -0.25 + math.sin(w * 9.0) * 0.34
        j["head_roll"] = 0.08
    elif act == "wave_both":
        s = math.sin(w * 8.5)
        j["l_arm_pitch"] = -2.45
        j["r_arm_pitch"] = -2.45
        j["l_arm_roll"] = 0.25 + s * 0.30
        j["r_arm_roll"] = -0.25 - s * 0.30
    elif act == "point_forward":
        j["r_arm_pitch"] = -1.55
        j["torso_yaw"] = -0.15
        j["head_yaw"] = 0.15
    elif act == "point_up":
        j["r_arm_pitch"] = -2.75
        j["head_pitch"] = -0.24
    elif act == "point_accuse":
        j["r_arm_pitch"] = -1.52 + math.sin(w * 8.0) * 0.08
        j["torso_pitch"] = 0.16
        j["l_arm_roll"] = 0.28
    elif act == "shrug":
        lift = 0.5 + 0.5 * math.sin(w * 3.5)
        j["l_arm_pitch"] = -0.85 * lift
        j["r_arm_pitch"] = -0.85 * lift
        j["l_arm_roll"] = 0.55 * lift
        j["r_arm_roll"] = -0.55 * lift
        j["head_roll"] = 0.16 * lift
    elif act == "beckon":
        j["r_arm_pitch"] = -1.45 + math.sin(w * 7.5) * 0.35
        j["torso_yaw"] = -0.10

    # --- Emotional Acting (10) ---
    elif act == "angry_stomp":
        s = abs(math.sin(w * 7.5))
        j["r_leg_pitch"] = -s * 0.45
        j["torso_pitch"] = 0.16
        j["l_arm_pitch"] = -0.45
        j["r_arm_pitch"] = -0.45
        j["l_arm_roll"] = 0.25
        j["r_arm_roll"] = -0.25
    elif act == "angry_cross_arms":
        j["l_arm_pitch"] = -0.85
        j["r_arm_pitch"] = -0.85
        j["l_arm_roll"] = -0.42
        j["r_arm_roll"] = 0.42
        j["head_pitch"] = 0.08
    elif act == "shock_lean_back":
        j["torso_pitch"] = -0.26
        j["l_arm_pitch"] = -1.95
        j["r_arm_pitch"] = -1.95
        j["l_arm_roll"] = 0.48
        j["r_arm_roll"] = -0.48
        j["pelvis_y"] = 0.06
    elif act == "fear_tremble":
        sh = math.sin(w * 28.0) * 0.06
        j["torso_yaw"] = sh
        j["head_yaw"] = -sh * 1.4
        j["l_arm_pitch"] = -1.35 + sh
        j["r_arm_pitch"] = -1.35 - sh
        j["l_arm_roll"] = -0.18
        j["r_arm_roll"] = 0.18
    elif act == "sad_slump":
        j["torso_pitch"] = 0.26
        j["head_pitch"] = 0.30
        j["l_arm_pitch"] = 0.15
        j["r_arm_pitch"] = 0.15
    elif act == "cry_cover_face":
        sob = abs(math.sin(w * 6.0))
        j["torso_pitch"] = 0.18 + sob * 0.08
        j["l_arm_pitch"] = -2.05
        j["r_arm_pitch"] = -2.05
        j["l_arm_roll"] = -0.28
        j["r_arm_roll"] = 0.28
    elif act == "laugh_bounce":
        s = abs(math.sin(w * 11.0))
        j["pelvis_y"] = s * 0.07
        j["torso_pitch"] = -0.16 + s * 0.10
        j["head_pitch"] = -0.22 + s * 0.12
        j["l_arm_roll"] = 0.25
        j["r_arm_roll"] = -0.25
    elif act == "smug_lean":
        j["torso_roll"] = -0.12
        j["head_roll"] = 0.12
        j["head_yaw"] = -0.14
        j["r_arm_roll"] = -0.35
    elif act == "think_chin":
        j["r_arm_pitch"] = -1.95
        j["r_arm_roll"] = 0.28
        j["head_pitch"] = 0.10
        j["head_roll"] = -0.12
    elif act == "facepalm":
        j["r_arm_pitch"] = -2.25
        j["r_arm_roll"] = 0.34
        j["head_pitch"] = 0.22

    # --- Combat & Action (10) ---
    elif act == "sword_slash":
        s = math.sin(w * 7.5)
        j["r_arm_pitch"] = -1.4 + s * 1.15
        j["r_arm_roll"] = -0.35 + s * 0.45
        j["torso_yaw"] = -s * 0.45
    elif act == "shield_block":
        j["l_arm_pitch"] = -1.35
        j["l_arm_roll"] = -0.38
        j["torso_yaw"] = 0.28
        j["pelvis_y"] = -0.05
    elif act == "punch_combo":
        s = math.sin(w * 11.0)
        j["r_arm_pitch"] = -1.55 if s >= 0 else -0.45
        j["l_arm_pitch"] = -1.55 if s < 0 else -0.45
        j["torso_yaw"] = -0.32 if s >= 0 else 0.32
    elif act == "kick_front":
        k = max(0.0, math.sin(w * 6.5))
        j["r_leg_pitch"] = -k * 1.35
        j["torso_pitch"] = -k * 0.22
        j["l_arm_roll"] = 0.45 * k
    elif act == "dodge_back":
        d = 0.5 + 0.5 * math.sin(w * 5.0)
        j["torso_pitch"] = -0.32 * d
        j["l_arm_pitch"] = -0.8 * d
        j["r_arm_pitch"] = -0.8 * d
    elif act == "cast_spell":
        s = math.sin(w * 6.0)
        j["l_arm_pitch"] = -1.65 + s * 0.20
        j["r_arm_pitch"] = -1.65 - s * 0.20
        j["l_arm_roll"] = 0.22
        j["r_arm_roll"] = -0.22
        j["pelvis_y"] = 0.05 + abs(s) * 0.04
    elif act == "command_order":
        # Royal King commanding pose (Image 1!)
        j["r_arm_pitch"] = -1.35 + math.sin(w * 3.0) * 0.14
        j["l_arm_roll"] = 0.12
        j["head_yaw"] = 0.12
        j["torso_pitch"] = -0.04
    elif act == "guard_stance":
        # Stern Guard pose (Image 1!)
        j["l_leg_roll"] = 0.08
        j["r_leg_roll"] = -0.08
        j["l_arm_roll"] = 0.12
        j["r_arm_roll"] = -0.12
        j["head_pitch"] = 0.06
    elif act == "pick_up_item":
        c = 0.5 - 0.5 * math.cos((w * 2.5) % math.tau)
        j["pelvis_y"] = -0.12 * c
        j["torso_pitch"] = 0.72 * c
        j["r_arm_pitch"] = -0.45 * c
    elif act == "carry_heavy":
        j["l_arm_pitch"] = -1.25
        j["r_arm_pitch"] = -1.25
        j["torso_pitch"] = -0.12
        j["pelvis_y"] = abs(math.sin(w * 4.5)) * 0.03

    return j


# ---------------------------------------------------------------------------
# 4. 3D Mesh Registration & Articulated Frame Submission for ModernGL Renderer
# ---------------------------------------------------------------------------
def _mat4_t(x: float, y: float, z: float) -> np.ndarray:
    m = np.eye(4, dtype="f4")
    m[0, 3], m[1, 3], m[2, 3] = x, y, z
    return m


def _mat4_rx(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]], dtype="f4")


def _mat4_ry(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]], dtype="f4")


def _mat4_rz(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], dtype="f4")


def _ensure_voxel_meshes(engine: Any) -> None:
    """Register shared articulated voxel-character meshes once on the ModernGL Renderer."""
    if "vx_torso" in engine.meshes:
        return
    engine.register_mesh("vx_torso", box_mesh(0.68, 0.70, 0.38, (0.0, 0.35, 0.0)))
    engine.register_mesh("vx_head", box_mesh(0.50, 0.50, 0.48, (0.0, 0.25, 0.0)))
    # Front face quad slightly in front of head (+Z) so the 2D decal texture renders razor-sharp!
    face_quad = box_mesh(0.49, 0.49, 0.01, (0.0, 0.25, 0.242))
    engine.register_mesh("vx_face_plate", face_quad)
    # Torso front decal plate (+Z)
    engine.register_mesh("vx_torso_plate", box_mesh(0.67, 0.69, 0.01, (0.0, 0.35, 0.193)))
    # Limbs pivoted at top (y = 0 down to y = -length)
    engine.register_mesh("vx_arm_sleeve", box_mesh(0.24, 0.52, 0.26, (0.0, -0.26, 0.0)))
    engine.register_mesh("vx_arm_hand", box_mesh(0.23, 0.16, 0.25, (0.0, -0.59, 0.0)))
    engine.register_mesh("vx_leg", box_mesh(0.32, 0.68, 0.34, (0.0, -0.34, 0.0)))
    # Hair cap + side fringe (blocky layered hair)
    hair_parts = [
        box_mesh(0.54, 0.13, 0.52, (0.0, 0.51, -0.01)),
        box_mesh(0.54, 0.44, 0.12, (0.0, 0.28, -0.22)),
        box_mesh(0.08, 0.22, 0.32, (-0.25, 0.39, -0.04)),
        box_mesh(0.08, 0.22, 0.32, (0.25, 0.39, -0.04)),
    ]
    engine.register_mesh("vx_hair_fringe", merge_meshes(hair_parts))
    # Royal spiky gold crown + blue sapphire gem (Images 1 & 2!)
    crown_parts = [box_mesh(0.54, 0.12, 0.52, (0.0, 0.55, 0.0))]
    for cx in (-0.22, -0.08, 0.08, 0.22):
        for cz in (-0.21, 0.21):
            sp = lathe([(0.055, 0.0), (0.005, 0.18)], segments=6)
            crown_parts.append(transform_mesh(sp, translate=(cx, 0.61, cz)))
    engine.register_mesh("vx_crown", merge_meshes(crown_parts))
    engine.register_mesh("vx_crown_gem", box_mesh(0.09, 0.09, 0.06, (0.0, 0.55, 0.27)))
    # Flat Guard Cap (Image 1!)
    cap_parts = [
        box_mesh(0.53, 0.12, 0.52, (0.0, 0.53, 0.0)),
        box_mesh(0.52, 0.04, 0.24, (0.0, 0.49, 0.30)),
    ]
    engine.register_mesh("vx_cap", merge_meshes(cap_parts))
    # White fur collar & royal beard & purple cape & blocky scarf
    engine.register_mesh("vx_fur_collar", box_mesh(0.78, 0.12, 0.48, (0.0, 0.72, 0.0)))
    engine.register_mesh("vx_scarf", merge_meshes([box_mesh(0.72, 0.13, 0.44, (0.0, 0.70, 0.0)), box_mesh(0.16, 0.38, 0.08, (0.20, 0.50, 0.22))]))
    engine.register_mesh("vx_beard", box_mesh(0.46, 0.16, 0.14, (0.0, 0.04, 0.24)))
    engine.register_mesh("vx_cape", box_mesh(0.66, 1.10, 0.06, (0.0, 0.20, -0.23)))


def build_voxel_actor_objects(
    engine: Any,
    spec: dict[str, Any],
    t: float,
    *,
    viseme: str = "sil",
    mask_id: int = 1,
) -> list[dict[str, Any]]:
    """Build articulated 3D ModernGL render objects for a voxel-blocky character at timestamp ``t``."""
    _ensure_voxel_meshes(engine)

    preset_name = str(spec.get("preset", "hero_hoodie")).lower()
    preset = VOXEL_PRESETS.get(preset_name, VOXEL_PRESETS["hero_hoodie"])

    aid = str(spec.get("id", "voxel_0"))
    skin = _rgb(spec.get("skin"), preset["skin"])
    torso_c = _rgb(spec.get("shirt", spec.get("torso_color")), preset["torso_color"])
    pants_c = _rgb(spec.get("pants", spec.get("pants_color")), preset["pants_color"])
    hair_c = _rgb(spec.get("hair_color"), preset["hair_color"])
    outfit = str(spec.get("outfit", preset["outfit"])).lower()
    hair_style = str(spec.get("hair_style", preset["hair_style"])).lower()
    accessory = str(spec.get("accessory", preset["accessory"])).lower()
    beard = bool(spec.get("beard", preset["beard"]))
    cape_c = _rgb(spec.get("cape"), preset["cape"]) if (spec.get("cape") or preset["cape"]) else None

    action = str(spec.get("action", "idle")).lower()
    expression = str(spec.get("expression", "happy")).lower()
    speed = float(spec.get("speed", 1.0))
    speaking = bool(spec.get("speaking", False))
    if viseme == "sil" and speaking:
        vseq = ("A", "E", "O", "MBP", "I", "U", "FV", "A", "SZ", "sil")
        viseme = vseq[int(t * 9.0) % len(vseq)]

    blink = ((t * 0.29 + hash(aid) % 10 * 0.11) % 1.0) > 0.955
    look_x = float(spec.get("look_x", 0.0))
    look_y = float(spec.get("look_y", 0.0))

    # Paint & register dynamic face decal + cached torso/pants decals
    face_tex_name = f"vx_face_{aid}"
    face_img = paint_voxel_face_tex(
        skin,
        expression=expression,
        viseme=viseme,
        blink=blink,
        look_x=look_x,
        look_y=look_y,
        beard=beard,
        hair_color=hair_c,
        sweat_drop=bool(spec.get("sweat_drop", False)),
        tear_drop=bool(spec.get("tear_drop", False)),
        glasses=(accessory == "glasses_round" or bool(spec.get("glasses", False))),
    )
    engine.register_texture_pil(face_tex_name, face_img)

    torso_tex_name = f"vx_torso_{aid}_{outfit}"
    if torso_tex_name not in engine.textures:
        engine.register_texture_pil(torso_tex_name, paint_voxel_torso_tex(torso_c, outfit=outfit))

    pants_tex_name = f"vx_pants_{aid}"
    if pants_tex_name not in engine.textures:
        engine.register_texture_pil(pants_tex_name, paint_voxel_pants_tex(pants_c))

    j = evaluate_voxel_joints(action, t, speed=speed)

    pos = spec.get("pos", [0.0, 0.0, 0.0])
    yaw_deg = float(spec.get("yaw", 0.0))
    scale = float(spec.get("scale", 1.0))
    sc_m = np.diag([scale, scale, scale, 1.0]).astype("f4")

    # Root pelvis sits at y = 0.68 (top of legs) + pelvis_y
    root = (
        _mat4_t(float(pos[0]), float(pos[1]) + (0.68 + j["pelvis_y"]) * scale, float(pos[2]))
        @ _mat4_ry(math.radians(yaw_deg) + j["pelvis_yaw"])
        @ _mat4_rx(j["pelvis_pitch"])
        @ _mat4_rz(j["pelvis_roll"])
        @ sc_m
    )

    torso_m = root @ _mat4_ry(j["torso_yaw"]) @ _mat4_rx(j["torso_pitch"]) @ _mat4_rz(j["torso_roll"])
    head_m = torso_m @ _mat4_t(0.0, 0.72, 0.0) @ _mat4_ry(j["head_yaw"]) @ _mat4_rx(j["head_pitch"]) @ _mat4_rz(j["head_roll"])

    l_arm_m = torso_m @ _mat4_t(-0.47, 0.66, 0.0) @ _mat4_rx(j["l_arm_pitch"]) @ _mat4_rz(j["l_arm_roll"])
    r_arm_m = torso_m @ _mat4_t(0.47, 0.66, 0.0) @ _mat4_rx(j["r_arm_pitch"]) @ _mat4_rz(j["r_arm_roll"])
    l_leg_m = root @ _mat4_t(-0.17, 0.0, 0.0) @ _mat4_rx(j["l_leg_pitch"]) @ _mat4_rz(j["l_leg_roll"])
    r_leg_m = root @ _mat4_t(0.17, 0.0, 0.0) @ _mat4_rx(j["r_leg_pitch"]) @ _mat4_rz(j["r_leg_roll"])

    def _f3(c: tuple[int, int, int]) -> tuple[float, float, float]:
        return (c[0] / 255.0, c[1] / 255.0, c[2] / 255.0)

    def _obj(mesh: str, model: np.ndarray, color: tuple[float, float, float], *, texture: str | None = None, rough: float = 0.58, metal: float = 0.0) -> dict[str, Any]:
        d_obj: dict[str, Any] = {
            "mesh": mesh,
            "model": np.asarray(model, dtype="f4"),
            "color": color,
            "roughness": rough,
            "metallic": metal,
            "mask": mask_id,
        }
        if texture:
            d_obj["texture"] = texture
        return d_obj

    objs: list[dict[str, Any]] = [
        _obj("vx_torso", torso_m, _f3(torso_c)),
        _obj("vx_torso_plate", torso_m, (1.0, 1.0, 1.0), texture=torso_tex_name),
        _obj("vx_head", head_m, _f3(skin)),
        _obj("vx_face_plate", head_m, (1.0, 1.0, 1.0), texture=face_tex_name),
        _obj("vx_arm_sleeve", l_arm_m, _f3(torso_c)),
        _obj("vx_arm_hand", l_arm_m, _f3(skin)),
        _obj("vx_arm_sleeve", r_arm_m, _f3(torso_c)),
        _obj("vx_arm_hand", r_arm_m, _f3(skin)),
        _obj("vx_leg", l_leg_m, (1.0, 1.0, 1.0), texture=pants_tex_name),
        _obj("vx_leg", r_leg_m, (1.0, 1.0, 1.0), texture=pants_tex_name),
    ]

    if hair_style in ("blocky_fringe", "royal_trim"):
        objs.append(_obj("vx_hair_fringe", head_m, _f3(hair_c), rough=0.65))
    if accessory == "crown_royal":
        objs.append(_obj("vx_crown", head_m, (0.95, 0.76, 0.16), rough=0.26, metal=0.72))
        objs.append(_obj("vx_crown_gem", head_m, (0.14, 0.42, 0.96), rough=0.18, metal=0.25))
    elif accessory == "cap_guard":
        objs.append(_obj("vx_cap", head_m, (0.58, 0.60, 0.64), rough=0.55))
    if beard:
        objs.append(_obj("vx_beard", head_m, _f3(hair_c), rough=0.72))
        objs.append(_obj("vx_fur_collar", torso_m, (0.92, 0.92, 0.94), rough=0.78))
    if spec.get("scarf"):
        sc_c = _rgb(spec["scarf"], (234, 179, 8))
        objs.append(_obj("vx_scarf", torso_m, _f3(sc_c), rough=0.72))
    if cape_c is not None:
        cape_sway = math.sin(t * 2.8) * 0.08 + abs(j["l_leg_pitch"]) * 0.18
        objs.append(_obj("vx_cape", torso_m @ _mat4_rx(cape_sway), _f3(cape_c), rough=0.68))

    return objs
