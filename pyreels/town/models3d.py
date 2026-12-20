"""
3D Procedural Modeling & Character Rigging System (Python + NumPy + Pillow)
Builds beveled Roblox-style 3D meshes, facial expression textures, muscular bodies,
protagonist (matching reference images), janitor, girl, jock, gym props, environments,
and a sleek 3D Lamborghini with an animated scissor door.
"""

import math
import numpy as np
from PIL import Image, ImageDraw


# ---------------------------------------------------------------------------
# Basic 3D Math Helpers
# ---------------------------------------------------------------------------
def mat4_identity():
    return np.eye(4, dtype=np.float32)


def mat4_translate(x, y, z):
    m = np.eye(4, dtype=np.float32)
    m[0, 3], m[1, 3], m[2, 3] = x, y, z
    return m


def mat4_scale(sx, sy, sz):
    m = np.eye(4, dtype=np.float32)
    m[0, 0], m[1, 1], m[2, 2] = sx, sy, sz
    return m


def mat4_rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array(
        [
            [1, 0, 0, 0],
            [0, c, -s, 0],
            [0, s, c, 0],
            [0, 0, 0, 1],
        ],
        dtype=np.float32,
    )


def mat4_rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array(
        [
            [c, 0, s, 0],
            [0, 1, 0, 0],
            [-s, 0, c, 0],
            [0, 0, 0, 1],
        ],
        dtype=np.float32,
    )


def mat4_rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array(
        [
            [c, -s, 0, 0],
            [s, c, 0, 0],
            [0, 0, 1, 0],
            [0, 0, 0, 1],
        ],
        dtype=np.float32,
    )


def mat4_trs(pos=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    T = mat4_translate(*pos)
    R = mat4_rot_y(rot[1]) @ mat4_rot_x(rot[0]) @ mat4_rot_z(rot[2])
    S = mat4_scale(*scale)
    return T @ R @ S


def mat4_perspective(fov_deg, aspect, near, far):
    f = 1.0 / math.tan(math.radians(fov_deg) / 2.0)
    m = np.zeros((4, 4), dtype=np.float32)
    m[0, 0] = f / aspect
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = (2.0 * far * near) / (near - far)
    m[3, 2] = -1.0
    return m


def mat4_ortho(l, r, b, t, n, f):
    m = np.zeros((4, 4), dtype=np.float32)
    m[0, 0] = 2.0 / (r - l)
    m[1, 1] = 2.0 / (t - b)
    m[2, 2] = -2.0 / (f - n)
    m[0, 3] = -(r + l) / (r - l)
    m[1, 3] = -(t + b) / (t - b)
    m[2, 3] = -(f + n) / (f - n)
    m[3, 3] = 1.0
    return m


def mat4_lookat(eye, target, up=(0, 1, 0)):
    eye = np.array(eye, dtype=np.float32)
    target = np.array(target, dtype=np.float32)
    up = np.array(up, dtype=np.float32)
    z = eye - target
    zn = np.linalg.norm(z)
    z = z / (zn if zn > 1e-6 else 1.0)
    x = np.cross(up, z)
    xn = np.linalg.norm(x)
    if xn < 1e-6:
        x = np.cross(np.array([0, 0, 1], dtype=np.float32), z)
        xn = np.linalg.norm(x)
    x = x / xn
    y = np.cross(z, x)
    m = np.eye(4, dtype=np.float32)
    m[0, :3] = x
    m[1, :3] = y
    m[2, :3] = z
    m[0, 3] = -np.dot(x, eye)
    m[1, 3] = -np.dot(y, eye)
    m[2, 3] = -np.dot(z, eye)
    return m


# ---------------------------------------------------------------------------
# Procedural 3D Primitives (returns interleaved float32: px,py,pz, nx,ny,nz, u,v)
# ---------------------------------------------------------------------------
def make_box(sx=1.0, sy=1.0, sz=1.0):
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    faces = [
        # +Z (front)
        ([(-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)], (0, 0, 1)),
        # -Z (back)
        ([(hx, -hy, -hz), (-hx, -hy, -hz), (-hx, hy, -hz), (hx, hy, -hz)], (0, 0, -1)),
        # +X (right)
        ([(hx, -hy, hz), (hx, -hy, -hz), (hx, hy, -hz), (hx, hy, hz)], (1, 0, 0)),
        # -X (left)
        ([(-hx, -hy, -hz), (-hx, -hy, hz), (-hx, hy, hz), (-hx, hy, -hz)], (-1, 0, 0)),
        # +Y (top)
        ([(-hx, hy, hz), (hx, hy, hz), (hx, hy, -hz), (-hx, hy, -hz)], (0, 1, 0)),
        # -Y (bottom)
        ([(-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz)], (0, -1, 0)),
    ]
    uvs = [(0, 1), (1, 1), (1, 0), (0, 0)]
    verts = []
    for pts, n in faces:
        for i in (0, 1, 2, 0, 2, 3):
            p = pts[i]
            uv = uvs[i]
            verts.append([p[0], p[1], p[2], n[0], n[1], n[2], uv[0], uv[1]])
    return np.array(verts, dtype=np.float32)


def make_rounded_box(sx=1.0, sy=1.0, sz=1.0, r=0.12, segs=3):
    """Smoothly beveled box (gives authentic modern Roblox render look with specular bevel edges)."""
    r = min(r, sx * 0.45, sy * 0.45, sz * 0.45)
    # Build a subdivided unit sphere/cube hybrid
    steps = segs * 2 + 2
    # Parametric superellipsoid-like beveled cube via normalized cube projection onto rounded box
    # Construct 6 faces with (steps x steps) grid, project onto rounded-box surface
    hx, hy, hz = sx * 0.5 - r, sy * 0.5 - r, sz * 0.5 - r
    verts = []
    face_defs = [
        ((0, 0, 1), (1, 0, 0), (0, 1, 0)),  # +Z front
        ((0, 0, -1), (-1, 0, 0), (0, 1, 0)),  # -Z back
        ((1, 0, 0), (0, 0, -1), (0, 1, 0)),  # +X right
        ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),  # -X left
        ((0, 1, 0), (1, 0, 0), (0, 0, -1)),  # +Y top
        ((0, -1, 0), (1, 0, 0), (0, 0, 1)),  # -Y bottom
    ]
    n_grid = steps
    for f_idx, (fn, fu, fv) in enumerate(face_defs):
        fn = np.array(fn, dtype=np.float32)
        fu = np.array(fu, dtype=np.float32)
        fv = np.array(fv, dtype=np.float32)
        grid_p = np.zeros((n_grid + 1, n_grid + 1, 3), dtype=np.float32)
        grid_n = np.zeros((n_grid + 1, n_grid + 1, 3), dtype=np.float32)
        grid_uv = np.zeros((n_grid + 1, n_grid + 1, 2), dtype=np.float32)
        for iy in range(n_grid + 1):
            for ix in range(n_grid + 1):
                u = ix / n_grid
                v = iy / n_grid
                # Cube point in [-1, 1]
                cu = u * 2.0 - 1.0
                cv = v * 2.0 - 1.0
                pt = fn + fu * cu + fv * cv
                # Map cube point to rounded box
                cx = np.clip(pt[0] * sx * 0.5, -hx, hx)
                cy = np.clip(pt[1] * sy * 0.5, -hy, hy)
                cz = np.clip(pt[2] * sz * 0.5, -hz, hz)
                core = np.array([cx, cy, cz], dtype=np.float32)
                raw = np.array([pt[0] * sx * 0.5, pt[1] * sy * 0.5, pt[2] * sz * 0.5], dtype=np.float32)
                d = raw - core
                dn = np.linalg.norm(d)
                if dn > 1e-6:
                    nrm = d / dn
                else:
                    nrm = fn
                grid_p[iy, ix] = core + nrm * r
                grid_n[iy, ix] = nrm
                # Only map UV nicely on +Z front face for face textures
                grid_uv[iy, ix] = [u, 1.0 - v] if f_idx == 0 else [0.02, 0.02]
        for iy in range(n_grid):
            for ix in range(n_grid):
                p00, p10, p11, p01 = (
                    grid_p[iy, ix],
                    grid_p[iy, ix + 1],
                    grid_p[iy + 1, ix + 1],
                    grid_p[iy + 1, ix],
                )
                n00, n10, n11, n01 = (
                    grid_n[iy, ix],
                    grid_n[iy, ix + 1],
                    grid_n[iy + 1, ix + 1],
                    grid_n[iy + 1, ix],
                )
                t00, t10, t11, t01 = (
                    grid_uv[iy, ix],
                    grid_uv[iy, ix + 1],
                    grid_uv[iy + 1, ix + 1],
                    grid_uv[iy + 1, ix],
                )
                for p, n, t in (
                    (p00, n00, t00),
                    (p10, n10, t10),
                    (p11, n11, t11),
                    (p00, n00, t00),
                    (p11, n11, t11),
                    (p01, n01, t01),
                ):
                    verts.append([p[0], p[1], p[2], n[0], n[1], n[2], t[0], t[1]])
    return np.array(verts, dtype=np.float32)


def make_cylinder(radius=0.5, height=1.0, segs=18, axis="y"):
    verts = []
    hy = height * 0.5
    for i in range(segs):
        a0 = 2 * math.pi * i / segs
        a1 = 2 * math.pi * (i + 1) / segs
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        # Side quad
        p00 = (c0 * radius, -hy, s0 * radius)
        p10 = (c1 * radius, -hy, s1 * radius)
        p11 = (c1 * radius, hy, s1 * radius)
        p01 = (c0 * radius, hy, s0 * radius)
        n0 = (c0, 0, s0)
        n1 = (c1, 0, s1)
        for p, n in ((p00, n0), (p11, n1), (p10, n1), (p00, n0), (p01, n0), (p11, n1)):
            verts.append([p[0], p[1], p[2], n[0], n[1], n[2], 0.5, 0.5])
        # Top cap
        for p in ((0, hy, 0), p11, p01):
            verts.append([p[0], p[1], p[2], 0, 1, 0, 0.5, 0.5])
        # Bottom cap
        for p in ((0, -hy, 0), p00, p10):
            verts.append([p[0], p[1], p[2], 0, -1, 0, 0.5, 0.5])
    arr = np.array(verts, dtype=np.float32)
    if axis == "x":
        R = mat4_rot_z(-math.pi / 2)[:3, :3]
        arr[:, :3] = arr[:, :3] @ R.T
        arr[:, 3:6] = arr[:, 3:6] @ R.T
    elif axis == "z":
        R = mat4_rot_x(math.pi / 2)[:3, :3]
        arr[:, :3] = arr[:, :3] @ R.T
        arr[:, 3:6] = arr[:, 3:6] @ R.T
    return arr


