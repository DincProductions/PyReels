"""
Antigravity 2050 Articulated Character, Armed Guard, Robocop & Banking Drone Rigs (rig_v7.py)
Every character uses the full 22-DOF skeletal hierarchy from anim_v7.py with exact hand sockets
so weapons, tools (RTRMAX red hammer), and props lock seamlessly to animated wrists!
"""
import math
from math import pi, sin, cos
from . import models3d as m
from . import assets003 as a
from . import anim_v7 as anim


def _part(out, parent, xyz, scale, col, rot=(0, 0, 0), mesh="rbox", rough=0.52, metal=0.0, glow=0.0, tex=None, surface=0, alpha=1.0):
    obj = m.item(mesh, parent @ m.mat4_trs(xyz, rot, scale), col, rough, metal, glow, texture=tex)
    if surface:
        obj["surface"] = surface
    if alpha < 0.99:
        obj["alpha"] = alpha
        obj["no_shadow"] = True
    out.append(obj)


# ---------------------------------------------------------------------------
# 1. FULL 22-DOF ARTICULATED HUMAN RIG (Josh, Inmates & Extras!)
# ---------------------------------------------------------------------------
def build_human_v7(pos=(0, 0, 0), yaw=0.0, pose=None, outfit="inmate_blue",
                   face_tex="face_mc_determined", muscle=0.0, scale=1.0,
                   with_hammer=False, return_hands=False):
    p = anim.make_pose(**(pose or {}))
    out = []

    # Color & outfit palette
    if outfit == "josh":
        skin = (0.94, 0.78, 0.64)
        hair = (0.38, 0.22, 0.12)
        shirt = (0.14, 0.62, 0.66)  # Signature Josh teal hoodie!
        hood_trim = (0.09, 0.46, 0.50)
        pants = (0.12, 0.14, 0.17)
        shoe = (0.84, 0.16, 0.18)
        is_hoodie = True
    elif outfit == "inmate_blue":
        skin = (0.90, 0.74, 0.59)
        hair = (0.20, 0.15, 0.12)
        shirt = (0.36, 0.52, 0.68)  # 2050 slate-blue inmate tech-suit
        hood_trim = (0.22, 0.34, 0.46)
        pants = (0.18, 0.23, 0.30)
        shoe = (0.22, 0.24, 0.28)
        is_hoodie = False
    elif outfit == "inmate_white":
        skin = (0.58, 0.40, 0.28)
        hair = (0.10, 0.09, 0.09)
        shirt = (0.82, 0.84, 0.86)
        hood_trim = (0.66, 0.68, 0.72)
        pants = (0.18, 0.22, 0.30)
        shoe = (0.78, 0.80, 0.84)
        is_hoodie = False
    elif outfit == "inmate_orange":
        skin = (0.86, 0.68, 0.52)
        hair = (0.44, 0.26, 0.14)
        shirt = (0.88, 0.38, 0.10)  # High-security sector orange!
        hood_trim = (0.64, 0.26, 0.08)
        pants = (0.76, 0.32, 0.10)
        shoe = (0.16, 0.18, 0.22)
        is_hoodie = False
    else:  # inmate_grey (2050 Vector minimal monochrome!)
        skin = (0.92, 0.76, 0.62)
        hair = (0.28, 0.20, 0.14)
        shirt = (0.30, 0.34, 0.40)
        hood_trim = (0.18, 0.22, 0.28)
        pants = (0.16, 0.18, 0.22)
        shoe = (0.24, 0.26, 0.30)
        is_hoodie = False

    # Proportions
    mm = max(0.0, min(0.8, muscle))
    tw = 0.66 + mm * 0.28
    th = 0.82 + mm * 0.08
    td = 0.35 + mm * 0.12
    aw = 0.21 + mm * 0.10
    al = 0.38
    lw = 0.26 + mm * 0.06
    ll = 0.42
    hip_h = ll * 2.0 + 0.14

    root = (
        m.mat4_translate(*pos)
        @ m.mat4_rot_y(yaw)
        @ m.mat4_scale(scale, scale, scale)
        @ m.mat4_translate(p["hip_x"], hip_h + p["hip_y"], p["hip_z"])
    )
    pelvis = root @ m.mat4_rot_y(p["pelvis_yaw"]) @ m.mat4_rot_z(p["pelvis_roll"]) @ m.mat4_rot_x(p["pelvis_pitch"])

    # Pelvis / waist block
    _part(out, pelvis, (0, -0.02, 0), (tw * 0.96, 0.24, td * 0.96), pants, rough=0.64)
    # 2050 Inmate ID glowing wristband / waist beacon strip
    if outfit != "josh":
        _part(out, pelvis, (0, 0.06, td * 0.49), (tw * 0.36, 0.045, 0.03), (0.95, 0.38, 0.12), glow=0.9)

    # Articulated Spine + Breathing Ribcage!
    br = p["breath"]
    spine = (
        pelvis
        @ m.mat4_translate(0, 0.10, 0)
        @ m.mat4_rot_y(p["spine_yaw"])
        @ m.mat4_rot_z(p["spine_roll"])
        @ m.mat4_rot_x(p["spine_pitch"])
    )
    torso = spine @ m.mat4_translate(0, th * 0.44, 0)
    _part(out, torso, (0, 0, 0), (tw * (1.0 + 0.022 * br), th, td * (1.0 + 0.038 * br)), shirt, rough=0.58)
    if is_hoodie:
        # Sculpted hoodie collar, pocket, drawstrings & back hood
        _part(out, torso, (0, th * 0.44, -0.04), (tw * 0.80, 0.18, td * 0.92), hood_trim, rough=0.60)
        _part(out, torso, (0, th * 0.34, -td * 0.48), (tw * 0.56, 0.28, 0.16), hood_trim, rough=0.60)
        _part(out, torso, (0, -th * 0.22, td * 0.50), (tw * 0.68, 0.26, 0.07), hood_trim, rough=0.58)
        for sx in (-0.11, 0.11):
            _part(out, torso, (sx, th * 0.22, td * 0.52), (0.03, 0.26, 0.03), (0.92, 0.94, 0.96), mesh="cyl")
    else:
        # 2050 minimalist prison jumpsuit chest seam & ID barcode patch
        _part(out, torso, (0, th * 0.46, 0), (tw * 0.72, 0.10, td * 0.86), hood_trim, rough=0.62)
        _part(out, torso, (tw * 0.24, th * 0.18, td * 0.50), (0.18, 0.09, 0.02), (0.92, 0.94, 0.96), rough=0.35)

    # Articulated Neck + Authentic Rounded Hero Head ("head_round") + Sculpted Hair!
    neck = spine @ m.mat4_translate(0, th + 0.04, 0)
    _part(out, neck, (0, 0.02, 0), (0.20, 0.16, 0.20), skin, mesh="cyl", rough=0.50)
    head = (
        neck
        @ m.mat4_translate(0, 0.34, 0)
        @ m.mat4_rot_y(p["head_yaw"])
        @ m.mat4_rot_x(p["head_pitch"])
        @ m.mat4_rot_z(p["head_roll"])
    )
    _part(out, head, (0, 0, 0), (0.665, 0.665, 0.625), (1.0, 1.0, 1.0), mesh="head_round", rough=0.46, tex=face_tex)
    if outfit == "josh":
        # Josh's EXACT signature 3-tone sculpted spiky anime/Roblox hero hair (hair0, hair1, hair2)!
        _part(out, head, (0, 0.104, -0.22), (0.657, 0.45, 0.265), (0.284, 0.135, 0.082), rough=0.56)
        for n_h, hcol in enumerate([(0.404, 0.202, 0.123), (0.477, 0.243, 0.149), (0.520, 0.278, 0.172)]):
            out.append(m.item("hair" + str(n_h), head, hcol, 0.56))
    else:
        _part(out, head, (0, 0.29, -0.02), (0.66, 0.20, 0.64), hair, rough=0.56)
        _part(out, head, (0, 0.12, -0.28), (0.64, 0.36, 0.14), hair, rough=0.56)
        for j_h in range(4):
            _part(out, head, (-0.247 + j_h * 0.151, 0.312, 0.116), (0.24, 0.20, 0.438), hair, rot=(-0.315, 0, 0.33), rough=0.56)

    # Articulated Shoulders -> Upper Arms -> Elbows -> Forearms -> Wrists/Hands!
    hand_mats = {}
    sh_x = tw * 0.5 + aw * 0.50
    sh_y = th * 0.80 + 0.015 * br
    for side, key in ((-1, "l"), (1, "r")):
        sh = (
            spine
            @ m.mat4_translate(side * sh_x, sh_y, 0)
            @ m.mat4_rot_z(p[key + "_sh_z"])
            @ m.mat4_rot_y(p[key + "_sh_y"])
            @ m.mat4_rot_x(p[key + "_sh_x"])
        )
        _part(out, sh, (0, 0.0, 0), (aw * 1.06, aw * 1.06, aw * 1.06), shirt, mesh="sphere", rough=0.56)
        _part(out, sh, (0, -al * 0.5, 0), (aw, al * 1.15, aw * 1.06), shirt, rough=0.56)
        el = sh @ m.mat4_translate(0, -al, 0) @ m.mat4_rot_x(-p[key + "_elbow"])
        _part(out, el, (0, 0, 0), (aw * 0.94, aw * 0.94, aw * 0.96), shirt, mesh="sphere", rough=0.56)
        _part(out, el, (0, -al * 0.45, 0), (aw * 0.92, al * 0.95, aw * 0.96), shirt, rough=0.56)
        _part(out, el, (0, -al * 0.84, 0), (aw * 0.95, 0.075, aw * 1.00), hood_trim, rough=0.60)
        hand_m = el @ m.mat4_translate(0, -al * 1.02, 0)
        _part(out, hand_m, (0, -0.02, 0), (aw * 0.84, 0.19, aw * 0.88), skin, rough=0.48)
        hand_mats[key] = hand_m

    # Articulated Legs -> Thighs -> Knees -> Shins -> Ankles -> Detailed Shoes!
    for side, key in ((-1, "l"), (1, "r")):
        hip = pelvis @ m.mat4_translate(side * tw * 0.26, -0.04, 0) @ m.mat4_rot_z(p[key + "_hip_z"]) @ m.mat4_rot_x(p[key + "_hip_x"])
        _part(out, hip, (0, -ll * 0.5, 0), (lw, ll * 1.16, lw * 1.08), pants, rough=0.64)
        knee = hip @ m.mat4_translate(0, -ll, 0) @ m.mat4_rot_x(p[key + "_knee"])
        _part(out, knee, (0, 0, 0.01), (lw * 0.96, lw * 0.86, lw * 0.98), pants, mesh="sphere", rough=0.64)
        _part(out, knee, (0, -ll * 0.48, 0), (lw * 0.94, ll * 1.04, lw * 1.02), pants, rough=0.64)
        foot = knee @ m.mat4_translate(0, -ll, 0) @ m.mat4_rot_x(p[key + "_ankle"])
        _part(out, foot, (0, -0.10, 0.07), (lw * 1.08, 0.07, lw * 1.48), (0.94, 0.95, 0.96), rough=0.45)  # Sole
        _part(out, foot, (0, -0.01, 0.07), (lw * 1.06, 0.15, lw * 1.44), shoe, rough=0.38)

    if with_hammer:
        out += rtrmax_red_hammer_v7(hand_mats["r"])

    if return_hands:
        return out, hand_mats
    return out


