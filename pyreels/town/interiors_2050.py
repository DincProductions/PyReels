"""
Production 005 v0.7 CINEMA — 2050 Hyper-Detailed Interiors & Dynamic Props (interiors_2050.py)
  1. cafeteria_2050 : Cold Vector-Dystopian Mess Hall + Elevated Guard Mezzanine + LED Columns
  2. workshop_2050  : 2050 Industrial Fabrication & Woodshop (warm wood benches inside cyber-concrete hall!)
  3. cell_dig_2050  : 2050 High-Security Cell 04 w/ True 3D 3x3 Removable Stone Masonry Wall + Laser Bars
  4. pipes_2050     : Cathedral-Scale 2050 Sub-Level Utility Pipe Labyrinth w/ Volumetric Steam & Gauges!
"""
import math
from functools import lru_cache
from math import pi, cos, sin
from . import models3d as m
from . import assets003 as a
from .world_2050 import make_batcher


@lru_cache(None)
def build_interiors_2050():
    all_meshes = {}
    sets = {}

    # =========================================================================
    # 1. 2050 COLD CLINICAL MESS HALL (Elevated Guard Walkway + Neon Columns!)
    # =========================================================================
    blk, rod, fin = make_batcher("cafe2050")
    blk(0, -0.10, 0, 22.0, 0.20, 22.0, "66707c", style=19, rough=0.28)
    blk(0, 3.6, -9.6, 22.0, 7.4, 0.45, "3a424d", style=14, rough=0.72)
    blk(-10.2, 3.6, 0, 0.45, 7.4, 22.0, "343c46", style=14, rough=0.72)
    blk(10.2,  3.6, 0, 0.45, 7.4, 22.0, "343c46", style=14, rough=0.72)
    blk(0, 7.2, 0, 22.0, 0.35, 22.0, "1e242e", style=25, metal=0.70)

    # Elevated 2050 Security Mezzanine Walkway across back wall (for Armed Human Guards!)
    blk(0, 3.6, -7.8, 20.0, 0.28, 2.8, "28303b", style=29, metal=0.80)
    blk(0, 4.6, -6.45, 20.0, 0.08, 0.08, "242c36", metal=0.86)
    blk(0, 3.65, -6.42, 20.0, 0.08, 0.08, "24d8ff", glow=1.7)
    for rx in range(-8, 10, 2):
        blk(rx, 4.1, -6.45, 0.07, 1.0, 0.07, "242c36", metal=0.86)

    # Structural Armored Columns w/ Glowing Cyan Accent Strips!
    for wx in (-7.2, -3.2, 3.2, 7.2):
        blk(wx, 3.6, -9.25, 0.52, 7.2, 0.42, "222832", style=25, metal=0.78)
        blk(wx, 3.6, -9.00, 0.08, 6.8, 0.06, "24d8ff", glow=1.6)
    # Holographic Back Wall Sign (completely clear of columns!)
    blk(0, 5.65, -9.18, 7.8, 1.15, 0.12, "ffffff", tex="mess_2050", rough=0.20, glow=0.45)

    # Sleek Stainless Serving Line underneath Mezzanine
    blk(0, 0.58, -7.2, 13.5, 1.16, 1.25, "2a323c", style=25, rough=0.30, metal=0.80)
    blk(0, 1.20, -7.2, 13.8, 0.08, 1.38, "bcc8d4", style=13, rough=0.18, metal=0.90)
    blk(0, 1.62, -6.70, 13.0, 0.70, 0.06, "3c6c84", style=28, rough=0.10)

    # 6 Sleek Brushed-Steel Prison Dining Tables + Trays + Ration Cups!
    for tx in (-4.4, 0.0, 4.4):
        for tz in (-2.4, 2.2):
            blk(tx, 0.82, tz, 3.6, 0.10, 1.25, "8e9aa6", style=13, rough=0.24, metal=0.84)
            for lx in (-1.45, 1.45):
                blk(tx + lx, 0.40, tz, 0.18, 0.80, 0.92, "20262f", style=25, metal=0.84)
            for bz in (-1.00, 1.00):
                blk(tx, 0.46, tz + bz, 3.6, 0.08, 0.42, "525c68", style=13, rough=0.34, metal=0.78)
            for dx in (-1.15, 0.0, 1.15):
                for dz in (-0.30, 0.30):
                    blk(tx + dx, 0.89, tz + dz, 0.56, 0.03, 0.38, "cdd8e2", kind="r", rough=0.20, metal=0.88)
                    blk(tx + dx + 0.09, 0.92, tz + dz, 0.22, 0.045, 0.20, "86785a", kind="r", rough=0.80)
                    blk(tx + dx - 0.16, 0.97, tz + dz, 0.11, 0.15, 0.11, "24a4c4", kind="c", rough=0.25)

    # Linear Suspended Architectural Ceiling LED Light Bars!
    for lx in (-4.4, 0.0, 4.4):
        for lz in (-2.4, 2.2):
            blk(lx, 6.55, lz, 0.06, 1.2, 0.06, "222830", metal=0.84)
            blk(lx, 5.95, lz, 2.4, 0.14, 0.32, "262e38", style=25, metal=0.82)
            blk(lx, 5.85, lz, 2.25, 0.06, 0.22, "dff4ff", glow=2.4)

    m_cafe, o_cafe = fin()
    all_meshes.update(m_cafe)
    sets["cafeteria_2050"] = o_cafe

    # =========================================================================
    # 2. 2050 INDUSTRIAL FABRICATION & WOODSHOP (Rich Lumber + Cyber-Concrete!)
    # =========================================================================
    blk, rod, fin = make_batcher("shop2050")
    blk(0, -0.10, 0, 20.0, 0.20, 20.0, "3c424a", style=14, rough=0.68)
    blk(0, 3.4, -7.4, 20.0, 7.0, 0.45, "444b54", style=14, rough=0.74)
    blk(-8.6, 3.4, 0, 0.45, 7.0, 20.0, "3c424c", style=14, rough=0.74)
    blk(8.6,  3.4, 0, 0.45, 7.0, 20.0, "3c424c", style=14, rough=0.74)
    blk(0, 6.6, 0, 20.0, 0.32, 20.0, "202630", style=25, metal=0.76)

    # Overhead Yellow/Steel Industrial Gantry I-Beam + Glowing Fabrication Sign
    blk(0, 5.55, -2.0, 17.0, 0.42, 0.48, "b8861e", style=13, metal=0.74)
    blk(0, 4.55, -7.08, 7.6, 1.05, 0.12, "ffffff", tex="shop_2050", rough=0.22, glow=0.38)

    # Wooden Tool Pegboard Wall + Hanging Saws, Wrenches, Blueprints & Spare Red Hammers!
    blk(-2.4, 2.45, -7.08, 5.8, 2.2, 0.14, "68482c", style=17, rough=0.70)
    for tx in (-4.4, -3.5, -2.6, -1.7, -0.8, 0.1):
        blk(tx, 2.60, -6.96, 0.14, 0.88, 0.05, "bcc4ce", style=13, metal=0.88)
        blk(tx, 3.02, -6.94, 0.25, 0.22, 0.08, "c4221e", kind="r", rough=0.30)
    blk(2.6, 2.25, -7.02, 2.6, 0.14, 0.48, "7c5634", style=17)
    blk(2.2, 2.58, -6.95, 0.36, 0.48, 0.36, "cc3022", kind="c", metal=0.50)
    blk(3.0, 2.52, -6.95, 0.30, 0.40, 0.30, "2674a8", kind="c", metal=0.55)

    # 6 Heavy Textured Wood-Grain Workbenches (Josh front-center at x=0, z=-1.0!)
    for wx, wz in ((0.0, -1.0), (-4.8, -1.4), (4.8, -1.4), (-4.6, -4.6), (0.0, -4.6), (4.6, -4.6)):
        blk(wx, 0.94, wz, 3.4, 0.18, 1.32, "b6824c", style=17, rough=0.56)
        blk(wx, 0.26, wz, 3.0, 0.10, 1.10, "805a34", style=17, rough=0.68)
        for lx in (-1.45, 1.45):
            for lz in (-0.52, 0.52):
                blk(wx + lx, 0.47, wz + lz, 0.18, 0.94, 0.18, "242b36", style=25, metal=0.82)

    # Cast-Iron Bench Vise + Clamped Hero Timber Plank + Lumber Stacks + Sawdust!
    blk(-1.35, 1.05, -0.40, 0.42, 0.24, 0.34, "20344c", kind="r", style=13, metal=0.80)
    blk(-1.35, 1.06, -0.18, 0.38, 0.06, 0.06, "d2dce4", kind="c", rot=(0, 0, pi / 2), metal=0.92)
    blk(0.0, 1.09, -1.0, 2.28, 0.13, 0.48, "d4a466", style=17, rough=0.52)
    for i in range(5):
        blk(-4.8, 1.08 + i * 0.11, -1.4, 2.6, 0.09, 0.42, "c89658", style=17, rough=0.62)
        blk(4.4,  0.10 + i * 0.12, 1.8,  3.0, 0.10, 0.48, "be8c50", style=17, rough=0.64)
    for sx, sz in ((-0.95, -0.72), (0.98, -1.25), (0.62, -0.68)):
        blk(sx, 1.05, sz, 0.22, 0.04, 0.14, "d2a264", rot=(0, sx * 2, 0), style=17)
    blk(0, 0.01, 1.6, 15.0, 0.02, 0.45, "ffffff", style=16)

    # Overhead Warm Industrial Pendant Work Lamps!
    for lx, lz in ((0.0, -1.0), (-4.8, -1.4), (4.8, -1.4)):
        blk(lx, 5.1, lz, 0.06, 2.4, 0.06, "222830", metal=0.84)
        blk(lx, 3.85, lz, 0.90, 0.38, 0.90, "242b34", kind="c", style=25, metal=0.80)
        blk(lx, 3.64, lz, 0.46, 0.16, 0.46, "ffe4a8", kind="s", glow=2.6)

    m_shop, o_shop = fin()
    all_meshes.update(m_shop)
    sets["workshop_2050"] = o_shop

    # =========================================================================
    # 3. 2050 HIGH-SECURITY CELL 04 (True 3D Carvable Masonry + Laser Door!)
    # =========================================================================
    blk, rod, fin = make_batcher("cell2050")
    blk(0, -0.10, 0, 8.8, 0.20, 8.8, "343b44", style=15, rough=0.34, metal=0.58)
    blk(0, 0.01, 2.48, 6.8, 0.02, 0.42, "ffffff", style=16)
    blk(-3.4, 2.2, 0, 0.36, 4.6, 7.2, "4a505a", style=14, rough=0.74)
    blk(3.4,  2.2, 0, 0.36, 4.6, 7.2, "4a505a", style=14, rough=0.74)
    blk(0, 4.45, 0, 7.6, 0.28, 7.6, "262c34", style=25, rough=0.50)

    # Back Heavy Stone Masonry Wall framing the real 1.75m x 1.75m carve-out opening at (0.35, 1.15, -3.2)!
    blk(-2.05, 2.2, -3.2, 3.1, 4.6, 0.42, "686662", style=20, rough=0.80)
    blk(2.35,  2.2, -3.2, 2.3, 4.6, 0.42, "686662", style=20, rough=0.80)
    blk(0.35,  3.25, -3.2, 1.75, 2.5, 0.42, "686662", style=20, rough=0.80)
    blk(0.35,  0.15, -3.2, 1.75, 0.32, 0.42, "686662", style=20, rough=0.80)

    # Hidden Illuminated 2050 Pipe Chamber right behind the stone wall!
    blk(0.35, 2.0, -5.8, 5.6, 4.4, 0.32, "1e242c", style=14, rough=0.80)
    blk(0.35, -0.10, -4.5, 5.6, 0.20, 2.8, "242b34", style=27, rough=0.30)
    blk(-0.25, 1.5, -4.8, 0.50, 4.2, 0.50, "8a5e44", kind="c", style=18, rough=0.42, metal=0.72)
    blk(1.05,  1.5, -5.0, 0.58, 4.2, 0.58, "60707c", kind="c", style=18, rough=0.42, metal=0.76)

    # Sleek 2050 Bunk Bed + Glowing Wall Terminal + Tally Marks + Plumbing!
    blk(-2.25, 0.52, -1.0, 1.55, 0.12, 2.65, "242b34", style=25, metal=0.80)
    blk(-2.25, 0.72, -1.0, 1.42, 0.26, 2.50, "344656", kind="r", rough=0.84)
    blk(-2.25, 0.90, -1.85, 1.15, 0.16, 0.56, "cfd8e2", kind="r", rough=0.84)
    blk(-2.25, 0.86, -0.55, 1.46, 0.08, 1.55, "22384c", kind="r", rough=0.88)
    for lx in (-2.95, -1.55):
        for lz in (-2.25, 0.25):
            blk(lx, 0.95, lz, 0.10, 1.9, 0.10, "202630", kind="c", metal=0.84)
    blk(-2.25, 1.95, -1.0, 1.55, 0.12, 2.65, "242b34", style=25, metal=0.80)
    # 2050 Holographic Wall Status Terminal on right wall
    blk(3.20, 2.15, 0.4, 0.08, 0.72, 1.05, "141a22", style=25)
    blk(3.15, 2.15, 0.4, 0.04, 0.56, 0.88, "24d8ff", glow=1.5)
    # Scratched white tally marks
    for ti in range(4):
        blk(-3.18, 2.15, -2.25 + ti * 0.11, 0.03, 0.34, 0.025, "e2e0d6", rough=0.9)
    blk(-3.17, 2.15, -2.08, 0.03, 0.03, 0.50, "e2e0d6", rot=(0.55, 0, 0), rough=0.9)
    # Stainless Steel Sink/Toilet + Conduit
    blk(2.75, 0.85, -1.9, 0.75, 0.75, 0.82, "9ca8b4", kind="r", rough=0.20, metal=0.88)
    blk(2.68, 0.44, -0.6, 0.68, 0.52, 0.76, "9ca8b4", kind="r", rough=0.20, metal=0.88)
    blk(3.12, 2.2, -1.9, 0.12, 4.2, 0.12, "78604c", kind="c", style=18, metal=0.76)

    # Futuristic Laser Frame + Outer 2050 Curved Catwalk Corridor!
    blk(0, 0.12, 2.75, 6.8, 0.24, 0.36, "1c222a", style=25, metal=0.84)
    blk(0, 4.15, 2.75, 6.8, 0.28, 0.38, "1c222a", style=25, metal=0.84)
    blk(0, 2.2, 8.2, 16.0, 5.4, 0.32, "323a46", style=21, rough=0.68)
    blk(0, 3.9, 8.00, 16.0, 0.10, 0.08, "24d8ff", glow=1.6)
    blk(0, -0.10, 5.5, 16.0, 0.20, 5.8, "28303a", style=29, rough=0.34, metal=0.78)

    m_cell, o_cell = fin()
    all_meshes.update(m_cell)
    sets["cell_dig_2050"] = o_cell

    # =========================================================================
    # 4. CATHEDRAL-SCALE 2050 SUB-LEVEL UTILITY PIPE LABYRINTH (Solo Finale!)
    # =========================================================================
    blk, rod, fin = make_batcher("pipe2050")
    # Flooded wet obsidian reflection trench (surface=27!) + perforated steel catwalk (surface=29!)
    blk(0, -0.22, -12.0, 9.6, 0.20, 48.0, "202832", style=27, rough=0.28)
    blk(0, -0.02, -12.0, 2.55, 0.12, 46.0, "424c58", style=29, rough=0.32, metal=0.76)
    for sgn in (-1, 1):
        blk(sgn * 1.36, 0.045, -12.0, 0.26, 0.02, 46.0, "ffffff", style=16)
        blk(sgn * 4.4, 3.0, -12.0, 0.45, 6.6, 48.0, "343c46", style=14, rough=0.78)
    blk(0, 6.1, -12.0, 9.6, 0.45, 48.0, "202630", style=25, rough=0.68)
    for z in range(-30, 8, 4):
        for sgn in (-1, 1):
            blk(sgn * 4.05, 3.0, z, 0.50, 6.2, 0.58, "242b34", style=25, metal=0.78)
        blk(0, 5.7, z, 8.6, 0.60, 0.60, "242b34", style=25, metal=0.78)

    # Massive Multi-Level Labyrinth of Flanged Rusted & Titanium Conduits, Red Valves & Gauges!
    for sgn in (-1, 1):
        pipe_specs = [
            (sgn * 3.35, 0.76, 0.72, "7e5840"),
            (sgn * 3.12, 1.78, 0.90, "5e6a76"),
            (sgn * 3.38, 2.98, 0.64, "8e5e3e"),
            (sgn * 3.00, 4.22, 0.80, "4e5c68"),
            (sgn * 2.28, 5.10, 0.56, "7a5640"),
        ]
        for px, py, prad, pcol in pipe_specs:
            blk(px, py, -12.0, prad, 46.0, prad, pcol, rot=(pi / 2, 0, 0), kind="c", style=18, rough=0.40, metal=0.78)
            for fz in range(-28, 8, 4):
                blk(px, py, fz, prad * 1.28, 0.18, prad * 1.28, "242a32", rot=(pi / 2, 0, 0), kind="c", style=25, metal=0.88)
        for vz in range(-26, 6, 5):
            blk(sgn * 2.48, 3.0, vz, 0.36, 6.0, 0.36, "76604e", kind="c", style=18, rough=0.44, metal=0.74)
            blk(sgn * 2.16, 1.65, vz, 0.14, 0.54, 0.54, "e02020", rot=(0, 0, pi / 2), kind="c", rough=0.28, metal=0.62)
            # Glowing digital 2050 pressure gauge!
            blk(sgn * 2.24, 2.38, vz, 0.10, 0.30, 0.30, "cfa642", rot=(0, 0, pi / 2), kind="c", metal=0.88)
            blk(sgn * 2.18, 2.38, vz, 0.04, 0.22, 0.22, "44f0ff", rot=(0, 0, pi / 2), kind="c", glow=1.6)
    for ox, oy, orad in ((-1.20, 5.05, 0.68), (0.0, 5.18, 0.84), (1.25, 5.00, 0.62)):
        blk(ox, oy, -12.0, orad, 46.0, orad, "566270", rot=(pi / 2, 0, 0), kind="c", style=18, rough=0.42, metal=0.80)
    # Maintenance Ladder + Escape Breach Wall behind Josh
    for ly in range(1, 11):
        blk(-1.85, ly * 0.48, -4.0, 0.68, 0.055, 0.055, "8e9aa6", metal=0.88)
    blk(0, 3.0, 6.4, 9.0, 6.2, 0.48, "4a505a", style=20, rough=0.80)
    blk(0, 4.0, 6.10, 4.2, 0.74, 0.10, "ffffff", tex="pipe_2050", rough=0.22, glow=0.45)
    blk(0, 1.15, 6.12, 1.75, 1.75, 0.16, "080b10", kind="r", rough=0.95)

    m_pipe, o_pipe = fin()
    all_meshes.update(m_pipe)
    sets["pipes_2050"] = o_pipe

    return all_meshes, sets