def make_sphere(radius=0.5, stacks=10, slices=14):
    verts = []
    for i in range(stacks):
        p0 = math.pi * (-0.5 + i / stacks)
        p1 = math.pi * (-0.5 + (i + 1) / stacks)
        for j in range(slices):
            t0 = 2 * math.pi * j / slices
            t1 = 2 * math.pi * (j + 1) / slices

            def pt(p, t):
                x = math.cos(p) * math.cos(t)
                y = math.sin(p)
                z = math.cos(p) * math.sin(t)
                return (x * radius, y * radius, z * radius), (x, y, z)

            v00, n00 = pt(p0, t0)
            v10, n10 = pt(p0, t1)
            v11, n11 = pt(p1, t1)
            v01, n01 = pt(p1, t0)
            for v, n in ((v00, n00), (v11, n11), (v10, n10), (v00, n00), (v01, n01), (v11, n11)):
                verts.append([v[0], v[1], v[2], n[0], n[1], n[2], 0.5, 0.5])
    return np.array(verts, dtype=np.float32)


def make_cone(radius=0.5, height=1.0, segs=12):
    verts = []
    hy = height * 0.5
    slope = radius / max(height, 1e-4)
    for i in range(segs):
        a0 = 2 * math.pi * i / segs
        a1 = 2 * math.pi * (i + 1) / segs
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        am = (a0 + a1) * 0.5
        p0 = (c0 * radius, -hy, s0 * radius)
        p1 = (c1 * radius, -hy, s1 * radius)
        tip = (0, hy, 0)
        n = np.array([math.cos(am), slope, math.sin(am)], dtype=np.float32)
        n /= np.linalg.norm(n)
        for p in (p0, tip, p1):
            verts.append([p[0], p[1], p[2], n[0], n[1], n[2], 0.5, 0.5])
        for p in ((0, -hy, 0), p0, p1):
            verts.append([p[0], p[1], p[2], 0, -1, 0, 0.5, 0.5])
    return np.array(verts, dtype=np.float32)


def make_wedge(sx=1.0, sy=1.0, sz=1.0):
    """Triangular prism wedge sloping down toward +Z (for Lamborghini hood, windshield, roofs)."""
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    # Back face (-Z) is full height; Front (+Z) is at -hy
    p_blb = (-hx, -hy, -hz)
    p_brb = (hx, -hy, -hz)
    p_tlb = (-hx, hy, -hz)
    p_trb = (hx, hy, -hz)
    p_blf = (-hx, -hy, hz)
    p_brf = (hx, -hy, hz)
    verts = []

    def add_tri(a, b, c):
        va, vb, vc = np.array(a), np.array(b), np.array(c)
        n = np.cross(vb - va, vc - va)
        ln = np.linalg.norm(n)
        if ln > 1e-6:
            n = n / ln
        for p in (a, b, c):
            verts.append([p[0], p[1], p[2], n[0], n[1], n[2], 0.5, 0.5])

    # Slope face
    add_tri(p_blf, p_brf, p_trb)
    add_tri(p_blf, p_trb, p_tlb)
    # Back face
    add_tri(p_brb, p_blb, p_tlb)
    add_tri(p_brb, p_tlb, p_trb)
    # Bottom face
    add_tri(p_blb, p_brb, p_brf)
    add_tri(p_blb, p_brf, p_blf)
    # Left triangle
    add_tri(p_blb, p_blf, p_tlb)
    # Right triangle
    add_tri(p_brf, p_brb, p_trb)
    return np.array(verts, dtype=np.float32)


# ---------------------------------------------------------------------------
# High-Res Roblox Face Texture Generator (Pillow)
# ---------------------------------------------------------------------------
def make_face_texture(
    skin_rgb=(244, 204, 164),
    expression="happy",
    eye_color=(88, 52, 28),
    eyelashes=False,
    mustache=False,
    blush=False,
    size=1024,
    blink=False,
):
    base = 1024
    img = Image.new("RGB", (base, base), skin_rgb)
    d = ImageDraw.Draw(img)

    def oval(x, y, w, h, col):
        d.ellipse(((x - w) * 2, (y - h) * 2, (x + w) * 2, (y + h) * 2), fill=col)

    def curve(a, b, c, width, color, taper=0):
        for t in np.linspace(0, 1, 100):
            x, y = (1 - t) ** 2 * np.array(a) + 2 * t * (1 - t) * np.array(b) + t * t * np.array(c)
            r = width * (1 - taper * abs(t * 2 - 1))
            oval(x, y, r, r, color)

    ink = (53, 29, 28)
    for side in (-1, 1):
        x, y = 256 + side * 84, 264
        if blush:
            for j in range(28):
                mix = 0.45 * j / 28
                oval(
                    x + side * 14,
                    320,
                    39 - j,
                    16 - j * 0.45,
                    tuple(int(c * (1 - mix) + v * mix) for c, v in zip(skin_rgb, (239, 95, 114))),
                )
        if expression == "laugh" or blink:
            curve((x - 41, y + 4), (x, y - 32), (x + 41, y + 4), 7, ink, 0.5)
        else:
            shock = expression == "shocked"
            w, h = (49, 55) if shock else (46, 43)
            oval(x, y - 3, w + 3, h + 4, ink)
            oval(x, y, w, h, (239, 230, 220))
            oval(x, y + 4, w - 2, h - 4, (255, 251, 244))
            cx = x - side * 7
            r = 19 if shock else 27
            oval(cx, y, r, r * 1.41, (41, 21, 21))
            oval(cx, y, r - 3, r * 1.29, eye_color)
            oval(cx, y + r * 0.53, r * 0.81, r * 0.72, tuple(min(255, int(v * 1.72)) for v in eye_color))
            oval(cx, y - 4, r * 0.64, r * 1.03, (32, 17, 21))
            oval(cx - 9, y - 18, 8, 10, "white")
            oval(cx + 10, y + 15, 3.6, 3.5, (255, 231, 180))
            if eyelashes:
                for j in range(2):
                    curve(
                        (x + side * 36, y - 24 + j * 10),
                        (x + side * 52, y - 22 + j * 11),
                        (x + side * 63, y - 43 + j * 15),
                        5,
                        ink,
                        0.6,
                    )
        lift = {"sad": -23, "determined": 21, "cool_smirk": 13}.get(expression, 0)
        by = 193 - (18 if expression == "shocked" else 0)
        curve(
            (x - side * 41, by + lift * 0.55),
            (x, by - 19),
            (x + side * 47, by - lift * 0.55),
            12,
            (88, 76, 70) if mustache else (58, 30, 21),
            0.42,
        )
    if mustache:
        for side in (-1, 1):
            curve((256, 339), (256 + side * 18, 319), (256 + side * 67, 353), 19, (107, 94, 86), 0.65)
    if expression == "shocked":
        oval(256, 370, 40, 44, ink)
        oval(256, 389, 26, 15, (188, 78, 80))
    elif expression == "laugh":
        d.chord((341, 635, 683, 850), 0, 180, fill="white", outline=ink, width=15)
    elif expression == "sad":
        curve((201, 383), (248, 341), (312, 376), 5, ink, 0.19)
    elif expression == "determined":
        curve((207, 366), (238, 364), (300, 363), 5, ink, 0.17)
    else:
        curve((198, 373), (283, 384), (321, 338 if not mustache else 365), 5, ink, 0.14)
    return img.resize((size, size), Image.Resampling.LANCZOS) if size != base else img


# ---------------------------------------------------------------------------
# Draw Command Representation
# ---------------------------------------------------------------------------
# Every object submitted to the renderer is a dict:
#   mesh: key in engine.meshes ('rbox', 'box', 'cyl', 'sphere', 'cone', 'wedge')
#   model: 4x4 float32 numpy matrix
#   color: (r, g, b) in 0..1
#   roughness: float (0.1 glossy .. 0.9 matte)
#   metallic: float (0.0 .. 1.0)
#   emission: float (0.0 .. 3.0)
#   texture: optional key in engine.textures (e.g. 'face_mc_happy')
def item(mesh, model, color, roughness=0.55, metallic=0.0, emission=0.0, texture=None):
    return {
        "mesh": mesh,
        "model": model,
        "color": color,
        "roughness": roughness,
        "metallic": metallic,
        "emission": emission,
        "texture": texture,
    }