# ---------------------------------------------------------------------------
# 2. EXACT 3D RTRMAX RED-HEADED MACHINIST HAMMER (Locked to hand_mats['r']!)
# ---------------------------------------------------------------------------
def rtrmax_red_hammer_v7(hand_m):
    o = []
    grip = hand_m @ m.mat4_translate(0.0, -0.02, 0.02) @ m.mat4_rot_x(0.72)
    _part(o, grip, (0, 0, 0.16), (0.068, 0.34, 0.088), (0.90, 0.78, 0.60), rot=(pi / 2, 0, 0), mesh="cyl", rough=0.50, surface=17)
    _part(o, grip, (0, 0, 0.42), (0.058, 0.28, 0.076), (0.87, 0.75, 0.57), rot=(pi / 2, 0, 0), mesh="cyl", rough=0.50, surface=17)
    _part(o, grip, (0, 0, 0.22), (0.073, 0.11, 0.092), (0.14, 0.13, 0.12), rot=(pi / 2, 0, 0), mesh="cyl", rough=0.70)
    red_head = (0.88, 0.09, 0.08)
    _part(o, grip, (0, -0.05, 0.56), (0.135, 0.23, 0.155), red_head, rough=0.18, metal=0.72)
    _part(o, grip, (0, 0.15, 0.56), (0.125, 0.19, 0.140), red_head, rot=(0, pi / 2, 0), mesh="wedge", rough=0.18, metal=0.72)
    _part(o, grip, (0, -0.175, 0.56), (0.120, 0.030, 0.135), (0.88, 0.90, 0.95), mesh="box", rough=0.10, metal=0.96)
    return o


