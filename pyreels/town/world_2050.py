"""
Production 005 v0.7 CINEMA — 2050 NEKKI "VECTOR" DYSTOPIAN WORLD BUILDERS (world_2050.py)
  1. bigeye_ext_2050 : 2050 Brutalist Cyberpunk Mega-Penitentiary Exterior
                       (Monolithic concrete & carbon-hex towers, holographic "BIG EYE" billboards,
                        distant Vector megatowers, wet reflective plaza, perimeter fence & checkpoint)
  2. panopticon_2050 : 2050 Modern Sci-Fi 360° 4-Story "BIG EYE" Panopticon
                       (96 illuminated cyber-brutalist cells, perforated steel catwalks w/ cyan LED trim,
                        geodesic glass-and-steel skylight dome, wet rain-slicked obsidian mirror floor,
                        and the towering glowing 2050 "BIG EYE" holographic central surveillance spire!)
  3. yard_2050       : 2050 Dystopian High-Security Prison Yard
                       (Worn turf, brutalist sandstone/concrete monoliths, retrofitted brick smokestack,
                        coiled 3D razor-wire fences, elevated guard tower, basketball court, outdoor gym!)
"""
import math
from collections import defaultdict
from functools import lru_cache
from math import pi, cos, sin
import numpy as np
from . import models3d as m
from . import assets003 as a
from .assets003 import SIGN_SPECS

SIGN_SPECS.update({
    "bigeye_2050_gate": ("BIG EYE • SECTOR 04", (12, 16, 24), (72, 236, 255)),
    "bigeye_obey": ("OBEY • BIG EYE WATCHES", (86, 12, 16), (255, 224, 152)),
    "bigeye_tower_2050": ("BIG EYE • CORE 04", (92, 10, 14), (255, 198, 120)),
    "yard_2050_sign": ("SECTOR 04 • MONITORED", (16, 22, 30), (255, 196, 82)),
    "mess_2050": ("MESS HALL • BLOCK 04", (14, 24, 34), (110, 236, 255)),
    "shop_2050": ("FABRICATION & WOODSHOP", (42, 28, 18), (255, 212, 122)),
    "pipe_2050": ("SUB-LEVEL UTILITY • RESTRICTED", (98, 16, 14), (255, 208, 86)),
})


def rgb(hex_str):
    return tuple(x / 255.0 for x in bytes.fromhex(hex_str))


def make_batcher(prefix):
    materials = defaultdict(list)
    primitives = {
        "b": m.make_box(),
        "c": m.make_cylinder(segs=14),
        "s": m.make_sphere(stacks=5, slices=8),
        "r": m.make_rounded_box(r=0.14, segs=2),
        "w": m.make_wedge(),
    }

    def block(x, y, z, w, h, d, col, rot=(0, 0, 0), kind="b", style=0, tex=None, rough=0.55, metal=0.0, glow=0.0):
        tr = m.mat4_trs((x, y, z), rot, (w, h, d))
        materials[(col, style, tex, kind, round(rough, 2), round(metal, 2), round(glow, 2))].append(tr)

    def rod(p, q, thick, col, style=0, rough=0.38, metal=0.78, glow=0.0):
        x, y, z = p
        X, Y, Z = q
        dx, dy, dz = X - x, Y - y, Z - z
        dist = math.dist(p, q)
        if dist < 1e-4:
            return
        block(
            (x + X) * 0.5, (y + Y) * 0.5, (z + Z) * 0.5,
            thick, thick, dist + 0.01, col,
            (-math.atan2(dy, math.hypot(dx, dz)), math.atan2(dx, dz), 0),
            kind="b", style=style, rough=rough, metal=metal, glow=glow,
        )

    def finalize():
        batches = defaultdict(list)
        for (col, style, tex, kind, rough, metal, glow), mats in materials.items():
            v = primitives[kind]
            mats = np.asarray(mats, dtype="f4")
            xyz = v[:, :3] @ mats[:, :3, :3].transpose(0, 2, 1) + mats[:, None, :3, 3]
            norm = v[:, 3:6] @ np.linalg.inv(mats[:, :3, :3])
            norm = norm / np.maximum(np.linalg.norm(norm, axis=2, keepdims=True), 1e-6)
            uvs = np.broadcast_to(v[:, 6:], (*xyz.shape[:2], 2))
            batches[(col, style, tex, rough, metal, glow)].append(
                np.concatenate([xyz, norm, uvs], axis=2).reshape(-1, 8)
            )
        meshes = {}
        objs = []
        for i, ((col, style, tex, rough, metal, glow), parts) in enumerate(batches.items()):
            name = f"{prefix}_{i}"
            meshes[name] = np.concatenate(parts).astype("f4")
            obj = m.item(name, m.mat4_identity(), rgb(col), rough, metal, glow, texture=tex)
            obj["surface"] = style
            if style in (6, 7, 15, 16, 19, 22, 23, 27) or glow > 0.4:
                obj["no_shadow"] = True
            objs.append(obj)
        return meshes, objs

    return block, rod, finalize


