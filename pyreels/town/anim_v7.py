"""
Antigravity Python AAA Animation Engine v0.7 (anim_v7.py)
Blender / AAA Game-Grade Procedural Skeletal Kinematics, 12-Principles Motion Curves,
Pose Blending, Living Crowd AI Behaviors, and Physics-Based Drone Banking!
"""
import math
from math import pi, sin, cos

# 22-DOF Full Anatomical Skeleton Defaults
DEFAULT_POSE = {
    "hip_x": 0.0, "hip_y": 0.0, "hip_z": 0.0,
    "pelvis_yaw": 0.0, "pelvis_roll": 0.0, "pelvis_pitch": 0.0,
    "spine_yaw": 0.0, "spine_pitch": 0.0, "spine_roll": 0.0,
    "breath": 0.0,
    "head_yaw": 0.0, "head_pitch": 0.0, "head_roll": 0.0,
    "l_sh_x": 0.05, "l_sh_z": -0.07, "l_sh_y": 0.0, "l_elbow": 0.16,
    "r_sh_x": 0.05, "r_sh_z": 0.07,  "r_sh_y": 0.0, "r_elbow": 0.16,
    "l_hip_x": 0.0, "l_hip_z": 0.0, "l_knee": 0.04, "l_ankle": 0.0,
    "r_hip_x": 0.0, "r_hip_z": 0.0, "r_knee": 0.04, "r_ankle": 0.0,
}


def smoothstep(x):
    x = max(0.0, min(1.0, float(x)))
    return x * x * (3.0 - 2.0 * x)


def smootherstep(x):
    x = max(0.0, min(1.0, float(x)))
    return x * x * x * (x * (x * 6.0 - 15.0) + 10.0)


def make_pose(**overrides):
    p = dict(DEFAULT_POSE)
    p.update(overrides)
    return p


def blend_poses(p1, p2, alpha):
    """Smoothly blends any two 22-DOF skeletal poses (AAA animation state cross-fading)."""
    u = smoothstep(alpha)
    out = {}
    for k in DEFAULT_POSE:
        v1 = p1.get(k, DEFAULT_POSE[k])
        v2 = p2.get(k, DEFAULT_POSE[k])
        out[k] = v1 + (v2 - v1) * u
    return out


# ---------------------------------------------------------------------------
# 1. ORGANIC IDLE & BREATHING (Never frozen or robotic!)
# ---------------------------------------------------------------------------
def clip_idle(t, seed=0.0, nervous=0.0):
    br_freq = 2.0 + 1.8 * nervous
    breath = 0.5 + 0.5 * sin(t * br_freq + seed * 3.1)
    sway = sin(t * 0.95 + seed * 1.7) * 0.032
    head_scan = sin(t * (1.1 + nervous * 1.4) + seed * 4.3) * (0.16 + 0.22 * nervous)
    return make_pose(
        hip_x=sway,
        hip_y=-0.012 * breath,
        pelvis_roll=-sway * 0.9,
        spine_roll=sway * 0.7,
        spine_pitch=0.03 + 0.025 * breath,
        breath=breath * (1.0 + 0.7 * nervous),
        head_yaw=head_scan,
        head_pitch=0.03 * sin(t * 0.7 + seed),
        l_sh_x=0.06 + 0.03 * sin(t * 1.1 + seed),
        r_sh_x=0.06 - 0.03 * sin(t * 1.1 + seed),
        l_sh_z=-0.08 - 0.02 * breath,
        r_sh_z=0.08 + 0.02 * breath,
        l_elbow=0.18 + 0.05 * breath,
        r_elbow=0.18 + 0.05 * breath,
        l_knee=0.05 + max(0.0, sway) * 0.6,
        r_knee=0.05 + max(0.0, -sway) * 0.6,
    )