# ---------------------------------------------------------------------------
# 3. 2050 ARMED HUMAN SECURITY GUARD (Silahlı İnsan Gardiyan + Pulse Rifle!)
# ---------------------------------------------------------------------------
def build_armed_guard_2050(pos=(0, 0, 0), yaw=0.0, pose=None, visor_mode="cyan", laser_sight=True, scale=1.08):
    p = anim.make_pose(**(pose or {}))
    out = []

    armor_dark = (0.14, 0.16, 0.20)
    armor_mid  = (0.24, 0.28, 0.34)
    undersuit  = (0.10, 0.11, 0.14)
    visor_col  = (0.18, 0.88, 1.0) if visor_mode == "cyan" else (1.0, 0.12, 0.14)

    tw, th, td = 0.72, 0.86, 0.40
    aw, al = 0.23, 0.39
    lw, ll = 0.28, 0.43
    hip_h = ll * 2.0 + 0.14

    root = (
        m.mat4_translate(*pos) @ m.mat4_rot_y(yaw) @ m.mat4_scale(scale, scale, scale)
        @ m.mat4_translate(p["hip_x"], hip_h + p["hip_y"], p["hip_z"])
    )
    pelvis = root @ m.mat4_rot_y(p["pelvis_yaw"]) @ m.mat4_rot_z(p["pelvis_roll"]) @ m.mat4_rot_x(p["pelvis_pitch"])
    _part(out, pelvis, (0, 0.0, 0), (tw * 1.02, 0.26, td * 1.04), armor_dark, rough=0.34, metal=0.65, surface=25)
    # Tactical belt pouches
    for px in (-0.28, 0.0, 0.28):
        _part(out, pelvis, (px, 0.02, td * 0.54), (0.14, 0.15, 0.10), armor_mid, rough=0.45, metal=0.4)

    spine = pelvis @ m.mat4_translate(0, 0.11, 0) @ m.mat4_rot_y(p["spine_yaw"]) @ m.mat4_rot_z(p["spine_roll"]) @ m.mat4_rot_x(p["spine_pitch"])
    torso = spine @ m.mat4_translate(0, th * 0.45, 0)
    # Armored Carbon-Hex Tactical Chest Rig + Back Power Pack!
    _part(out, torso, (0, 0, 0), (tw, th, td), undersuit, rough=0.60)
    _part(out, torso, (0, 0.05, 0.04), (tw * 1.06, th * 0.74, td * 1.08), armor_dark, rough=0.26, metal=0.76, surface=25)
    _part(out, torso, (0, 0.14, td * 0.56), (tw * 0.52, 0.06, 0.04), visor_col, glow=2.0)  # Glowing chest status bar!
    _part(out, torso, (0, 0.06, -td * 0.58), (tw * 0.68, th * 0.58, 0.20), armor_mid, rough=0.30, metal=0.74, surface=25)
    # Armored tactical helmet with glowing 2050 visor slit + radio antenna!
    head = spine @ m.mat4_translate(0, th + 0.32, 0) @ m.mat4_rot_y(p["head_yaw"]) @ m.mat4_rot_x(p["head_pitch"])
    _part(out, head, (0, 0.02, 0), (0.56, 0.56, 0.56), armor_dark, rough=0.22, metal=0.78, surface=25)
    _part(out, head, (0, 0.03, 0.265), (0.44, 0.13, 0.07), visor_col, glow=2.4)
    _part(out, head, (0.29, 0.20, -0.06), (0.03, 0.34, 0.03), (0.55, 0.60, 0.68), mesh="cyl", metal=0.9)

    # Armored Arms + Pauldrons
    hand_mats = {}
    sh_x = tw * 0.52 + aw * 0.50
    for side, key in ((-1, "l"), (1, "r")):
        sh = spine @ m.mat4_translate(side * sh_x, th * 0.80, 0) @ m.mat4_rot_z(p[key + "_sh_z"]) @ m.mat4_rot_x(p[key + "_sh_x"])
        _part(out, sh, (side * 0.04, 0.04, 0), (aw * 1.38, aw * 1.15, aw * 1.32), armor_mid, rough=0.26, metal=0.78, surface=25)
        _part(out, sh, (0, -al * 0.5, 0), (aw, al * 1.12, aw), undersuit, rough=0.58)
        el = sh @ m.mat4_translate(0, -al, 0) @ m.mat4_rot_x(-p[key + "_elbow"])
        _part(out, el, (0, -al * 0.45, 0), (aw * 0.98, al * 0.96, aw * 1.04), armor_dark, rough=0.30, metal=0.72)
        hand_m = el @ m.mat4_translate(0, -al * 1.02, 0)
        _part(out, hand_m, (0, -0.02, 0), (aw * 0.88, 0.19, aw * 0.92), (0.14, 0.15, 0.18), rough=0.45)
        hand_mats[key] = hand_m

    # Armored Tactical Legs + Knee Guards + Combat Boots
    for side, key in ((-1, "l"), (1, "r")):
        hip = pelvis @ m.mat4_translate(side * tw * 0.27, -0.04, 0) @ m.mat4_rot_x(p[key + "_hip_x"])
        _part(out, hip, (0, -ll * 0.5, 0), (lw, ll * 1.14, lw * 1.08), undersuit, rough=0.58)
        knee = hip @ m.mat4_translate(0, -ll, 0) @ m.mat4_rot_x(p[key + "_knee"])
        _part(out, knee, (0, 0.0, lw * 0.48), (lw * 0.88, 0.18, 0.12), armor_mid, rough=0.28, metal=0.76)
        _part(out, knee, (0, -ll * 0.48, 0), (lw * 0.96, ll * 1.02, lw * 1.04), armor_dark, rough=0.32, metal=0.72)
        foot = knee @ m.mat4_translate(0, -ll, 0) @ m.mat4_rot_x(p[key + "_ankle"])
        _part(out, foot, (0, -0.04, 0.08), (lw * 1.10, 0.20, lw * 1.54), (0.10, 0.11, 0.14), rough=0.36, metal=0.5)

    # DETAILED 3D 2050 SCI-FI TACTICAL PULSE RIFLE locked across the guard's hands!
    rifle_root = torso @ m.mat4_translate(0.10, -0.08, 0.48) @ m.mat4_rot_y(-0.34) @ m.mat4_rot_x(0.14)
    _part(out, rifle_root, (0, 0, 0.12), (0.11, 0.18, 0.92), (0.16, 0.18, 0.22), rough=0.24, metal=0.84, surface=25)  # Receiver
    _part(out, rifle_root, (0, 0.02, 0.72), (0.065, 0.065, 0.46), (0.34, 0.38, 0.44), rot=(pi / 2, 0, 0), mesh="cyl", rough=0.18, metal=0.92)  # Barrel
    _part(out, rifle_root, (0, 0.14, 0.10), (0.08, 0.09, 0.26), (0.12, 0.14, 0.18), rough=0.22, metal=0.80)  # Holo sight
    _part(out, rifle_root, (0, 0.15, 0.10), (0.04, 0.05, 0.04), visor_col, glow=2.4)  # Scope optic glow
    _part(out, rifle_root, (0, -0.14, 0.22), (0.075, 0.22, 0.12), (0.22, 0.25, 0.30), rot=(0.22, 0, 0), rough=0.32, metal=0.75)  # Magazine
    _part(out, rifle_root, (0, 0.0, -0.34), (0.09, 0.16, 0.30), (0.14, 0.16, 0.20), rough=0.35, metal=0.65)  # Stock
    _part(out, rifle_root, (0, 0.04, 0.35), (0.12, 0.03, 0.38), visor_col, glow=1.8)  # Glowing pulse rail!
    if laser_sight:
        # Volumetric translucent crimson/cyan tactical laser beam projecting from muzzle!
        _part(out, rifle_root, (0, 0.02, 2.95), (0.024, 4.0, 0.024), (1.0, 0.12, 0.14), rot=(pi / 2, 0, 0), mesh="cyl", glow=2.2, alpha=0.36)

    return out


