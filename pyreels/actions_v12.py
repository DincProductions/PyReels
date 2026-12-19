"""PyReels v1.2 Expanded Action Library — 56 new distinct procedural actions (105 total with town base)."""
from __future__ import annotations

from math import cos, pi, sin
from typing import Any

import numpy as np

V12_ACTION_CATALOG: dict[str, dict[str, Any]] = {
    # Locomotion (14)
    "fast_walk": {"category": "Locomotion", "default_mood": "focus", "locomotion": True, "speed": 1.85},
    "sprint": {"category": "Locomotion", "default_mood": "exert", "locomotion": True, "speed": 4.4},
    "backward_walk": {"category": "Locomotion", "default_mood": "worried", "locomotion": True, "speed": -0.95},
    "turn_in_place": {"category": "Locomotion", "default_mood": "focus", "locomotion": False},
    "land": {"category": "Locomotion", "default_mood": "exert", "locomotion": False},
    "crouch": {"category": "Locomotion", "default_mood": "focus", "locomotion": False},
    "crawl": {"category": "Locomotion", "default_mood": "exert", "locomotion": True, "speed": 0.55},
    "stumble": {"category": "Locomotion", "default_mood": "shock", "locomotion": True, "speed": 0.9},
    "jog": {"category": "Locomotion", "default_mood": "focus", "locomotion": True, "speed": 2.4},
    "tiptoe": {"category": "Locomotion", "default_mood": "worried", "locomotion": True, "speed": 0.55},
    "climb": {"category": "Locomotion", "default_mood": "exert", "locomotion": False},
    "vault": {"category": "Locomotion", "default_mood": "exert", "locomotion": True, "speed": 2.1},
    "slide": {"category": "Locomotion", "default_mood": "exert", "locomotion": True, "speed": 2.5},
    "backpedal": {"category": "Locomotion", "default_mood": "shock", "locomotion": True, "speed": -1.35},
    # Social Interaction (14)
    "point": {"category": "Social Interaction", "default_mood": "focus", "locomotion": False},
    "hug": {"category": "Social Interaction", "default_mood": "happy", "locomotion": False},
    "nod": {"category": "Social Interaction", "default_mood": "happy", "locomotion": False},
    "shake_head": {"category": "Social Interaction", "default_mood": "worried", "locomotion": False},
    "facepalm": {"category": "Social Interaction", "default_mood": "tired", "locomotion": False},
    "sit": {"category": "Social Interaction", "default_mood": "neutral", "locomotion": False},
    "stand_up": {"category": "Social Interaction", "default_mood": "focus", "locomotion": False},
    "talk": {"category": "Social Interaction", "default_mood": "neutral", "locomotion": False},
    "talk_excited": {"category": "Social Interaction", "default_mood": "happy", "locomotion": False},
    "talk_whisper": {"category": "Social Interaction", "default_mood": "worried", "locomotion": False},
    "beckon": {"category": "Social Interaction", "default_mood": "smirk", "locomotion": False},
    "stop_gesture": {"category": "Social Interaction", "default_mood": "focus", "locomotion": False},
    "thumbs_up": {"category": "Social Interaction", "default_mood": "happy", "locomotion": False},
    "whisper": {"category": "Social Interaction", "default_mood": "focus", "locomotion": False},
    # Emotional Acting (14)
    "nervous": {"category": "Emotional Acting", "default_mood": "worried", "locomotion": False},
    "terrified": {"category": "Emotional Acting", "default_mood": "shock", "locomotion": False},
    "angry": {"category": "Emotional Acting", "default_mood": "angry", "locomotion": False},
    "crying": {"category": "Emotional Acting", "default_mood": "worried", "locomotion": False},
    "laughing": {"category": "Emotional Acting", "default_mood": "happy", "locomotion": False},
    "disappointed": {"category": "Emotional Acting", "default_mood": "tired", "locomotion": False},
    "confused": {"category": "Emotional Acting", "default_mood": "worried", "locomotion": False},
    "excited": {"category": "Emotional Acting", "default_mood": "happy", "locomotion": False},
    "suspicious": {"category": "Emotional Acting", "default_mood": "focus", "locomotion": False},
    "embarrassed": {"category": "Emotional Acting", "default_mood": "worried", "locomotion": False},
    "shocked": {"category": "Emotional Acting", "default_mood": "shock", "locomotion": False},
    "relieved": {"category": "Emotional Acting", "default_mood": "happy", "locomotion": False},
    "startled": {"category": "Emotional Acting", "default_mood": "shock", "locomotion": False},
    "defeated": {"category": "Emotional Acting", "default_mood": "tired", "locomotion": False},
    # Object Interaction (14)
    "pick_up": {"category": "Object Interaction", "default_mood": "focus", "locomotion": False},
    "put_down": {"category": "Object Interaction", "default_mood": "neutral", "locomotion": False},
    "push": {"category": "Object Interaction", "default_mood": "exert", "locomotion": False},
    "pull": {"category": "Object Interaction", "default_mood": "exert", "locomotion": False},
    "open_door": {"category": "Object Interaction", "default_mood": "focus", "locomotion": False},
    "close_door": {"category": "Object Interaction", "default_mood": "neutral", "locomotion": False},
    "drink": {"category": "Object Interaction", "default_mood": "happy", "locomotion": False},
    "eat": {"category": "Object Interaction", "default_mood": "happy", "locomotion": False},
    "use_phone": {"category": "Object Interaction", "default_mood": "focus", "locomotion": False},
    "hold_flashlight": {"category": "Object Interaction", "default_mood": "focus", "locomotion": False},
    "enter_vehicle": {"category": "Object Interaction", "default_mood": "focus", "locomotion": False},
    "exit_vehicle": {"category": "Object Interaction", "default_mood": "focus", "locomotion": False},
    "hand_off": {"category": "Object Interaction", "default_mood": "focus", "locomotion": False},
    "inspect_item": {"category": "Object Interaction", "default_mood": "focus", "locomotion": False},
}