# ---------------------------------------------------------------------------
# Dynamic Props: Animated Sinking Nails, Sparks, 3D Stone Wall Cavity & Volumetric Steam!
# ---------------------------------------------------------------------------
def animated_nails_and_sparks(t, strike_phase):
    o = []
    depth = 0.03 + 0.07 * min(1.0, max(0.0, (t - 24.25) / 5.5))
    for nx, ny in ((-0.42, 1.19), (0.08, 1.25 - depth), (0.50, 1.24)):
        a.part(o, (nx, ny, -1.0), (0.036, 0.18, 0.036), (0.86, 0.90, 0.96), "cyl", rough=0.14, metal=0.96)
        a.part(o, (nx, ny + 0.09, -1.0), (0.094, 0.028, 0.094), (0.90, 0.94, 0.98), "cyl", rough=0.12, metal=0.96)
    if strike_phase < 0.22:
        for k in range(8):
            ang = k * 0.785 + t * 5.0
            r = 0.07 + strike_phase * 1.65
            a.part(o, (0.08 + cos(ang) * r, 1.28 + strike_phase * 1.0 - strike_phase * strike_phase * 2.5, -1.0 + sin(ang) * r),
                   (0.044, 0.044, 0.044), (1.0, 0.74, 0.16), "sphere", glow=3.6)
    return o