# ---------------------------------------------------------------------------
# 4. 2050 APEX-07 TACTICAL ROBOCOP MECH (Sleek Obsidian Vector Enforcer!)
# ---------------------------------------------------------------------------
def build_robocop_2050(pos=(0, 0, 0), yaw=0.0, pose=None, mode="red", t=0.0, scale=1.18):
    p = anim.make_pose(**(pose or {}))
    out = []
    visor = (1.0, 0.10, 0.12) if mode == "red" else (0.16, 0.88, 1.0)
    hull = (0.15, 0.17, 0.22)
    chrome = (0.62, 0.68, 0.76)

    tw, th, td = 0.82, 0.92, 0.48
    aw, al = 0.26, 0.42
    lw, ll = 0.30, 0.46
    hip_h = ll * 2.0 + 0.14

    root = m.mat4_translate(*pos) @ m.mat4_rot_y(yaw) @ m.mat4_scale(scale, scale, scale) @ m.mat4_translate(p["hip_x"], hip_h + p["hip_y"], p["hip_z"])
    pelvis = root @ m.mat4_rot_y(p["pelvis_yaw"]) @ m.mat4_rot_x(p["pelvis_pitch"])
    _part(out, pelvis, (0, 0, 0), (tw * 0.92, 0.26, td * 0.94), hull, rough=0.22, metal=0.86, surface=25)

    spine = pelvis @ m.mat4_translate(0, 0.12, 0) @ m.mat4_rot_y(p["spine_yaw"]) @ m.mat4_rot_x(p["spine_pitch"])
    torso = spine @ m.mat4_translate(0, th * 0.46, 0)
    _part(out, torso, (0, 0, 0), (tw, th, td), hull, rough=0.20, metal=0.88, surface=25)
    # Glowing Core Reactor & Shoulder Strobe Bar
    pulse = 2.0 + 0.5 * sin(t * 7.0)
    _part(out, torso, (0, 0.12, td * 0.52), (0.26, 0.26, 0.08), visor, mesh="cyl", rot=(pi / 2, 0, 0), glow=pulse)
    _part(out, torso, (0, 0.44, -0.05), (tw * 0.92, 0.12, 0.16), chrome, rough=0.18, metal=0.92)
    _part(out, torso, (-0.30, 0.52, -0.05), (0.16, 0.08, 0.14), (1.0, 0.10, 0.12), glow=2.6 if int(t * 6) % 2 == 0 else 0.3)
    _part(out, torso, (0.30,  0.52, -0.05), (0.16, 0.08, 0.14), (0.14, 0.72, 1.0), glow=2.6 if int(t * 6) % 2 == 1 else 0.3)

    # Cybernetic Sensor Head w/ Sweeping Laser Visor!
    head = spine @ m.mat4_translate(0, th + 0.32, 0) @ m.mat4_rot_y(p["head_yaw"])
    _part(out, head, (0, 0, 0), (0.54, 0.48, 0.54), hull, rough=0.18, metal=0.90, surface=25)
    _part(out, head, (0, 0.02, 0.275), (0.48, 0.12, 0.06), visor, glow=2.8)
    _part(out, head, (0, 0.02, 2.2), (0.45, 3.8, 0.10), visor, rot=(pi / 2, 0, 0), mesh="cyl", glow=1.6, alpha=0.16)

    for side, key in ((-1, "l"), (1, "r")):
        sh = spine @ m.mat4_translate(side * (tw * 0.55 + aw * 0.45), th * 0.80, 0) @ m.mat4_rot_z(p[key + "_sh_z"]) @ m.mat4_rot_x(p[key + "_sh_x"])
        _part(out, sh, (0, 0.04, 0), (aw * 1.45, aw * 1.25, aw * 1.38), chrome, rough=0.18, metal=0.90)
        _part(out, sh, (0, -al * 0.5, 0), (aw, al * 1.10, aw), hull, rough=0.22, metal=0.86)
        el = sh @ m.mat4_translate(0, -al, 0) @ m.mat4_rot_x(-p[key + "_elbow"])
        _part(out, el, (0, -al * 0.48, 0), (aw * 1.05, al * 1.02, aw * 1.08), hull, rough=0.22, metal=0.86, surface=25)

    for side, key in ((-1, "l"), (1, "r")):
        hip = pelvis @ m.mat4_translate(side * tw * 0.28, -0.04, 0) @ m.mat4_rot_x(p[key + "_hip_x"])
        _part(out, hip, (0, -ll * 0.5, 0), (lw, ll * 1.12, lw * 1.08), hull, rough=0.22, metal=0.86)
        knee = hip @ m.mat4_translate(0, -ll, 0) @ m.mat4_rot_x(p[key + "_knee"])
        _part(out, knee, (0, 0, 0), (lw * 0.92, lw * 0.92, lw * 0.92), chrome, mesh="sphere", rough=0.16, metal=0.94)
        _part(out, knee, (0, -ll * 0.48, 0), (lw * 0.98, ll * 1.04, lw * 1.06), hull, rough=0.22, metal=0.88, surface=25)
        foot = knee @ m.mat4_translate(0, -ll, 0)
        _part(out, foot, (0, -0.05, 0.09), (lw * 1.18, 0.22, lw * 1.62), chrome, rough=0.20, metal=0.90)

    return out


