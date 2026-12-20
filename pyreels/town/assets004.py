"""
Production 004 — Research-Grounded 3D Hero Models & Dynamic City Lights:
  1. APEX-04 Sci-Fi Police Security Drone (Armored Orb + 4 Ducted Rotors + Gimbal Scanner Lens + Laser Rings)
  2. UNIT-04 Articulated Robotic Police Officer (Robocop Armor + Hydraulic Joints + Dynamic LED Visor + Stun Baton)
  3. Stylized City Pedestrians (Freeze mid-stride on siren!)
  4. Dynamic City Lights (Streetlamps, Traffic Lights, Precinct Beacons, Police Cruiser Red/Blue Lightbars)
  5. Diegetic 3D Dashboards & Street Countdown Screens
"""
import math
from . import models3d as m
from . import assets003 as a

NAVY = (0.09, 0.16, 0.29)
CHARCOAL = (0.11, 0.13, 0.16)
ARMOR_WHITE = (0.86, 0.89, 0.93)
TITANIUM = (0.36, 0.40, 0.46)
HAZARD_YEL = (0.96, 0.76, 0.10)

MODE_COLORS = {
    'blue':  (0.14, 0.72, 1.00),
    'amber': (1.00, 0.68, 0.12),
    'green': (0.16, 1.00, 0.45),
    'red':   (1.00, 0.10, 0.12),
}