# ---------------------------------------------------------------------------
# 2. AAA BIOMECHANICAL WALK CYCLE (Pelvis sway, spine counter-twist, heel-toe!)
# ---------------------------------------------------------------------------
def clip_walk(t, speed=6.2, amp=0.92, heavy=0.0, seed=0.0):
    ph = t * speed + seed * 2.7
    s = sin(ph)
    c = cos(ph)

    # Asymmetric biomechanical leg arcs (high knee swing on forward pass, planted stance on back pass)
    l_lift = max(0.0, -c)
    r_lift = max(0.0, c)
    l_knee = 0.08 + (l_lift ** 1.35) * (0.78 * amp)
    r_knee = 0.08 + (r_lift ** 1.35) * (0.78 * amp)
    l_hip = -s * (0.48 * amp) - 0.40 * l_knee
    r_hip = s * (0.48 * amp) - 0.40 * r_knee

    # Realistic ankle plant & toe-off roll
    l_ankle = -(l_hip + l_knee) * 0.62 - 0.16 * max(0.0, s)
    r_ankle = -(r_hip + r_knee) * 0.62 - 0.16 * max(0.0, -s)

    # Vertical double-frequency bounce (lowest on heel strike, highest on mid-stance)
    bounce = -0.055 * amp * (1.0 - abs(c)) - 0.025 * heavy
    lat_shift = -0.042 * amp * c

    # Pelvis yaw + roll, COUNTER-ROTATED by upper spine twist (key to lifelike AAA walk!)
    pelv_yaw = -0.14 * amp * s
    pelv_roll = 0.07 * amp * c
    sp_yaw = 0.20 * amp * s
    sp_roll = -0.06 * amp * c

    # Overlapping natural arm swing (0.12 rad phase lag behind legs!)
    s_arm = sin(ph - 0.18)
    l_sh_x = s_arm * (0.50 * amp) + 0.06
    r_sh_x = -s_arm * (0.50 * amp) + 0.06
    l_el = 0.22 + max(0.0, -s_arm) * (0.42 * amp)
    r_el = 0.22 + max(0.0, s_arm) * (0.42 * amp)

    return make_pose(
        hip_x=lat_shift,
        hip_y=bounce,
        pelvis_yaw=pelv_yaw,
        pelvis_roll=pelv_roll,
        spine_yaw=sp_yaw,
        spine_roll=sp_roll,
        spine_pitch=0.08 * amp + 0.04 * heavy,
        breath=0.5 + 0.5 * sin(t * 2.6 + seed),
        head_yaw=-sp_yaw * 0.45 + 0.08 * sin(t * 1.1 + seed),
        head_pitch=-0.04 * amp,
        l_sh_x=l_sh_x, l_sh_z=-0.08 - 0.04 * heavy, l_elbow=l_el,
        r_sh_x=r_sh_x, r_sh_z=0.08 + 0.04 * heavy, r_elbow=r_el,
        l_hip_x=l_hip, l_knee=l_knee, l_ankle=l_ankle,
        r_hip_x=r_hip, r_knee=r_knee, r_ankle=r_ankle,
    )


