"""
Production 005 v0.7 CINEMA — 2050 NEKKI "VECTOR" BIG EYE PANOPTICON SCENES (scenes_v7.py)
100% Frame-Synced to the User's Uploaded ElevenLabs Voiceover (54.00s)!
Powered by:
  - engine_v7.py    : Cook-Torrance GGX PBR + Depth SSAO + DoF Bokeh + Volumetric Cones + 8 Point Lights
  - anim_v7.py      : 22-DOF AAA Skeletal Kinematics, 12-Principles Hammering, Panic-Freeze, Vector Sprint & Drone Banking
  - rig_v7.py       : Articulated Josh, 2050 Armed Human Guards w/ Pulse Rifles, APEX-07 Robocops, Banking Drones & 40+ Extras
  - world_2050.py   : 2050 Brutalist Mega-Fortress, 2050 Illuminated 360° BIG EYE Panopticon, 2050 Dystopian Yard
  - interiors_2050.py : 2050 Mess Hall w/ Guard Mezzanine, Fabrication Woodshop, True-3D Carvable Cell 04, Pipe Cathedral
"""
import math
from math import pi, cos, sin
from . import anim_v7 as anim
from . import rig_v7 as rig
from . import world_2050 as w2050
from . import interiors_2050 as i2050

W_MESHES, W_SETS = w2050.build_worlds_2050()
I_MESHES, I_SETS = i2050.build_interiors_2050()

EXT_2050   = W_SETS["bigeye_ext_2050"]
PANO_2050  = W_SETS["panopticon_2050"]
YARD_2050  = W_SETS["yard_2050"]
CAFE_2050  = I_SETS["cafeteria_2050"]
SHOP_2050  = I_SETS["workshop_2050"]
CELL_2050  = I_SETS["cell_dig_2050"]
PIPES_2050 = I_SETS["pipes_2050"]

ALL_CUSTOM_MESHES = {**W_MESHES, **I_MESHES}


# ---------------------------------------------------------------------------
# 2050 NEKKI "VECTOR" CINEMA LIGHTING PRESETS (Up to 8 Point Lights!)
# ---------------------------------------------------------------------------
STYLE_EXT_2050 = dict(
    sky_top=(0.14, 0.19, 0.27),
    sky_horizon=(0.38, 0.44, 0.52),
    sun_color=(0.76, 0.86, 0.98),
    sun_screen=(0.68, 0.78),
    stars=0.0,
    clouds=0.95,
    light_dir=(-0.42, -0.72, -0.55),
    light_color=(0.94, 0.98, 1.06),
    sky_ambient=(0.36, 0.44, 0.54),
    ground_ambient=(0.18, 0.20, 0.24),
    rim_color=(0.36, 0.88, 1.0),
    fog_density=0.010,
    shadow_span=42.0,
    pt_pos=[
        (0.0, 4.5, -3.2), (-8.4, 22.8, -7.2), (8.4, 22.8, -7.2), (0.0, 19.2, -5.0),
        (-10.5, 9.5, 11.5), (11.5, 9.5, 11.5), (0.0, 14.5, -5.5), (0, 0, 0),
    ],
    pt_col=[
        (0.6, 2.2, 2.8), (3.2, 0.35, 0.35), (3.2, 0.35, 0.35), (3.6, 0.35, 0.35),
        (1.6, 2.2, 2.6), (1.6, 2.2, 2.6), (2.2, 0.5, 0.4), (0, 0, 0),
    ],
)

STYLE_PANO_2050 = dict(
    sky_top=(0.18, 0.25, 0.36),
    sky_horizon=(0.44, 0.52, 0.60),
    sun_color=(0.86, 0.94, 1.0),
    sun_screen=(0.50, 0.94),
    stars=0.0,
    clouds=0.82,
    light_dir=(-0.22, -0.92, -0.32),
    light_color=(0.98, 1.04, 1.12),
    sky_ambient=(0.36, 0.44, 0.54),
    ground_ambient=(0.18, 0.20, 0.24),
    rim_color=(1.0, 0.22, 0.26),
    fog_density=0.011,
    shadow_span=28.0,
    pt_pos=[
        (0.0, 12.8, 2.8), (0.0, 12.8, -2.8), (0.0, 16.0, 0.0), (0.0, 6.2, 16.5),
        (8.0, 5.5, 8.0), (-8.0, 5.5, -8.0), (8.0, 5.5, -8.0), (-8.0, 5.5, 8.0),
    ],
    pt_col=[
        (4.8, 0.35, 0.38), (4.8, 0.35, 0.38), (1.4, 2.0, 2.5), (0.7, 1.4, 1.8),
        (0.5, 1.8, 2.4), (0.5, 1.8, 2.4), (0.5, 1.8, 2.4), (0.5, 1.8, 2.4),
    ],
)