# ---------------------------------------------------------------------------
# 3D Roblox Character Builder (Supports Skinny -> Buff Transformation!)
# ---------------------------------------------------------------------------
def build_character(
    pos=(0, 0, 0),
    yaw=0.0,
    muscle=0.0,  # 0.0 = skinny MC, 1.0 = insanely muscular!
    outfit="mc_hoodie",  # 'mc_hoodie', 'mc_gym', 'mc_buff_drip', 'janitor', 'girl', 'jock', 'town1', 'town2', 'town3'
    face_tex="face_mc_happy",
    pose=None,  # dict of joint angles & states
    sunglasses=False,
    sunglasses_drop=0.0,  # 0.0 = on face, 1.0 = raised above eyes (for cool put-on anim)
    prop=None,  # 'mop', 'dumbbell_both', 'barbell'
    time_s=0.0,
):
    """
    Returns a list of draw items for an articulated 3D Roblox character.
    Origin is at the character's feet (y = 0).
    """
    pose = pose or {}
    walk_phase = pose.get("walk", 0.0)
    walk_amp = pose.get("walk_amp", 0.0)

    torso_lean = pose.get("torso_lean", 0.0)
    head_yaw = pose.get("head_yaw", 0.0)
    phase = time_s * 2.57 + pos[0] * 1.82
    breath = 0.012 * math.sin(phase)
    head_pitch = pose.get("head_pitch", 0.0) + 0.024 * math.sin(phase * 0.91)
    head_yaw += 0.035 * math.sin(phase * 0.67)

    # Palette by outfit
    skin = (0.95, 0.80, 0.64)
    hair_col = (0.41, 0.25, 0.14)
    shirt_col = (0.14, 0.59, 0.65)  # MC iconic teal hoodie
    pants_col = (0.13, 0.14, 0.17)  # Black pants
    shoe_col = (0.85, 0.15, 0.15)  # Iconic red sneakers
    shirtless = False
    is_girl = False
    is_janitor = False

    if outfit == "mc_gym":
        shirt_col = (0.12, 0.15, 0.19)  # Black athletic tank
        pants_col = (0.18, 0.20, 0.24)
    elif outfit == "mc_buff_drip":
        shirt_col = (0.11, 0.55, 0.62)  # Sleek fitted teal jacket/hoodie over black tee
        pants_col = (0.10, 0.11, 0.13)
        shoe_col = (0.88, 0.14, 0.14)  # Crisp red sneakers
    elif outfit == "janitor":
        shirtless = True
        is_janitor = True
        skin = (0.92, 0.75, 0.60)
        hair_col = (0.55, 0.56, 0.60)
        pants_col = (0.16, 0.30, 0.56)
        shoe_col = (0.22, 0.18, 0.15)
    elif outfit == "girl":
        is_girl = True
        skin = (0.96, 0.82, 0.68)
        hair_col = (0.93, 0.77, 0.34)  # Blonde hair
        shirt_col = (0.88, 0.30, 0.42)  # Stylish pink/coral jacket
        pants_col = (0.22, 0.38, 0.65)  # Denim skirt/shorts
        shoe_col = (0.94, 0.94, 0.96)
    elif outfit == "jock":
        skin = (0.90, 0.73, 0.56)
        hair_col = (0.18, 0.14, 0.11)
        shirt_col = (0.76, 0.14, 0.18)  # Red varsity jacket
        pants_col = (0.18, 0.24, 0.36)
        shoe_col = (0.92, 0.92, 0.92)
    elif outfit == "town1":
        skin = (0.52, 0.34, 0.22)
        shirtless = True
        pants_col = (0.20, 0.30, 0.48)
        shoe_col = (0.18, 0.18, 0.20)
    elif outfit == "town2":
        skin = (0.93, 0.76, 0.60)
        hair_col = (0.65, 0.36, 0.15)
        shirt_col = (0.18, 0.46, 0.80)
        pants_col = (0.22, 0.22, 0.26)
        shoe_col = (0.25, 0.25, 0.28)
    elif outfit == "town3":
        skin = (0.84, 0.64, 0.46)
        hair_col = (0.14, 0.12, 0.11)
        shirt_col = (0.22, 0.62, 0.32)
        pants_col = (0.18, 0.22, 0.30)
        shoe_col = (0.82, 0.82, 0.84)

    out = []

    # Proportions scale dramatically with `muscle` (0.0 -> 1.0)
    m = float(np.clip(muscle, 0.0, 1.25))
    if is_girl:
        torso_w, torso_h, torso_d = 0.68, 0.82, 0.38
        arm_w, arm_h = 0.24, 0.76
        leg_w, leg_h = 0.28, 0.84
    else:
        torso_w = 0.68 + m * 0.52  # Skinny 0.68 -> Muscular 1.20!
        torso_h = 0.84 + m * 0.14
        torso_d = 0.36 + m * 0.26
        arm_w = 0.23 + m * 0.22  # Skinny noodle arms -> huge biceps!
        arm_h = 0.80 + m * 0.08
        leg_w = 0.28 + m * 0.14
        leg_h = 0.84 + m * 0.04

    hip_y = leg_h + 0.14

    # Signed phase gives each foot a stance phase and a shorter swinging phase.
    # A positive X rotation sends a downward limb backwards, toward -Z.
    stride = math.sin(walk_phase) * walk_amp
    run = min(1.0, max(0.0, (walk_amp - 1.0) / 0.35))
    root = mat4_translate(*pos) @ mat4_rot_y(yaw)
    joints = []
    for side, key in ((-1, "l"), (1, "r")):
        lift = max(0.0, -side * math.cos(walk_phase))
        knee = pose.get(key + "_knee", walk_amp * (0.08 + lift**2 * (0.60 + 0.43 * run)))
        thigh = pose.get(key + "_leg_x", side * stride * 0.435 - 0.5 * knee)
        joints.append((side, thigh, knee))
    support = max((math.cos(a) + math.cos(a + k)) * 0.5 for _, a, k in joints)
    bob = leg_h * (support - 1) + pose.get("y_offset", 0.0) + run * 0.095 * math.sin(walk_phase) ** 2
    if run:
        slope = math.tan(0.22)
        bob += max(
            0.0,
            max(
                leg_h
                * 0.5
                * (math.cos(a) + math.cos(a + k) - 2 * support - slope * (math.sin(a) + math.sin(a + k)))
                for _, a, k in joints
            ),
        )
    root = root @ mat4_translate(0, bob, 0)
    white = (0.965, 0.958, 0.95)

    def part(parent, xyz, scale, color, rot=(0, 0, 0), mesh="rbox", rough=0.56, metal=0):
        out.append(item(mesh, parent @ mat4_trs(xyz, rot, scale), color, rough, metal))

    for side, thigh, knee in joints:
        hip = root @ mat4_translate(side * torso_w * 0.247, hip_y, 0) @ mat4_rot_x(thigh)
        shin = hip @ mat4_translate(0, -leg_h * 0.5, 0) @ mat4_rot_x(knee)
        part(hip, (0, -leg_h * 0.236, 0), (leg_w, 0.57 * leg_h, leg_w * 1.11), pants_col)
        part(shin, (0, -leg_h * 0.19, 0), (leg_w * 0.98, 0.495 * leg_h, leg_w * 1.08), pants_col)
        part(shin, (0, 0, 0.012), (leg_w * 0.98, leg_w * 0.84, leg_w), pants_col, mesh="sphere")
        foot = shin @ mat4_translate(0, -leg_h * 0.5, 0) @ mat4_rot_x(-(thigh + knee) * 0.9 - 0.22 * run)

        part(foot, (0, -0.106, 0.07), (leg_w * 1.115, 0.069, leg_w * 1.51), white)
        part(foot, (0, 0.002, 0.07), (leg_w * 1.09, 0.171, leg_w * 1.485), shoe_col, rough=0.4)
        part(foot, (0, 0.067, 0.14), (leg_w * 0.7, 0.16, 0.108), shoe_col, (-0.18, 0, 0))
        for j in range(2):
            part(
                foot,
                (0, 0.116 - 0.033 * j, 0.19 + 0.033 * j),
                (leg_w * 0.65, 0.023, 0.035),
                white,
                (-0.25, 0, 0),
            )
    torso_m = (
        root
        @ mat4_translate(0, hip_y + breath, 0)
        @ mat4_rot_x(torso_lean)
        @ mat4_rot_y(stride * 0.075)
        @ mat4_translate(0, torso_h * 0.5, 0)
    )
    part(torso_m, (0, 0, 0), (torso_w, torso_h, torso_d), skin if shirtless else shirt_col)
    part(torso_m, (0, torso_h * 0.5, 0), (0.325, 0.205, 0.32), skin, mesh="cyl")
    if outfit in ("mc_hoodie", "mc_buff_drip"):
        trim = (0.055, 0.445, 0.495)
        cord = (0.31, 0.835, 0.855)
        z = torso_d * 0.5
        part(torso_m, (0, 0.235, -z), (0.62 + 0.18 * m, 0.465, 0.34), shirt_col, (-0.28, 0, 0))
        part(torso_m, (0, torso_h * 0.395, z), (0.275, 0.161, 0.031), white)
        part(torso_m, (0, -torso_h * 0.454, 0), (torso_w * 0.985, 0.097, torso_d * 1.015), trim)
        part(torso_m, (0, -torso_h * 0.224, z), (0.454, 0.208, 0.07), trim)
        part(torso_m, (0, -torso_h * 0.224, z + 0.011), (0.425, 0.182, 0.067), shirt_col)
        for side in (-1, 1):
            part(
                torso_m,
                (side * 0.165, -torso_h * 0.215, z + 0.045),
                (0.02, 0.146, 0.018),
                cord,
                (0, 0, side * 0.49),
            )
            part(
                torso_m,
                (side * 0.153, torso_h * 0.423, 0.006),
                (0.205, 0.158, torso_d * 1.18),
                shirt_col,
                (0, 0, side * 0.4),
            )
            part(
                torso_m,
                (side * 0.145, torso_h * 0.366, z + 0.02),
                (0.329, 0.104, 0.099),
                shirt_col,
                (0, 0, side * 0.49),
            )
            cz = z + 0.074 + 0.037 * m
            part(
                torso_m,
                (side * 0.121, torso_h * 0.332, cz),
                (0.060, 0.06, 0.024),
                (0.22, 0.27, 0.28),
                mesh="sphere",
                metal=0.62,
            )
            part(
                torso_m,
                (side * 0.121, torso_h * 0.18, cz + 0.012),
                (0.021, torso_h * 0.30, 0.021),
                cord,
                (0, 0, side * 0.03),
                mesh="cyl",
            )
            part(torso_m, (side * 0.125, torso_h * 0.03, cz + 0.012), (0.032, 0.058, 0.032), trim, mesh="cyl")

    elif outfit == "girl":
        # White top under open coral jacket
        out.append(
            item(
                "box",
                torso_m @ mat4_translate(0, 0.02, torso_d * 0.48) @ mat4_scale(0.28, torso_h * 0.88, 0.06),
                (0.96, 0.96, 0.97),
                0.6,
            )
        )
        for side in (-1, 1):
            part(torso_m, (side * 0.148, 0.012, 0.22), (0.028, 0.664, 0.03), (0.995, 0.634, 0.639))
            part(
                torso_m,
                (side * 0.209, 0.249, 0.204),
                (0.107, 0.293, 0.044),
                (0.933, 0.359, 0.474),
                (0, 0, -side * 0.327),
            )
            part(
                torso_m,
                (side * 0.204, -0.197, 0.201),
                (0.167, 0.036, 0.035),
                (0.88, 0.54, 0.531),
                (0, 0, side * 0.366),
            )
        part(
            torso_m, (0, 0.154, 0.247), (0.069, 0.069, 0.021), (0.91, 0.661, 0.238), mesh="sphere", metal=0.63
        )
        # Skirt flare
        out.append(
            item(
                "rbox",
                root @ mat4_translate(0, hip_y - 0.14, 0) @ mat4_scale(torso_w * 1.12, 0.32, torso_d * 1.18),
                pants_col,
                0.65,
            )
        )
    elif outfit == "jock":
        # Varsity white stripe & letter 'M' badge
        out.append(
            item(
                "box",
                torso_m @ mat4_translate(0, 0.0, torso_d * 0.49) @ mat4_scale(0.10, torso_h * 0.90, 0.05),
                (0.95, 0.95, 0.96),
                0.5,
            )
        )
        out.append(
            item(
                "box",
                torso_m @ mat4_translate(torso_w * 0.22, 0.16, torso_d * 0.51) @ mat4_scale(0.18, 0.20, 0.04),
                (0.96, 0.80, 0.16),
                0.4,
            )
        )
    elif outfit == "janitor":
        # Blue overall straps over his glorious six-pack
        for sgn in (-1, 1):
            out.append(
                item(
                    "box",
                    torso_m
                    @ mat4_translate(sgn * torso_w * 0.34, 0.05, 0)
                    @ mat4_scale(0.12, torso_h * 1.02, torso_d * 1.05),
                    (0.15, 0.28, 0.54),
                    0.65,
                )
            )

    if outfit == "jock":
        for row in range(5):
            part(
                torso_m,
                (0, 0.33 - 0.159 * row, torso_d * 0.5 + 0.028),
                (0.051, 0.051, 0.024),
                (0.88, 0.71, 0.326),
                mesh="sphere",
                metal=0.64,
            )
        for sign in (-1, 1):
            part(
                torso_m,
                (sign * 0.31, -0.255, torso_d * 0.506),
                (0.309, 0.047, 0.028),
                white,
                (0, 0, sign * 0.39),
            )
    # --- 3D SCULPTED MUSCLES (Pecs + Six-Pack Abs when muscle > 0.45!) ---
    if m > 0.45 and outfit != "mc_buff_drip":
        musc_col = skin if shirtless else tuple(min(1.0, c * 1.06) for c in shirt_col)
        # Sculpted pecs
        for sgn in (-1, 1):
            out.append(
                item(
                    "rbox",
                    torso_m
                    @ mat4_translate(sgn * torso_w * 0.22, torso_h * 0.18, torso_d * 0.44)
                    @ mat4_scale(torso_w * 0.38, torso_h * 0.30, 0.18 * m),
                    musc_col,
                    0.45,
                )
            )
        # Glorious 3D Six-Pack Abs (especially visible on shirtless janitor & townspeople!)
        if shirtless or outfit == "mc_gym":
            ab_col = (skin[0] * 0.96, skin[1] * 0.95, skin[2] * 0.93) if shirtless else musc_col
            for row in range(3):
                for sgn in (-1, 1):
                    ay = -0.04 - row * 0.135
                    out.append(
                        item(
                            "rbox",
                            torso_m
                            @ mat4_translate(sgn * 0.14 * m, ay, torso_d * 0.49)
                            @ mat4_scale(0.20 * m, 0.11, 0.11),
                            ab_col,
                            0.42,
                        )
                    )

    # Two-link shoulder/elbow chains. Barbell uses an analytic planar IK
    # solution so the palms and bar share a target for the entire press.
    shoulder_x = torso_w * 0.5 + arm_w * 0.50
    shoulder_y = torso_h * 0.36
    length = arm_h * 0.48
    sleeve = skin if shirtless or outfit == "mc_gym" else white if outfit == "jock" else shirt_col
    for side, key in ((-1, "l"), (1, "r")):
        swing = pose.get(key + "_arm_x", -side * stride * 0.43 + 0.06 + 0.035 * math.cos(phase))
        spread = -pose.get(key + "_arm_z", -side * (0.055 + 0.078 * m))
        elbow = pose.get(key + "_elbow", 0.11 + 0.35 * walk_amp + run * 0.63)
        if prop == "dumbbell_both":
            elbow = min(2.37, -swing * 1.73)
            swing = -0.12 - 0.07 * elbow
            spread = side * 0.172
        if prop == "barbell":
            rise = pose.get("barbell_y", 0.35) - shoulder_y
            reach = min(0.49, math.sqrt(max(0.001, (1.999 * length) ** 2 - rise**2)))
            rise = min(rise, math.sqrt((1.999 * length) ** 2 - reach**2))
            elbow = 2 * math.acos(min(1.0, math.hypot(rise, reach) / (2 * length)))
            swing = -math.atan2(reach, -rise) + elbow * 0.5
            spread = 0
        upper = (
            torso_m
            @ mat4_translate(side * shoulder_x, shoulder_y, 0)
            @ mat4_rot_z(spread)
            @ mat4_rot_x(swing)
        )
        lower = upper @ mat4_translate(0, -length, 0) @ mat4_rot_x(-elbow)
        part(upper, (0, -length * 0.39, 0), (arm_w, length * 1.42, arm_w * 1.085), sleeve)
        if m > 0.32:
            part(upper, (0, 0.015, 0), (arm_w * 1.18, arm_w * 1.16, arm_w * 1.19), sleeve, mesh="sphere")
            part(
                upper,
                (side * 0.019, -length * 0.56, 0.049),
                (arm_w * 1.01, length * 1.03, arm_w * 1.05),
                sleeve,
                mesh="sphere",
            )
        part(lower, (0, 0, 0), (arm_w * 0.99, arm_w * 0.98, arm_w * 1.03), sleeve, mesh="sphere")
        part(lower, (0, -length * 0.35, 0), (arm_w * 0.955, length * 0.83, arm_w * 1.02), sleeve)
        if not shirtless:
            cuff = (0.05, 0.45, 0.49) if outfit.startswith("mc_") else shirt_col
            part(lower, (0, -length * 0.68, 0), (arm_w * 0.97, 0.092, arm_w * 1.04), cuff)
            if outfit in ("jock", "mc_gym", "mc_buff_drip"):
                part(lower, (0, -length * 0.66, 0), (arm_w * 0.98, 0.023, arm_w * 1.05), white)
        hand_m = lower @ mat4_translate(0, -length, 0)
        part(hand_m, (0, 0, 0), (arm_w * 0.85, 0.213 + 0.036 * m, arm_w * 0.89), skin)
        part(hand_m, (-side * arm_w * 0.377, 0.017, 0.037), (arm_w * 0.26, 0.109, 0.126), skin)
        if prop == "dumbbell_both":
            part(
                hand_m,
                (0, 0, 0.03),
                (0.055, 0.79, 0.055),
                (0.73, 0.76, 0.79),
                (0, 0, math.pi / 2),
                "cyl",
                0.22,
                0.82,
            )
            for s in (-1, 1):
                for offset, diam, width, col in [
                    (0.26, 0.35, 0.115, (0.18, 0.21, 0.26)),
                    (0.328, 0.31, 0.051, (0.12, 0.14, 0.19)),
                    (0.36, 0.205, 0.018, (0.1, 0.78, 0.84)),
                    (0.372, 0.158, 0.02, (0.15, 0.18, 0.22)),
                ]:
                    part(
                        hand_m,
                        (s * offset, 0, 0.03),
                        (diam, width, diam),
                        col,
                        (0, 0, math.pi / 2),
                        "cyl",
                        0.32,
                        0.48,
                    )
        elif prop == "mop" and side == 1:
            pole = mat4_translate(*hand_m[:3, 3]) @ mat4_rot_y(yaw)
            y = hand_m[1, 3]
            part(pole, (0, 0.34 - y * 0.5, 0), (0.05, y + 0.62, 0.05), (0.64, 0.45, 0.22), mesh="cyl")
            part(pole, (0, 0.1 - y, 0), (0.56, 0.14, 0.235), white)
    if prop == "barbell":
        bar = torso_m @ mat4_translate(0, shoulder_y + rise, reach) @ mat4_rot_z(math.pi / 2)
        part(bar, (0, 0, 0), (0.066, 3.15, 0.066), (0.78, 0.80, 0.84), mesh="cyl", metal=0.85, rough=0.21)
        for side in (-1, 1):
            for x, r, w, c in [
                (1.055, 0.58, 0.12, (0.16, 0.2, 0.26)),
                (1.14, 0.565, 0.038, (0.07, 0.72, 0.85)),
                (1.235, 0.55, 0.14, (0.17, 0.20, 0.24)),
                (1.33, 0.195, 0.08, white),
            ]:
                part(bar, (0, side * x, 0), (r, w, r), c, mesh="cyl", metal=0.45, rough=0.36)

    # --- HEAD & FACE ---
    head_m = (
        torso_m @ mat4_translate(0, torso_h * 0.5 + 0.34, 0) @ mat4_rot_y(head_yaw) @ mat4_rot_x(head_pitch)
    )
    out.append(
        item(
            "head_round", head_m @ mat4_scale(0.665, 0.665, 0.625), (1.0, 1.0, 1.0), 0.48, 0.0, 0.0, texture=face_tex
        )
    )

    # --- HAIR / HAT ---
    if is_janitor:
        part(head_m, (0, 0.323, 0.324), (0.129, 0.109, 0.021), (0.97, 0.784, 0.285), mesh="rbox")
        part(head_m, (0, 0.329, 0.337), (0.075, 0.063, 0.011), (0.1, 0.315, 0.616), mesh="rbox")
        # Janitor cap
        out.append(
            item(
                "rbox",
                head_m @ mat4_translate(0, 0.30, 0) @ mat4_scale(0.66, 0.18, 0.64),
                (0.14, 0.26, 0.50),
                0.6,
            )
        )
        out.append(
            item(
                "rbox",
                head_m @ mat4_translate(0, 0.24, 0.28) @ mat4_scale(0.58, 0.06, 0.28),
                (0.10, 0.20, 0.40),
                0.55,
            )
        )
    elif is_girl:
        # Pretty blonde hair (top + side waves + long back)
        out.append(
            item(
                "rbox", head_m @ mat4_translate(0, 0.28, -0.02) @ mat4_scale(0.68, 0.22, 0.66), hair_col, 0.48
            )
        )
        out.append(
            item(
                "rbox",
                head_m @ mat4_translate(0, -0.08, -0.26) @ mat4_scale(0.70, 0.76, 0.24),
                hair_col,
                0.48,
            )
        )
        for sgn in (-1, 1):
            out.append(
                item(
                    "rbox",
                    head_m @ mat4_translate(sgn * 0.32, -0.04, 0.02) @ mat4_scale(0.14, 0.64, 0.46),
                    hair_col,
                    0.48,
                )
            )
        for n, col in enumerate([(0.87, 0.574, 0.207), (0.96, 0.697, 0.287), (1.0, 0.786, 0.387)]):
            out.append(item("hair" + str(n), head_m @ mat4_scale(0.96, 0.86, 0.98), col, 0.56))
        for side in (-1, 1):
            part(head_m, (side * 0.33, -0.14, 0.24), (0.125, 0.52, 0.158), hair_col, (0.17, 0, side * 0.125))
            part(head_m, (side * 0.34, 0.185, 0.327), (0.08, 0.085, 0.036), (0.92, 0.31, 0.42), mesh="sphere")
    elif outfit.startswith("mc_"):
        part(head_m, (0, 0.24, -0.025), (0.66, 0.262, 0.599), (0.31, 0.148, 0.091))
        part(head_m, (0, 0.104, -0.22), (0.657, 0.45, 0.265), (0.284, 0.135, 0.082))
        for n, col in enumerate([(0.404, 0.202, 0.123), (0.477, 0.243, 0.149), (0.52, 0.278, 0.172)]):
            out.append(item("hair" + str(n), head_m, col, 0.59))
    else:
        # Short styled hair for jock & townspeople
        out.append(
            item(
                "rbox", head_m @ mat4_translate(0, 0.29, -0.02) @ mat4_scale(0.66, 0.20, 0.64), hair_col, 0.52
            )
        )
        out.append(
            item(
                "rbox", head_m @ mat4_translate(0, 0.12, -0.28) @ mat4_scale(0.64, 0.36, 0.14), hair_col, 0.52
            )
        )

        for j in range(4):
            part(head_m, (-0.247 + j * 0.151, 0.312, 0.116), (0.24, 0.20, 0.438), hair_col, (-0.315, 0, 0.33))
    # --- COOL BLACK SUNGLASSES (Act 8 Phonk Edit!) ---
    if sunglasses:
        sg_y = -0.005 + sunglasses_drop * 0.28
        sg_z = 0.32 + sunglasses_drop * 0.12
        sg_m = head_m @ mat4_translate(0, sg_y, sg_z)
        # Left & Right glossy black lenses
        for sgn in (-1, 1):
            out.append(
                item(
                    "rbox",
                    sg_m @ mat4_translate(sgn * 0.15, 0, 0) @ mat4_scale(0.262, 0.171, 0.05),
                    (0.04, 0.04, 0.06),
                    0.08,
                    0.75,
                )
            )
            # Subtle white glint strip on lens
            out.append(
                item(
                    "box",
                    sg_m
                    @ mat4_translate(sgn * 0.15 - 0.04, 0.02, 0.028)
                    @ mat4_rot_z(0.55)
                    @ mat4_scale(0.016, 0.115, 0.006),
                    (0.52, 0.72, 0.81),
                    0.1,
                    0.0,
                    0.32,
                )
            )
            part(
                sg_m,
                (sgn * 0.255, 0.025, 0.027),
                (0.021, 0.021, 0.01),
                (0.89, 0.683, 0.192),
                mesh="sphere",
                metal=0.82,
            )
        # Bridge & temples
        out.append(
            item(
                "box",
                sg_m @ mat4_translate(0, 0.02, 0) @ mat4_scale(0.10, 0.035, 0.04),
                (0.05, 0.05, 0.06),
                0.2,
                0.8,
            )
        )
        for sgn in (-1, 1):
            out.append(
                item(
                    "box",
                    sg_m @ mat4_translate(sgn * 0.30, 0.02, -0.24) @ mat4_scale(0.035, 0.035, 0.50),
                    (0.05, 0.05, 0.06),
                    0.2,
                    0.8,
                )
            )

    return out