def cctv_2050(pos=(0, 3.6, 0), yaw=0.0, pitch=0.25, t=0.0, phase=0.0):
    o = []
    swivel = yaw + 0.42 * sin(t * 1.4 + phase)
    root = m.mat4_translate(*pos) @ m.mat4_rot_y(swivel) @ m.mat4_rot_x(pitch)
    a.part(o, (0, 0.12, -0.22), (0.12, 0.24, 0.34), (0.16, 0.20, 0.26), "rbox", parent=root, metal=0.84)
    a.part(o, (0, 0, 0.05), (0.24, 0.22, 0.56), (0.22, 0.26, 0.32), "rbox", parent=root, rough=0.24, metal=0.78)
    a.part(o, (0, 0, 0.34), (0.18, 0.18, 0.08), (0.06, 0.08, 0.10), "cyl", rot=(pi / 2, 0, 0), parent=root, rough=0.1)
    led_glow = 2.8 if (int(t * 4.0 + phase) % 2 == 0) else 0.4
    a.part(o, (0.08, 0.07, 0.33), (0.048, 0.048, 0.048), (1.0, 0.08, 0.12), "sphere", parent=root, glow=led_glow)
    return o


def dynamic_cell_dig_2050(t, hole_stage=0, chipping=False):
    o = []
    pulse = 2.2 + 0.45 * sin(t * 5.2)
    for bx in (-2.4, -1.6, -0.8, 0.0, 0.8, 1.6, 2.4):
        a.part(o, (bx, 2.12, 2.75), (0.048, 3.72, 0.048), (1.0, 0.09, 0.12), "cyl", glow=pulse)
    a.part(o, (0, 4.25, -0.5), (1.6, 0.10, 0.34), (0.72, 0.90, 1.0), "rbox", glow=2.0)

    if hole_stage == 0:
        removed = set()
        back_plate = True
    elif hole_stage == 1:
        removed = {(1, 1)}
        back_plate = True
    elif hole_stage == 2:
        removed = {(1, 1), (0, 1), (1, 0), (1, 2), (2, 1)}
        back_plate = True
    else:
        removed = {(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (2, 1)}
        back_plate = False

    if back_plate:
        a.part(o, (0.35, 1.15, -3.52), (1.84, 1.84, 0.12), (0.06, 0.07, 0.10), "box", rough=0.96)

    for row in range(3):
        for col in range(3):
            if (row, col) in removed:
                continue
            bx = 0.35 + (col - 1) * 0.59 + (0.05 if row == 1 else 0.0)
            by = 0.58 + row * 0.58
            shade = 0.40 + 0.03 * ((row + col) % 2)
            a.part(o, (bx, by, -3.20), (0.61, 0.58, 0.42), (shade + 0.01, shade, shade - 0.01), "box", rough=0.80)
            o[-1]["surface"] = 20

    if hole_stage >= 1:
        rubble_sets = {
            1: [(0.18, -2.76, 0.18), (0.56, -2.68, 0.16), (0.34, -2.50, 0.13), (0.02, -2.85, 0.12)],
            2: [(-0.18, -2.72, 0.24), (0.34, -2.62, 0.26), (0.78, -2.76, 0.22),
                (0.12, -2.38, 0.19), (0.62, -2.44, 0.17), (-0.05, -2.18, 0.14), (0.48, -2.12, 0.15)],
            3: [(-0.34, -2.65, 0.28), (0.16, -2.48, 0.25), (0.82, -2.58, 0.29),
                (1.12, -2.80, 0.23), (-0.12, -2.18, 0.19), (0.56, -2.12, 0.21), (0.32, -3.55, 0.24)],
        }
        for rx, rz, rs in rubble_sets[hole_stage]:
            a.part(o, (rx, rs * 0.42, rz), (rs * 1.1, rs * 0.65, rs), (0.44, 0.43, 0.40), "rbox", rot=(0.35, rx * 7, 0.25))
            o[-1]["surface"] = 20
        if hole_stage == 3:
            a.part(o, (0.35, 3.0, -4.6), (2.4, 0.14, 0.24), (0.20, 0.92, 1.0), "rbox", glow=3.0)
            a.part(o, (0.35, 1.2, -5.5), (0.34, 2.8, 0.34), (1.0, 0.22, 0.14), "cyl", glow=1.8)
            # Volumetric cyan light shaft spilling softly through the jagged stone hole into Cell 04!
            shaft = m.item("cyl", m.mat4_trs((0.35, 1.15, -2.95), (pi / 2, 0, 0), (0.88, 2.2, 0.88)),
                           (0.24, 0.90, 1.0), 0.1, 0.0, 1.0)
            shaft["alpha"] = 0.085
            shaft["no_shadow"] = True
            o.append(shaft)

    if chipping:
        sp = (t * 2.1) % 1.0
        if sp < 0.35:
            for k in range(6):
                ang = k * 1.05 + t * 4.0
                r = 0.08 + sp * 1.15
                a.part(o, (0.35 + cos(ang) * r, 1.18 + sp * 0.58 - sp * sp * 2.0, -2.92 + sp * 0.55),
                       (0.048, 0.048, 0.048), (1.0, 0.78, 0.42), "sphere", glow=2.6)
    return o


def dynamic_pipe_lights_2050(t):
    o = []
    for i, z in enumerate(range(-26, 6, 6)):
        col = (1.0, 0.14, 0.12) if (i % 2 == 0) else (0.18, 0.88, 1.0)
        a.part(o, (0.0, 5.50, z), (1.5, 0.16, 0.36), col, "rbox", glow=2.5)
    # Translucent Volumetric Steam Plumes venting from high-pressure pipe flanges!
    for idx, (sx, sy, sz) in enumerate(((-2.3, 1.85, -4.0), (2.3, 2.95, -9.0), (-2.2, 3.6, -14.0), (2.2, 1.75, -18.0), (-2.1, 2.2, -22.0))):
        ph = (t * 0.75 + idx * 0.31) % 1.0
        st = m.item("sphere", m.mat4_trs((sx * (1.0 - ph * 0.42), sy + ph * 0.85, sz), (0, 0, 0),
                                         (0.45 + ph * 0.85, 0.38 + ph * 0.65, 0.45 + ph * 0.85)),
                    (0.72, 0.88, 0.96), 0.9, 0.0, 0.35)
        st["alpha"] = 0.22 * (1.0 - ph)
        st["no_shadow"] = True
        o.append(st)
    a.part(o, (0.0, 2.6, -31.0), (5.6, 4.6, 0.2), (0.20, 0.74, 0.98), "box", glow=1.6)
    return o