# ---------------------------------------------------------------------------
# 1. APEX-04 SCI-FI POLICE SECURITY DRONE
# ---------------------------------------------------------------------------
def police_drone(pos=(0, 2.2, 0), yaw=0.0, pitch=0.0, t=0.0, mode='red', scan_beam=False, scale=1.0):
    """
    Research-based hybrid Orb/Quad Police Interceptor Drone:
      - Matte charcoal & gloss white segmented shell armor + yellow hazard markings
      - 4 angled ducted-fan thrusters with spinning carbon blades & rim LEDs
      - Spherical under-slung optical gimbal + multi-ring metallic lens + pulsing status core
      - Optional volumetric laser scan rings projecting forward
    """
    o = []
    hover = 0.06 * math.sin(t * 4.2 + pos[0] * 1.7)
    roll = 0.04 * math.sin(t * 2.6 + pos[2])
    root = (
        m.mat4_translate(pos[0], pos[1] + hover, pos[2])
        @ m.mat4_rot_y(yaw)
        @ m.mat4_rot_x(pitch)
        @ m.mat4_rot_z(roll)
        @ m.mat4_scale(scale, scale, scale)
    )

    eye_col = MODE_COLORS.get(mode, MODE_COLORS['red'])
    pulse = 1.65 + 0.65 * math.sin(t * (14.0 if mode == 'red' else 5.0))

    # Central armored orb fuselage
    a.part(o, (0, 0.02, 0), (0.86, 0.56, 0.96), CHARCOAL, 'sphere', parent=root, rough=0.35, metal=0.45)
    # Gloss white upper police shell fairing
    a.part(o, (0, 0.17, -0.02), (0.76, 0.30, 0.84), ARMOR_WHITE, 'rbox', parent=root, rough=0.22, metal=0.18)
    # Navy tactical center ridge + antenna
    a.part(o, (0, 0.32, -0.06), (0.28, 0.11, 0.66), NAVY, 'rbox', parent=root, rough=0.32, metal=0.35)
    a.part(o, (-0.10, 0.52, -0.26), (0.028, 0.34, 0.028), TITANIUM, 'cyl', rot=(-0.18, 0, 0), parent=root, metal=0.8)
    a.part(o, (0.10, 0.45, -0.24), (0.024, 0.22, 0.024), TITANIUM, 'cyl', rot=(-0.12, 0, 0), parent=root, metal=0.8)
    # Top mini police strobe beacon (alternating red/blue when active!)
    strobe_col = (1.0, 0.12, 0.14) if (int(t * 8) % 2 == 0 or mode == 'red') else (0.14, 0.56, 1.0)
    a.part(o, (0, 0.39, 0.06), (0.22, 0.06, 0.08), strobe_col, 'rbox', parent=root, glow=1.7, rough=0.15)

    # Yellow/Black hazard side chevrons & cooling louver vents
    for sgn in (-1, 1):
        a.part(o, (sgn * 0.41, 0.12, 0.08), (0.06, 0.09, 0.36), HAZARD_YEL, 'box', parent=root, rough=0.35)
        for v in range(3):
            a.part(o, (sgn * 0.36, 0.06, -0.24 - v * 0.09), (0.10, 0.04, 0.05), (0.05, 0.06, 0.08), 'box', parent=root)

    # 4 Articulated Outrigger Arms + Shrouded Ducted Rotors
    for sx in (-1, 1):
        for sz in (-1, 1):
            ax, az = sx * 0.68, sz * 0.52
            # Carbon strut arm
            ang_y = math.atan2(ax, az)
            a.part(o, (ax * 0.52, 0.08, az * 0.52), (0.11, 0.08, 0.62), TITANIUM, 'rbox',
                   rot=(0, ang_y, 0), parent=root, rough=0.3, metal=0.7)
            # Ducted rotor shroud (outer ring + dark inner hollow)
            a.part(o, (ax, 0.10, az), (0.50, 0.12, 0.50), CHARCOAL, 'cyl', parent=root, rough=0.32, metal=0.5)
            a.part(o, (ax, 0.11, az), (0.40, 0.13, 0.40), (0.05, 0.06, 0.08), 'cyl', parent=root, rough=0.7)
            # Glowing rotor rim accent
            a.part(o, (ax, 0.04, az), (0.43, 0.03, 0.43), eye_col, 'cyl', parent=root, glow=0.95)
            # Spinning high-speed twin carbon blades
            spin = t * 34.0 * (sx * sz)
            a.part(o, (ax, 0.13, az), (0.37, 0.02, 0.06), (0.22, 0.24, 0.28), 'box',
                   rot=(0, spin, 0), parent=root, rough=0.25, metal=0.6)
            a.part(o, (ax, 0.13, az), (0.06, 0.02, 0.37), (0.22, 0.24, 0.28), 'box',
                   rot=(0, spin, 0), parent=root, rough=0.25, metal=0.6)

    # Under-slung Optical Scanner Gimbal (+Z is front looking direction!)
    a.part(o, (0, -0.14, 0.36), (0.42, 0.36, 0.36), CHARCOAL, 'sphere', parent=root, rough=0.25, metal=0.65)
    # Anodized metallic lens bezel
    a.part(o, (0, -0.14, 0.50), (0.30, 0.30, 0.10), TITANIUM, 'cyl', rot=(math.pi / 2, 0, 0),
           parent=root, rough=0.2, metal=0.88)
    # Smoked glass inner aperture
    a.part(o, (0, -0.14, 0.53), (0.23, 0.23, 0.06), (0.03, 0.04, 0.06), 'cyl', rot=(math.pi / 2, 0, 0),
           parent=root, rough=0.08, metal=0.5)
    # Glowing Core Scanner Eye!
    a.part(o, (0, -0.14, 0.55), (0.14, 0.14, 0.05), eye_col, 'sphere', parent=root, glow=pulse, rough=0.1)
    # Micro-lidar sensor dots flanking lens
    for sgn in (-1, 1):
        a.part(o, (sgn * 0.21, -0.05, 0.45), (0.05, 0.05, 0.05), eye_col, 'sphere', parent=root, glow=1.1)

    # Volumetric-style Laser Scanner Rings projecting out toward the subject!
    if scan_beam:
        for k in range(4):
            phase = ((t * 1.8 + k * 0.25) % 1.0)
            dist = 0.75 + phase * 1.9
            rad = 0.16 + phase * 0.52
            # 4 segmented arc bars forming a crisp sci-fi scanning ring
            for seg in range(4):
                ang = seg * math.pi * 0.5 + t * 2.2
                rx = math.cos(ang) * rad
                ry = -0.14 + math.sin(ang) * rad
                a.part(o, (rx, ry, dist), (rad * 0.55, 0.025, 0.025), eye_col, 'box',
                       rot=(0, 0, ang + math.pi / 2), parent=root, glow=1.55 * (1.0 - phase * 0.45))

    return o