# ---------------------------------------------------------------------------
# 3D Lamborghini Supercar Builder (Aventador-style with Scissor Door!)
# ---------------------------------------------------------------------------
def build_lamborghini(pos=(0, 0, 0), yaw=0.0, wheel_spin=0.0, door_open=0.0, headlights=1.8):
    root = mat4_translate(*pos) @ mat4_rot_y(yaw)
    paint = (1.0, 0.675, 0.032)
    carbon = (0.078, 0.084, 0.108)
    glass = (0.066, 0.129, 0.203)
    silver = (0.681, 0.705, 0.758)
    out = [item("shell", root, paint, 0.24, 0.36), item("canopy", root, glass, 0.105, 0.64)]

    def piece(base, pos, size, col, rot=(0, 0, 0), mesh="box", rough=0.32, metal=0.35, glow=0.0):
        out.append(item(mesh, base @ mat4_trs(pos, rot, size), col, rough, metal, glow))

    piece(root, (0, 0.19, 0.015), (1.89, 0.125, 4.62), carbon, mesh="rbox")
    piece(root, (0, 1.231, -0.265), (1.38, 0.042, 0.935), carbon, mesh="rbox")
    piece(root, (0, 0.169, 2.297), (2.043, 0.061, 0.303), carbon, mesh="rbox")
    piece(root, (0, 0.311, 2.347), (0.797, 0.19, 0.045), carbon)
    piece(root, (0, 0.499, 2.278), (0.095, 0.023, 0.112), carbon, (0.30, 0, 0), mesh="rbox")
    piece(root, (0, 0.523, 2.274), (0.05, 0.012, 0.055), paint, (0.3, 0, 0))
    piece(root, (0, 1.095, -2.153), (2.18, 0.067, 0.3), carbon, (0.14, 0, 0))
    for j in range(5):
        piece(root, (0, 1.181 - j * 0.074, -0.889 - j * 0.20), (1.355, 0.05, 0.154), carbon, (-0.32, 0, 0))
    for s in (-1, 1):
        # A-pillars, wing end plates and rear diffuser.
        piece(root, (s * 0.752, 0.968, 0.715), (0.061, 0.057, 1.248), paint, (0.383, s * 0.104, 0), "rbox")
        piece(root, (s * 0.68, 0.925, -2.154), (0.072, 0.307, 0.128), carbon, (-0.30, 0, 0))
        piece(root, (s * 1.064, 1.13, -2.176), (0.037, 0.163, 0.36), carbon, (0.12, 0, 0))
        piece(root, (s * 0.641, 0.625, -2.38), (0.581, 0.106, 0.046), carbon)
        for j in range(3):
            piece(
                root,
                (s * (0.45 + j * 0.16), 0.627, -2.412),
                (0.104, 0.033, 0.026),
                (1.0, 0.076, 0.024),
                (0, 0, s * 0.34),
                glow=2.0,
            )
        for x in (0.18, 0.35):
            piece(root, (s * x, 0.298, -2.391), (0.142, 0.179, 0.142), silver, (math.pi / 2, 0, 0), "cyl")
            piece(root, (s * x, 0.298, -2.396), (0.11, 0.184, 0.11), carbon, (math.pi / 2, 0, 0), "cyl")
        # Front trapezoidal air ducts, vanes, lamp housing and LED branches.
        piece(root, (s * 0.704, 0.338, 2.353), (0.543, 0.204, 0.051), carbon)
        for j in range(4):
            piece(
                root,
                (s * (0.525 + j * 0.108), 0.319, 2.39),
                (0.022, 0.17, 0.012),
                (0.23, 0.24, 0.27),
                (0, 0, -s * 0.34),
            )
        piece(root, (s * 0.425, 0.317, 2.396), (0.068, 0.257, 0.036), paint, (0, 0, -s * 0.36))
        piece(root, (s * 0.957, 0.335, 2.385), (0.051, 0.246, 0.031), paint, (0, 0, s * 0.23))
        lamp = root @ mat4_translate(s * 0.746, 0.606, 2.22) @ mat4_rot_y(s * 0.23) @ mat4_rot_x(-0.978)
        piece(lamp, (0, 0, 0), (0.443, 0.329, 0.068), carbon, (0, 0, s * 0.15), "rbox")
        for dx, y, angle, w in [
            (-0.102, -0.045, 0.054, 0.203),
            (0.077, 0.031, 0.715, 0.22),
            (0.077, -0.079, -0.39, 0.183),
        ]:
            piece(
                lamp,
                (s * dx, y, 0.044),
                (w, 0.027, 0.019),
                (0.79, 0.957, 1.0),
                (0, 0, s * angle),
                glow=headlights * 1.65,
            )
        piece(
            root, (s * 0.463, 0.621, 1.872), (0.025, 0.019, 0.789), (0.72, 0.42, 0.02), (0.247, s * -0.26, 0)
        )
        piece(root, (s * 0.991, 0.195, -0.075), (0.112, 0.133, 2.11), carbon)
        piece(root, (s * 1.036, 0.266, -0.1), (0.038, 0.035, 2.0), paint)
        piece(root, (s * 1.04, 0.518, -0.791), (0.066, 0.372, 0.42), carbon, (-0.49, 0, 0), "rbox")
        for i in range(3):
            piece(
                root,
                (s * 1.08, 0.439 + i * 0.082, -0.763 - i * 0.044),
                (0.021, 0.019, 0.269),
                (0.245, 0.252, 0.261),
            )
        # Recess behind the moving panel with a seat back and sill.
        if s == 1:
            piece(root, (0.997, 0.524, 0.152), (0.027, 0.417, 1.079), (0.046, 0.055, 0.075), mesh="rbox")
            piece(
                root,
                (1.012, 0.541, -0.188),
                (0.025, 0.348, 0.17),
                (0.184, 0.203, 0.259),
                (-0.21, 0, 0),
                "rbox",
            )
            piece(root, (1.024, 0.398, 0.057), (0.014, 0.101, 0.577), (0.175, 0.196, 0.226), mesh="rbox")
            piece(root, (1.032, 0.319, 0.148), (0.028, 0.021, 1.029), silver)
        # The driver's side is +X locally, facing the courtyard after yaw.
        # Rotate around the windshield foot, raising the rear edge of the door.
        d = max(0, min(1, door_open)) if s == 1 else 0
        hinge = (
            root @ mat4_translate(s * 1.023, 0.675, 0.694) @ mat4_rot_z(-s * d * 0.19) @ mat4_rot_x(d * 1.27)
        )
        piece(hinge, (0, -0.146, -0.567), (0.071, 0.414, 1.182), paint, mesh="rbox")
        piece(hinge, (-s * 0.074, 0.203, -0.687), (0.04, 0.332, 0.885), glass, (0, 0, s * 0.332))
        piece(hinge, (s * 0.044, -0.019, -0.936), (0.019, 0.038, 0.183), carbon)
        piece(hinge, (s * 0.077, 0.148, -0.142), (0.208, 0.032, 0.047), carbon, (0, 0, s * 0.41))
        piece(hinge, (s * 0.203, 0.203, -0.126), (0.224, 0.095, 0.153), paint, mesh="rbox")
        for wz, rad in [(1.452, 0.391), (-1.47, 0.412)]:
            wheel = root @ mat4_translate(s * 1.025, rad, wz)
            spin = wheel @ mat4_rot_x(wheel_spin)
            # Layered sidewall, polished lip, rotor, fixed caliper and twin spokes.
            for dx, r, w, col, rough, metal in [
                (0, 1, 0.321, (0.058, 0.061, 0.072), 0.84, 0.0),
                (0.164, 0.794, 0.025, silver, 0.24, 0.8),
                (0.179, 0.752, 0.025, carbon, 0.45, 0.48),
                (0.194, 0.552, 0.016, (0.32, 0.34, 0.38), 0.47, 0.72),
                (0.225, 0.17, 0.044, silver, 0.25, 0.8),
                (0.253, 0.106, 0.029, paint, 0.29, 0.38),
            ]:
                piece(
                    spin,
                    (s * dx, 0, 0),
                    (rad * r * 2, w, rad * r * 2),
                    col,
                    (0, 0, math.pi / 2),
                    "cyl",
                    rough,
                    metal,
                )
            piece(wheel, (s * 0.208, 0, -0.176), (0.027, 0.25, 0.078), (0.96, 0.155, 0.05), mesh="rbox")
            for i in range(5):
                spoke = spin @ mat4_rot_x(i * math.tau / 5)
                for k in (-1, 1):
                    piece(
                        spoke,
                        (s * 0.236, 0.167, k * 0.039),
                        (0.032, 0.253, 0.037),
                        (0.31, 0.339, 0.406),
                        (k * 0.25, 0, 0),
                        metal=0.81,
                    )
                piece(spoke, (s * 0.257, 0.056, 0), (0.013, 0.022, 0.022), silver)
    return out