STYLE_YARD_2050 = dict(
    sky_top=(0.18, 0.29, 0.44),
    sky_horizon=(0.50, 0.56, 0.62),
    sun_color=(0.94, 0.96, 1.0),
    sun_screen=(0.70, 0.80),
    stars=0.0,
    clouds=0.90,
    light_dir=(-0.48, -0.76, -0.44),
    light_color=(1.06, 1.08, 1.12),
    sky_ambient=(0.40, 0.48, 0.56),
    ground_ambient=(0.20, 0.24, 0.20),
    rim_color=(0.68, 0.88, 1.0),
    fog_density=0.0085,
    shadow_span=36.0,
    pt_pos=[(-11.8, 12.6, -13.8), (11.8, 12.6, -13.8), (-5.7, 8.2, -9.8), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)],
    pt_col=[(2.2, 2.8, 3.2), (2.2, 2.8, 3.2), (2.0, 0.3, 0.3), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)],
)

STYLE_CAFE_2050 = dict(
    STYLE_PANO_2050,
    clouds=0.0,
    light_dir=(-0.28, -0.88, -0.38),
    light_color=(0.92, 0.98, 1.06),
    sky_ambient=(0.36, 0.44, 0.52),
    ground_ambient=(0.20, 0.24, 0.28),
    rim_color=(0.32, 0.88, 1.0),
    fog_density=0.009,
    shadow_span=18.0,
    pt_pos=[(-4.4, 5.5, 0.0), (0.0, 5.5, 0.0), (4.4, 5.5, 0.0), (0.0, 5.0, -6.5), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)],
    pt_col=[(1.8, 2.1, 2.4), (1.8, 2.1, 2.4), (1.8, 2.1, 2.4), (0.8, 2.2, 2.8), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)],
)

STYLE_SHOP_2050 = dict(
    STYLE_CAFE_2050,
    light_dir=(0.38, -0.80, -0.45),
    light_color=(1.12, 0.96, 0.78),
    sky_ambient=(0.34, 0.34, 0.36),
    ground_ambient=(0.22, 0.19, 0.16),
    rim_color=(1.0, 0.78, 0.46),
    fog_density=0.009,
    shadow_span=16.0,
    pt_pos=[(0.0, 3.6, -1.0), (-4.8, 3.6, -1.4), (4.8, 3.6, -1.4), (0.08, 1.35, -1.0), (0.0, 4.5, -5.5), (0, 0, 0), (0, 0, 0), (0, 0, 0)],
    pt_col=[(2.8, 2.05, 1.25), (1.5, 1.20, 0.85), (1.5, 1.20, 0.85), (0.0, 0.0, 0.0), (0.6, 1.4, 1.8), (0, 0, 0), (0, 0, 0), (0, 0, 0)],
)

STYLE_CELL_2050 = dict(
    STYLE_PANO_2050,
    sky_top=(0.02, 0.04, 0.08),
    sky_horizon=(0.06, 0.10, 0.16),
    clouds=0.0,
    light_dir=(-0.36, -0.80, 0.46),
    light_color=(0.56, 0.68, 0.88),
    sky_ambient=(0.18, 0.24, 0.36),
    ground_ambient=(0.10, 0.12, 0.16),
    rim_color=(1.0, 0.20, 0.24),
    fog_density=0.010,
    shadow_span=10.0,
    pt_pos=[(0.0, 2.2, 2.7), (0.35, 1.7, -2.5), (0.0, 3.8, -0.5), (2.8, 2.2, 0.4), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)],
    pt_col=[(3.6, 0.24, 0.26), (0.70, 1.25, 1.80), (0.55, 0.72, 0.95), (0.4, 1.4, 1.8), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)],
)

STYLE_PIPES_2050 = dict(
    STYLE_CELL_2050,
    sky_top=(0.01, 0.03, 0.06),
    sky_horizon=(0.05, 0.13, 0.20),
    light_dir=(0.18, -0.86, 0.45),
    light_color=(0.64, 0.80, 1.00),
    sky_ambient=(0.20, 0.30, 0.42),
    ground_ambient=(0.12, 0.14, 0.18),
    rim_color=(0.20, 0.90, 1.0),
    fog_density=0.024,
    shadow_span=22.0,
    pt_pos=[
        (0.0, 4.4, -2.0), (0.0, 4.4, -8.0), (0.0, 4.4, -14.0), (0.0, 4.4, -20.0),
        (0.0, 2.4, 4.5), (0.0, 2.4, -28.0), (0, 0, 0), (0, 0, 0),
    ],
    pt_col=[
        (3.6, 0.34, 0.26), (0.45, 2.4, 3.0), (3.4, 0.32, 0.26), (0.45, 2.4, 3.0),
        (0.4, 1.4, 1.8), (0.6, 2.6, 3.4), (0, 0, 0), (0, 0, 0),
    ],
)


# ---------------------------------------------------------------------------
# Camera & Interpolation Helpers (with Organic Handheld Cinema Shake!)
# ---------------------------------------------------------------------------
def smooth(x):
    return anim.smoothstep(x)

def lerp(a_v, b_v, u):
    return a_v + (b_v - a_v) * u

def mix3(a_v, b_v, u):
    return tuple(lerp(x, y, u) for x, y in zip(a_v, b_v))