# ---------------------------------------------------------------------------
# 2. UNIT-04 ARTICULATED ROBOTIC POLICE OFFICER (ROBOCOP / MECH ENFORCER)
# ---------------------------------------------------------------------------
def robocop(pos=(0, 0, 0), yaw=0.0, t=0.0, mode='blue', pose=None, scale=1.08):
    """
    Research-based Sci-Fi Robotic Police Officer:
      - Heroic broad armored chest & squared shoulder pauldrons (Midnight Navy + Stark White + Yellow accents)
      - Exposed dark-titanium mechanical joints at elbows & knees
      - Aerodynamic riot helmet + speaker faceplate + glowing horizontal LED Visor Bar
      - Glowing tactical stun-baton in right hand
    """
    pose = pose or {}
    walk_p = pose.get('walk', 0.0)
    walk_amp = pose.get('walk_amp', 0.0)
    l_leg_x = pose.get('l_leg_x', -math.sin(walk_p) * 0.55 * walk_amp)
    r_leg_x = pose.get('r_leg_x', math.sin(walk_p) * 0.55 * walk_amp)
    l_arm_x = pose.get('l_arm_x', math.sin(walk_p) * 0.45 * walk_amp)
    r_arm_x = pose.get('r_arm_x', -math.sin(walk_p) * 0.45 * walk_amp)
    head_yaw = pose.get('head_yaw', 0.0)
    bob = abs(math.sin(walk_p)) * 0.04 * walk_amp

    visor_col = MODE_COLORS.get(mode, MODE_COLORS['blue'])
    visor_glow = 2.2 if mode == 'red' else 1.5

    root = m.mat4_translate(pos[0], pos[1] + bob, pos[2]) @ m.mat4_rot_y(yaw) @ m.mat4_scale(scale, scale, scale)
    o = []

    # --- ARTICULATED ARMORED LEGS ---
    for side, lx in ((-1, l_leg_x), (1, r_leg_x)):
        hip = root @ m.mat4_translate(side * 0.21, 0.96, 0) @ m.mat4_rot_x(lx)
        # Upper thigh armor
        a.part(o, (0, -0.22, 0), (0.31, 0.42, 0.32), NAVY, 'rbox', parent=hip, rough=0.35, metal=0.4)
        # Mechanical titanium knee joint
        a.part(o, (0, -0.45, 0.02), (0.24, 0.16, 0.26), TITANIUM, 'cyl', rot=(0, 0, math.pi / 2),
               parent=hip, rough=0.25, metal=0.8)
        # Armored shin guard (white front plate + dark frame)
        a.part(o, (0, -0.68, 0), (0.29, 0.40, 0.30), CHARCOAL, 'rbox', parent=hip, rough=0.38, metal=0.5)
        a.part(o, (0, -0.67, 0.12), (0.22, 0.34, 0.10), ARMOR_WHITE, 'rbox', parent=hip, rough=0.26, metal=0.2)
        # Heavy tactical boot
        a.part(o, (0, -0.89, 0.08), (0.31, 0.18, 0.44), CHARCOAL, 'rbox', parent=hip, rough=0.45, metal=0.4)

    # --- HEROIC ARMORED TORSO ---
    torso = root @ m.mat4_translate(0, 1.44, 0)
    # Waist hydraulic core & utility belt
    a.part(o, (0, -0.34, 0), (0.64, 0.26, 0.38), TITANIUM, 'rbox', parent=torso, rough=0.3, metal=0.75)
    a.part(o, (0, -0.28, 0.02), (0.76, 0.14, 0.44), CHARCOAL, 'rbox', parent=torso, rough=0.4, metal=0.5)
    # Broad squared upper torso armor
    a.part(o, (0, 0.08, 0), (0.88, 0.64, 0.48), NAVY, 'rbox', parent=torso, rough=0.32, metal=0.42)
    # Stark White Composite Chestplate + Police Gold Badge + Glowing Chest Core LED
    a.part(o, (0, 0.10, 0.18), (0.74, 0.50, 0.18), ARMOR_WHITE, 'rbox', parent=torso, rough=0.24, metal=0.2)
    a.part(o, (0.22, 0.19, 0.28), (0.14, 0.16, 0.04), (0.95, 0.78, 0.20), 'rbox', parent=torso, rough=0.2, metal=0.85)
    a.part(o, (-0.18, 0.18, 0.28), (0.20, 0.06, 0.04), visor_col, 'box', parent=torso, glow=1.35)
    # Back power pack with status LED strip
    a.part(o, (0, 0.10, -0.28), (0.58, 0.52, 0.18), CHARCOAL, 'rbox', parent=torso, rough=0.35, metal=0.6)
    a.part(o, (0, 0.14, -0.38), (0.34, 0.06, 0.04), visor_col, 'box', parent=torso, glow=1.2)

    # --- ARMORED ARMS, PAULDRONS & TACTICAL STUN BATON ---
    for side, ax in ((-1, l_arm_x), (1, r_arm_x)):
        sh = torso @ m.mat4_translate(side * 0.56, 0.28, 0) @ m.mat4_rot_x(ax) @ m.mat4_rot_z(side * 0.12)
        # Squared armored shoulder pauldron + reflective yellow safety stripe
        a.part(o, (0, 0.02, 0), (0.36, 0.28, 0.38), ARMOR_WHITE, 'rbox', parent=sh, rough=0.25, metal=0.25)
        a.part(o, (side * 0.15, 0.02, 0), (0.08, 0.07, 0.32), HAZARD_YEL, 'box', parent=sh, rough=0.35)
        # Upper arm + mechanical elbow joint + armored forearm
        a.part(o, (0, -0.22, 0), (0.25, 0.34, 0.25), NAVY, 'rbox', parent=sh, rough=0.35, metal=0.45)
        a.part(o, (0, -0.42, 0), (0.22, 0.14, 0.22), TITANIUM, 'sphere', parent=sh, rough=0.25, metal=0.8)
        a.part(o, (0, -0.62, 0.04), (0.26, 0.34, 0.27), CHARCOAL, 'rbox', parent=sh, rough=0.32, metal=0.55)
        # Gauntlet hand
        a.part(o, (0, -0.82, 0.04), (0.22, 0.18, 0.22), TITANIUM, 'rbox', parent=sh, rough=0.3, metal=0.75)
        # Tactical glowing stun-baton in right hand
        if side == 1:
            a.part(o, (0, -0.86, 0.32), (0.07, 0.07, 0.68), CHARCOAL, 'cyl', rot=(math.pi / 2, 0, 0),
                   parent=sh, rough=0.3, metal=0.7)
            a.part(o, (0, -0.86, 0.60), (0.085, 0.085, 0.22), visor_col, 'cyl', rot=(math.pi / 2, 0, 0),
                   parent=sh, glow=1.6)

    # --- AERODYNAMIC RIOT HELMET & SINGLE-BAR LED VISOR ---
    head = torso @ m.mat4_translate(0, 0.72, 0) @ m.mat4_rot_y(head_yaw)
    # Armored neck collar
    a.part(o, (0, -0.26, 0), (0.34, 0.20, 0.34), TITANIUM, 'cyl', parent=head, rough=0.3, metal=0.75)
    # Helmet main shell (gloss white top + dark navy sides/chin)
    a.part(o, (0, 0.02, 0), (0.64, 0.64, 0.66), NAVY, 'head_round', parent=head, rough=0.28, metal=0.4)
    a.part(o, (0, 0.19, -0.02), (0.66, 0.34, 0.68), ARMOR_WHITE, 'rbox', parent=head, rough=0.20, metal=0.25)
    # Lower faceplate with metallic speaker grille
    a.part(o, (0, -0.14, 0.30), (0.42, 0.22, 0.10), CHARCOAL, 'rbox', parent=head, rough=0.35, metal=0.6)
    for g in range(3):
        a.part(o, (0, -0.18 + g * 0.05, 0.355), (0.24, 0.022, 0.02), TITANIUM, 'box', parent=head, metal=0.85)
    # Smoked glass visor housing
    a.part(o, (0, 0.05, 0.29), (0.58, 0.18, 0.12), (0.04, 0.05, 0.07), 'rbox', parent=head, rough=0.08, metal=0.6)
    # Iconic glowing single-bar horizontal LED Visor!
    a.part(o, (0, 0.05, 0.355), (0.50, 0.065, 0.04), visor_col, 'rbox', parent=head, glow=visor_glow, rough=0.1)
    # Side temple sensor pods
    for sgn in (-1, 1):
        a.part(o, (sgn * 0.34, 0.05, 0.04), (0.08, 0.16, 0.22), TITANIUM, 'rbox', parent=head, metal=0.75)

    return o