# ---------------------------------------------------------------------------
# 3D Environment Builders
# ---------------------------------------------------------------------------
def build_town_square():
    """Vibrant Roblox Town Square inspired by user's Image #3."""
    out = []
    # Cobblestone ground
    out.append(item("box", mat4_translate(0, -0.1, 0) @ mat4_scale(44, 0.2, 44), (0.64, 0.60, 0.54), 0.88))
    # Central stone steps & fountain
    out.append(
        item("cyl", mat4_translate(0, 0.15, -6.5) @ mat4_scale(5.2, 0.3, 5.2), (0.76, 0.74, 0.70), 0.8)
    )
    out.append(
        item("cyl", mat4_translate(0, 0.55, -6.5) @ mat4_scale(3.4, 0.6, 3.4), (0.72, 0.72, 0.74), 0.75)
    )
    out.append(
        item(
            "cyl",
            mat4_translate(0, 0.86, -6.5) @ mat4_scale(3.0, 0.08, 3.0),
            (0.28, 0.72, 0.94),
            0.12,
            0.1,
            0.25,
        )
    )
    out.append(
        item("cyl", mat4_translate(0, 1.45, -6.5) @ mat4_scale(0.6, 1.4, 0.6), (0.76, 0.76, 0.78), 0.75)
    )
    out.append(
        item("cyl", mat4_translate(0, 2.05, -6.5) @ mat4_scale(1.8, 0.25, 1.8), (0.78, 0.78, 0.80), 0.75)
    )

    # Stylized houses framing left & right
    house_specs = [
        (-8.2, -5.0, 0.2, (0.90, 0.78, 0.62), (0.82, 0.38, 0.24)),
        (8.2, -5.0, -0.2, (0.88, 0.82, 0.68), (0.80, 0.34, 0.22)),
        (-6.5, -13.5, 0.0, (0.86, 0.74, 0.58), (0.78, 0.32, 0.20)),
        (6.5, -13.5, 0.0, (0.92, 0.84, 0.70), (0.84, 0.40, 0.25)),
    ]
    for hx, hz, hyaw, wall_c, roof_c in house_specs:
        hm = mat4_translate(hx, 0, hz) @ mat4_rot_y(hyaw)
        out.append(item("rbox", hm @ mat4_translate(0, 2.8, 0) @ mat4_scale(5.2, 5.6, 4.6), wall_c, 0.78))
        out.append(
            item(
                "cone",
                hm @ mat4_translate(0, 6.7, 0) @ mat4_rot_y(math.pi / 4) @ mat4_scale(4.6, 2.6, 4.6),
                roof_c,
                0.72,
            )
        )
        # Windows
        for wx in (-1.2, 1.2):
            out.append(
                item(
                    "box",
                    hm @ mat4_translate(wx, 3.6, 2.32) @ mat4_scale(1.1, 1.2, 0.12),
                    (0.38, 0.62, 0.82),
                    0.2,
                    0.3,
                )
            )
        # Awning
        out.append(
            item(
                "wedge",
                hm @ mat4_translate(0, 2.2, 2.65) @ mat4_scale(3.8, 0.55, 0.9),
                (0.85, 0.24, 0.22),
                0.7,
            )
        )

    # Blocky Roblox trees
    for tx, tz in ((-5.5, 1.5), (5.5, 1.5), (-10.5, -10.0), (10.5, -10.0)):
        out.append(
            item("rbox", mat4_translate(tx, 1.4, tz) @ mat4_scale(0.65, 2.8, 0.65), (0.48, 0.32, 0.18), 0.85)
        )
        out.append(
            item("rbox", mat4_translate(tx, 3.4, tz) @ mat4_scale(2.5, 2.2, 2.5), (0.32, 0.66, 0.24), 0.8)
        )
        out.append(
            item("rbox", mat4_translate(tx, 4.6, tz) @ mat4_scale(1.7, 1.3, 1.7), (0.40, 0.74, 0.28), 0.8)
        )
    return decorate(out, "town")