# ---------------------------------------------------------------------------
# 3. NEKKI "VECTOR" ATHLETIC PARKOUR SPRINT!
# ---------------------------------------------------------------------------
def clip_vector_sprint(t, speed=10.5, seed=0.0):
    ph = t * speed + seed
    s = sin(ph)
    c = cos(ph)
    l_lift = max(0.0, -c)
    r_lift = max(0.0, c)

    l_knee = 0.18 + (l_lift ** 1.2) * 1.25
    r_knee = 0.18 + (r_lift ** 1.2) * 1.25
    l_hip = -s * 0.78 - 0.42 * l_knee
    r_hip = s * 0.78 - 0.42 * r_knee

    # Explosive airborne flight bounce!
    flight = 0.075 * (abs(s) ** 1.4) - 0.06
    pelv_yaw = -0.24 * s
    sp_yaw = 0.34 * s

    s_arm = sin(ph - 0.12)
    return make_pose(
        hip_x=-0.03 * c,
        hip_y=flight,
        pelvis_yaw=pelv_yaw,
        pelvis_roll=0.10 * c,
        spine_yaw=sp_yaw,
        spine_pitch=0.34 + 0.05 * abs(s),  # Signature Vector forward athletic sprint lean!
        spine_roll=-0.08 * c,
        breath=0.85,
        head_yaw=-sp_yaw * 0.55,
        head_pitch=-0.26,  # Eyes locked ahead down the tunnel!
        l_sh_x=s_arm * 0.92 - 0.18, l_sh_z=-0.10, l_elbow=1.08 + 0.25 * max(0.0, -s_arm),
        r_sh_x=-s_arm * 0.92 - 0.18, r_sh_z=0.10, r_elbow=1.08 + 0.25 * max(0.0, s_arm),
        l_hip_x=l_hip, l_knee=l_knee, l_ankle=-(l_hip + l_knee) * 0.55 - 0.22,
        r_hip_x=r_hip, r_knee=r_knee, r_ankle=-(r_hip + r_knee) * 0.55 - 0.22,
    )


# ---------------------------------------------------------------------------
# 4. 12-PRINCIPLES AAA WOODSHOP HAMMER STRIKE (Anticipation -> Snap -> Recoil!)
# ---------------------------------------------------------------------------
def clip_hammer_nail(t, cycle):
    """
    cycle in [0, 1):
      0.00..0.14 : Crisp impact & shock-absorption recoil!
      0.14..0.72 : Elastic anticipation wind-up (hips dip, spine coils right, right arm lifts high!)
      0.72..1.00 : Explosive snap-strike downward acceleration (u^3)!
    """
    if cycle < 0.14:
        # Impact shock recoil!
        u = cycle / 0.14
        recoil = sin(u * pi)
        lift = 0.04 * recoil
        torso_twist = -0.14 + 0.05 * recoil
        dip = -0.055 * recoil
        head_nod = 0.16 + 0.08 * recoil
    elif cycle < 0.72:
        # Smooth anticipation wind-up!
        u = smootherstep((cycle - 0.14) / 0.58)
        lift = u
        torso_twist = -0.14 + 0.40 * u
        dip = -0.03 * sin(u * pi)
        head_nod = 0.16 - 0.12 * u
    else:
        # Explosive cubic snap strike down onto nail!
        u = (cycle - 0.72) / 0.28
        snap = u * u * u
        lift = 1.0 - snap
        torso_twist = 0.26 - 0.40 * snap
        dip = -0.05 * snap
        head_nod = 0.04 + 0.12 * snap

    return make_pose(
        hip_y=dip,
        pelvis_yaw=torso_twist * 0.35,
        spine_yaw=torso_twist,
        spine_pitch=0.14 + 0.08 * (1.0 - lift),
        spine_roll=-0.06 * lift,
        breath=0.5 + 0.5 * sin(t * 3.0),
        head_yaw=-torso_twist * 0.45,
        head_pitch=head_nod,
        # Right arm holding RTRMAX Red Machinist Hammer!
        r_sh_x=-0.68 - 0.88 * lift,
        r_sh_z=0.12 + 0.10 * lift,
        r_elbow=0.52 + 0.42 * lift,
        # Left arm bracing heavy lumber plank firmly on workbench!
        l_sh_x=-0.82 - 0.04 * (1.0 - lift),
        l_sh_z=-0.16,
        l_elbow=0.62,
        l_hip_x=-0.12, l_knee=0.18 - dip * 2.5,
        r_hip_x=0.10,  r_knee=0.14 - dip * 2.5,
    )