# ---------------------------------------------------------------------------
# 3. STYLIZED CITY CIVILIANS (Walk normally -> FREEZE mid-stride!)
# ---------------------------------------------------------------------------
def civilian(pos=(0, 0, 0), yaw=0.0, variant=0, pose=None, time_s=0.0):
    """Uses Westview v0.4 articulated character model with varied city outfits."""
    outfits = ('town2', 'girl', 'town3', 'town1')
    faces = ('face_jock_smirk', 'face_girl_happy', 'face_town2_shocked', 'face_town1')
    out = outfits[variant % len(outfits)]
    fac = faces[variant % len(faces)]
    return m.build_character(pos, yaw, muscle=0.0, outfit=out, face_tex=fac, pose=pose, time_s=time_s)


# ---------------------------------------------------------------------------
# 4. DYNAMIC CITY SIREN LIGHTS, TRAFFIC LIGHTS & POLICE CRUISER LIGHTBARS
# ---------------------------------------------------------------------------
def dynamic_city_lights(t, mode='normal'):
    """
    Renders dynamic emissive streetlamps, traffic signals, precinct beacons,
    and flashing Red/Blue police cruiser lightbars so the whole city reacts to Freeze Protocol!
    """
    o = []
    if mode == 'freeze':
        lamp_col = (1.0, 0.10, 0.12)
        lamp_glow = 1.85 + 0.65 * math.sin(t * 9.0)
        sig_idx = 2  # Top red bulb lit
        sig_col = (1.0, 0.10, 0.12)
    elif mode == 'warning':
        lamp_col = (1.0, 0.62, 0.10)
        lamp_glow = 1.3 + 0.9 * max(0.0, math.sin(t * 14.0))
        sig_idx = 1  # Middle amber bulb lit
        sig_col = (1.0, 0.72, 0.10)
    elif mode == 'clear':
        lamp_col = (0.18, 1.0, 0.48)
        lamp_glow = 1.65
        sig_idx = 0  # Bottom green bulb lit
        sig_col = (0.16, 1.0, 0.46)
    else:
        lamp_col = (1.0, 0.88, 0.62)
        lamp_glow = 0.75
        sig_idx = 0
        sig_col = (0.18, 0.96, 0.45)

    # Streetlamp fixtures along both sidewalks
    for S in (-1, 1):
        for z in range(-44, 48, 10):
            a.part(o, (S * 5.05, 5.82, z), (0.64, 0.10, 0.26), lamp_col, 'box', glow=lamp_glow)

    # Traffic signal lenses
    for z in (-34, -14, 14, 34):
        for S in (-1, 1):
            for i in range(3):
                lit = (i == sig_idx)
                col = sig_col if lit else (0.12, 0.13, 0.14)
                gl = 2.0 if lit else 0.0
                a.part(o, (2.45 * S, 5.62 + i * 0.42, z), (0.34, 0.34, 0.50), col, 'cyl',
                       rot=(math.pi / 2, 0, 0), glow=gl)

    # Precinct 04 Blue Entrance Beacons + Rooftop Aviation Strobe
    prec_col = (1.0, 0.10, 0.12) if mode == 'freeze' else (0.14, 0.56, 1.0)
    for dz in (-3.6, 3.6):
        a.part(o, (-8.48, 3.15, -4.0 + dz), (0.24, 0.38, 0.24), prec_col, 'sphere', glow=1.7)
    a.part(o, (-10.2, 18.5, -4.0), (0.28, 0.28, 0.28), (1.0, 0.10, 0.10), 'sphere',
           glow=2.2 if math.sin(t * 7.0) > 0 else 0.2)

    # Flashing Red/Blue LED Lightbars on the 3 Parked Police Cruisers!
    cruisers = [(-4.65, -7.8, 0.18), (-4.65, -1.2, 0.18), (-4.65, -21.5, 0.0)]
    flash = (int(t * 9.0) % 2 == 0)
    red_g = 2.4 if (flash or mode == 'freeze') else 0.35
    blu_g = 2.4 if (not flash) else 0.35
    for cx, cz, cang in cruisers:
        par = m.mat4_trs((cx, 0.0, cz), (0, cang, 0))
        a.part(o, (-0.36, 1.66, -0.10), (0.58, 0.11, 0.28), (1.0, 0.08, 0.10), 'rbox', parent=par, glow=red_g)
        a.part(o, (0.36, 1.66, -0.10), (0.58, 0.11, 0.28), (0.10, 0.46, 1.0), 'rbox', parent=par, glow=blu_g)

    return o