def build_school_courtyard():
    """Stylized High School Building + Road + Courtyard (Acts 1, 2, 3, 6, 7, 8)."""
    out = []
    # Road / Asphalt in foreground (for Lamborghini!)
    out.append(
        item("box", mat4_translate(0, -0.10, 6.5) @ mat4_scale(50, 0.2, 9.0), (0.19, 0.20, 0.23), 0.85)
    )
    # Road lane dashes
    for dx in range(-18, 20, 4):
        out.append(
            item("box", mat4_translate(dx, -0.01, 6.5) @ mat4_scale(2.0, 0.03, 0.22), (0.94, 0.82, 0.24), 0.7)
        )
    # Sidewalk & School Courtyard
    out.append(
        item("box", mat4_translate(0, -0.10, -5.0) @ mat4_scale(50, 0.2, 14.0), (0.76, 0.74, 0.70), 0.82)
    )
    out[-1]["surface"] = 1
    # Green lawn strips
    for sx in (-12.5, 12.5):
        out.append(
            item("box", mat4_translate(sx, 0.02, -3.0) @ mat4_scale(12, 0.12, 9.5), (0.28, 0.64, 0.26), 0.9)
        )

    # Main School Building (Warm brick + cream pillars + grand steps)
    out.append(
        item("rbox", mat4_translate(0, 4.2, -11.5) @ mat4_scale(22.0, 8.4, 7.0), (0.76, 0.36, 0.28), 0.78)
    )
    # Cream cornice & roof trim
    out.append(
        item("box", mat4_translate(0, 8.5, -11.4) @ mat4_scale(22.6, 0.65, 7.4), (0.92, 0.89, 0.82), 0.7)
    )
    # Entrance pediment & pillars
    out.append(
        item("box", mat4_translate(0, 0.25, -7.0) @ mat4_scale(7.5, 0.5, 2.4), (0.84, 0.82, 0.78), 0.8)
    )
    for px in (-2.8, -1.1, 1.1, 2.8):
        out.append(
            item("cyl", mat4_translate(px, 3.4, -7.6) @ mat4_scale(0.45, 5.8, 0.45), (0.94, 0.92, 0.88), 0.65)
        )
    # School Double Doors
    out.append(
        item("box", mat4_translate(0, 2.1, -7.95) @ mat4_scale(2.4, 3.2, 0.18), (0.24, 0.34, 0.50), 0.45)
    )
    # School Signboard above entrance
    out.append(
        item("rbox", mat4_translate(0, 6.6, -7.6) @ mat4_scale(6.8, 1.1, 0.35), (0.16, 0.26, 0.44), 0.5)
    )
    out.append(
        item(
            "box",
            mat4_translate(0, 6.6, -7.40) @ mat4_scale(5.8, 0.65, 0.08),
            (0.96, 0.84, 0.28),
            0.35,
            0.2,
            0.15,
        )
    )

    # Windows across facade
    for wy in (2.5, 5.5):
        for wx in (-8.0, -5.2, 5.2, 8.0):
            out.append(
                item(
                    "box",
                    mat4_translate(wx, wy, -7.96) @ mat4_scale(1.8, 1.9, 0.12),
                    (0.46, 0.72, 0.90),
                    0.18,
                    0.35,
                )
            )

    # Lockers along side courtyard wall (for school vibe!)
    for lx in (-5.5, -4.5, -3.5):
        out.append(
            item(
                "rbox",
                mat4_translate(lx, 1.2, -7.6) @ mat4_scale(0.85, 2.3, 0.65),
                (0.22, 0.48, 0.78),
                0.42,
                0.3,
            )
        )

    # Trees
    for tx, tz in ((-9.5, -1.5), (9.5, -1.5), (-13.0, -5.0), (13.0, -5.0)):
        out.append(
            item("rbox", mat4_translate(tx, 1.5, tz) @ mat4_scale(0.65, 3.0, 0.65), (0.46, 0.30, 0.18), 0.85)
        )
        out.append(
            item("rbox", mat4_translate(tx, 3.7, tz) @ mat4_scale(2.7, 2.4, 2.7), (0.26, 0.62, 0.24), 0.82)
        )
    return decorate(out, "school")