# ---------------------------------------------------------------------------
# 5. SNEAKY NIGHT STONE-WALL CHIPPING + NERVOUS OVER-THE-SHOULDER GLANCES!
# ---------------------------------------------------------------------------
def clip_wall_chip(t, period=0.72, look_back=True):
    cycle = (t % period) / period
    if cycle < 0.16:
        recoil = sin((cycle / 0.16) * pi)
        lift = 0.05 * recoil
        twist = -0.16
        dip = -0.045 * recoil
    elif cycle < 0.74:
        u = smootherstep((cycle - 0.16) / 0.58)
        lift = u
        twist = -0.16 + 0.44 * u
        dip = -0.025 * sin(u * pi)
    else:
        u = ((cycle - 0.74) / 0.26) ** 3
        lift = 1.0 - u
        twist = 0.28 - 0.44 * u
        dip = -0.04 * u

    # Periodic nervous glance back over shoulder toward cell laser door!
    glance = 0.0
    if look_back:
        g_ph = (t % 3.4) / 3.4
        if 0.62 < g_ph < 0.88:
            glance = sin(((g_ph - 0.62) / 0.26) * pi) * 0.92

    return make_pose(
        hip_y=dip - 0.04,
        pelvis_yaw=twist * 0.30,
        spine_yaw=twist,
        spine_pitch=0.18 + 0.07 * (1.0 - lift),
        breath=0.6 + 0.4 * sin(t * 4.5),
        head_yaw=-twist * 0.35 + glance,
        head_pitch=0.08 * (1.0 - lift),
        r_sh_x=-0.70 - 0.85 * lift,
        r_sh_z=0.14 + 0.10 * lift,
        r_elbow=0.50 + 0.40 * lift,
        l_sh_x=-0.62, l_sh_z=-0.22, l_elbow=0.75,  # Bracing hand against stone wall!
        l_hip_x=-0.16, l_knee=0.26,
        r_hip_x=0.14,  r_knee=0.20,
    )


# ---------------------------------------------------------------------------
# 6. TENSE PANIC-FREEZE AGAINST STONE WALL (Hiding hammer, eyes tracking guard!)
# ---------------------------------------------------------------------------
def clip_panic_freeze(t, guard_x=0.0):
    # Heavy adrenaline chest breathing + subtle eye/head tracking of guard passing outside!
    breath = 0.5 + 0.5 * sin(t * 4.8)
    track_yaw = max(-0.48, min(0.48, guard_x * 0.15))
    return make_pose(
        hip_y=-0.02,
        spine_pitch=-0.05 + 0.02 * breath,  # Pressed flat back against stone wall!
        breath=breath * 1.45,
        head_yaw=track_yaw,
        head_pitch=-0.04,
        head_roll=-track_yaw * 0.14,
        # Both arms pulled tensely behind back hiding the red hammer!
        l_sh_x=0.38, l_sh_z=-0.06, l_elbow=0.55,
        r_sh_x=0.46, r_sh_z=0.06,  r_elbow=0.62,
        l_knee=0.06, r_knee=0.06,
    )


# ---------------------------------------------------------------------------
# 7. ATHLETIC CROUCH-CLIMB THROUGH STONE BREACH!
# ---------------------------------------------------------------------------
def clip_crouch_climb(t, speed=6.0):
    ph = t * speed
    s = sin(ph)
    c = cos(ph)
    return make_pose(
        hip_y=-0.26 + 0.04 * abs(s),
        pelvis_yaw=-0.18 * s,
        spine_yaw=0.20 * s,
        spine_pitch=0.48,  # Low athletic duck under jagged stone lintel!
        breath=0.75,
        head_pitch=-0.34,
        head_yaw=0.10 * sin(t * 2.4),
        l_sh_x=-0.78 + 0.30 * s, l_sh_z=-0.22, l_elbow=0.68,
        r_sh_x=-0.78 - 0.30 * s, r_sh_z=0.22,  r_elbow=0.68,
        l_hip_x=-0.55 - 0.38 * s, l_knee=0.92 + 0.25 * max(0.0, -c),
        r_hip_x=-0.55 + 0.38 * s, r_knee=0.92 + 0.25 * max(0.0, c),
    )