# ---------------------------------------------------------------------------
# 5. 2050 BANKING PHYSICS HUNTER-SEEKER DRONE (Volumetric Scan Cone!)
# ---------------------------------------------------------------------------
def build_drone_2050(pos=(0, 5, 0), yaw=0.0, pitch=0.0, roll=0.0, t=0.0, mode="red", scan_beam=True, scale=1.25):
    o = []
    root = (
        m.mat4_translate(*pos)
        @ m.mat4_rot_y(yaw)
        @ m.mat4_rot_x(pitch)
        @ m.mat4_rot_z(roll)
        @ m.mat4_scale(scale, scale, scale)
    )
    glow_col = (1.0, 0.12, 0.14) if mode == "red" else (0.16, 0.88, 1.0)
    # Sleek carbon-hex stealth fuselage
    _part(o, root, (0, 0, 0), (0.88, 0.26, 1.08), (0.14, 0.16, 0.20), rough=0.20, metal=0.86, surface=25)
    _part(o, root, (0, 0.14, -0.08), (0.56, 0.16, 0.68), (0.24, 0.28, 0.34), rough=0.22, metal=0.84)
    # 4 Ducted Hover Thruster Rings + Glowing Cyan/Red Downwash Rings!
    for sx in (-0.64, 0.64):
        for sz in (-0.48, 0.48):
            _part(o, root, (sx * 0.5, 0.02, sz * 0.5), (abs(sx) * 1.0, 0.07, 0.10), (0.28, 0.32, 0.38), rot=(0, 0.5 * sx * sz, 0), metal=0.88)
            _part(o, root, (sx, 0.02, sz), (0.42, 0.14, 0.42), (0.18, 0.20, 0.25), mesh="cyl", rough=0.22, metal=0.86)
            _part(o, root, (sx, -0.04, sz), (0.32, 0.06, 0.32), glow_col, mesh="cyl", glow=2.4)
    # Gimbaled Underbelly Optical Eye Turret
    eye_swivel = 0.45 * sin(t * 1.8)
    gimbal = root @ m.mat4_translate(0, -0.22, 0.22) @ m.mat4_rot_y(eye_swivel) @ m.mat4_rot_x(0.42)
    _part(o, gimbal, (0, 0, 0), (0.28, 0.28, 0.28), (0.10, 0.12, 0.16), mesh="sphere", rough=0.18, metal=0.88)
    _part(o, gimbal, (0, 0, 0.14), (0.16, 0.16, 0.08), glow_col, mesh="sphere", glow=3.2)
    # True Translucent Volumetric Searchlight Cone (silky Blender fog shaft!)
    if scan_beam:
        _part(o, gimbal, (0, 0, 3.8), (0.85, 7.4, 0.85), glow_col, rot=(pi / 2, 0, 0), mesh="cyl", glow=1.1, alpha=0.075)
    return o