def is_v12_action(name: str) -> bool:
    return name in V12_ACTION_CATALOG


def evaluate_v12_action(a: dict[str, Any], t: float, duration: float):
    """Evaluate any of the 56 v1.2 procedural actions, returning (pos, yaw, scale, pose_dict)."""
    from .backends import get_backend

    ramp, travel, classic = get_backend("town").get_motion_helpers()

    m = a.get("action", "idle")
    cfg = dict(a, action="idle", pose={}, gesture=None)
    pos, yaw, scale, p = classic(cfg, t, duration)
    dur = max(0.05, float(duration))
    u = max(0.0, min(1.0, t / dur))
    cycles = max(0.1, float(a.get("cycles", 1.0)))
    q = ((t + float(a.get("phase", 0.0))) * cycles / dur) % 1.0
    h = 2.0 * pi * q
    s1, c1 = sin(h), cos(h)
    rise = 0.5 - 0.5 * c1
    p["plant"] = True

    meta = V12_ACTION_CATALOG[m]
    if meta.get("locomotion"):
        spd = float(meta.get("speed", 1.2))
        sign = -1.0 if spd < 0 else 1.0
        length = float(a.get("distance", abs(spd) * dur * scale)) / max(1e-4, scale)
        r = 0.16
        d = length * (u * u / (2 * r) if u < r else (u - r / 2 if u < 1 - r else 1 - r - (1 - u) ** 2 / (2 * r))) / (1 - r)
        run_fac = 1.0 if m in ("sprint", "jog", "vault", "slide") else 0.25
        stride = 1.85 if m == "sprint" else (0.72 if m in ("tiptoe", "crawl") else 1.25)
        p = travel(t, d, length, run_fac, stride)
        if sign < 0:
            for k in ("l", "r"):
                fx, fy, fz = p[k + "_foot"]
                p[k + "_foot"] = (fx, fy, -fz)
            p.update(spine_pitch=-0.10, head_pitch=0.08)
        pos = pos + scale * sign * d * np.array([sin(yaw), 0.0, cos(yaw)])

    # Distinct kinematic styling per action
    if m == "sprint":
        p.update(spine_pitch=p["spine_pitch"] + 0.24, head_pitch=-0.18, l_elbow=1.55, r_elbow=1.55)
    elif m == "fast_walk":
        p.update(spine_pitch=p["spine_pitch"] + 0.09, l_elbow=0.72, r_elbow=0.72)
    elif m == "jog":
        p.update(spine_pitch=p["spine_pitch"] + 0.12, l_elbow=1.18, r_elbow=1.18)
    elif m == "tiptoe":
        p.update(hip_y=p["hip_y"] + 0.06, spine_pitch=0.14, l_sh_z=-0.55, r_sh_z=0.55)
    elif m == "crawl":
        p.update(hip_y=-0.62, spine_pitch=1.08, head_pitch=-0.62, l_goal=(-0.30, 0.35 + 0.12 * s1, 0.58), r_goal=(0.30, 0.35 - 0.12 * s1, 0.58))
    elif m == "stumble":
        wob = sin(2.0 * h)
        p.update(spine_pitch=0.38 + 0.18 * wob, spine_roll=0.28 * s1, hip_y=-0.22 - 0.12 * abs(s1), l_sh_z=-1.2, r_sh_z=1.1)
    elif m == "vault":
        arc = max(0.0, sin(pi * u))
        pos[1] += scale * 0.52 * arc
        p.update(spine_pitch=0.42 * arc, l_goal=(-0.32, 1.05, 0.45), r_goal=(0.32, 1.05, 0.45))
    elif m == "slide":
        p.update(hip_y=-0.46, spine_pitch=-0.38, l_foot=(-0.22, 0.16, 0.58), r_foot=(0.24, 0.14, -0.26))
    elif m == "turn_in_place":
        yaw = yaw + pi * u
        p.update(spine_yaw=0.22 * sin(pi * u), head_yaw=0.35 * sin(pi * u))
    elif m == "land":
        dip = sin(pi * min(1.0, u * 1.4))
        p.update(hip_y=-0.38 * dip, spine_pitch=0.45 * dip, head_pitch=-0.25 * dip, l_sh_z=-0.65 * dip, r_sh_z=0.65 * dip)
    elif m == "crouch":
        p.update(hip_y=-0.44, hip_z=-0.16, spine_pitch=0.48, head_pitch=-0.34, l_foot=(-0.26, 0.14, 0.12), r_foot=(0.26, 0.14, -0.10))
    elif m == "climb":
        p.update(hip_y=-0.10 + 0.08 * s1, l_goal=(-0.28, 1.95 + 0.25 * s1, 0.45), r_goal=(0.28, 1.95 - 0.25 * s1, 0.45), spine_pitch=0.18)
    elif m == "point":
        p.update(spine_yaw=-0.16, head_yaw=0.14, r_goal=(0.22, 1.72, 0.78), r_curl=0.25, r_tool=-1.55)
    elif m == "hug":
        p.update(spine_pitch=0.16 * rise, l_goal=(-0.22, 1.56, 0.62 * (0.4 + 0.6 * rise)), r_goal=(0.22, 1.56, 0.62 * (0.4 + 0.6 * rise)), l_curl=0.55, r_curl=0.55)
    elif m == "nod":
        p.update(head_pitch=0.26 * sin(2.0 * h), spine_pitch=0.05 * sin(2.0 * h))
    elif m == "shake_head":
        p.update(head_yaw=0.36 * sin(2.0 * h), head_roll=-0.06 * sin(2.0 * h))
    elif m == "facepalm":
        p.update(head_pitch=0.24 * rise, spine_pitch=0.12 * rise, r_goal=(0.06, 2.08, 0.42), r_curl=0.15)
    elif m == "sit":
        p.update(hip_y=-0.46, hip_z=-0.24, spine_pitch=0.08, l_foot=(-0.20, 0.14, 0.36), r_foot=(0.20, 0.14, 0.36), l_elbow=0.95, r_elbow=0.95)
    elif m == "stand_up":
        k = 1.0 - ramp(u, 0.1, 0.85)
        p.update(hip_y=-0.46 * k, hip_z=-0.22 * k, spine_pitch=0.35 * sin(pi * u))
    elif m == "talk":
        p.update(head_yaw=0.14 * s1, head_pitch=0.06 * c1, spine_yaw=0.09 * s1,
                 l_goal=(-0.34, 1.46 + 0.08 * s1, 0.46), r_goal=(0.34, 1.52 + 0.09 * c1, 0.48), l_curl=0.22, r_curl=0.22)
    elif m == "talk_excited":
        p.update(head_yaw=0.22 * s1, spine_pitch=-0.05 + 0.08 * c1,
                 l_goal=(-0.44, 1.66 + 0.15 * s1, 0.52), r_goal=(0.44, 1.68 + 0.15 * c1, 0.52), l_curl=0.15, r_curl=0.15)
    elif m == "talk_whisper" or m == "whisper":
        p.update(spine_pitch=0.22, head_yaw=-0.18, r_goal=(0.14, 1.88, 0.46), r_curl=0.12)
    elif m == "beckon":
        p.update(r_goal=(0.32, 1.72, 0.56 - 0.14 * rise), r_curl=0.2 + 0.5 * rise, head_pitch=-0.06)
    elif m == "stop_gesture":
        p.update(spine_pitch=-0.06, r_goal=(0.26, 1.78, 0.72), r_curl=0.05, r_tool=-0.2)
    elif m == "thumbs_up":
        p.update(r_goal=(0.34, 1.68, 0.58), r_curl=0.92, head_roll=0.08, spine_yaw=-0.1)
    elif m == "nervous":
        p.update(hip_x=0.05 * sin(3 * h), head_yaw=0.32 * sin(2 * h), spine_pitch=0.12, l_goal=(-0.18, 1.42, 0.42), r_goal=(0.18, 1.42, 0.42), l_curl=0.65, r_curl=0.65)
    elif m == "terrified":
        p.update(hip_y=-0.22, spine_pitch=-0.20, head_yaw=0.42 * sin(3 * h), l_goal=(-0.38, 1.98, 0.44), r_goal=(0.38, 1.98, 0.44), breath=1.4)
    elif m == "angry":
        p.update(spine_pitch=0.18, head_pitch=0.14, l_sh_z=-0.38, r_sh_z=0.38, l_elbow=0.95, r_elbow=0.95, l_curl=1.0, r_curl=1.0, hip_y=-0.08)
    elif m == "crying":
        p.update(hip_y=-0.12, spine_pitch=0.30 + 0.04 * sin(4 * h), head_pitch=0.25, l_goal=(-0.16, 1.86, 0.44), r_goal=(0.16, 1.86, 0.44))
    elif m == "laughing":
        p.update(spine_pitch=-0.12 + 0.16 * s1, head_pitch=-0.22 + 0.12 * s1, hip_y=-0.06 + 0.04 * cos(4 * h), r_goal=(0.14, 1.38, 0.36))
    elif m == "disappointed":
        p.update(hip_y=-0.09, spine_pitch=0.24, head_pitch=0.32, head_roll=0.12, l_sh_z=-0.06, r_sh_z=0.06)
    elif m == "confused":
        p.update(head_roll=0.26, head_yaw=-0.14, r_goal=(0.24, 2.08, 0.24), l_goal=(-0.38, 1.38, 0.36))
    elif m == "excited":
        pos[1] += scale * 0.16 * max(0.0, sin(2 * h))
        p.update(l_sh_z=-2.1 * rise, r_sh_z=2.1 * rise, head_pitch=-0.18 * rise)
    elif m == "suspicious":
        p.update(spine_yaw=0.24, head_yaw=-0.26, head_pitch=0.08, l_goal=(-0.22, 1.44, 0.36), r_goal=(0.22, 1.44, 0.36))
    elif m == "embarrassed":
        p.update(head_pitch=0.28, head_yaw=0.18, spine_roll=-0.08, r_goal=(0.22, 2.12, -0.06))
    elif m == "shocked":
        p.update(spine_pitch=-0.22, hip_y=-0.15, l_goal=(-0.44, 1.72, 0.48), r_goal=(0.44, 1.72, 0.48), l_curl=0.08, r_curl=0.08)
    elif m == "relieved":
        p.update(spine_pitch=0.10 * rise, head_pitch=-0.18 * (1 - rise), breath=1.2 * (1 - rise), r_goal=(0.12, 1.62, 0.36))
    elif m == "startled":
        jolt = sin(pi * min(1.0, u * 2.2))
        p.update(hip_y=-0.24 * jolt, spine_pitch=-0.24 * jolt, head_yaw=0.55 * jolt, l_goal=(-0.42, 1.82, 0.45), r_goal=(0.42, 1.82, 0.45))
    elif m == "defeated":
        p.update(hip_y=-0.28, spine_pitch=0.52, head_pitch=0.42, l_sh_z=-0.08, r_sh_z=0.08)
    elif m == "pick_up":
        bend = sin(pi * u)
        p.update(hip_y=-0.42 * bend, spine_pitch=0.78 * bend, head_pitch=0.22 * bend,
                 r_goal=(0.20, 1.35 - 0.92 * bend, 0.48 + 0.14 * bend), r_curl=0.2 + 0.75 * ramp(u, 0.45, 0.65))
    elif m == "put_down":
        bend = sin(pi * u)
        p.update(hip_y=-0.38 * bend, spine_pitch=0.68 * bend,
                 r_goal=(0.22, 1.28 - 0.72 * bend, 0.52), r_curl=0.85 * (1.0 - ramp(u, 0.45, 0.65)))
    elif m == "push":
        p.update(spine_pitch=0.34, hip_y=-0.14, l_goal=(-0.26, 1.54, 0.72 + 0.12 * rise), r_goal=(0.26, 1.54, 0.72 + 0.12 * rise), l_curl=0.1, r_curl=0.1)
    elif m == "pull":
        p.update(spine_pitch=-0.22 * rise, hip_y=-0.16, l_goal=(-0.22, 1.48, 0.74 - 0.34 * rise), r_goal=(0.22, 1.48, 0.74 - 0.34 * rise), l_curl=0.95, r_curl=0.95)
    elif m == "open_door":
        p.update(spine_yaw=0.28 * rise, r_goal=(0.30, 1.24, 0.64 - 0.24 * rise), r_curl=0.85)
    elif m == "close_door":
        p.update(spine_yaw=-0.24 * rise, r_goal=(0.30, 1.24, 0.42 + 0.28 * rise), r_curl=0.80)
    elif m == "drink":
        sip = sin(pi * u)
        p.update(head_pitch=-0.22 * sip, r_goal=(0.10, 1.55 + 0.36 * sip, 0.46), r_curl=0.92)
    elif m == "eat":
        bite = 0.5 - 0.5 * cos(2 * h)
        p.update(head_pitch=0.12 * bite, r_goal=(0.08, 1.52 + 0.32 * bite, 0.44), l_goal=(-0.18, 1.36, 0.44), r_curl=0.82)
    elif m == "use_phone":
        p.update(head_pitch=0.38, l_goal=(-0.14, 1.60, 0.50), r_goal=(0.14, 1.60, 0.50), l_curl=0.55, r_curl=0.45)
    elif m == "hold_flashlight":
        sweep = 0.28 * sin(h)
        p.update(spine_yaw=sweep * 0.45, head_yaw=sweep * 0.65,
                 r_goal=(0.34 + 0.14 * sweep, 1.58, 0.68), r_curl=0.95, r_tool=-1.52)
    elif m == "enter_vehicle":
        p.update(hip_y=-0.38 * u, spine_pitch=0.32 * sin(pi * u), spine_yaw=0.55 * u, r_goal=(0.36, 1.28, 0.52))
    elif m == "exit_vehicle":
        k = 1.0 - u
        p.update(hip_y=-0.38 * k, spine_pitch=0.32 * sin(pi * u), spine_yaw=-0.45 * k)
    elif m == "hand_off":
        reach_u = sin(pi * min(1.0, u * 1.15))
        p.update(spine_pitch=0.14 * reach_u, r_goal=(0.18, 1.48, 0.44 + 0.36 * reach_u), r_curl=0.85 * (1.0 - ramp(u, 0.52, 0.72)))
    elif m == "inspect_item":
        p.update(head_pitch=0.26, head_yaw=0.14 * s1, l_goal=(-0.12, 1.56, 0.48), r_goal=(0.14, 1.58 + 0.04 * c1, 0.48), l_curl=0.65, r_curl=0.75)

    return pos, yaw, scale, p