# ---------------------------------------------------------------------------
# 8. SEATED MESS HALL EATING POSE
# ---------------------------------------------------------------------------
def clip_seated_eat(t, seed=0.0, focused=False):
    bite = max(0.0, sin(t * 2.1 + seed * 3.0)) ** 2
    if focused:
        bite *= 0.55
    return make_pose(
        hip_y=-0.15,
        spine_pitch=0.14 + 0.08 * bite,
        breath=0.5 + 0.5 * sin(t * 2.0 + seed),
        head_yaw=0.18 * sin(t * 1.1 + seed * 2.3),
        head_pitch=0.18 - 0.10 * bite,
        r_sh_x=-0.62 - 0.42 * bite, r_sh_z=0.08, r_elbow=0.65 + 0.55 * bite,
        l_sh_x=-0.58, l_sh_z=-0.12, l_elbow=0.68,
        l_hip_x=-1.48, l_knee=1.48,
        r_hip_x=-1.48, r_knee=1.48,
    )


# ---------------------------------------------------------------------------
# 9. 2050 ARMED HUMAN SECURITY GUARD (Tactical Two-Handed Rifle Patrol!)
# ---------------------------------------------------------------------------
def clip_guard_rifle(t, walking=True, speed=5.0, seed=0.0):
    base = clip_walk(t, speed=speed, amp=0.78, heavy=0.6, seed=seed) if walking else clip_idle(t, seed=seed)
    scan = 0.28 * sin(t * 1.25 + seed * 2.1)
    # Lock upper body into tactical two-handed low-ready rifle combat stance!
    base.update(
        spine_yaw=base["spine_yaw"] * 0.35 + scan * 0.6,
        spine_pitch=0.08,
        head_yaw=scan * 0.9,
        head_pitch=0.04,
        # Right trigger hand holding rifle grip, left support hand cradling barrel shroud!
        r_sh_x=-0.62, r_sh_z=0.10, r_elbow=0.82,
        l_sh_x=-0.88, l_sh_z=-0.26, l_elbow=0.92,
    )
    return base


# ---------------------------------------------------------------------------
# 10. 2050 ROBOCOP HYDRAULIC SERVO GAIT!
# ---------------------------------------------------------------------------
def clip_robocop_servo(t, walking=True, speed=4.6, seed=0.0):
    if not walking:
        scan = 0.42 * sin(t * 1.5 + seed)
        return make_pose(
            spine_yaw=scan * 0.35, head_yaw=scan,
            l_sh_x=-0.12, r_sh_x=-0.12, l_sh_z=-0.12, r_sh_z=0.12,
            l_elbow=0.28, r_elbow=0.28,
        )
    # Slight servo step-quantization creates unmistakable heavy cybernetic weight!
    ph = t * speed + seed * 2.0
    s_raw = sin(ph)
    s = math.copysign(abs(s_raw) ** 0.78, s_raw)
    c = cos(ph)
    l_knee = 0.08 + max(0.0, -c) * 0.64
    r_knee = 0.08 + max(0.0, c) * 0.64
    return make_pose(
        hip_y=-0.04 * (1.0 - abs(c)),
        pelvis_yaw=-0.08 * s,
        spine_yaw=0.10 * s,
        spine_pitch=0.06,
        head_yaw=0.32 * sin(t * 1.6 + seed),
        l_sh_x=s * 0.32 - 0.08, l_sh_z=-0.14, l_elbow=0.34,
        r_sh_x=-s * 0.32 - 0.08, r_sh_z=0.14, r_elbow=0.34,
        l_hip_x=-s * 0.40 - 0.35 * l_knee, l_knee=l_knee,
        r_hip_x=s * 0.40 - 0.35 * r_knee, r_knee=r_knee,
    )