# ---------------------------------------------------------------------------
# 5. DIEGETIC 3D LAMBO DASHBOARD & COUNTDOWN DISPLAY
# ---------------------------------------------------------------------------
def lambo_dashboard(t, screen_key='hud_5min', alert_red=False):
    """High-detail Lamborghini digital cluster screen for close-up countdown shots."""
    o = []
    a.part(o, (0, 0, 0), (5.2, 4.2, 0.24), (0.04, 0.05, 0.08))
    a.part(o, (0, 0, 0.13), (2.30, 1.32, 0.26), (0.18, 0.21, 0.26), 'rbox', metal=0.45)
    a.part(o, (0, 0, 0.24), (2.20, 1.22, 0.13), (0.03, 0.05, 0.09), 'rbox')

    pulse = (1.35 + 0.55 * math.sin(t * 16.0)) if alert_red else 1.1
    a.sign(o, screen_key, (0, 0.10, 0.32), (1.92, 0.48, 0.012), glow=pulse)

    # Accent telemetry bar underneath
    bar_col = (1.0, 0.14, 0.12) if alert_red else (0.18, 0.84, 0.98)
    for i in range(10):
        lit = True if not alert_red else (i < 3 or int(t * 10) % 2 == 0)
        a.part(o, (-0.72 + 0.16 * i, -0.28, 0.32), (0.12, 0.14, 0.02),
               bar_col if lit else (0.16, 0.18, 0.22), 'rbox', glow=1.3 if lit else 0.15)

    # Twin sports tachometer dials on sides
    for side in (-1, 1):
        x = 2.15 * side
        a.part(o, (x, 0, 0.15), (1.65, 0.17, 1.65), (0.28, 0.32, 0.38), 'cyl', rot=(math.pi / 2, 0, 0), metal=0.6)
        a.part(o, (x, 0, 0.22), (1.56, 0.13, 1.56), (0.04, 0.06, 0.09), 'cyl', rot=(math.pi / 2, 0, 0))
        for i in range(19):
            ang = i * math.pi / 14.0 - 0.5
            col = (1.0, 0.20, 0.14) if (alert_red or i >= 14) else (0.20, 0.84, 0.98)
            a.part(o, (x + 0.66 * math.cos(ang), 0.66 * math.sin(ang), 0.30),
                   (0.11, 0.03, 0.012), col, rot=(0, 0, ang), glow=1.05)
    return o


def grocery_bag(pos=(0, 0, 0), yaw=0.0):
    """Paper grocery bag Josh is carrying when the siren freezes him mid-step!"""
    o = []
    root = m.mat4_translate(*pos) @ m.mat4_rot_y(yaw)
    a.part(o, (0, 0, 0), (0.36, 0.44, 0.24), (0.72, 0.56, 0.36), 'rbox', parent=root, rough=0.85)
    # Baguette & green celery sticking out the top for instant silhouette readability!
    a.part(o, (-0.08, 0.30, 0.0), (0.11, 0.38, 0.11), (0.85, 0.62, 0.28), 'cyl', rot=(0, 0, 0.18), parent=root)
    a.part(o, (0.09, 0.28, 0.02), (0.14, 0.26, 0.14), (0.24, 0.68, 0.26), 'rbox', rot=(0, 0, -0.15), parent=root)
    return o