def lerp_val(a_v, b_v, u):
    return a_v + (b_v - a_v) * u


@lru_cache(None)
def build_worlds_2050():
    all_meshes = {}
    sets = {}

    # =========================================================================
    # 1. 2050 NEKKI "VECTOR" BRUTALIST MEGA-PENITENTIARY EXTERIOR
    # =========================================================================
    blk, rod, fin = make_batcher("ext2050")
    # Wet rain-slicked obsidian foreground plaza & street (surface=27 real mirror reflection!)
    blk(0, -0.14, 18.0, 120, 0.28, 22.0, "262c34", style=27, rough=0.42)
    blk(0, 0.02, 11.5, 120, 0.10, 2.2, "444c56", style=14, rough=0.72)
    # Dark dystopian turf & concrete security apron
    blk(0, -0.10, -2.0, 110, 0.20, 26.0, "2e3b26", style=22, rough=0.90)
    blk(0, 0.015, 2.0, 11.0, 0.04, 18.0, "343b44", style=15, rough=0.38, metal=0.4)  # Central armored approach lane!
    for sx in (-5.6, 5.6):
        blk(sx, 0.03, 2.0, 0.24, 0.02, 18.0, "ffffff", style=16)

    # CENTRAL 2050 BRUTALIST MEGA-KEEP (Monolithic concrete + carbon-hex armor + glowing crimson/cyan strips!)
    blk(0, 10.5, -13.0, 15.0, 21.0, 12.0, "3a404a", style=14, rough=0.74)
    blk(0, 11.5, -6.9, 13.6, 17.5, 0.65, "222730", style=25, rough=0.32, metal=0.76)  # Carbon-hex armor facade!
    # Fortified Armored Blast-Gate Portico + Illuminated Cyan/Red Security Arch!
    blk(0, 3.6, -5.2, 10.4, 0.95, 3.8, "242a34", style=25, rough=0.30, metal=0.78)
    for px in (-4.4, -2.2, 2.2, 4.4):
        blk(px, 1.8, -3.9, 0.72, 3.6, 0.72, "2c333e", style=25, metal=0.72)
        blk(px, 1.8, -3.50, 0.08, 3.2, 0.06, "28dcff", glow=1.9)  # Vertical cyan LED gate strips!
    blk(0, 1.8, -6.3, 4.4, 3.6, 0.45, "14181e", style=13, metal=0.82)
    # Huge Holographic Billboard Screens on Central Fortress!
    blk(0, 4.65, -3.25, 7.6, 1.15, 0.14, "ffffff", tex="bigeye_2050_gate", rough=0.20, glow=0.45)
    blk(0, 15.2, -6.45, 9.8, 2.15, 0.16, "ffffff", tex="bigeye_obey", rough=0.20, glow=0.48)
    # Glowing crimson "BIG EYE" colossal circular surveillance emblem above keep!
    blk(0, 19.2, -6.5, 4.6, 4.6, 0.55, "181c24", kind="c", rot=(pi / 2, 0, 0), style=25, metal=0.84)
    blk(0, 19.2, -6.18, 3.6, 3.6, 0.12, "ff1a22", kind="c", rot=(pi / 2, 0, 0), glow=2.6)
    blk(0, 19.2, -6.10, 1.9, 1.9, 0.14, "12151a", kind="c", rot=(pi / 2, 0, 0), rough=0.15)
    blk(0, 19.2, -6.00, 0.85, 0.85, 0.14, "ff2228", kind="c", rot=(pi / 2, 0, 0), glow=3.2)

    # TWIN 2050 ARMORED OCTAGONAL SURVEILLANCE TURRET SPIRES (Modernized Gothic Fortress Silhouette!)
    for sgn in (-1, 1):
        tx = sgn * 8.4
        blk(tx, 12.2, -7.2, 4.2, 24.4, 4.2, "2e343e", kind="c", style=25, rough=0.34, metal=0.76)
        blk(tx, 24.6, -7.2, 5.0, 1.10, 5.0, "1e232c", kind="c", style=25, metal=0.82)
        # Glowing crimson command deck glass ring on top of each turret!
        blk(tx, 23.0, -7.2, 4.45, 1.45, 4.45, "121820", kind="c", style=28, rough=0.10)
        blk(tx, 23.0, -7.2, 4.52, 0.18, 4.52, "ff1c24", kind="c", glow=2.6)
        # Vertical glowing cyan data conduit strips running up each turret
        blk(tx, 12.0, -5.05, 0.18, 19.5, 0.10, "24d8ff", glow=1.8)
        # Comms spire + red aviation warning beacon!
        blk(tx, 27.6, -7.2, 0.24, 5.5, 0.24, "545e6c", kind="c", metal=0.88)
        blk(tx, 30.4, -7.2, 0.45, 0.45, 0.45, "ff1a1e", kind="s", glow=3.2)

    # FLANKING 2050 BRUTALIST CELLBLOCK WINGS + SKYBRIDGES + DISTANT VECTOR MEGATOWERS!
    for sgn in (-1, 1):
        wx_c = sgn * 25.5
        blk(wx_c, 6.8, -11.0, 31.0, 13.6, 10.5, "3c434d", style=14, rough=0.76)
        blk(wx_c, 13.8, -10.8, 31.6, 0.85, 11.0, "20252e", style=25, metal=0.78)
        # Glowing cyan horizontal architectural accent line across wings!
        blk(wx_c, 13.3, -5.58, 30.8, 0.16, 0.10, "24d8ff", glow=1.6)
        for kx in range(12, 39, 3):
            x_w = sgn * kx
            blk(x_w, 6.8, -5.72, 1.50, 8.2, 0.28, "121922", style=28, rough=0.12)
            blk(x_w, 6.8, -5.52, 1.74, 0.24, 0.26, "222832", style=25)
            # Subtle glowing red/cyan security bar inside each window bay
            blk(x_w, 10.6, -5.55, 1.20, 0.08, 0.08, "ff2228" if kx % 2 == 0 else "24d8ff", glow=1.5)
        # Distant oppressive Nekki-Vector brutalist megatowers looming in fog!
        for mx, mh, mz in ((sgn * 26.0, 44.0, -34.0), (sgn * 46.0, 56.0, -44.0), (sgn * 14.0, 38.0, -46.0)):
            blk(mx, mh * 0.5, mz, 12.0, mh, 12.0, "252b34", style=14, rough=0.80)
            blk(mx, mh - 1.2, mz + 6.05, 8.5, 0.35, 0.20, "ff2228" if mx > 0 else "24d8ff", glow=2.0)

    # 2050 Electrified Perimeter Barrier Pylons + Armored Checkpoint Booth!
    for fx in range(-36, 39, 4):
        if abs(fx) < 6:
            continue
        blk(fx, 2.2, 10.5, 0.28, 4.4, 0.28, "222730", style=25, metal=0.80)
        blk(fx, 4.5, 10.5, 0.16, 0.26, 0.16, "ff2024", glow=2.4)
        for fy in (0.9, 2.1, 3.3, 4.2):
            blk(fx + 2.0, fy, 10.5, 4.0, 0.045, 0.045, "28dcff" if fy > 3.8 else "525c68",
                metal=0.85, glow=1.4 if fy > 3.8 else 0.0)
    # Armored Checkpoint Booth on left of entrance
    blk(-7.6, 1.6, 9.2, 3.0, 3.2, 2.8, "242a34", style=25, metal=0.78)
    blk(-7.6, 2.1, 10.62, 2.2, 1.1, 0.10, "1c3442", style=28)
    blk(-7.6, 3.3, 9.2, 3.4, 0.26, 3.2, "181c24", style=25)
    # Sleek 2050 Light Pylons along the wet street (well clear of center!)
    for lx in (-18.0, -10.5, 11.5, 19.0):
        blk(lx, 5.2, 13.0, 0.22, 10.4, 0.22, "2a303a", kind="c", metal=0.84)
        blk(lx, 10.2, 12.2, 0.55, 0.18, 1.8, "222832", style=25)
        blk(lx, 10.05, 11.7, 0.45, 0.08, 1.2, "8ce8ff", glow=2.6)

    m_ext, o_ext = fin()
    all_meshes.update(m_ext)
    sets["bigeye_ext_2050"] = o_ext

    # =========================================================================
    # 2. 2050 MODERN SCI-FI 360° 4-STORY "BIG EYE" PANOPTICON!
    # =========================================================================
    blk, rod, fin = make_batcher("pano2050")
    R_OUT = 18.0
    R_CAT = 15.4
    N_BAYS = 24
    TIER_H = 3.25
    TOTAL_H = TIER_H * 4 + 2.4  # ~15.4m high sleek cyber-brutalist rotunda!

    # WET RAIN-SLICKED OBSIDIAN CONCRETE MIRROR FLOOR (surface=27 triggers real planar reflection!)
    blk(0, -0.12, 0, 39.0, 0.24, 39.0, "262c34", kind="c", style=27, rough=0.40)
    # Glowing cyan concentric security perimeter rings inlaid into floor around BIG EYE tower!
    for r_ring, col_r, gl in ((11.2, "24d8ff", 1.8), (7.6, "ff2228", 2.0)):
        for k in range(32):
            a0 = k * math.tau / 32.0
            a1 = (k + 1) * math.tau / 32.0
            rod((cos(a0) * r_ring, 0.015, sin(a0) * r_ring),
                (cos(a1) * r_ring, 0.015, sin(a1) * r_ring), 0.09, col_r, glow=gl)

    bay_arc = math.tau / N_BAYS
    bay_w = 2.0 * R_OUT * math.sin(bay_arc * 0.5) + 0.12
    cat_w = 2.0 * R_CAT * math.sin(bay_arc * 0.5) + 0.14

    for b_idx in range(N_BAYS):
        ang = b_idx * bay_arc
        ca, sa = cos(ang), sin(ang)
        yaw = math.atan2(-ca, -sa)

        # Outer 2050 ribbed brutalist concrete perimeter wall (surface=21!)
        ox, oz = ca * (R_OUT + 1.9), sa * (R_OUT + 1.9)
        blk(ox, TOTAL_H * 0.5, oz, bay_w * 1.12, TOTAL_H, 0.55, "3e4652", rot=(0, yaw, 0), style=21, rough=0.66)

        # Ground-floor sleek carbon-armored retaining ring (leaving 4 grand illuminated archways!)
        gx, gz = ca * R_CAT, sa * R_CAT
        if b_idx not in (0, 6, 12, 18):
            blk(gx, 1.2, gz, cat_w, 2.4, 0.36, "2a313c", rot=(0, yaw, 0), style=25, rough=0.36, metal=0.72)
            blk(gx * 0.99, 2.28, gz * 0.99, cat_w * 0.92, 0.07, 0.06, "22d8ff", rot=(0, yaw, 0), glow=1.6)

        # Sleek brushed-steel & concrete radial cell dividers across all 4 tiers!
        ang_div = ang + bay_arc * 0.5
        dx, dz = cos(ang_div) * (R_OUT + 0.15), sin(ang_div) * (R_OUT + 0.15)
        yaw_div = math.atan2(-cos(ang_div), -sin(ang_div))
        blk(dx, 2.4 + TIER_H * 2.0, dz, 0.26, TIER_H * 4.0, 3.8, "343c48", rot=(0, yaw_div, 0), style=14, rough=0.62)
        # Vertical glowing cyan conduit trim running along every 2nd divider pillar!
        if b_idx % 2 == 0:
            blk(cos(ang_div) * (R_CAT + 0.12), 2.4 + TIER_H * 2.0, sin(ang_div) * (R_CAT + 0.12),
                0.08, TIER_H * 3.9, 0.08, "24d8ff", glow=1.4)

        # 4 STACKED 2050 CIRCULAR CELL TIERS (96 Futuristic Illuminated Cells!)
        for tier in range(4):
            ty = 2.4 + tier * TIER_H
            # Perforated sci-fi steel catwalk deck (surface=29!)
            cx, cz = ca * ((R_OUT + R_CAT) * 0.5), sa * ((R_OUT + R_CAT) * 0.5)
            blk(cx, ty, cz, cat_w * 1.06, 0.22, 4.6, "46505e", rot=(0, yaw, 0), style=29, rough=0.34, metal=0.76)
            # Glowing LED edge strip along each circular catwalk balcony!
            ex, ez = ca * (R_CAT - 0.08), sa * (R_CAT - 0.08)
            blk(ex, ty + 0.02, ez, cat_w * 0.98, 0.07, 0.07,
                "ff262c" if tier == 3 else "24d8ff", rot=(0, yaw, 0), glow=1.6)

            # Dark recessed high-tech cell bay + glowing overhead cell strip + sleek vertical bars!
            rx, rz = ca * (R_OUT - 0.1), sa * (R_OUT - 0.1)
            blk(rx, ty + 1.60, rz, bay_w * 0.76, 2.75, 0.18, "121720", rot=(0, yaw, 0), rough=0.85)
            # Warm/cool interior cell glow header (makes all 96 cells look ALIVE!)
            lx, lz = ca * (R_OUT - 0.28), sa * (R_OUT - 0.28)
            blk(lx, ty + 2.82, lz, bay_w * 0.52, 0.10, 0.10,
                "ffe2a8" if (b_idx + tier) % 3 != 0 else "74dcff", rot=(0, yaw, 0), glow=1.8)
            # Sleek vertical titanium containment bars
            for bar_off in (-1.0, -0.5, 0.0, 0.5, 1.0):
                bx = rx + (-sa) * bar_off
                bz = rz + (ca) * bar_off
                blk(bx, ty + 1.60, bz, 0.048, 2.72, 0.048, "28303a", metal=0.88)

            # Modern Safety Railings (dark titanium rail + frosted glass balustrade!)
            rlx, rlz = ca * (R_CAT - 0.14), sa * (R_CAT - 0.14)
            blk(rlx, ty + 1.08, rlz, cat_w, 0.06, 0.07, "242b36", rot=(0, yaw, 0), metal=0.86)
            blk(rlx, ty + 0.58, rlz, cat_w * 0.94, 0.05, 0.05, "28323e", rot=(0, yaw, 0), metal=0.84)
            for p_off in (-1.3, 0.0, 1.3):
                blk(rlx + (-sa) * p_off, ty + 0.58, rlz + ca * p_off, 0.06, 1.08, 0.06, "242b36", metal=0.86)

        # MONUMENTAL 2050 GEODESIC STEEL-AND-GLASS SKYLIGHT DOME!
        p_rim = (ca * (R_OUT + 1.4), TOTAL_H, sa * (R_OUT + 1.4))
        p_hub = (ca * 4.4, TOTAL_H + 4.8, sa * 4.4)
        rod(p_rim, p_hub, 0.24, "222832", style=25, metal=0.86)
        p_rim_lo = (ca * (R_OUT + 0.6), TOTAL_H - 1.2, sa * (R_OUT + 0.6))
        p_hub_lo = (ca * 4.4, TOTAL_H + 3.6, sa * 4.4)
        rod(p_rim_lo, p_hub_lo, 0.14, "24d8ff" if b_idx % 4 == 0 else "343e4c", metal=0.84, glow=1.2 if b_idx % 4 == 0 else 0.0)
        if b_idx % 3 != 1:
            blk(ca * 12.8, TOTAL_H + 2.0, sa * 12.8, bay_w * 0.78, 0.10, 9.0, "2e3642",
                rot=(-0.30, yaw, 0), style=25, rough=0.34, metal=0.78)

    # Concentric Steel Truss & Glowing Cyan Dome Rings overhead!
    for r_ring, y_ring, col_r, gl in (
        (13.8, TOTAL_H + 1.4, "2a323e", 0.0),
        (8.8,  TOTAL_H + 3.0, "24d8ff", 1.5),
        (4.4,  TOTAL_H + 4.6, "ff2228", 2.0),
    ):
        for k in range(N_BAYS):
            a0, a1 = k * bay_arc, (k + 1) * bay_arc
            rod((cos(a0) * r_ring, y_ring, sin(a0) * r_ring),
                (cos(a1) * r_ring, y_ring, sin(a1) * r_ring), 0.16, col_r, metal=0.86, glow=gl)

    # TWIN SLEEK 2050 INDUSTRIAL STAIRCASES descending to the wet mirror floor
    for sgn in (-1, 1):
        for st in range(11):
            u_s = st / 10.0
            blk(sgn * 13.8, lerp_val(0.2, 2.4, u_s), lerp_val(4.8, 0.0, u_s), 1.9, 0.18, 0.50, "343d48", style=29, metal=0.78)
        rod((sgn * 12.8, 1.1, 4.8), (sgn * 12.8, 3.4, 0.0), 0.07, "24d8ff", glow=1.6)

    # =========================================================================
    # THE 2050 ILLUMINATED "BIG EYE" CENTRAL SURVEILLANCE SPIRE (Işıklı Modern Kule!)
    # =========================================================================
    # Tapered matte obsidian carbon-hex core + glowing vertical data veins!
    blk(0, 5.5, 0, 3.7, 11.0, 3.7, "1c212a", kind="c", style=25, rough=0.24, metal=0.86)
    blk(0, 5.5, 0, 3.82, 9.6, 3.82, "202834", kind="c", style=26, rough=0.28, metal=0.80)
    # 4 Structural Armored Flying Buttress Fins gripping the floor!
    for k in range(4):
        ak = k * pi * 0.5 + pi * 0.25
        blk(cos(ak) * 2.55, 2.8, sin(ak) * 2.55, 0.55, 5.6, 1.95, "262e3a", rot=(0, -ak, 0), style=25, metal=0.84)
        blk(cos(ak) * 3.10, 2.8, sin(ak) * 3.10, 0.10, 5.2, 0.10, "24d8ff", glow=1.8)
    # Armored Blast Door at Tower Base + Vertical Cyan Energy Columns
    blk(0, 1.35, 1.88, 1.25, 2.4, 0.20, "141820", style=13, metal=0.85)
    for k in range(8):
        ak = k * math.tau / 8.0
        blk(cos(ak) * 1.92, 6.2, sin(ak) * 1.92, 0.12, 8.8, 0.12,
            "ff2228" if k % 2 == 0 else "24d8ff", glow=1.8)
    # Glowing "BIG EYE • CORE 04" Holographic Sign Ring on 4 sides of shaft!
    for k in range(4):
        ak = k * pi * 0.5
        blk(sin(ak) * 2.02, 9.2, cos(ak) * 2.02, 2.9, 0.68, 0.08, "ffffff", rot=(0, ak, 0), tex="bigeye_tower_2050", rough=0.22, glow=0.45)

    # Flared 2050 Command Ring Balcony (y = 11.1) + Illuminated Glass Guardrail!
    blk(0, 11.1, 0, 5.8, 0.48, 5.8, "202630", kind="c", style=25, metal=0.86)
    blk(0, 11.12, 0, 5.95, 0.10, 5.95, "24d8ff", kind="c", glow=2.0)
    # Upper 360° Smoked-Glass Command Pod + Triple Crimson BIG EYE Hologram Crown!
    blk(0, 12.8, 0, 4.3, 2.9, 4.3, "141922", kind="c", style=25, rough=0.22, metal=0.88)
    blk(0, 12.8, 0, 4.46, 1.45, 4.46, "0e141c", kind="c", style=28, rough=0.08, metal=0.65)
    blk(0, 14.5, 0, 5.2, 0.55, 5.2, "1e242e", kind="c", style=25, metal=0.86)
    blk(0, 16.0, 0, 0.34, 3.0, 0.34, "546070", kind="c", metal=0.90)
    blk(0, 17.6, 0, 0.55, 0.55, 0.55, "ff1a22", kind="s", glow=3.2)

    # EMBEDDED FIRST-PERSON TIER-2 CELL 04 (z=+17.6, y=5.65!) — Futuristic 2050 Bunk + Framing Laser Bars!
    blk(-1.1, 6.20, 17.8, 1.15, 0.14, 2.2, "242b36", style=25, metal=0.82)
    blk(-1.1, 6.38, 17.8, 1.05, 0.22, 2.05, "32404e", kind="r", rough=0.82)
    blk(-1.1, 6.52, 18.4, 0.88, 0.14, 0.45, "cfd8e2", kind="r", rough=0.82)
    for fbx in (-1.38, -0.92, 0.86, 1.32):
        blk(fbx, 7.25, 15.5, 0.048, 3.0, 0.048, "ff2028", glow=2.2)  # Vertical crimson laser cell bars!
    blk(0.0, 8.65, 15.5, 3.2, 0.16, 0.16, "202630", style=25, metal=0.86)

    m_pano, o_pano = fin()
    all_meshes.update(m_pano)
    sets["panopticon_2050"] = o_pano

    # =========================================================================
    # 3. 2050 DYSTOPIAN HIGH-SECURITY PRISON YARD (Nekki Vector + Fox River!)
    # =========================================================================
    blk, rod, fin = make_batcher("yard2050")
    blk(0, -0.12, 0, 76.0, 0.24, 76.0, "2e3e24", style=22, rough=0.90)
    # Concrete Perimeter Paths, Basketball Court & Outdoor Gym Pad
    blk(0, 0.01, -14.0, 52.0, 0.04, 4.4, "5a626c", style=14)
    blk(-14.5, 0.01, 2.0, 4.0, 0.04, 34.0, "5a626c", style=14)
    blk(14.5,  0.01, 2.0, 4.0, 0.04, 34.0, "5a626c", style=14)
    blk(0.0, 0.015, 12.6, 15.0, 0.04, 9.6, "68707a", style=14, rough=0.76)
    blk(1.5, 0.015, -7.2, 8.0, 0.04, 4.8, "626a74", style=14)

    # 2050 BRUTALIST WORKSHOP BUILDING ON RIGHT (Sandstone + Carbon-Hex Tech Retrofit!)
    blk(16.4, 4.4, -6.0, 12.0, 8.8, 22.0, "6e685e", style=20, rough=0.80)
    blk(13.5, 10.0, -6.0, 6.8, 0.26, 22.6, "4a525c", rot=(0, 0, 0.44), style=24, rough=0.52, metal=0.62)
    blk(19.3, 10.0, -6.0, 6.8, 0.26, 22.6, "3c434c", rot=(0, 0, -0.44), style=24, rough=0.52, metal=0.62)
    blk(10.3, 2.5, -6.0, 0.22, 4.8, 4.2, "182430", style=28, rough=0.14)
    blk(10.22, 5.8, -6.0, 0.12, 0.96, 6.4, "ffffff", rot=(0, -pi / 2, 0), tex="yard_2050_sign", rough=0.25, glow=0.35)

    # TOWERING INDUSTRIAL THERMAL SMOKESTACK RETROFITTED WITH 2050 BEACON RINGS!
    blk(5.8, 17.5, -19.5, 3.6, 35.0, 3.6, "6e4030", kind="c", style=8, rough=0.84)
    blk(5.8, 35.2, -19.5, 4.1, 0.75, 4.1, "2a3038", kind="c", style=25)
    for sy in (14.5, 22.5, 30.5):
        blk(5.8, sy, -19.5, 3.76, 0.26, 3.76, "222730", kind="c", metal=0.84)
        blk(5.8, sy + 0.18, -19.5, 3.84, 0.10, 3.84, "ff1e24", kind="c", glow=2.2)

    # BACK & LEFT 2050 BRUTALIST CELLBLOCK MONOLITHS + DISTANT VECTOR SKYSCRAPERS!
    blk(-19.5, 5.5, -4.0, 11.0, 11.0, 28.0, "464e58", style=14, rough=0.78)
    blk(-19.5, 11.8, -4.0, 11.8, 2.0, 28.6, "242b34", rot=(0, 0, 0.16), style=25, metal=0.75)
    for wy in (3.2, 7.2):
        for wz in range(-14, 10, 4):
            blk(-13.92, wy, wz, 0.20, 2.3, 1.4, "141e28", style=28)
    # Far Rear Monolith Wing + Rooftop Radar Domes & Holographic Propaganda Banner!
    blk(-2.0, 6.2, -23.5, 36.0, 12.4, 10.0, "4a525c", style=14, rough=0.78)
    blk(-2.0, 12.6, -23.5, 36.6, 0.75, 10.4, "222832", style=25)
    blk(-2.0, 12.3, -18.35, 35.8, 0.14, 0.10, "24d8ff", glow=1.6)
    blk(-3.5, 9.8, -18.25, 11.5, 2.1, 0.16, "ffffff", tex="bigeye_obey", rough=0.22, glow=0.40)
    for vx in range(-12, 12, 5):
        blk(vx, 13.4, -20.0, 1.1, 1.1, 1.1, "5c6674", kind="s", style=25, metal=0.78)
    for wx in range(-15, 13, 3):
        blk(wx, 5.2, -18.42, 1.45, 5.2, 0.22, "121922", style=28)
    # Distant Vector Megatowers rising behind the yard!
    for mx, mh, mz in ((-18.0, 42.0, -42.0), (18.0, 48.0, -45.0), (-4.0, 36.0, -48.0)):
        blk(mx, mh * 0.5, mz, 13.0, mh, 13.0, "282f3a", style=14, rough=0.82)
        blk(mx, mh - 1.5, mz + 6.55, 9.0, 0.32, 0.16, "ff2024" if mx > 0 else "24d8ff", glow=1.8)

    # ELEVATED ARMORED GUARD WATCHBOX overlooking the yard (left-back!)
    blk(-7.2, 3.6, -12.2, 0.45, 7.2, 0.45, "242a34", style=25, metal=0.82)
    blk(-4.2, 3.6, -12.2, 0.45, 7.2, 0.45, "242a34", style=25, metal=0.82)
    blk(-5.7, 7.3, -12.2, 4.4, 0.42, 3.8, "202630", style=25, metal=0.84)
    blk(-5.7, 8.6, -12.2, 4.0, 2.2, 3.4, "161c24", style=25, metal=0.82)
    blk(-5.7, 8.9, -10.45, 3.4, 0.95, 0.10, "203c4e", style=28)
    blk(-5.7, 9.9, -12.2, 4.6, 0.34, 4.0, "1c222c", style=25)
    blk(-5.7, 7.5, -10.25, 4.2, 0.10, 0.08, "ff2228", glow=2.2)

    # GALVANIZED CHAIN-LINK + 3D HELICAL COILED RAZOR-WIRE + GLOWING SECURITY PYLONS!
    def add_razor_fence(p0, p1, h=3.4):
        dist = math.dist((p0[0], p0[2]), (p1[0], p1[2]))
        steps = max(2, int(dist / 3.0))
        dx = (p1[0] - p0[0]) / dist
        dz = (p1[2] - p0[2]) / dist
        for i in range(steps + 1):
            u_f = i / steps
            fx = p0[0] + (p1[0] - p0[0]) * u_f
            fz = p0[2] + (p1[2] - p0[2]) * u_f
            blk(fx, h * 0.5, fz, 0.14, h, 0.14, "727c88", kind="c", metal=0.82)
            blk(fx, h + 0.25, fz, 0.08, 0.65, 0.08, "727c88", rot=(0.45 * dx, 0, -0.45 * dz), metal=0.82)
            if i % 2 == 0:
                blk(fx, h + 0.68, fz, 0.12, 0.12, 0.12, "ff2024", kind="s", glow=2.0)
        for ry in (0.15, h * 0.5, h):
            rod((p0[0], ry, p0[2]), (p1[0], ry, p1[2]), 0.06, "8a94a0", metal=0.84)
        n_diag = int(dist / 0.85)
        for k in range(n_diag):
            u0 = k / n_diag
            u1 = min(1.0, (k + 1.5) / n_diag)
            x0, z0 = p0[0] + (p1[0] - p0[0]) * u0, p0[2] + (p1[2] - p0[2]) * u0
            x1, z1 = p0[0] + (p1[0] - p0[0]) * u1, p0[2] + (p1[2] - p0[2]) * u1
            rod((x0, 0.15, z0), (x1, h, z1), 0.022, "76808a", metal=0.78)
            rod((x1, 0.15, z1), (x0, h, z0), 0.022, "76808a", metal=0.78)
        n_coils = int(dist / 0.55)
        for c_i in range(n_coils):
            t0 = c_i / n_coils
            cx = p0[0] + (p1[0] - p0[0]) * t0
            cz = p0[2] + (p1[2] - p0[2]) * t0
            rad = 0.42
            for seg in range(6):
                a0 = seg * math.tau / 6.0
                a1 = (seg + 1) * math.tau / 6.0
                q0 = (cx + (-dz) * cos(a0) * rad * 0.7 + dx * (seg * 0.05), h + 0.35 + sin(a0) * rad,
                      cz + (dx) * cos(a0) * rad * 0.7 + dz * (seg * 0.05))
                q1 = (cx + (-dz) * cos(a1) * rad * 0.7 + dx * ((seg + 1) * 0.05), h + 0.35 + sin(a1) * rad,
                      cz + (dx) * cos(a1) * rad * 0.7 + dz * ((seg + 1) * 0.05))
                rod(q0, q1, 0.024, "cfd8e2", metal=0.92, rough=0.16)

    add_razor_fence((-13.0, 0, 7.6), (-3.2, 0, 7.6), h=3.2)
    add_razor_fence((3.2, 0, 7.6), (13.0, 0, 7.6), h=3.2)
    add_razor_fence((-13.5, 0, -16.0), (13.5, 0, -16.0), h=4.0)

    # YARD PROPS: Basketball Hoop, Weight Benches, Pull-up Cage, Floodlight Towers, Dumpsters!
    blk(6.8, 1.85, 11.2, 0.22, 3.7, 0.22, "2a303a", kind="c", metal=0.8)
    blk(6.2, 3.35, 11.2, 0.10, 1.25, 1.85, "d8e2ec", rough=0.22)
    blk(5.75, 2.98, 11.2, 0.56, 0.06, 0.56, "ff4218", kind="c", metal=0.6)
    for wx in (0.0, 2.8):
        blk(wx, 0.45, -7.2, 0.48, 0.14, 1.55, "1c2028", kind="r")
        blk(wx, 0.98, -7.75, 1.55, 0.05, 0.05, "c4ccd4", kind="c", rot=(0, 0, pi / 2), metal=0.92)
        for sgn in (-0.65, 0.65):
            blk(wx + sgn, 0.98, -7.75, 0.09, 0.44, 0.44, "161a20", kind="c", rot=(0, 0, pi / 2), metal=0.76)
    for px in (7.4, 10.0):
        blk(px, 1.35, -7.2, 0.12, 2.7, 0.12, "363e48", kind="c", metal=0.84)
    blk(8.7, 2.65, -7.2, 2.8, 0.09, 0.09, "c4ccd4", kind="c", rot=(0, 0, pi / 2), metal=0.88)
    # Tall 2050 Stadium Floodlight Towers flanking the yard!
    for fx, fz in ((-11.8, -14.5), (11.8, -14.5)):
        blk(fx, 6.5, fz, 0.34, 13.0, 0.34, "242a34", kind="c", metal=0.84)
        blk(fx, 13.0, fz + 0.35, 2.4, 0.95, 0.38, "1c222a", style=25)
        blk(fx, 13.0, fz + 0.58, 2.1, 0.65, 0.10, "e0f6ff", glow=2.8)
    for dz in (-1.5, -10.5):
        blk(9.0, 0.72, dz, 1.8, 1.44, 2.4, "203228", kind="r", style=25, metal=0.65)

    m_yard, o_yard = fin()
    all_meshes.update(m_yard)
    sets["yard_2050"] = o_yard

    return all_meshes, sets