def build_bedroom():
    """MC's Bedroom with Mirror (Act 4 Promise & Act 5 Mirror Transformation Reveal)."""
    out = []
    # Warm wood floor
    out.append(item("box", mat4_translate(0, -0.1, 0) @ mat4_scale(10, 0.2, 10), (0.42, 0.28, 0.18), 0.72))
    # Back & side walls
    out.append(
        item("box", mat4_translate(0, 2.8, -3.2) @ mat4_scale(10, 6.0, 0.25), (0.24, 0.28, 0.38), 0.85)
    )
    out.append(
        item("box", mat4_translate(-4.0, 2.8, 0) @ mat4_scale(0.25, 6.0, 10), (0.20, 0.24, 0.34), 0.85)
    )
    out.append(item("box", mat4_translate(4.0, 2.8, 0) @ mat4_scale(0.25, 6.0, 10), (0.20, 0.24, 0.34), 0.85))
    # Bed on left
    out.append(
        item("rbox", mat4_translate(-2.4, 0.45, -1.4) @ mat4_scale(2.1, 0.7, 3.0), (0.38, 0.24, 0.15), 0.7)
    )
    out.append(
        item("rbox", mat4_translate(-2.4, 0.85, -1.4) @ mat4_scale(1.95, 0.35, 2.8), (0.18, 0.46, 0.64), 0.8)
    )
    out.append(
        item("rbox", mat4_translate(-2.4, 1.05, -2.3) @ mat4_scale(1.4, 0.22, 0.6), (0.94, 0.94, 0.96), 0.85)
    )
    # Glowing night window on right wall
    out.append(
        item(
            "box",
            mat4_translate(3.85, 2.6, -1.2) @ mat4_scale(0.12, 2.0, 1.8),
            (0.14, 0.22, 0.42),
            0.2,
            0.0,
            0.55,
        )
    )
    # Wall Mirror Frame (centered at z = -3.02)
    out.append(
        item("rbox", mat4_translate(0.0, 2.0, -3.02) @ mat4_scale(2.2, 3.0, 0.14), (0.58, 0.42, 0.24), 0.55)
    )
    out.append(
        item(
            "box",
            mat4_translate(0.0, 2.0, -2.94) @ mat4_scale(1.92, 2.72, 0.06),
            (0.62, 0.74, 0.84),
            0.08,
            0.92,
            0.12,
        )
    )
    # Dumbbell on floor (foreshadowing!)
    out.append(
        item(
            "cyl",
            mat4_translate(1.8, 0.22, -1.8) @ mat4_rot_z(math.pi / 2) @ mat4_scale(0.06, 0.6, 0.06),
            (0.7, 0.72, 0.76),
            0.3,
            0.8,
        )
    )
    for ds in (-0.25, 0.25):
        out.append(
            item(
                "cyl",
                mat4_translate(1.8 + ds, 0.22, -1.8) @ mat4_rot_z(math.pi / 2) @ mat4_scale(0.32, 0.12, 0.32),
                (0.14, 0.14, 0.16),
                0.4,
                0.6,
            )
        )
    return decorate(out, "room")


def build_hill_road():
    """Dramatic Uphill Road at Dawn/Night for Running Montage."""
    out = []
    # Sloped road going up along -Z
    slope_m = mat4_rot_x(0.22)
    out.append(
        item(
            "box",
            slope_m @ mat4_translate(0, -0.15, -8.0) @ mat4_scale(6.5, 0.3, 42.0),
            (0.18, 0.19, 0.22),
            0.88,
        )
    )
    # Grass hillside flanks
    out.append(
        item(
            "box",
            slope_m @ mat4_translate(-10.0, -0.3, -8.0) @ mat4_scale(14.0, 0.5, 42.0),
            (0.16, 0.34, 0.18),
            0.92,
        )
    )
    out.append(
        item(
            "box",
            slope_m @ mat4_translate(10.0, -0.3, -8.0) @ mat4_scale(14.0, 0.5, 42.0),
            (0.16, 0.34, 0.18),
            0.92,
        )
    )
    # Road center stripes + Glowing Streetlights
    for i in range(10):
        z = 4.0 - i * 3.8
        out.append(
            item(
                "box",
                slope_m @ mat4_translate(0, 0.02, z) @ mat4_scale(0.22, 0.04, 1.6),
                (0.95, 0.82, 0.25),
                0.7,
            )
        )
        if i % 2 == 0:
            side = -3.8 if (i % 4 == 0) else 3.8
            lm = slope_m @ mat4_translate(side, 0, z)
            out.append(
                item(
                    "cyl",
                    lm @ mat4_translate(0, 2.6, 0) @ mat4_scale(0.16, 5.2, 0.16),
                    (0.22, 0.24, 0.28),
                    0.5,
                    0.7,
                )
            )
            out.append(
                item(
                    "rbox",
                    lm @ mat4_translate(-side * 0.18, 5.1, 0) @ mat4_scale(0.8, 0.18, 0.32),
                    (1.0, 0.88, 0.58),
                    0.1,
                    0.0,
                    2.2,
                )
            )
    return decorate(out, "hill")


def build_gym():
    """Moody Neon-Lit Underground Gym for Training Montage."""
    out = []
    # Black rubber gym floor
    out.append(item("box", mat4_translate(0, -0.1, 0) @ mat4_scale(16, 0.2, 16), (0.12, 0.13, 0.15), 0.78))
    # Dark concrete walls
    out.append(item("box", mat4_translate(0, 3.2, -5.0) @ mat4_scale(16, 7.0, 0.3), (0.14, 0.15, 0.19), 0.88))
    out.append(item("box", mat4_translate(-6.5, 3.2, 0) @ mat4_scale(0.3, 7.0, 16), (0.13, 0.14, 0.18), 0.88))
    out.append(item("box", mat4_translate(6.5, 3.2, 0) @ mat4_scale(0.3, 7.0, 16), (0.13, 0.14, 0.18), 0.88))

    # Neon cyan/red LED motivation strips on back wall!
    out.append(
        item(
            "box",
            mat4_translate(0, 4.6, -4.82) @ mat4_scale(10.0, 0.14, 0.08),
            (0.12, 0.85, 1.0),
            0.1,
            0.0,
            2.4,
        )
    )
    out.append(
        item(
            "box",
            mat4_translate(-3.8, 2.4, -4.82) @ mat4_scale(0.12, 3.6, 0.08),
            (1.0, 0.22, 0.28),
            0.1,
            0.0,
            2.0,
        )
    )
    out.append(
        item(
            "box",
            mat4_translate(3.8, 2.4, -4.82) @ mat4_scale(0.12, 3.6, 0.08),
            (1.0, 0.22, 0.28),
            0.1,
            0.0,
            2.0,
        )
    )

    # Power Squat Rack behind MC
    for rx in (-1.6, 1.6):
        for rz in (-3.2, -1.8):
            out.append(
                item(
                    "box",
                    mat4_translate(rx, 1.8, rz) @ mat4_scale(0.14, 3.6, 0.14),
                    (0.18, 0.20, 0.24),
                    0.4,
                    0.7,
                )
            )
    out.append(
        item("box", mat4_translate(0, 3.5, -2.5) @ mat4_scale(3.4, 0.14, 0.14), (0.85, 0.18, 0.18), 0.35, 0.6)
    )

    # Dumbbell Rack on side
    out.append(
        item(
            "box", mat4_translate(-4.6, 0.75, -2.2) @ mat4_scale(0.8, 1.1, 3.6), (0.18, 0.19, 0.22), 0.5, 0.6
        )
    )
    for i in range(5):
        out.append(
            item(
                "cyl",
                mat4_translate(-4.5, 1.38, -3.5 + i * 0.65)
                @ mat4_rot_z(math.pi / 2)
                @ mat4_scale(0.28, 0.45, 0.28),
                (0.10, 0.10, 0.12),
                0.35,
                0.7,
            )
        )

    # Weight Bench on right
    out.append(
        item("rbox", mat4_translate(3.2, 0.55, -2.0) @ mat4_scale(0.8, 0.22, 2.2), (0.72, 0.14, 0.16), 0.55)
    )
    out.append(
        item("box", mat4_translate(3.2, 0.26, -2.7) @ mat4_scale(0.5, 0.5, 0.14), (0.2, 0.2, 0.22), 0.4, 0.7)
    )
    out.append(
        item("box", mat4_translate(3.2, 0.26, -1.3) @ mat4_scale(0.5, 0.5, 0.14), (0.2, 0.2, 0.22), 0.4, 0.7)
    )
    return decorate(out, "gym")


