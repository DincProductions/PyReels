"""PyReels v1.5.1 Painterly Anime & Anime 2D Painterly Scenery, Character Modeler, Lighting & Film Grade.

Produces hand-painted painterly anime-inspired 2D anime frames on CPU (Pillow + NumPy):
- Volumetric multi-layered cumulus clouds with sunlit cream tops & lavender undersides
- Atmospheric-perspective mountains, rolling hills, village cottages, trees & swaying grass
- Diagonal golden sunbeams, drifting sakura petals, glowing fireflies & cozy steam wisps
- Organic anime character modeling: tapered jawline, layered wind-swaying hair with
  bangs/braid/highlights, almond gradient-iris eyes, cel-shaded clothing & sunlit rim light
- Warm painterly film bloom & subtle watercolor grain post-grade
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .rig2d import _darken, _lighten, _parse_rgba, evaluate_rig2d_pose

GHIBLI_THEMES: dict[str, dict[str, Any]] = {
    "summer_day": {
        "sky_top": (46, 134, 214),
        "sky_mid": (122, 198, 246),
        "sky_bot": (235, 246, 255),
        "cloud_lit": (255, 253, 245, 242),
        "cloud_sh": (176, 202, 232, 225),
        "mtn_far": (118, 162, 198, 255),
        "mtn_mid": (86, 146, 142, 255),
        "hill_back": (74, 152, 92, 255),
        "hill_front": (54, 134, 68, 255),
        "ground": (78, 148, 72, 255),
        "sun_color": (255, 248, 214, 110),
        "warmth": 1.04,
    },
    "golden_hour": {
        "sky_top": (72, 92, 162),
        "sky_mid": (236, 154, 118),
        "sky_bot": (255, 224, 158),
        "cloud_lit": (255, 238, 198, 242),
        "cloud_sh": (184, 128, 146, 220),
        "mtn_far": (132, 112, 152, 255),
        "mtn_mid": (112, 108, 118, 255),
        "hill_back": (96, 128, 78, 255),
        "hill_front": (72, 112, 60, 255),
        "ground": (92, 124, 64, 255),
        "sun_color": (255, 216, 136, 125),
        "warmth": 1.12,
    },
    "twilight_sakura": {
        "sky_top": (48, 44, 102),
        "sky_mid": (166, 108, 162),
        "sky_bot": (252, 196, 186),
        "cloud_lit": (255, 224, 226, 235),
        "cloud_sh": (138, 104, 158, 220),
        "mtn_far": (94, 82, 134, 255),
        "mtn_mid": (74, 72, 114, 255),
        "hill_back": (66, 94, 86, 255),
        "hill_front": (46, 78, 68, 255),
        "ground": (58, 92, 74, 255),
        "sun_color": (255, 196, 210, 95),
        "warmth": 1.06,
    },
    "starry_night": {
        "sky_top": (14, 22, 54),
        "sky_mid": (28, 46, 94),
        "sky_bot": (54, 82, 132),
        "cloud_lit": (118, 146, 188, 180),
        "cloud_sh": (36, 54, 96, 190),
        "mtn_far": (32, 48, 86, 255),
        "mtn_mid": (24, 42, 72, 255),
        "hill_back": (24, 54, 56, 255),
        "hill_front": (18, 44, 44, 255),
        "ground": (22, 50, 48, 255),
        "sun_color": (210, 232, 255, 70),
        "warmth": 0.96,
    },
}

ANIME_FX_TYPES = ("sakura", "fireflies", "sunbeams", "steam", "leaves")


def _draw_cumulus_cloud(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    scale: float,
    lit: tuple[int, int, int, int],
    shadow: tuple[int, int, int, int],
) -> None:
    """Paint a puffy multi-puff Painterly Anime cumulus cloud with soft shadow underside & sunlit crown."""
    puffs = [
        (-1.15, 0.22, 0.52),
        (-0.62, -0.05, 0.68),
        (0.0, -0.24, 0.84),
        (0.68, -0.02, 0.66),
        (1.18, 0.24, 0.48),
        (-0.28, 0.22, 0.62),
        (0.34, 0.24, 0.60),
    ]
    # Shadow base slightly lowered
    for ox, oy, r in puffs:
        rr = r * scale
        px = cx + ox * scale
        py = cy + (oy + 0.14) * scale
        draw.ellipse([px - rr, py - rr * 0.82, px + rr, py + rr * 0.82], fill=shadow)
    # Sunlit warm crown
    for ox, oy, r in puffs:
        rr = r * scale * 0.94
        px = cx + ox * scale
        py = cy + oy * scale
        draw.ellipse([px - rr, py - rr * 0.84, px + rr, py + rr * 0.78], fill=lit)


def _draw_cottage(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    s: float,
    t: float,
    is_night: bool,
) -> None:
    """Paint a cozy Painterly Anime village cottage with terracotta roof, warm glowing windows & chimney smoke."""
    wall = (242, 228, 198, 255) if not is_night else (88, 96, 118, 255)
    wall_sh = _darken(wall, 0.84)
    roof = (188, 86, 62, 255) if not is_night else (84, 52, 62, 255)
    outline = (62, 42, 34, 220)
    win = (255, 226, 128, 245) if is_night else (164, 212, 232, 235)

    # Chimney + gentle smoke puffs
    ch_x = x + s * 0.28
    draw.rectangle([ch_x, y - s * 1.12, ch_x + s * 0.18, y - s * 0.55], fill=(168, 118, 98, 255), outline=outline, width=1)
    for i in range(4):
        p = ((t * 0.45 + i * 0.25) % 1.0)
        sx = ch_x + s * 0.09 + math.sin(p * 5.0 + i) * s * 0.16 + p * s * 0.22
        sy = y - s * 1.15 - p * s * 0.95
        sr = s * (0.08 + p * 0.16)
        sa = int(125 * (1.0 - p))
        draw.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(248, 246, 242, sa))

    # Main wall + shaded side
    draw.rectangle([x - s * 0.60, y - s * 0.62, x + s * 0.60, y], fill=wall, outline=outline, width=2)
    draw.rectangle([x + s * 0.15, y - s * 0.62, x + s * 0.60, y], fill=wall_sh)
    # Pitched terracotta roof
    roof_pts = [(x - s * 0.74, y - s * 0.58), (x, y - s * 1.08), (x + s * 0.74, y - s * 0.58)]
    draw.polygon(roof_pts, fill=roof, outline=outline, width=2)
    # Door & glowing window
    draw.rounded_rectangle([x - s * 0.12, y - s * 0.36, x + s * 0.12, y], radius=max(2, int(s * 0.05)), fill=(124, 78, 52, 255), outline=outline, width=1)
    draw.rectangle([x - s * 0.44, y - s * 0.44, x - s * 0.22, y - s * 0.22], fill=win, outline=outline, width=1)
    draw.rectangle([x + s * 0.24, y - s * 0.44, x + s * 0.46, y - s * 0.22], fill=win, outline=outline, width=1)


def _draw_ghibli_tree(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    s: float,
    t: float,
    palette: tuple[tuple[int, int, int, int], tuple[int, int, int, int], tuple[int, int, int, int]],
) -> None:
    """Paint a painterly multi-cluster Painterly Anime tree with swaying foliage and sunlit leaf highlights."""
    dark_leaf, mid_leaf, lit_leaf = palette
    sway = math.sin(t * 1.4 + x * 0.01) * s * 0.04
    trunk_col = (102, 72, 52, 255)
    outline = (54, 38, 30, 210)
    # Tapered trunk
    draw.polygon(
        [(x - s * 0.12, y), (x + s * 0.12, y), (x + s * 0.07 + sway * 0.4, y - s * 0.78), (x - s * 0.07 + sway * 0.4, y - s * 0.78)],
        fill=trunk_col,
        outline=outline,
        width=2,
    )
    clusters = [
        (-0.42, -0.82, 0.44),
        (0.42, -0.80, 0.42),
        (0.0, -1.16, 0.56),
        (-0.28, -1.04, 0.42),
        (0.30, -1.02, 0.40),
    ]
    for ox, oy, r in clusters:
        cx, cy, rr = x + ox * s + sway, y + oy * s, r * s
        draw.ellipse([cx - rr, cy - rr * 0.88, cx + rr, cy + rr * 0.88], fill=dark_leaf)
    for ox, oy, r in clusters:
        cx, cy, rr = x + ox * s + sway * 1.1, y + (oy - 0.06) * s, r * s * 0.84
        draw.ellipse([cx - rr, cy - rr * 0.82, cx + rr, cy + rr * 0.80], fill=mid_leaf)
    # Sunlit top dappled highlights
    for ox, oy, r in ((-0.12, -1.28, 0.28), (0.22, -1.12, 0.22), (-0.34, -0.96, 0.20)):
        cx, cy, rr = x + ox * s + sway * 1.2, y + oy * s, r * s
        draw.ellipse([cx - rr, cy - rr * 0.78, cx + rr, cy + rr * 0.75], fill=lit_leaf)


def render_ghibli_background(
    spec: dict[str, Any],
    w: int,
    h: int,
    t: float,
    cam_x: float = 0.5,
) -> Image.Image:
    """Render a full painterly Painterly Anime/anime layered background with parallax sky, clouds, hills, village & grass."""
    theme_name = str(spec.get("theme", "summer_day")).lower()
    th = GHIBLI_THEMES.get(theme_name, GHIBLI_THEMES["summer_day"])
    is_night = theme_name == "starry_night"

    # 3-stop smooth atmospheric sky gradient
    y = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    split = 0.48
    u1 = np.clip(y / split, 0.0, 1.0)
    u2 = np.clip((y - split) / (1.0 - split), 0.0, 1.0)
    t_col = np.array(th["sky_top"], dtype=np.float32)
    m_col = np.array(th["sky_mid"], dtype=np.float32)
    b_col = np.array(th["sky_bot"], dtype=np.float32)
    sky_row = np.where(y <= split, t_col * (1.0 - u1) + m_col * u1, m_col * (1.0 - u2) + b_col * u2)
    arr = np.broadcast_to(sky_row[:, None, :], (h, w, 3)).clip(0, 255).astype(np.uint8).copy()
    img = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    # Twinkling stars for night/twilight
    if theme_name in ("starry_night", "twilight_sakura"):
        rng = np.random.default_rng(77)
        n_st = 55 if is_night else 22
        xs, ys = rng.uniform(0, w, n_st), rng.uniform(0, h * 0.42, n_st)
        rs = rng.uniform(1.2, max(2.4, w * 0.004), n_st)
        for i in range(n_st):
            a = int((140 + 100 * math.sin(t * 2.2 + i)) * (1.0 if is_night else 0.55))
            r = float(rs[i])
            draw.ellipse([xs[i] - r, ys[i] - r, xs[i] + r, ys[i] + r], fill=(255, 252, 232, a))

    # Soft sun / moon halo
    sun_x = w * float(spec.get("sun_x", 0.78))
    sun_y = h * float(spec.get("sun_y", 0.20))
    sun_c = th["sun_color"]
    for mult, af in ((0.22, 0.28), (0.13, 0.52), (0.065, 1.0)):
        sr = min(w, h) * mult
        draw.ellipse([sun_x - sr, sun_y - sr, sun_x + sr, sun_y + sr], fill=(sun_c[0], sun_c[1], sun_c[2], int(sun_c[3] * af)))

    # Drifting Painterly Anime volumetric cumulus clouds (parallax 0.20)
    dx_cloud = (cam_x - 0.5) * w * 0.20
    cloud_specs = [
        (0.22, 0.20, 0.14, 0.008),
        (0.68, 0.16, 0.17, 0.006),
        (0.88, 0.30, 0.13, 0.010),
        (0.12, 0.33, 0.11, 0.007),
    ]
    for cx0, cy0, sc, drift in cloud_specs:
        cx = ((cx0 + t * drift) % 1.35 - 0.15) * w - dx_cloud
        _draw_cumulus_cloud(draw, cx, cy0 * h, sc * min(w, h), th["cloud_lit"], th["cloud_sh"])

    # Distant misty mountain ridge (parallax 0.32)
    dx_mtn = (cam_x - 0.5) * w * 0.32
    mtn_pts = [(0, h * 0.75)]
    for i in range(18):
        px = (i / 17.0) * w * 1.4 - w * 0.2 - dx_mtn
        py = h * (0.52 - 0.08 * math.sin(i * 0.75) - 0.04 * math.cos(i * 1.6))
        mtn_pts.append((px, py))
    mtn_pts.append((w * 1.2, h * 0.75))
    draw.polygon(mtn_pts, fill=th["mtn_far"])

    # Midground rolling hills (parallax 0.55)
    dx_hill = (cam_x - 0.5) * w * 0.55
    hill1 = [(-w * 0.2, h * 0.85)]
    for i in range(24):
        u = i / 23.0
        px = (u * 1.4 - 0.2) * w - dx_hill
        py = h * (0.60 + 0.045 * math.sin(u * math.tau * 1.1 + 0.4))
        hill1.append((px, py))
    hill1.append((w * 1.2, h * 0.85))
    draw.polygon(hill1, fill=th["hill_back"])

    # Optional cozy village cottages & trees on the hills
    if spec.get("village", True):
        _draw_cottage(draw, w * 0.24 - dx_hill, h * 0.62, min(w, h) * 0.085, t, is_night)
        _draw_cottage(draw, w * 0.79 - dx_hill, h * 0.64, min(w, h) * 0.072, t + 1.1, is_night)

    # Foreground lush meadow & dirt path (parallax 0.85)
    dx_fg = (cam_x - 0.5) * w * 0.85
    hill2 = [(-w * 0.2, h)]
    for i in range(24):
        u = i / 23.0
        px = (u * 1.4 - 0.2) * w - dx_fg
        py = h * (0.68 + 0.032 * math.cos(u * math.tau * 0.9))
        hill2.append((px, py))
    hill2.append((w * 1.2, h))
    draw.polygon(hill2, fill=th["hill_front"])

    # Warm sunlit meadow path
    path_col = (218, 196, 152, 225) if not is_night else (64, 72, 86, 220)
    path_pts = [
        (w * 0.36 - dx_fg, h * 0.70),
        (w * 0.64 - dx_fg, h * 0.70),
        (w * 0.84 - dx_fg, h),
        (w * 0.16 - dx_fg, h),
    ]
    draw.polygon(path_pts, fill=path_col)

    # Lush Painterly Anime trees framing left & right edges
    if spec.get("trees", True):
        if theme_name == "twilight_sakura":
            leaf_pal = ((166, 76, 118, 255), (226, 134, 168, 255), (255, 206, 222, 255))
        elif is_night:
            leaf_pal = ((16, 42, 48, 255), (28, 66, 72, 255), (56, 98, 108, 255))
        else:
            leaf_pal = ((32, 92, 52, 255), (56, 136, 68, 255), (144, 206, 92, 255))
        _draw_ghibli_tree(draw, w * 0.10 - dx_fg, h * 0.73, min(w, h) * 0.22, t, leaf_pal)
        _draw_ghibli_tree(draw, w * 0.92 - dx_fg, h * 0.74, min(w, h) * 0.20, t + 1.7, leaf_pal)

    # Swaying foreground grass blades & wildflowers
    rng_g = np.random.default_rng(19)
    n_blades = 42
    g_xs = rng_g.uniform(0.0, 1.0, n_blades)
    g_ys = rng_g.uniform(0.76, 0.99, n_blades)
    g_hs = rng_g.uniform(0.018, 0.042, n_blades)
    blade_col = _darken(th["hill_front"], 0.78)
    for i in range(n_blades):
        bx = float(g_xs[i]) * w
        by = float(g_ys[i]) * h
        bh = float(g_hs[i]) * h
        sw = math.sin(t * 2.4 + i * 0.7) * bh * 0.28
        draw.line([(bx, by), (bx + sw, by - bh)], fill=blade_col, width=max(2, int(w * 0.0035)))
        if i % 5 == 0:
            fcol = (255, 242, 168, 235) if i % 10 == 0 else (255, 186, 206, 235)
            fr = max(2.5, w * 0.0055)
            draw.ellipse([bx + sw - fr, by - bh - fr, bx + sw + fr, by - bh + fr], fill=fcol)

    return img


def draw_anime_fx(draw: ImageDraw.ImageDraw, fx: dict[str, Any], t: float, w: int, h: int) -> bool:
    """Render Painterly Anime/anime-specific atmospheric FX (``sakura``, ``fireflies``, ``sunbeams``, ``steam``, ``leaves``)."""
    kind = str(fx.get("type", "")).lower()
    if kind not in ANIME_FX_TYPES:
        return False
    start = float(fx.get("start", 0.0))
    end = float(fx.get("end", 9999.0))
    if not (start <= t <= end):
        return True
    dt = max(0.0, t - start)
    count = max(1, min(90, int(fx.get("count", 28))))
    seed = int(fx.get("seed", 55))
    rng = np.random.default_rng(seed)

    if kind in ("sakura", "leaves"):
        xs = rng.uniform(0.0, 1.0, count)
        y0s = rng.uniform(-0.2, 1.0, count)
        vys = rng.uniform(0.08, 0.18, count)
        vxs = rng.uniform(-0.08, -0.02, count)
        szs = rng.uniform(0.009, 0.018, count)
        pal = [(255, 198, 216, 225), (255, 174, 200, 215), (255, 226, 236, 230)] if kind == "sakura" else [(124, 188, 76, 225), (218, 152, 54, 225), (186, 94, 52, 225)]
        for i in range(count):
            px = ((float(xs[i]) + float(vxs[i]) * dt + math.sin(dt * 2.2 + i) * 0.03) % 1.05) * w
            py = ((float(y0s[i]) + float(vys[i]) * dt) % 1.10) * h
            sz = float(szs[i]) * min(w, h)
            ang = dt * 2.6 + i
            dx, dy = math.cos(ang) * sz, math.sin(ang) * sz * 0.55
            col = pal[i % len(pal)]
            draw.polygon([(px - dx, py - dy), (px + dy * 0.6, py - dx * 0.6), (px + dx, py + dy), (px - dy * 0.6, py + dx * 0.6)], fill=col)

    elif kind == "fireflies":
        xs = rng.uniform(0.05, 0.95, count)
        ys = rng.uniform(0.45, 0.95, count)
        for i in range(count):
            px = (float(xs[i]) + math.sin(dt * 0.9 + i * 1.7) * 0.04) * w
            py = (float(ys[i]) + math.cos(dt * 0.7 + i * 2.1) * 0.03) * h
            pulse = 0.4 + 0.6 * (0.5 + 0.5 * math.sin(dt * 3.5 + i))
            r_out = max(4.0, w * 0.016 * pulse)
            r_in = max(1.8, r_out * 0.35)
            draw.ellipse([px - r_out, py - r_out, px + r_out, py + r_out], fill=(248, 236, 120, int(65 * pulse)))
            draw.ellipse([px - r_in, py - r_in, px + r_in, py + r_in], fill=(255, 252, 212, int(245 * pulse)))

    elif kind == "sunbeams":
        beam_col = _parse_rgba(fx.get("color"), (255, 244, 204, 34))
        for i in range(min(6, max(2, count // 6))):
            bx = w * (0.18 + i * 0.20) + math.sin(dt * 0.5 + i) * w * 0.02
            bw = w * (0.10 + (i % 2) * 0.05)
            pts = [(bx, 0), (bx + bw, 0), (bx - w * 0.34 + bw * 1.4, h), (bx - w * 0.34, h)]
            draw.polygon(pts, fill=beam_col)

    elif kind == "steam":
        cx = float(fx.get("x", 0.5)) * w
        cy = float(fx.get("y", 0.65)) * h
        for i in range(min(18, count)):
            p = ((dt * 0.55 + i / max(1, min(18, count))) % 1.0)
            px = cx + math.sin(p * 6.0 + i) * w * 0.025
            py = cy - p * h * 0.18
            sr = w * (0.014 + p * 0.032)
            a = int(95 * math.sin(p * math.pi))
            draw.ellipse([px - sr, py - sr, px + sr, py + sr], fill=(255, 252, 248, a))

    return True


def apply_ghibli_film_grade(rgb: np.ndarray, *, bloom: float = 0.22, vignette: float = 0.22) -> np.ndarray:
    """Apply soft painterly anime sunlit highlight bloom + warm gentle vignette."""
    img = Image.fromarray(rgb, mode="RGB")
    h, w = rgb.shape[:2]
    arr = rgb.astype(np.float32)

    if bloom > 1e-3:
        # Extract bright sunlit highlights and softly bloom them
        hi = np.clip((arr - 185.0) * 2.2, 0.0, 255.0).astype(np.uint8)
        hi_img = Image.fromarray(hi, mode="RGB").filter(ImageFilter.GaussianBlur(radius=max(3.0, min(w, h) * 0.018)))
        arr = arr + np.array(hi_img, dtype=np.float32) * float(bloom)

    # Subtle warm film tint (slightly golden highlights, rich shadows)
    arr[:, :, 0] *= 1.025
    arr[:, :, 1] *= 1.01
    arr[:, :, 2] *= 0.985

    if vignette > 1e-3:
        yy, xx = np.meshgrid(np.linspace(-1.0, 1.0, h, dtype=np.float32), np.linspace(-1.0, 1.0, w, dtype=np.float32), indexing="ij")
        dist2 = xx * xx + yy * yy
        vig = np.clip(1.0 - dist2 * float(vignette) * 0.45, 0.72, 1.0)[:, :, None]
        arr *= vig

    return arr.clip(0, 255).astype(np.uint8)


def draw_anime_hero_2d(
    draw: ImageDraw.ImageDraw,
    anchor_x: float,
    anchor_y: float,
    unit_px: float,
    t: float,
    spec: dict[str, Any],
) -> dict[str, Any]:
    """High-craft Painterly Anime / 2D anime character renderer with sculpted jawline, layered flowing hair,
    detailed almond eyes, cel-shaded tunic/dress/sash, and sunlit rim lighting."""
    action = str(spec.get("action", "idle")).lower()
    expression = str(spec.get("expression", "happy")).lower()
    facing = -1.0 if float(spec.get("facing", 1.0)) < 0 else 1.0
    speed = float(spec.get("speed", 1.0))
    speaking = bool(spec.get("speaking", False)) or action == "talk"
    viseme = str(spec.get("viseme", ""))
    if not viseme and speaking:
        seq = ("A", "E", "O", "MBP", "I", "U", "A", "sil")
        viseme = seq[int(t * 8.5) % len(seq)]
    elif not viseme:
        viseme = "sil"

    skin = _parse_rgba(spec.get("skin"), (255, 224, 196, 255))
    skin_sh = _darken(skin, 0.88)
    shirt = _parse_rgba(spec.get("shirt", spec.get("color")), (82, 178, 224, 255))
    shirt_sh = _darken(shirt, 0.80)
    shirt_rim = _lighten(shirt, 1.24)
    pants = _parse_rgba(spec.get("pants"), (48, 62, 92, 255))
    hair = _parse_rgba(spec.get("hair"), (58, 38, 28, 255))
    hair_sh = _darken(hair, 0.76)
    hair_hi = _lighten(hair, 1.55)
    accent = _parse_rgba(spec.get("accent"), (238, 134, 88, 255))
    outline = _parse_rgba(spec.get("outline"), (64, 42, 34, 255))
    shoe_col = _parse_rgba(spec.get("shoes"), (92, 58, 42, 255))
    hair_style = str(spec.get("hair_style", "braid")).lower()
    outfit = str(spec.get("outfit", "dress_sash")).lower()

    pose = evaluate_rig2d_pose(action, t, facing=facing, speed=speed)
    extra_squash = float(spec.get("squash", 1.0))
    sx_s = 1.0 / max(0.5, math.sqrt(max(0.25, extra_squash)))
    sy_s = max(0.5, extra_squash)

    def to_px(pt: tuple[float, float]) -> tuple[float, float]:
        return (anchor_x + pt[0] * unit_px * sx_s, anchor_y + pt[1] * unit_px * sy_s)

    hip = to_px(pose["hip"])
    sh = to_px(pose["shoulder"])
    head = to_px(pose["head"])
    l_hip, r_hip = to_px(pose["l_hip"]), to_px(pose["r_hip"])
    l_knee, r_knee = to_px(pose["l_knee"]), to_px(pose["r_knee"])
    l_foot, r_foot = to_px(pose["l_foot"]), to_px(pose["r_foot"])
    l_sh, r_sh = to_px(pose["l_shoulder"]), to_px(pose["r_shoulder"])
    l_elb, r_elb = to_px(pose["l_elbow"]), to_px(pose["r_elbow"])
    l_hnd, r_hnd = to_px(pose["l_hand"]), to_px(pose["r_hand"])

    ow = max(2, int(round(unit_px * 0.017)))
    hr = unit_px * 0.225
    wind = math.sin(t * 2.6) * hr * 0.14

    # Soft ground contact shadow
    draw.ellipse([anchor_x - unit_px * 0.34, anchor_y - unit_px * 0.065, anchor_x + unit_px * 0.34, anchor_y + unit_px * 0.065], fill=(28, 36, 30, 80))

    # 1. Back flowing hair silhouette (sways in wind)
    if hair_style in ("braid", "long", "bob"):
        back_len = unit_px * (0.72 if hair_style == "long" else 0.52 if hair_style == "braid" else 0.24)
        bx = head[0] - facing * hr * 0.32
        pts_bh = [
            (head[0] - hr * 1.02, head[1] - hr * 0.15),
            (head[0] + hr * 0.85, head[1] - hr * 0.15),
            (bx + hr * 0.85 + wind, head[1] + back_len),
            (bx - hr * 0.65 + wind * 1.3, head[1] + back_len * 1.04),
        ]
        draw.polygon(pts_bh, fill=hair_sh, outline=outline, width=ow)
        if hair_style == "braid":
            # Braided segments + white jasmine flower accent
            for bi in range(4):
                by = head[1] + hr * 0.72 + bi * hr * 0.38
                bxx = bx - facing * hr * 0.12 + wind * (0.3 + bi * 0.25)
                draw.ellipse([bxx - hr * 0.26, by - hr * 0.20, bxx + hr * 0.26, by + hr * 0.20], fill=hair, outline=outline, width=max(1, ow - 1))
                if bi in (1, 3):
                    draw.ellipse([bxx - hr * 0.11, by - hr * 0.11, bxx + hr * 0.11, by + hr * 0.11], fill=(255, 252, 240, 255))

    # 2. Back arm & legs
    def _limb(p0, p1, w0, col):
        draw.line([p0, p1], fill=outline, width=int(w0 + ow * 2))
        draw.line([p0, p1], fill=col, width=int(w0))
        r = w0 * 0.5
        draw.ellipse([p0[0] - r, p0[1] - r, p0[0] + r, p0[1] + r], fill=col)
        draw.ellipse([p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r], fill=col)

    arm_w = unit_px * 0.088
    leg_w = unit_px * 0.105
    _limb(l_sh, l_elb, arm_w, shirt_sh)
    _limb(l_elb, l_hnd, arm_w * 0.84, skin_sh)
    _limb(l_hip, l_knee, leg_w, _darken(pants, 0.82))
    _limb(l_knee, l_foot, leg_w * 0.86, _darken(pants, 0.82))
    _limb(r_hip, r_knee, leg_w, pants)
    _limb(r_knee, r_foot, leg_w * 0.86, pants)
    # Shoes
    for ft, col in ((l_foot, _darken(shoe_col, 0.82)), (r_foot, shoe_col)):
        x0 = min(ft[0] - leg_w * 0.5, ft[0] + leg_w * 0.9 * facing)
        x1 = max(ft[0] - leg_w * 0.5, ft[0] + leg_w * 0.9 * facing)
        draw.rounded_rectangle([x0, ft[1] - leg_w * 0.4, x1, ft[1] + leg_w * 0.22], radius=max(2, int(leg_w * 0.28)), fill=col, outline=outline, width=max(1, ow))

    # 3. Sculpted Anime Torso + Flowing Skirt/Tunic + Sash + Rim Light
    tw_top = unit_px * 0.185
    tw_waist = unit_px * 0.155
    tw_hem = unit_px * (0.32 if outfit == "dress_sash" else 0.21)
    hem_y = hip[1] + unit_px * (0.28 if outfit == "dress_sash" else 0.08)
    body_pts = [
        (sh[0] - tw_top, sh[1] - unit_px * 0.03),
        (sh[0] + tw_top, sh[1] - unit_px * 0.03),
        (hip[0] + tw_waist, hip[1] - unit_px * 0.02),
        (hip[0] + tw_hem + wind * 0.4, hem_y),
        (hip[0] - tw_hem + wind * 0.4, hem_y),
        (hip[0] - tw_waist, hip[1] - unit_px * 0.02),
    ]
    draw.polygon(body_pts, fill=shirt, outline=outline, width=ow)
    # Cel-shadow half (trailing side)
    sh_pts = [
        (sh[0], sh[1] - unit_px * 0.03),
        (sh[0] - facing * tw_top, sh[1] - unit_px * 0.03),
        (hip[0] - facing * tw_waist, hip[1] - unit_px * 0.02),
        (hip[0] - facing * tw_hem + wind * 0.4, hem_y),
        (hip[0] + wind * 0.2, hem_y),
    ]
    draw.polygon(sh_pts, fill=shirt_sh)
    # Sunlit rim light strip on leading edge
    draw.line(
        [(sh[0] + facing * tw_top * 0.88, sh[1]), (hip[0] + facing * tw_waist * 0.88, hip[1]), (hip[0] + facing * tw_hem * 0.88 + wind * 0.4, hem_y - 2)],
        fill=shirt_rim,
        width=max(2, ow + 1),
    )
    # Flowing diagonal sash / scarf
    sash_pts = [
        (sh[0] - facing * tw_top * 0.72, sh[1] - unit_px * 0.02),
        (sh[0] - facing * tw_top * 0.12, sh[1] - unit_px * 0.02),
        (hip[0] + facing * tw_waist * 0.95, hip[1] + unit_px * 0.06),
        (hip[0] + facing * tw_waist * 0.35, hip[1] + unit_px * 0.08),
    ]
    draw.polygon(sash_pts, fill=accent, outline=outline, width=max(1, ow - 1))

    # Delicate neck + chin cast shadow
    _limb(sh, (head[0], head[1] + hr * 0.62), unit_px * 0.095, skin)
    draw.ellipse([head[0] - hr * 0.26, head[1] + hr * 0.58, head[0] + hr * 0.26, head[1] + hr * 0.88], fill=skin_sh)

    # 4. Sculpted Seamless Anime Head (no internal cheek seam)
    # Build smooth organic anime head contour (rounded crown + gently tapered chin)
    head_pts = []
    for k in range(28):
        ang = (k / 28.0) * math.tau
        ca, sa = math.cos(ang), math.sin(ang)
        if sa > 0:
            # Lower half tapers smoothly toward chin
            taper = 1.0 - 0.24 * (sa ** 1.3)
            rx = hr * 0.96 * taper
            ry = hr * 1.02
        else:
            rx = hr * 0.98
            ry = hr * 0.98
        head_pts.append((head[0] + ca * rx, head[1] + sa * ry))
    draw.polygon(head_pts, fill=skin, outline=outline, width=ow)

    # 5. Expressive Painterly Anime Almond Eyes (slightly larger & lower for authentic anime appeal)
    blink = ((t * 0.28 + 0.21) % 1.0) > 0.955
    fcx = head[0] + facing * hr * 0.12
    ey = head[1] + hr * 0.12
    sep = hr * 0.42
    er = hr * 0.205
    for ex in (fcx - sep * 0.5, fcx + sep * 0.5):
        if blink or expression == "laughing":
            draw.arc([ex - er, ey - er * 0.35, ex + er, ey + er * 0.55], 195, 345, fill=outline, width=max(2, ow))
        else:
            draw.ellipse([ex - er * 1.05, ey - er * 0.92, ex + er * 1.05, ey + er * 0.88], fill=(255, 255, 255, 255), outline=outline, width=max(1, ow - 1))
            ir = er * 0.72
            draw.ellipse([ex - ir * 0.84, ey - ir * 0.90, ex + ir * 0.84, ey + ir * 0.90], fill=(78, 46, 32, 255))
            draw.ellipse([ex - ir * 0.44, ey - ir * 0.44, ex + ir * 0.44, ey + ir * 0.44], fill=(26, 14, 12, 255))
            draw.arc([ex - ir * 0.70, ey - ir * 0.08, ex + ir * 0.70, ey + ir * 0.78], 15, 165, fill=(178, 118, 78, 235), width=max(2, ow))
            sr1 = max(2.2, ir * 0.36)
            draw.ellipse([ex - ir * 0.34 - sr1, ey - ir * 0.42 - sr1, ex - ir * 0.34 + sr1, ey - ir * 0.42 + sr1], fill=(255, 253, 246, 255))
            sr2 = max(1.2, sr1 * 0.52)
            draw.ellipse([ex + ir * 0.30 - sr2, ey + ir * 0.28 - sr2, ex + ir * 0.30 + sr2, ey + ir * 0.28 + sr2], fill=(255, 242, 212, 225))
            draw.arc([ex - er * 1.18, ey - er * 1.06, ex + er * 1.18, ey + er * 0.32], 192, 348, fill=outline, width=max(2, ow + 1))

    # Eyebrows
    by = ey - er * 1.38
    for ex in (fcx - sep * 0.5, fcx + sep * 0.5):
        draw.arc([ex - er * 0.9, by - er * 0.35, ex + er * 0.9, by + er * 0.35], 200, 340, fill=outline, width=max(1, ow))

    # Soft watercolor cheek blush
    blush = (252, 138, 150, 105)
    for ex in (fcx - sep * 0.84, fcx + sep * 0.84):
        draw.ellipse([ex - hr * 0.17, ey + hr * 0.22, ex + hr * 0.17, ey + hr * 0.38], fill=blush)

    # Delicate anime nose shadow dot + mouth
    draw.ellipse([fcx - 1.5, ey + hr * 0.26, fcx + 1.5, ey + hr * 0.30], fill=skin_sh)
    my = head[1] + hr * 0.60
    if viseme != "sil" or expression == "surprised":
        draw.ellipse([fcx - hr * 0.15, my - hr * 0.09, fcx + hr * 0.15, my + hr * 0.14], fill=(176, 78, 86, 255), outline=outline, width=max(1, ow))
    elif expression in ("sad", "scared"):
        draw.arc([fcx - hr * 0.18, my, fcx + hr * 0.18, my + hr * 0.18], 195, 345, fill=outline, width=max(1, ow))
    else:
        draw.arc([fcx - hr * 0.20, my - hr * 0.12, fcx + hr * 0.20, my + hr * 0.12], 15, 165, fill=outline, width=max(1, ow))

    # 6. Layered Front Hair Crown + Face-Framing Side Locks + Sweeping Bangs + Sunlit Gloss
    draw.chord([head[0] - hr * 1.12, head[1] - hr * 1.18, head[0] + hr * 1.12, head[1] + hr * 0.28], 176, 364, fill=hair, outline=outline, width=ow)
    # Face-framing side hair locks curving past the temples/cheeks
    for side in (-1.0, 1.0):
        sl_pts = [
            (head[0] + side * hr * 0.78, head[1] - hr * 0.45),
            (head[0] + side * hr * 1.12, head[1] - hr * 0.35),
            (head[0] + side * hr * 1.04 + wind * 0.35, head[1] + hr * 0.78),
            (head[0] + side * hr * 0.76 + wind * 0.25, head[1] + hr * 0.52),
        ]
        draw.polygon(sl_pts, fill=hair, outline=outline, width=max(1, ow - 1))
    # 4 sweeping anime bang strands naturally parting over the forehead
    for b_off, b_len in ((-0.52, 0.46), (-0.18, 0.54), (0.18, 0.50), (0.52, 0.44)):
        bx0 = head[0] + b_off * hr
        draw.polygon(
            [
                (bx0 - hr * 0.26, head[1] - hr * 0.52),
                (bx0 + hr * 0.26, head[1] - hr * 0.52),
                (bx0 + facing * hr * 0.08 + wind * 0.25, head[1] - hr * 0.52 + b_len * hr),
            ],
            fill=hair,
        )
    # Glossy Painterly Anime hair highlight arcs
    draw.arc([head[0] - hr * 0.74, head[1] - hr * 0.90, head[0] + hr * 0.74, head[1] - hr * 0.18], 208, 322, fill=hair_hi, width=max(2, ow + 1))

    # 7. Front arm (drawn over torso)
    _limb(r_sh, r_elb, arm_w, shirt)
    _limb(r_elb, r_hnd, arm_w * 0.84, skin)

    return {
        "head_pos": (float(head[0]), float(head[1])),
        "head_radius": float(hr),
        "anchor": (float(anchor_x), float(anchor_y)),
        "bbox": [float(anchor_x - unit_px * 0.55), float(head[1] - hr * 1.25), float(anchor_x + unit_px * 0.55), float(anchor_y + unit_px * 0.1)],
    }