# ---------------------------------------------------------------------------
# 11. LIVING CROWD EXTRAS BEHAVIORS (40-60 Figüranlar!)
# ---------------------------------------------------------------------------
def clip_inmate_extra(t, behavior="idle", seed=0.0):
    if behavior == "walk":
        return clip_walk(t, speed=5.4 + (seed % 1.4), amp=0.82, seed=seed)
    elif behavior == "rail_lean":
        sway = sin(t * 0.85 + seed * 2.0) * 0.04
        return make_pose(
            hip_x=sway,
            spine_pitch=0.26,
            head_yaw=0.24 * sin(t * 0.9 + seed * 3.1),
            head_pitch=0.10,
            l_sh_x=-0.78, l_sh_z=-0.16, l_elbow=0.85,
            r_sh_x=-0.78, r_sh_z=0.16,  r_elbow=0.85,
            l_knee=0.10, r_knee=0.08,
        )
    elif behavior == "chat":
        g1 = sin(t * 2.8 + seed * 4.0)
        g2 = cos(t * 1.9 + seed * 2.3)
        return make_pose(
            hip_x=0.028 * g2,
            spine_yaw=0.12 * g2,
            head_yaw=0.20 * sin(t * 1.7 + seed),
            head_pitch=0.10 * sin(t * 3.4 + seed),
            l_sh_x=-0.42 - 0.24 * max(0.0, g1), l_sh_z=-0.16, l_elbow=0.72 + 0.22 * g1,
            r_sh_x=-0.36 - 0.26 * max(0.0, -g1), r_sh_z=0.16, r_elbow=0.68 - 0.20 * g1,
            l_knee=0.06, r_knee=0.08,
        )
    elif behavior == "squat":
        u = 0.5 + 0.5 * sin(t * 2.4 + seed * 3.0)
        return make_pose(
            hip_y=-0.42 * u,
            spine_pitch=0.28 * u,
            l_sh_x=-1.15 * u, l_elbow=0.25,
            r_sh_x=-1.15 * u, r_elbow=0.25,
            l_hip_x=-1.05 * u, l_knee=1.75 * u,
            r_hip_x=-1.05 * u, r_knee=1.75 * u,
        )
    elif behavior == "shop_work":
        cy = ((t * 1.45 + seed) % 1.0)
        return clip_hammer_nail(t + seed, cy)
    elif behavior == "eat":
        return clip_seated_eat(t, seed=seed)
    return clip_idle(t, seed=seed)


# ---------------------------------------------------------------------------
# 12. PHYSICS-BASED DRONE BANKING KINEMATICS!
# ---------------------------------------------------------------------------
def drone_flight_state(pos_fn, t):
    """Computes smooth aerodynamic yaw, pitch-into-thrust & lateral banking roll from trajectory derivatives!"""
    dt = 0.05
    p0 = pos_fn(t - dt)
    p1 = pos_fn(t)
    p2 = pos_fn(t + dt)
    vx, vy, vz = (p2[0] - p0[0]) / (2 * dt), (p2[1] - p0[1]) / (2 * dt), (p2[2] - p0[2]) / (2 * dt)
    ax = (p2[0] - 2 * p1[0] + p0[0]) / (dt * dt)
    az = (p2[2] - 2 * p1[2] + p0[2]) / (dt * dt)
    speed_xz = math.hypot(vx, vz)
    yaw = math.atan2(vx, vz) if speed_xz > 0.08 else 0.0
    # Pitch forward proportionally to horizontal speed, roll into lateral centripetal acceleration!
    pitch = min(0.32, speed_xz * 0.055) + 0.04 * sin(t * 2.8)
    lat_a = ax * cos(yaw) - az * sin(yaw)
    roll = max(-0.36, min(0.36, -lat_a * 0.06)) + 0.03 * cos(t * 2.3)
    bob_y = 0.14 * sin(t * 3.1 + p1[0] * 0.3)
    return (p1[0], p1[1] + bob_y, p1[2]), yaw, pitch, roll