def decorate(out, scene):
    T, S, X, Y, Z = mat4_translate, mat4_scale, mat4_rot_x, mat4_rot_y, mat4_rot_z
    cream = (0.91, 0.88, 0.807)
    blue = (0.185, 0.316, 0.457)
    steel = (0.182, 0.216, 0.261)
    aqua = (0.087, 0.747, 0.882)

    def add(x, y, z, w, h, d, col, base=None, mesh="box", shine=0.0, emit=0.0):
        mat = T(x, y, z) @ S(w, h, d)
        out.append(
            item(mesh, mat if base is None else base @ mat, col, 0.66 - shine * 0.48, shine * 0.52, emit)
        )
        return out[-1]

    def window(base, x, y, z, w, h):
        add(x, y, z, w + 0.145, h + 0.15, 0.131, cream, base)
        add(x, y, z + 0.072, w, h, 0.052, blue, base, shine=0.92)
        add(x, y, z + 0.102, w * 0.94, h * 0.94, 0.02, (0.285, 0.528, 0.71), base, shine=0.7)
        add(x, y + 0.21 * h, z + 0.12, w, 0.052, 0.027, cream, base)
        add(x, y, z + 0.12, 0.05, h, 0.028, cream, base)
        add(x, y - 0.51 * h, z + 0.045, w + 0.28, 0.116, 0.264, cream, base)

    out[0]["surface"] = {"school": 2, "town": 1, "room": 3, "gym": 4, "hill": 2}[scene]
    if scene in ("town", "school"):
        for i in range(9):
            x = (i - 4) * 5.14
            y = 3.44 + 1.12 * math.cos(i * 4.2)
            z = 17.2 if scene == "school" else -19.0
            side = T(x, 0, z) @ Y(math.pi if z > 0 else 0.0)
            wall = [(0.78, 0.564, 0.422), (0.817, 0.734, 0.577), (0.491, 0.633, 0.707)][i % 3]
            add(0, y / 2, 0, 4.98, y, 3.92, wall, side)
            add(0, y, 0, 5.08, 0.21, 4.01, cream, side)
            for wx in (-1.45, 0, 1.45):
                window(side, wx, y - 0.94, 2.0, 0.86, 1.11)
        for sign in (-1, 1):
            for j in range(5):
                x = sign * (1.85 + 3.09 * j)
                z = (12.52 if scene == "school" else -13.15) + math.cos(j)
                add(x, 1.36, z, 0.314, 2.72, 0.314, (0.399, 0.251, 0.144))
                for k in range(3):
                    add(
                        x + 0.64 * (k - 1),
                        2.74 + 0.81 * (k % 2),
                        z + 0.3 * k,
                        1.97,
                        2.01,
                        2.29,
                        (0.19 + 0.047 * k, 0.522 + 0.056 * k, 0.219),
                        mesh="sphere",
                    )
            for z in (-4.0, 0.8):
                x = sign * 6.82
                add(x, 1.85, z, 0.117, 3.7, 0.117, steel, mesh="cyl")
                add(x, 3.79, z, 0.389, 0.52, 0.389, (1.0, 0.811, 0.46), mesh="rbox", emit=0.68)
                add(x, 4.071, z, 0.55, 0.125, 0.55, steel)
                add(x, 0.382, z, 1.38, 0.73, 1.44, (0.65, 0.501, 0.362), mesh="rbox")
                add(x, 0.91, z, 1.49, 0.59, 1.47, (0.148, 0.478, 0.219), mesh="rbox")
        for k in range(8):
            # Low-poly cumulus in world space so the view changes during a pan.
            for j in range(4):
                cloud = add(
                    26 * math.cos(k * 0.785) + j * 1.72,
                    7.15 + math.sin(k * 5) + 1.12 * math.sin(j),
                    26 * math.sin(k * 0.785),
                    5.23,
                    2.1 + 1.24 * (j % 2),
                    4.8,
                    (0.855, 0.9, 0.99),
                    mesh="sphere",
                    emit=0.24,
                )
                cloud["no_shadow"] = True
    if scene == "school":
        for wy in (2.47, 5.56):
            for wx in (-8.4, -5.17, 5.17, 8.4):
                window(None, wx, wy, -7.867, 2.28, 1.92)
        for side in (-1, 1):
            window(None, side * 0.519, 2.347, -7.796, 0.788, 1.79)
            add(side * 0.149, 1.96, -7.599, 0.049, 0.472, 0.066, cream)
            for x in (1.1, 2.8):
                for y in (0.567, 6.025):
                    add(side * x, y, -7.6, 0.623, 0.233, 0.623, cream, mesh="cyl")
            add(side * 6.75, 3.921, -7.955, 7.5, 0.169, 0.157, cream)
            # Trees to frame approach from the roadside.
            for j in range(4):
                for k in range(3):
                    add(
                        side * (7 + j * 2.8) + 0.39 * (k - 1),
                        0.56 + 0.13 * (k % 2),
                        1.34,
                        1.65,
                        1.06,
                        1.18,
                        (0.214, 0.5 + 0.026 * k, 0.19),
                        mesh="rbox",
                    )
        for x in (-5.5, -4.5, -3.5):
            for j in range(3):
                add(x, 2.01 - 0.083 * j, -7.26, 0.431, 0.029, 0.021, steel)
            add(x + 0.178, 1.216, -7.25, 0.074, 0.26, 0.062, cream)
        add(0, 6.64, -7.31, 6.19, 0.88, 0.118, (1.0, 1.0, 1.0))["texture"] = "school"
        for z in (2.24, 10.85):
            add(0, 0.004, z, 48, 0.009, 0.092, cream)
        for k in range(12):
            add(9, 0.005, 2.65 + 0.704 * k, 2.87, 0.011, 0.33, cream)
    if scene == "town":
        for x, z, yaw in [(-8.2, -5, 0.2), (8.2, -5, -0.2), (-6.5, -13.5, 0), (6.5, -13.5, 0)]:
            for wx in (-1.2, 1.2):
                window(T(x, 0, z) @ Y(yaw), wx, 3.61, 2.42, 1.22, 1.38)
        for j in range(12):
            angle = j * math.pi / 6
            add(
                math.cos(angle) * 1.04,
                1.44,
                -6.5 + math.sin(angle) * 1.04,
                0.06,
                1.1,
                0.06,
                (0.251, 0.739, 0.944),
                mesh="cyl",
            )
    if scene == "hill":
        for s in (-1, 1):
            add(s * 2.87, 0.008, -6, 0.094, 0.016, 33, cream, X(0.22))
            add(s * 3.107, 0.733, -6, 0.122, 0.162, 33, (0.491, 0.533, 0.645), X(0.22))
            for j in range(13):
                z = 6 - j * 2.65
                add(s * 3.107, 0.353, z, 0.104, 0.706, 0.123, steel, X(0.22))
                add(s * 3.107, 0.88, z, 0.124, 0.131, 0.087, (1.0, 0.56, 0.175), X(0.22), emit=0.92)
                for k in range(2):
                    add(
                        s * (7.45 + 1.55 * math.sin(j * 46)),
                        1.28 + k * 1.35,
                        z,
                        3.12 - 0.55 * k,
                        4.13,
                        3.37,
                        (0.115, 0.225 + 0.091 * k, 0.201),
                        X(0.22),
                        mesh="cone",
                    )
                add(s * 15, -0.15, z, 3.35, 2.23 + 5.8 * math.cos(j) ** 2, 3.45, (0.211, 0.198, 0.24))
    if scene in ("room", "gym"):
        if scene == "room":
            mirror = next(a for a in out if a["metallic"] == 0.92)
            for sign in (-1, 1):
                add(sign * 1.035, 2, -2.913, 0.027, 2.69, 0.024, (1.0, 0.694, 0.34), emit=1.65)
                add(sign * 2.34, 2.89, -3.041, 1.25, 1.87, 0.072, cream)
                add(sign * 2.34, 2.89, -2.991, 1.12, 1.74, 0.034, blue)
                for j in range(3):
                    add(
                        sign * 2.34,
                        2.48 + 0.36 * j,
                        -2.962,
                        0.916 - j * 0.14,
                        0.188,
                        0.033,
                        (0.15, 0.681, 0.745),
                    )
            add(2.155, 1.24, -2.44, 1.31, 0.107, 0.764, cream)
            for j in range(7):
                add(
                    1.642 + j * 0.153,
                    1.506,
                    -2.499,
                    0.129,
                    0.42 + 0.16 * math.sin(j) ** 2,
                    0.326,
                    [blue, cream, aqua][j % 3],
                )
        else:
            add(0, 2.46, -4.79, 7.25, 3.92, 0.107, steel)
            mirror = add(0, 2.46, -4.704, 7.08, 3.77, 0.071, blue)
            for s in (-1, 1):
                add(s * 1.21, 2.46, -4.659, 0.027, 3.78, 0.031, steel)
                add(s * 2.39, 0.322, -2.07, 0.838, 0.144, 0.901, steel)
                add(s * 2.39, 1.092, -2.07, 0.114, 1.54, 0.122, steel)
                for j in range(3):
                    base = T(s * 2.39, 0.64 + j * 0.49, -1.86) @ X(math.pi / 2)
                    for radius, depth, col in [
                        (0.476, 0, steel),
                        (0.364, 0.09, [aqua, (0.854, 0.129, 0.088), cream][j]),
                        (0.26, 0.104, steel),
                        (0.079, 0.136, cream),
                    ]:
                        add(0, depth, 0, radius, 0.15, radius, col, base, "cyl", 0.55)
                for j in range(4):
                    add(s * 4.59, 3.79, -2 + j * 2.01, 3.36, 0.08, 0.091, aqua, emit=2.0)
                add(s * 1.6, 3.5, -2.5, 0.114, 0.117, 1.59, steel)
            for j in range(5):
                for s in (-1, 1):
                    add(
                        0,
                        0,
                        0,
                        0.32,
                        0.113,
                        0.32,
                        steel,
                        T(-4.5 + s * 0.184, 1.38, -3.5 + j * 0.65) @ Z(1.571),
                        "cyl",
                    )
        mirror["surface"] = 5
        mirror["no_shadow"] = True
    return out