# ---------------------------------------------------------------------------
# Dynamic 2050 "BIG EYE" Holographic Iris Rings & Volumetric Searchlight Beams!
# ---------------------------------------------------------------------------
def dynamic_bigeye_turret_2050(t):
    """Rotating glowing crimson 2050 BIG EYE holographic iris + true translucent volumetric searchlight cones!"""
    o = []
    sweep = t * 0.92
    pulse = 2.6 + 0.6 * sin(t * 7.5)
    # Triple stacked glowing crimson holographic surveillance rings around upper command pod!
    for ry, rad, gl in ((12.15, 4.65, pulse), (12.80, 4.95, pulse * 1.15), (13.45, 4.65, pulse)):
        a.part(o, (0, ry, 0), (rad, 0.14, rad), (1.0, 0.08, 0.12), "cyl", glow=gl)

    # Dual opposing rotating armored optic pods + translucent volumetric searchlight cones!
    for offset in (0.0, pi):
        ang = sweep + offset
        ex, ez = cos(ang) * 2.42, sin(ang) * 2.42
        yaw = math.atan2(ex, ez)
        a.part(o, (ex, 12.8, ez), (0.78, 0.78, 0.78), (0.10, 0.12, 0.16), "sphere", rough=0.18, metal=0.88)
        a.part(o, (ex * 1.12, 12.8, ez * 1.12), (0.50, 0.50, 0.50), (1.0, 0.06, 0.10), "sphere", glow=3.4)
        # True translucent additive volumetric crimson searchlight cone slicing across the Panopticon!
        bx, bz = cos(ang) * 9.0, sin(ang) * 9.0
        beam = m.item("cyl", m.mat4_trs((bx, 8.2, bz), (0.98, yaw, 0), (1.95, 16.2, 1.95)),
                      (1.0, 0.10, 0.14), 0.1, 0.0, 1.8)
        beam["alpha"] = 0.17
        beam["no_shadow"] = True
        o.append(beam)

    # Vertical skylight god-ray cone descending from central dome cupola!
    godray = m.item("cyl", m.mat4_trs((0.0, 13.5, 0.0), (0, 0, 0), (8.2, 16.5, 8.2)),
                    (0.55, 0.82, 1.0), 0.1, 0.0, 0.9)
    godray["alpha"] = 0.075
    godray["no_shadow"] = True
    o.append(godray)
    return o