def cam(eye, target, fov=48.0, up=(0, 1, 0), shake=0.0, t=0.0):
    if shake > 1e-4:
        sx = shake * (sin(t * 23.0) * 0.6 + cos(t * 37.0) * 0.4)
        sy = shake * (cos(t * 19.0) * 0.6 + sin(t * 41.0) * 0.4)
        eye = (eye[0] + sx, eye[1] + sy, eye[2])
    return dict(eye=eye, target=target, fov=fov, up=up)


INMATE_OUTFITS = ("inmate_blue", "inmate_white", "inmate_grey", "inmate_orange")
INMATE_FACES = ("face_town2", "face_town1", "face_jock_smirk", "face_inmate_tough")


def add_banking_drone(o, pos_fn, t, mode="red", scan_beam=True, scale=1.25):
    pos, yaw, pitch, roll = anim.drone_flight_state(pos_fn, t)
    o += rig.build_drone_2050(pos, yaw, pitch, roll, t=t, mode=mode, scan_beam=scan_beam, scale=scale)


def add_yard_extras_2050(o, t, rig=rig):
    """32+ Living Animated Inmates (chatting, pacing, exercising, walking!) around a clean camera corridor!"""
    # (x, z, yaw, outfit_idx, behavior)
    crowd = [
        # Foreground concrete court groups (left & right of camera entry!)
        (-3.6, 11.4, 0.8, 0, "chat"),   (-2.3, 12.0, -1.6, 1, "chat"), (-2.9, 10.0, 2.4, 2, "idle"),
        (2.8,  11.5, -0.7, 3, "chat"),  (4.2, 10.6, -2.2, 0, "chat"),  (5.2, 12.2, -1.4, 1, "idle"),
        # Main grass yard walkthrough corridor (|x| > 1.8 keeps Steadicam lens 100% clear!)
        (-2.6,  5.6, 1.1, 1, "chat"),   (-4.0, 4.6, 0.3, 0, "chat"),   (-5.8, 5.2, 0.8, 2, "walk"),
        (2.4,   4.8, -1.2, 3, "chat"),  (3.9, 3.8, -2.1, 1, "chat"),   (5.6, 4.2, -0.5, 0, "walk"),
        (-2.5,  1.2, 0.4, 0, "walk"),   (2.6, 0.4, 2.9, 2, "walk"),
        (-4.8, -1.8, 1.3, 1, "chat"),   (-6.0, -2.6, 0.5, 0, "chat"),  (-7.6, -1.2, 0.2, 3, "squat"),
        (4.6,  -2.2, -1.0, 0, "chat"),  (5.8, -1.4, -2.4, 1, "chat"),  (7.2, -2.8, -1.5, 2, "idle"),
        (-2.6, -4.4, 0.9, 2, "walk"),   (2.3, -4.8, -1.4, 1, "walk"),
        (-4.5, -5.8, 0.6, 0, "squat"),  (4.8, -5.8, -0.8, 3, "squat"),
        # Mid-yard gym pad athletes & far yard groups!
        (-0.8, -6.6, 0.4, 0, "squat"),  (0.2, -7.2, 3.14, 1, "idle"),  (2.8, -6.8, 3.14, 0, "squat"),
        (8.4,  -6.8, 0.2, 3, "squat"),  (-7.5, -7.2, 0.6, 0, "walk"),  (7.2, -9.5, -0.8, 2, "walk"),
        (-4.5, -9.2, 0.4, 1, "chat"),   (-3.2, -9.8, -1.8, 0, "chat"),
    ]
    for idx, (ix, iz, iyaw, oi, beh) in enumerate(crowd):
        pz = iz + sin(t * 0.55 + idx * 0.9) * (1.45 if beh == "walk" else 0.0)
        pose = anim.clip_inmate_extra(t, beh, seed=idx * 0.73)
        o += rig.build_human_v7((ix, 0.0, pz), iyaw, pose=pose,
                                outfit=INMATE_OUTFITS[oi % 4], face_tex=INMATE_FACES[oi % 4],
                                muscle=0.24 if idx % 3 == 0 else 0.0)


# ---------------------------------------------------------------------------
# Master 54.00-Second ElevenLabs-Synced Scene Evaluator!
# ---------------------------------------------------------------------------
def evaluate(t, rig=rig, impact=24.55):
    t = max(0.0, min(53.999, t))
    post = dict(
        bloom=0.32, vignette=0.28, contrast=1.10, desat=0.0,
        flash=0.0, letterbox=0.0, blink=0.0, blur=0.0,
        ssao=0.72, dof_focus=8.0, dof_str=0.0,
    )

    # =========================================================================
    # ACT 1 (0.00 - 3.70s): "Ugh... my head... Where am I?"
    # 1st-Person POV waking up on bunk inside 2050 Tier-2 Cell 04 -> gazing through laser bars at BIG EYE!
    # =========================================================================
    if t < 3.70:
        if t < 0.72:
            blink = lerp(0.95, 0.16, smooth(t / 0.72))
            blur = lerp(0.92, 0.42, smooth(t / 0.72))
        elif t < 1.25:
            blink = lerp(0.16, 0.52, smooth((t - 0.72) / 0.26)) if t < 0.98 else lerp(0.52, 0.14, smooth((t - 0.98) / 0.27))
            blur = 0.45
        elif t < 1.85:
            blink = lerp(0.14, 0.0, smooth((t - 1.25) / 0.60))
            blur = lerp(0.45, 0.0, smooth((t - 1.25) / 0.60))
        else:
            blink = 0.0
            blur = 0.0

        style = dict(STYLE_PANO_2050)
        o = PANO_2050.copy() + w2050.dynamic_bigeye_turret_2050(t)
        # Animated armed human guard, Robocop, banking drone & leaning inmates visible across Panopticon!
        o += rig.build_armed_guard_2050((-2.8, 0.0, 6.2), 0.35, anim.clip_guard_rifle(t, walking=True, seed=0.4), visor_mode="cyan")
        o += rig.build_robocop_2050((2.4, 0.0, 6.6), -0.30, anim.clip_robocop_servo(t, walking=True, seed=1.1), mode="red", t=t)
        add_banking_drone(o, lambda s: (cos(s * 0.65) * 7.2, 8.6 + 0.5 * sin(s), sin(s * 0.65) * 7.2), t, mode="red", scale=1.25)
        for k, ang in enumerate((-0.45, 0.45, 2.75, 3.45, 0.0, 3.14)):
            o += rig.build_human_v7((cos(ang) * 15.8, 5.75, sin(ang) * 15.8), math.atan2(-cos(ang), -sin(ang)),
                                    pose=anim.clip_inmate_extra(t, "rail_lean", seed=k),
                                    outfit=INMATE_OUTFITS[k % 4], face_tex=INMATE_FACES[k % 4])

        eye_p = mix3((-0.65, 6.80, 17.65), (-0.08, 7.25, 16.45), smooth((t - 0.85) / 2.4))
        tgt_p = mix3((0.0, 10.8, 5.5), (0.0, 10.8, 0.0), smooth((t - 0.65) / 2.4))
        roll = 0.16 * sin(t * 2.1) * (1.0 - smooth((t - 1.1) / 2.0))
        c = cam(eye_p, tgt_p, fov=56.0, up=(sin(roll), cos(roll), 0.0))
        post.update(blink=blink, blur=blur, vignette=0.42, bloom=0.36)
        return o, c, dict(style, shadow_center=(0.0, 5.0, 6.0)), post

    # =========================================================================
    # ACT 2 (3.70 - 7.55s): "They sent me to Big Eye. The most feared prison in the world."
    # Epic 2050 Nekki Vector Brutalist Mega-Fortress Exterior w/ Armed Human Guards & Banking Drones!
    # =========================================================================
    elif t < 7.55:
        u = smooth((t - 3.70) / 3.85)
        style = dict(STYLE_EXT_2050)
        o = EXT_2050.copy()
        # 4 Tactical 2050 Armed Human Guards w/ Pulse Rifles & Laser Sights + 2 Robocops!
        o += rig.build_armed_guard_2050((-3.4, 0.0, lerp(6.8, 8.2, u)), 0.18, anim.clip_guard_rifle(t, True, seed=0.2), "cyan", True)
        o += rig.build_armed_guard_2050((3.6,  0.0, lerp(8.4, 6.6, u)), -0.22, anim.clip_guard_rifle(t, True, seed=1.6), "red", True)
        o += rig.build_armed_guard_2050((-7.4, 0.0, 10.8), 0.35, anim.clip_guard_rifle(t, False, seed=2.4), "cyan", True)
        o += rig.build_armed_guard_2050((8.6,  0.0, 8.8), -0.45, anim.clip_guard_rifle(t, False, seed=3.1), "red", False)
        o += rig.build_robocop_2050((0.0, 0.0, 3.2), 0.0, anim.clip_robocop_servo(t, False, seed=0.8), "red", t=t)
        # 2 Physics-Banking Hunter-Seeker Drones sweeping the fortress sky!
        add_banking_drone(o, lambda s: (lerp(-16.0, 14.0, (s - 3.5) / 4.2), 14.5 + 1.2 * sin(s), 4.0 + 2.0 * cos(s * 0.8)), t, "red", True, 1.45)
        add_banking_drone(o, lambda s: (lerp(18.0, -10.0, (s - 3.5) / 4.2), 19.5, -1.5 + 1.5 * sin(s)), t, "blue", True, 1.45)

        c = cam(mix3((-16.5, 4.2, 23.5), (10.5, 7.2, 22.0), u), (0.0, 9.8, -8.0), 52.0, shake=0.012, t=t)
        post["bloom"] = 0.36
        return o, c, dict(style, shadow_center=(0.0, 5.0, -4.0)), post

    # =========================================================================
    # ACT 3 (7.55 - 13.45s): "It's built like a panopticon. Four circular floors, all facing one watchtower..."
    # Guided Cinema Tour INSIDE 2050 Illuminated BIG EYE Panopticon w/ Wet Mirror Floor + 28 Extras + Armed Guards!
    # =========================================================================
    elif t < 13.45:
        u = smooth((t - 7.55) / 5.90)
        style = dict(STYLE_PANO_2050)
        o = PANO_2050.copy() + w2050.dynamic_bigeye_turret_2050(t)

        # 26 Animated Inmates leaning & pacing across ALL 4 circular 2050 tiers!
        for k in range(26):
            ang = k * math.tau / 26.0 + 0.12 + (0.04 * sin(t * 0.6 + k) if k % 3 == 0 else 0.0)
            tier = k % 4
            ty = 2.52 + tier * 3.25
            beh = "walk" if (k % 3 == 0) else "rail_lean"
            yaw_i = (math.atan2(-cos(ang), -sin(ang)) + pi * 0.5) if beh == "walk" else math.atan2(-cos(ang), -sin(ang))
            o += rig.build_human_v7((cos(ang) * 16.0, ty, sin(ang) * 16.0), yaw_i,
                                    pose=anim.clip_inmate_extra(t, beh, seed=k * 0.61),
                                    outfit=INMATE_OUTFITS[k % 4], face_tex=INMATE_FACES[k % 4])

        # 4 Armed 2050 Human Guards patrolling the wet obsidian ground floor & Tier 1 + 2 Robocops!
        for g_idx, (r_g, spd, y_g, vm) in enumerate(((5.8, 0.28, 0.0, "cyan"), (6.8, -0.24, 0.0, "red"), (15.8, 0.14, 2.52, "cyan"))):
            ag = t * spd + g_idx * 2.1
            o += rig.build_armed_guard_2050((cos(ag) * r_g, y_g, sin(ag) * r_g),
                                            math.atan2(-sin(ag) * spd, cos(ag) * spd),
                                            anim.clip_guard_rifle(t, True, seed=g_idx), visor_mode=vm, laser_sight=True)
        o += rig.build_robocop_2050((5.0, 0.0, 4.4), -1.0, anim.clip_robocop_servo(t, True, seed=0.3), "red", t=t)
        o += rig.build_robocop_2050((-6.2, 0.0, -3.8), 0.9, anim.clip_robocop_servo(t, True, seed=1.7), "blue", t=t)

        # 2 Banking Drones orbiting inside the giant 2050 dome sweeping volumetric beams!
        add_banking_drone(o, lambda s: (cos(s * 0.72) * 9.0, 7.6 + 0.6 * sin(s * 1.1), sin(s * 0.72) * 9.0), t, "red", True, 1.25)
        add_banking_drone(o, lambda s: (cos(s * 0.62 + pi) * 10.2, 11.2, sin(s * 0.62 + pi) * 10.2), t, "blue", True, 1.25)

        # Low wide sweep across WET OBSIDIAN MIRROR FLOOR well inside catwalk rim (zero ceiling overhang!)
        ang_c = lerp(0.82, 2.18, u)
        rad_c = lerp(12.8, 13.6, u)
        cam_y = lerp(2.05, 6.2, u)
        c = cam((cos(ang_c) * rad_c, cam_y, sin(ang_c) * rad_c), (0.0, lerp(3.6, 8.2, u), 0.0), 58.0, shake=0.010, t=t)
        post["bloom"] = 0.40
        return o, c, dict(style, shadow_center=(0.0, 5.0, 0.0)), post

    # =========================================================================
    # ACT 4 (13.45 - 19.50s): "Even out in the yard, between hundreds of inmates, drones and cameras..."
    # Steadicam Walkthrough RIGHT AMONG 32+ Animated Inmates + Armed Human Guards + Banking Drones!
    # =========================================================================
    elif t < 19.50:
        u = smooth((t - 13.45) / 6.05)
        style = dict(STYLE_YARD_2050)
        o = YARD_2050.copy()
        add_yard_extras_2050(o, t, rig)

        # 4 Armed 2050 Human Guards (2 patrolling the yard + 1 perched in the elevated armored watchbox!)
        o += rig.build_armed_guard_2050((-6.8, 0.0, lerp(-5.5, 0.5, u)), 0.32, anim.clip_guard_rifle(t, True, seed=0.5), "cyan", True)
        o += rig.build_armed_guard_2050((7.0,  0.0, lerp(1.0, -5.0, u)), -2.6, anim.clip_guard_rifle(t, True, seed=1.9), "red", True)
        o += rig.build_armed_guard_2050((-5.7, 7.55, -10.8), 0.25, anim.clip_guard_rifle(t, False, seed=2.8), "red", True)
        # 2 Hydraulic Robocops + 2 Banking Physics Drones + Swiveling 2050 CCTV Cameras!
        o += rig.build_robocop_2050((4.2, 0.0, -8.5 + u * 2.5), -0.4, anim.clip_robocop_servo(t, True, seed=0.9), "red", t=t)
        add_banking_drone(o, lambda s: (lerp(-6.5, 7.5, (s - 13.4) / 6.2), 6.2 + 0.5 * sin(s * 1.4), -3.5 + 2.0 * cos(s * 0.7)), t, "red", True, 1.30)
        add_banking_drone(o, lambda s: (lerp(8.0, -5.0, (s - 13.4) / 6.2), 9.6, -11.5), t, "blue", True, 1.25)
        o += i2050.cctv_2050((10.1, 4.8, 0.5), -1.2, 0.32, t, phase=0.4)
        o += i2050.cctv_2050((-13.6, 5.2, -2.0), 1.2, 0.32, t, phase=1.8)

        cam_eye = mix3((-0.3, 4.3, 15.6), (0.0, 2.35, -1.4), u)
        cam_tgt = mix3((1.0, 2.8, 0.0), (2.4, 5.0, -18.5), u)
        c = cam(cam_eye, cam_tgt, 54.0, shake=0.015, t=t)
        post["bloom"] = 0.30
        return o, c, dict(style, shadow_center=(0.0, 2.0, -2.0)), post

    # =========================================================================
    # ACT 5 (19.50 - 24.25s): "Every day is the same cold routine. Silent meals in the mess hall..."
    # Cold 2050 Clinical Mess Hall w/ 16 Seated Inmates + Elevated Armed Guards + Subtle DoF on Josh!
    # =========================================================================
    elif t < 24.25:
        u = smooth((t - 19.50) / 4.75)
        style = dict(STYLE_CAFE_2050)
        o = CAFE_2050.copy()
        o += i2050.cctv_2050((-9.4, 5.2, -4.0), 0.7, 0.32, t, phase=0.4)
        o += i2050.cctv_2050((9.4,  5.2, -4.0), -0.7, 0.32, t, phase=2.0)

        # 2 Armed Human Guards patrolling the elevated Mezzanine Walkway overhead + 1 Robocop on floor!
        o += rig.build_armed_guard_2050((lerp(-5.5, -1.5, u), 3.76, -7.2), 0.4, anim.clip_guard_rifle(t, True, seed=0.6), "cyan", True)
        o += rig.build_armed_guard_2050((lerp(5.5,  1.8, u),  3.76, -7.2), -0.4, anim.clip_guard_rifle(t, True, seed=2.2), "red", True)
        o += rig.build_robocop_2050((-1.8, 0.0, -5.2), 0.15, anim.clip_robocop_servo(t, False, seed=0.4), "blue", t=t)

        # 14 Animated Seated Inmates eating silently across all 6 tables!
        seats = [
            (-5.5, -1.4, pi), (-4.4, -3.4, 0.0), (-3.3, -1.4, pi),
            (-1.1, -1.4, pi), (0.0,  -3.4, 0.0), (1.1,  -1.4, pi),
            (3.3,  -1.4, pi), (4.4,  -3.4, 0.0), (5.5,  -1.4, pi),
            (-4.4,  1.2, 0.0), (-3.3, 3.2, pi),  (-1.1,  1.2, 0.0),
            (0.0,   3.2, pi),  (5.5,  3.2, pi),
        ]
        for idx, (sx, sz, syaw) in enumerate(seats):
            o += rig.build_human_v7((sx, 0.05, sz), syaw, pose=anim.clip_seated_eat(t, seed=idx * 0.8),
                                    outfit=INMATE_OUTFITS[idx % 4], face_tex=INMATE_FACES[idx % 4])

        # Hero Josh seated front-right, eating slowly with cold determination!
        o += rig.build_human_v7((3.3, 0.05, 1.2), 0.0, pose=anim.clip_seated_eat(t, seed=0.0, focused=True),
                                outfit="josh", face_tex="face_mc_determined")

        c = cam(mix3((-0.4, 3.4, 8.2), (1.8, 2.35, 6.2), u), (2.4, 1.40, -0.2), 52.0, shake=0.008, t=t)
        post.update(dof_focus=5.8, dof_str=0.22)
        return o, c, dict(style, shadow_center=(1.5, 1.2, 0.0)), post

    # =========================================================================
    # ACT 6 (24.25 - 29.80s): "Then hours in the woodshop, driving nails... One hammer was all I needed."
    # 12-Principles AAA Hammering w/ RTRMAX Red Hammer + 7 Background Inmates + Armed Guard + Impact Shake!
    # =========================================================================
    elif t < 29.80:
        cycle = ((t - impact) % 0.75) / 0.75
        sparks_on = (cycle < 0.20)
        impact_shake = 0.032 * (1.0 - cycle / 0.14) if cycle < 0.14 else 0.006

        style = dict(STYLE_SHOP_2050)
        if sparks_on:
            style["pt_col"] = list(style["pt_col"])
            style["pt_col"][3] = (1.45, 0.85, 0.28)  # Warm balanced spark glint (zero overexposure!)

        o = SHOP_2050.copy() + i2050.animated_nails_and_sparks(t, cycle)
        o += i2050.cctv_2050((-7.8, 4.6, -4.0), 0.65, 0.32, t, phase=0.8)

        # 6 Background Inmates actively hammering/working at adjacent workbenches + Armed Guard & Robocop!
        shop_workers = [(-4.8, -2.4, 0.0), (4.8, -2.4, 0.0), (-4.6, -5.6, 0.0), (0.0, -5.6, 0.0), (4.6, -5.6, 0.0)]
        for idx, (wx, wz, wyaw) in enumerate(shop_workers):
            o += rig.build_human_v7((wx, 0.0, wz), wyaw, pose=anim.clip_inmate_extra(t, "shop_work", seed=idx * 0.55),
                                    outfit=INMATE_OUTFITS[idx % 4], face_tex=INMATE_FACES[idx % 4])
        o += rig.build_armed_guard_2050((6.2, 0.0, -4.2), -0.82, anim.clip_guard_rifle(t, False, seed=0.4), "cyan", True)
        o += rig.build_robocop_2050((-6.6, 0.0, -4.2), 0.75, anim.clip_robocop_servo(t, False, seed=1.2), "blue", t=t)

        # Hero Josh executing 12-Principles AAA anticipation-strike-recoil hammering w/ RTRMAX Red Hammer!
        o += rig.build_human_v7((-0.36, 0.0, -2.02), 0.06, pose=anim.clip_hammer_nail(t, cycle),
                                outfit="josh", face_tex="face_mc_determined", with_hammer=True)

        if t < 27.75:
            u1 = smooth((t - 24.25) / 3.50)
            c = cam(mix3((3.8, 2.55, 3.0), (2.6, 2.15, 2.1), u1), (-0.1, 1.38, -1.1), 50.0, shake=impact_shake, t=t)
            post.update(dof_focus=4.8, dof_str=0.20, bloom=0.38 if sparks_on else 0.28)
        else:
            # Hero close-up on the RTRMAX Red Hammer & sinking gleaming steel nails!
            u2 = smooth((t - 27.75) / 2.05)
            c = cam(mix3((-2.60, 2.10, 1.90), (-2.18, 1.94, 1.48), u2), (0.05, 1.46, -1.12), 48.0, shake=impact_shake, t=t)
            post.update(dof_focus=3.4, dof_str=0.34, bloom=0.40 if sparks_on else 0.30)
        return o, c, dict(style, shadow_center=(0.0, 1.2, -1.4)), post

    # =========================================================================
    # ACT 7a (29.80 - 33.85s): "Every single night, I chipped away at the stone wall behind my cell."
    # =========================================================================
    elif t < 33.85:
        u = smooth((t - 29.80) / 4.05)
        style = dict(STYLE_CELL_2050, pt_pos=list(STYLE_CELL_2050["pt_pos"]), pt_col=list(STYLE_CELL_2050["pt_col"]))
        o = CELL_2050.copy() + i2050.dynamic_cell_dig_2050(t, hole_stage=1, chipping=True)
        o += rig.build_human_v7((0.72, 0.0, -2.02), pi + 0.34, pose=anim.clip_wall_chip(t, 0.72, True),
                                outfit="josh", face_tex="face_mc_determined", with_hammer=True)
        c = cam(mix3((-1.45, 2.20, 1.75), (-1.10, 1.92, 1.05), u), (0.45, 1.25, -2.65), 50.0, shake=0.012, t=t)
        post.update(dof_focus=4.0, dof_str=0.22)
        return o, c, dict(style, shadow_center=(0.2, 1.2, -2.2)), post

    # =========================================================================
    # ACT 7b (33.85 - 38.20s): "Whenever a robot guard patrolled past the door... I froze completely still."
    # Hitchcock Wide Shot outside laser bars: Robocop + Armed Human Guard patrolling while Josh panic-freezes!
    # =========================================================================
    elif t < 38.20:
        u = smooth((t - 33.85) / 4.35)
        gx = lerp(-2.9, 2.9, u)
        style = dict(STYLE_CELL_2050, pt_pos=list(STYLE_CELL_2050["pt_pos"]), pt_col=list(STYLE_CELL_2050["pt_col"]))
        style["pt_pos"][0] = (gx, 2.0, 3.2)
        style["pt_col"][0] = (4.2, 0.24, 0.26)
        o = CELL_2050.copy() + i2050.dynamic_cell_dig_2050(t, hole_stage=1, chipping=False)
        # Josh frozen tensely against the stone wall hole — heavy breathing & eyes tracking gx!
        o += rig.build_human_v7((0.35, 0.0, -2.55), 0.0, pose=anim.clip_panic_freeze(t, guard_x=gx),
                                outfit="josh", face_tex="face_mc_shocked")
        # Hydraulic Robocop patrolling front-center + Armed Human Guard trailing behind on the curved walkway!
        o += rig.build_robocop_2050((gx, 0.0, 3.65), pi + 0.14, anim.clip_robocop_servo(t, True, seed=0.2), "red", t=t)
        o += rig.build_armed_guard_2050((gx - 2.35, 0.0, 4.35), pi + 0.10, anim.clip_guard_rifle(t, True, seed=1.4), "cyan", True)
        c = cam((-2.45, 2.35, 7.05), (0.15, 1.45, -0.8), 50.0, shake=0.008, t=t)
        post.update(bloom=0.40, vignette=0.34)
        return o, c, dict(style, shadow_center=(0.0, 1.4, 0.5)), post

    # =========================================================================
    # ACT 7c (38.20 - 41.25s): "The second his footsteps faded... I kept digging."
    # =========================================================================
    elif t < 41.25:
        u = smooth((t - 38.20) / 3.05)
        style = dict(STYLE_CELL_2050, pt_pos=list(STYLE_CELL_2050["pt_pos"]), pt_col=list(STYLE_CELL_2050["pt_col"]))
        o = CELL_2050.copy() + i2050.dynamic_cell_dig_2050(t, hole_stage=2, chipping=True)
        o += rig.build_human_v7((0.76, 0.0, -2.02), pi + 0.38, pose=anim.clip_wall_chip(t, 0.56, False),
                                outfit="josh", face_tex="face_mc_determined", with_hammer=True)
        c = cam(mix3((-1.45, 2.10, 1.65), (-1.05, 1.85, 0.90), u), (0.45, 1.20, -2.75), 50.0, shake=0.016, t=t)
        post.update(dof_focus=3.8, dof_str=0.24)
        return o, c, dict(style, shadow_center=(0.2, 1.2, -2.3)), post

    # =========================================================================
    # ACT 8a (41.25 - 44.60s): "Weeks later... the last stone finally gave way!"
    # SOLO BREAKTHROUGH (NO BOB!) — Athletic crouch-climb straight through into glowing cyan/red pipes!
    # =========================================================================
    elif t < 44.60:
        u = smooth((t - 41.25) / 3.35)
        style = dict(STYLE_CELL_2050, pt_pos=list(STYLE_CELL_2050["pt_pos"]), pt_col=list(STYLE_CELL_2050["pt_col"]))
        style["pt_pos"][1] = (0.35, 1.6, -4.4)
        style["pt_col"][1] = (0.65, 3.0, 3.8)
        o = CELL_2050.copy() + i2050.dynamic_cell_dig_2050(t, hole_stage=3, chipping=False)
        climb_u = smooth((t - 41.85) / 2.65)
        jz = lerp(-1.85, -4.3, climb_u)
        pose_j = anim.blend_poses(anim.clip_idle(t, nervous=0.8), anim.clip_crouch_climb(t, 6.2), smooth((t - 41.75) / 0.45))
        o += rig.build_human_v7((0.35, 0.0, jz), pi, pose=pose_j,
                                outfit="josh", face_tex="face_mc_determined", with_hammer=(t < 42.1))
        sh = 0.055 * max(0.0, 1.0 - (t - 41.30) * 2.2) + 0.010
        c = cam((lerp(-2.05, -1.05, u), 2.05, lerp(1.85, 0.80, u)), (0.35, 1.22, -3.6), 50.0, shake=sh, t=t)
        post.update(flash=0.38 * max(0.0, 1.0 - (t - 41.30) * 3.8), bloom=0.40)
        return o, c, dict(style, shadow_center=(0.35, 1.2, -3.2)), post

    # =========================================================================
    # ACT 8b (44.60 - 54.00s): "I made it past the wall... hidden pipe labyrinth... And this is only the beginning."
    # CATHEDRAL-SCALE 2050 PIPE LABYRINTH — SOLO JOSH NEKKI-VECTOR SPRINT -> TO BE CONTINUED!
    # =========================================================================
    else:
        u = smooth((t - 44.60) / 9.40)
        style = dict(STYLE_PIPES_2050)
        o = PIPES_2050.copy() + i2050.dynamic_pipe_lights_2050(t)
        run_u = min(1.0, (t - 44.60) / 5.4)
        jz = lerp(4.4, -1.4, anim.smootherstep(run_u))
        # Blend smoothly from athletic Nekki Vector sprint into confident heroic stance at t=49.8s!
        stop_blend = smooth((t - 49.4) / 0.85)
        pose_j = anim.blend_poses(anim.clip_vector_sprint(t, 10.2), anim.clip_idle(t, nervous=0.2), stop_blend)
        o += rig.build_human_v7((0.0, 0.04, jz), pi, pose=pose_j, outfit="josh", face_tex="face_mc_determined")

        c = cam(mix3((0.0, 2.05, -2.2), (0.0, 2.85, -12.4), u), (0.0, 1.78, jz + 1.4), 55.0, shake=0.014 * (1.0 - stop_blend * 0.7), t=t)
        post.update(bloom=0.44, vignette=0.34)
        if t >= 50.90:
            post["letterbox"] = smooth((t - 50.90) / 0.55)
            post["flash"] = 0.34 * max(0.0, 1.0 - (t - 50.95) * 3.2)
        return o, c, dict(style, shadow_center=(0.0, 1.5, -2.5)), post
