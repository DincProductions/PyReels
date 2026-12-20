"""PyReels v2.0 Phase 1 Kickoff — 3D Procedural Modeling & Built-In 10-Prop 3D Asset Library.

All mesh builders return contiguous ``(N, 8)`` float32 triangle arrays formatted as
``[px, py, pz, nx, ny, nz, u, v]``, directly compatible with ``Renderer.register_mesh()``.
"""
from __future__ import annotations

import math
from typing import Any, Sequence

import numpy as np


def _normalize(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    if n < 1e-8:
        return np.array([0.0, 1.0, 0.0], dtype=np.float32)
    return (v / n).astype(np.float32)


def _tri(
    p0: Sequence[float],
    p1: Sequence[float],
    p2: Sequence[float],
    n0: Sequence[float] | None = None,
    n1: Sequence[float] | None = None,
    n2: Sequence[float] | None = None,
    uv0: tuple[float, float] = (0.0, 0.0),
    uv1: tuple[float, float] = (1.0, 0.0),
    uv2: tuple[float, float] = (1.0, 1.0),
) -> list[list[float]]:
    a = np.asarray(p0, dtype=np.float32)
    b = np.asarray(p1, dtype=np.float32)
    c = np.asarray(p2, dtype=np.float32)
    if n0 is None or n1 is None or n2 is None:
        fn = _normalize(np.cross(b - a, c - a))
        n0 = fn if n0 is None else n0
        n1 = fn if n1 is None else n1
        n2 = fn if n2 is None else n2
    return [
        [float(a[0]), float(a[1]), float(a[2]), float(n0[0]), float(n0[1]), float(n0[2]), float(uv0[0]), float(uv0[1])],
        [float(b[0]), float(b[1]), float(b[2]), float(n1[0]), float(n1[1]), float(n1[2]), float(uv1[0]), float(uv1[1])],
        [float(c[0]), float(c[1]), float(c[2]), float(n2[0]), float(n2[1]), float(n2[2]), float(uv2[0]), float(uv2[1])],
    ]


def merge_meshes(parts: Sequence[np.ndarray]) -> np.ndarray:
    """Concatenate multiple ``(N, 8)`` float32 meshes into a single contiguous VBO array."""
    valid = [np.ascontiguousarray(p, dtype=np.float32).reshape(-1, 8) for p in parts if p is not None and len(p) > 0]
    if not valid:
        return np.zeros((0, 8), dtype=np.float32)
    return np.ascontiguousarray(np.concatenate(valid, axis=0), dtype=np.float32)


def transform_mesh(
    verts: np.ndarray,
    *,
    translate: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: tuple[float, float, float] | float = (1.0, 1.0, 1.0),
    rotate_y_deg: float = 0.0,
) -> np.ndarray:
    """Apply scale, Y-axis rotation, and translation to an ``(N, 8)`` mesh (preserving unit normals)."""
    out = np.array(verts, dtype=np.float32, copy=True).reshape(-1, 8)
    if len(out) == 0:
        return out
    if isinstance(scale, (int, float)):
        sx = sy = sz = float(scale)
    else:
        sx, sy, sz = float(scale[0]), float(scale[1]), float(scale[2])
    out[:, 0] *= sx
    out[:, 1] *= sy
    out[:, 2] *= sz

    # Inverse-transpose scale for normals
    out[:, 3] /= sx if abs(sx) > 1e-6 else 1.0
    out[:, 4] /= sy if abs(sy) > 1e-6 else 1.0
    out[:, 5] /= sz if abs(sz) > 1e-6 else 1.0

    if abs(rotate_y_deg) > 1e-5:
        rad = math.radians(rotate_y_deg)
        c, s = math.cos(rad), math.sin(rad)
        px, pz = out[:, 0].copy(), out[:, 2].copy()
        out[:, 0] = c * px + s * pz
        out[:, 2] = -s * px + c * pz
        nx, nz = out[:, 3].copy(), out[:, 5].copy()
        out[:, 3] = c * nx + s * nz
        out[:, 5] = -s * nx + c * nz

    # Re-normalize normals
    nlen = np.linalg.norm(out[:, 3:6], axis=1, keepdims=True)
    nlen = np.where(nlen < 1e-8, 1.0, nlen)
    out[:, 3:6] /= nlen

    out[:, 0] += float(translate[0])
    out[:, 1] += float(translate[1])
    out[:, 2] += float(translate[2])
    return np.ascontiguousarray(out, dtype=np.float32)


def box_mesh(
    sx: float = 1.0,
    sy: float = 1.0,
    sz: float = 1.0,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> np.ndarray:
    """Create an outward-facing box mesh centered at ``center`` with dimensions ``(sx, sy, sz)``."""
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    cx, cy, cz = center
    faces = [
        # +Z
        ((-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz), (0, 0, 1)),
        # -Z
        ((hx, -hy, -hz), (-hx, -hy, -hz), (-hx, hy, -hz), (hx, hy, -hz), (0, 0, -1)),
        # +X
        ((hx, -hy, hz), (hx, -hy, -hz), (hx, hy, -hz), (hx, hy, hz), (1, 0, 0)),
        # -X
        ((-hx, -hy, -hz), (-hx, -hy, hz), (-hx, hy, hz), (-hx, hy, -hz), (-1, 0, 0)),
        # +Y
        ((-hx, hy, hz), (hx, hy, hz), (hx, hy, -hz), (-hx, hy, -hz), (0, 1, 0)),
        # -Y
        ((-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz), (0, -1, 0)),
    ]
    rows: list[list[float]] = []
    for p0, p1, p2, p3, n in faces:
        q0 = (p0[0] + cx, p0[1] + cy, p0[2] + cz)
        q1 = (p1[0] + cx, p1[1] + cy, p1[2] + cz)
        q2 = (p2[0] + cx, p2[1] + cy, p2[2] + cz)
        q3 = (p3[0] + cx, p3[1] + cy, p3[2] + cz)
        rows.extend(_tri(q0, q1, q2, n, n, n, (0, 0), (1, 0), (1, 1)))
        rows.extend(_tri(q0, q2, q3, n, n, n, (0, 0), (1, 1), (0, 1)))
    return np.asarray(rows, dtype=np.float32)


def lathe(
    profile: Sequence[tuple[float, float]],
    *,
    segments: int = 20,
    cap_bottom: bool = True,
    cap_top: bool = True,
) -> np.ndarray:
    """Revolve a 2D ``[(radius, y), ...]`` profile around the Y axis with smooth analytic normals."""
    if len(profile) < 2:
        raise ValueError("lathe profile requires at least 2 (radius, y) points")
    segs = max(3, int(segments))
    pts = [(max(0.0, float(r)), float(y)) for r, y in profile]
    m = len(pts)

    # Compute 2D profile outward normals (dr, dy) -> outward radial/vertical normal (dy, -dr)
    prof_n: list[tuple[float, float]] = []
    for i in range(m):
        i0 = max(0, i - 1)
        i1 = min(m - 1, i + 1)
        dr = pts[i1][0] - pts[i0][0]
        dy = pts[i1][1] - pts[i0][1]
        ln = math.hypot(dr, dy)
        if ln < 1e-6:
            prof_n.append((1.0, 0.0))
        else:
            prof_n.append((dy / ln, -dr / ln))

    rows: list[list[float]] = []
    for i in range(m - 1):
        r0, y0 = pts[i]
        r1, y1 = pts[i + 1]
        nr0, ny0 = prof_n[i]
        nr1, ny1 = prof_n[i + 1]
        v0 = i / max(1, m - 1)
        v1 = (i + 1) / max(1, m - 1)

        for s in range(segs):
            u0 = s / segs
            u1 = (s + 1) / segs
            a0 = u0 * math.tau
            a1 = u1 * math.tau
            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)

            p00 = (r0 * c0, y0, r0 * s0)
            p10 = (r0 * c1, y0, r0 * s1)
            p11 = (r1 * c1, y1, r1 * s1)
            p01 = (r1 * c0, y1, r1 * s0)

            n00 = (nr0 * c0, ny0, nr0 * s0)
            n10 = (nr0 * c1, ny0, nr0 * s1)
            n11 = (nr1 * c1, ny1, nr1 * s1)
            n01 = (nr1 * c0, ny1, nr1 * s0)

            if r0 > 1e-5 or r1 > 1e-5:
                rows.extend(_tri(p00, p10, p11, n00, n10, n11, (u0, v0), (u1, v0), (u1, v1)))
                rows.extend(_tri(p00, p11, p01, n00, n11, n01, (u0, v0), (u1, v1), (u0, v1)))

    if cap_bottom and pts[0][0] > 1e-5:
        r0, y0 = pts[0]
        c_pt = (0.0, y0, 0.0)
        for s in range(segs):
            a0 = (s / segs) * math.tau
            a1 = ((s + 1) / segs) * math.tau
            p0 = (r0 * math.cos(a0), y0, r0 * math.sin(a0))
            p1 = (r0 * math.cos(a1), y0, r0 * math.sin(a1))
            rows.extend(_tri(c_pt, p0, p1, (0, -1, 0), (0, -1, 0), (0, -1, 0)))

    if cap_top and pts[-1][0] > 1e-5:
        r1, y1 = pts[-1]
        c_pt = (0.0, y1, 0.0)
        for s in range(segs):
            a0 = (s / segs) * math.tau
            a1 = ((s + 1) / segs) * math.tau
            p0 = (r1 * math.cos(a0), y1, r1 * math.sin(a0))
            p1 = (r1 * math.cos(a1), y1, r1 * math.sin(a1))
            rows.extend(_tri(c_pt, p1, p0, (0, 1, 0), (0, 1, 0), (0, 1, 0)))

    return np.asarray(rows, dtype=np.float32)


def extrude_polygon(
    polygon_2d: Sequence[tuple[float, float]],
    depth: float = 0.5,
) -> np.ndarray:
    """Extrude a 2D convex/star-shaped polygon ``[(x, y), ...]`` along Z from ``-depth/2`` to ``+depth/2``."""
    pts = [(float(x), float(y)) for x, y in polygon_2d]
    if len(pts) < 3:
        raise ValueError("extrude_polygon requires at least 3 vertices")

    # Ensure CCW winding in XY
    area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if area < 0:
        pts = list(reversed(pts))

    hz = float(depth) * 0.5
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    n = len(pts)
    rows: list[list[float]] = []

    # Front (+Z) and Back (-Z) fan caps
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        rows.extend(_tri((cx, cy, hz), (x0, y0, hz), (x1, y1, hz), (0, 0, 1), (0, 0, 1), (0, 0, 1)))
        rows.extend(_tri((cx, cy, -hz), (x1, y1, -hz), (x0, y0, -hz), (0, 0, -1), (0, 0, -1), (0, 0, -1)))
        # Side quad
        ex, ey = x1 - x0, y1 - y0
        ln = math.hypot(ex, ey)
        sn = (ey / ln, -ex / ln, 0.0) if ln > 1e-6 else (0.0, 1.0, 0.0)
        rows.extend(_tri((x0, y0, -hz), (x1, y1, -hz), (x1, y1, hz), sn, sn, sn, (0, 0), (1, 0), (1, 1)))
        rows.extend(_tri((x0, y0, -hz), (x1, y1, hz), (x0, y0, hz), sn, sn, sn, (0, 0), (1, 1), (0, 1)))

    return np.asarray(rows, dtype=np.float32)


def tube_along_path(
    points: Sequence[tuple[float, float, float]],
    *,
    radius: float = 0.06,
    radial_segments: int = 12,
    closed_caps: bool = True,
) -> np.ndarray:
    """Sweep a circular cross-section along a 3D polyline using parallel-transport (Bishop) frames."""
    pts = [np.asarray(p, dtype=np.float32) for p in points]
    if len(pts) < 2:
        raise ValueError("tube_along_path requires at least 2 points")
    segs = max(3, int(radial_segments))
    r = max(1e-4, float(radius))

    # Build tangents
    tangents: list[np.ndarray] = []
    for i in range(len(pts)):
        if i == 0:
            t = _normalize(pts[1] - pts[0])
        elif i == len(pts) - 1:
            t = _normalize(pts[-1] - pts[-2])
        else:
            t = _normalize(pts[i + 1] - pts[i - 1])
        tangents.append(t)

    # Initial frame normal perpendicular to tangents[0]
    ref = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    if abs(float(np.dot(tangents[0], ref))) > 0.92:
        ref = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    normal = _normalize(np.cross(tangents[0], ref))
    binormal = _normalize(np.cross(tangents[0], normal))

    rings: list[list[tuple[np.ndarray, np.ndarray]]] = []
    for i, p in enumerate(pts):
        if i > 0:
            # Parallel transport normal onto plane perpendicular to tangents[i]
            t_cur = tangents[i]
            proj = normal - float(np.dot(normal, t_cur)) * t_cur
            if float(np.linalg.norm(proj)) > 1e-6:
                normal = _normalize(proj)
            binormal = _normalize(np.cross(t_cur, normal))
        ring = []
        for s in range(segs):
            ang = (s / segs) * math.tau
            d = math.cos(ang) * normal + math.sin(ang) * binormal
            ring.append((p + d * r, _normalize(d)))
        rings.append(ring)

    rows: list[list[float]] = []
    for i in range(len(rings) - 1):
        v0 = i / max(1, len(rings) - 1)
        v1 = (i + 1) / max(1, len(rings) - 1)
        for s in range(segs):
            s_next = (s + 1) % segs
            u0 = s / segs
            u1 = (s + 1) / segs
            p00, n00 = rings[i][s]
            p10, n10 = rings[i][s_next]
            p11, n11 = rings[i + 1][s_next]
            p01, n01 = rings[i + 1][s]
            rows.extend(_tri(p00, p10, p11, n00, n10, n11, (u0, v0), (u1, v0), (u1, v1)))
            rows.extend(_tri(p00, p11, p01, n00, n11, n01, (u0, v0), (u1, v1), (u0, v1)))

    if closed_caps:
        n_start = -tangents[0]
        n_end = tangents[-1]
        for s in range(segs):
            s_next = (s + 1) % segs
            rows.extend(_tri(pts[0], rings[0][s_next][0], rings[0][s][0], n_start, n_start, n_start))
            rows.extend(_tri(pts[-1], rings[-1][s][0], rings[-1][s_next][0], n_end, n_end, n_end))

    return np.asarray(rows, dtype=np.float32)


def terrain_grid(
    *,
    width: float = 12.0,
    depth: float = 12.0,
    nx: int = 20,
    nz: int = 20,
    amplitude: float = 0.55,
    seed: int = 42,
) -> np.ndarray:
    """Generate a procedural multi-octave undulating terrain mesh with smooth vertex normals."""
    nx = max(2, int(nx))
    nz = max(2, int(nz))
    rng = np.random.default_rng(seed)
    p1 = float(rng.uniform(0, math.tau))
    p2 = float(rng.uniform(0, math.tau))

    xs = np.linspace(-width * 0.5, width * 0.5, nx + 1, dtype=np.float32)
    zs = np.linspace(-depth * 0.5, depth * 0.5, nz + 1, dtype=np.float32)
    gx, gz = np.meshgrid(xs, zs, indexing="ij")
    gy = (
        np.sin(gx * 0.55 + p1) * np.cos(gz * 0.55 + p2) * 0.65
        + np.sin(gx * 1.35 - gz * 0.95 + p2) * 0.35
    ).astype(np.float32) * float(amplitude)

    # Analytic partial derivatives for smooth normals
    dx = width / nx
    dz = depth / nz
    dydx = np.gradient(gy, dx, axis=0)
    dydz = np.gradient(gy, dz, axis=1)
    norms = np.stack([-dydx, np.ones_like(gy), -dydz], axis=-1)
    nlen = np.linalg.norm(norms, axis=-1, keepdims=True)
    norms = norms / np.where(nlen < 1e-8, 1.0, nlen)

    rows: list[list[float]] = []
    for i in range(nx):
        u0, u1 = i / nx, (i + 1) / nx
        for j in range(nz):
            v0, v1 = j / nz, (j + 1) / nz
            p00 = (gx[i, j], gy[i, j], gz[i, j])
            p10 = (gx[i + 1, j], gy[i + 1, j], gz[i + 1, j])
            p11 = (gx[i + 1, j + 1], gy[i + 1, j + 1], gz[i + 1, j + 1])
            p01 = (gx[i, j + 1], gy[i, j + 1], gz[i, j + 1])
            n00, n10, n11, n01 = norms[i, j], norms[i + 1, j], norms[i + 1, j + 1], norms[i, j + 1]
            rows.extend(_tri(p00, p01, p11, n00, n01, n11, (u0, v0), (u0, v1), (u1, v1)))
            rows.extend(_tri(p00, p11, p10, n00, n11, n10, (u0, v0), (u1, v1), (u1, v0)))

    return np.asarray(rows, dtype=np.float32)


# ---------------------------------------------------------------------------
# Built-In 10-Prop Procedural 3D Asset Library (v2.0 Phase 1)
# ---------------------------------------------------------------------------

ASSETS_3D_CATALOG: dict[str, dict[str, Any]] = {
    "chair": {"category": "furniture", "description": "Stylized dining/office chair with tapered legs, seat, and backrest."},
    "table": {"category": "furniture", "description": "Table with tabletop slab, apron frame, and 4 legs."},
    "streetlamp": {"category": "urban", "description": "Fluted lathe base, pole, swept gooseneck arm, and street lantern."},
    "tree_stylized": {"category": "nature", "description": "Lathe organic trunk with multi-tier stylized foliage canopy."},
    "car_stylized": {"category": "vehicle", "description": "Extruded stylized car chassis with cabin and 4 lathe wheels."},
    "building_modular": {"category": "architecture", "description": "Multi-story modular building block with roof cornice and entrance awning."},
    "crate": {"category": "prop", "description": "Reinforced wooden shipping crate with corner framing rails."},
    "barrel": {"category": "prop", "description": "Curved lathe wooden/industrial barrel with raised iron hoops."},
    "monitor_desk": {"category": "office", "description": "Workstation desk with widescreen monitor, stand, and keyboard."},
    "bookshelf": {"category": "furniture", "description": "Tall 4-tier bookcase with staggered book clusters."},
    "char_blocky_hero": {"category": "character", "description": "Compact 1:3.6 Roblox/voxel-style 3D hero with sculpted hoodie, drawstrings, blocky hair cap, and boots."},
    "char_death_knight": {"category": "character", "description": "Horned 3D Skeleton / Death Knight with spiked shoulder pauldrons, armored rib-collar, and cape."},
    "char_stylized_cartoon": {"category": "character", "description": "1:5.5 stylized cartoon 3D character with lathe rounded head, cap, vest, and chunky boots."},
    "char_semi_realistic": {"category": "character", "description": "1:7 semi-realistic 3D human character with tapered lathe limbs, collared shirt, and sculpted hair."},
}


def list_3d_assets() -> list[dict[str, Any]]:
    """Return metadata for all built-in procedural 3D assets."""
    return [{"name": k, **v} for k, v in ASSETS_3D_CATALOG.items()]


def build_3d_asset(name: str, *, scale: float = 1.0) -> np.ndarray:
    """Build a named procedural 3D prop as an ``(N, 8)`` float32 mesh (grounded at y=0)."""
    key = name.strip().lower()
    if key.startswith("prop_") and key[5:] in ASSETS_3D_CATALOG:
        key = key[5:]
    if key not in ASSETS_3D_CATALOG:
        raise ValueError(f"Unknown 3D asset '{name}'. Available: {', '.join(sorted(ASSETS_3D_CATALOG))}")

    parts: list[np.ndarray] = []

    if key == "chair":
        # 4 legs
        for lx in (-0.21, 0.21):
            for lz in (-0.21, 0.21):
                parts.append(box_mesh(0.055, 0.46, 0.055, (lx, 0.23, lz)))
        # Seat
        parts.append(box_mesh(0.50, 0.06, 0.50, (0.0, 0.48, 0.0)))
        # Back posts & backrest slats
        parts.append(box_mesh(0.055, 0.52, 0.055, (-0.21, 0.74, -0.21)))
        parts.append(box_mesh(0.055, 0.52, 0.055, (0.21, 0.74, -0.21)))
        parts.append(box_mesh(0.48, 0.14, 0.045, (0.0, 0.88, -0.21)))
        parts.append(box_mesh(0.46, 0.10, 0.040, (0.0, 0.68, -0.21)))

    elif key == "table":
        parts.append(box_mesh(1.30, 0.07, 0.78, (0.0, 0.75, 0.0)))
        parts.append(box_mesh(1.12, 0.08, 0.62, (0.0, 0.68, 0.0)))
        for lx in (-0.56, 0.56):
            for lz in (-0.31, 0.31):
                parts.append(box_mesh(0.07, 0.72, 0.07, (lx, 0.36, lz)))

    elif key == "streetlamp":
        # Fluted lathe base + tapered shaft
        parts.append(
            lathe(
                [(0.22, 0.0), (0.22, 0.12), (0.14, 0.25), (0.11, 0.80), (0.07, 3.60), (0.09, 3.70)],
                segments=14,
            )
        )
        # Swept curved gooseneck arm
        arm_pts = [
            (0.0, 3.65, 0.0),
            (0.18, 3.92, 0.0),
            (0.48, 4.04, 0.0),
            (0.76, 3.98, 0.0),
            (0.88, 3.82, 0.0),
        ]
        parts.append(tube_along_path(arm_pts, radius=0.045, radial_segments=10))
        # Lantern shade
        parts.append(
            transform_mesh(
                lathe([(0.05, 0.24), (0.22, 0.16), (0.16, 0.0)], segments=12),
                translate=(0.88, 3.60, 0.0),
            )
        )

    elif key == "tree_stylized":
        # Tapered organic trunk
        parts.append(
            lathe([(0.26, 0.0), (0.19, 0.5), (0.15, 1.4), (0.11, 2.2)], segments=12)
        )
        # 3-tier stylized foliage puffs
        parts.append(
            transform_mesh(
                lathe([(0.01, 0.0), (1.05, 0.35), (0.85, 0.95), (0.01, 1.25)], segments=14),
                translate=(0.0, 1.85, 0.0),
            )
        )
        parts.append(
            transform_mesh(
                lathe([(0.01, 0.0), (0.82, 0.30), (0.62, 0.80), (0.01, 1.05)], segments=14),
                translate=(0.0, 2.65, 0.0),
            )
        )

    elif key == "car_stylized":
        # Extruded side silhouette (rotated so car length is along X, width along Z)
        car_profile = [
            (-1.85, 0.35),
            (1.85, 0.35),
            (1.85, 0.82),
            (1.05, 0.95),
            (0.55, 1.45),
            (-0.75, 1.45),
            (-1.25, 0.95),
            (-1.85, 0.85),
        ]
        parts.append(extrude_polygon(car_profile, depth=1.55))
        # 4 wheels (lathe cylinders rotated onto Z axis via simple box/lathe combo)
        wheel_prof = [(0.34, -0.12), (0.34, 0.12)]
        wheel_y = lathe(wheel_prof, segments=14)
        # Swap Y and Z on wheel to orient axle along Z
        wheel_z = wheel_y.copy()
        wheel_z[:, [1, 2]] = wheel_z[:, [2, 1]]
        wheel_z[:, [4, 5]] = wheel_z[:, [5, 4]]
        for wx in (-1.15, 1.15):
            for wz in (-0.82, 0.82):
                parts.append(transform_mesh(wheel_z, translate=(wx, 0.34, wz)))

    elif key == "building_modular":
        parts.append(box_mesh(4.2, 6.4, 3.6, (0.0, 3.2, 0.0)))
        # Roof cornice
        parts.append(box_mesh(4.5, 0.24, 3.9, (0.0, 6.52, 0.0)))
        # Entrance canopy
        parts.append(box_mesh(1.5, 0.14, 0.85, (0.0, 2.25, 2.15)))
        # Front window ledges (2 floors x 2 windows)
        for wy in (3.5, 5.1):
            for wx in (-1.1, 1.1):
                parts.append(box_mesh(0.95, 0.12, 0.22, (wx, wy, 1.86)))

    elif key == "crate":
        parts.append(box_mesh(0.92, 0.92, 0.92, (0.0, 0.46, 0.0)))
        # Top & bottom frame rails
        for ry in (0.06, 0.90):
            parts.append(box_mesh(1.02, 0.10, 1.02, (0.0, ry, 0.0)))
        # Corner posts
        for cx in (-0.46, 0.46):
            for cz in (-0.46, 0.46):
                parts.append(box_mesh(0.10, 0.96, 0.10, (cx, 0.48, cz)))

    elif key == "barrel":
        parts.append(
            lathe(
                [
                    (0.30, 0.0),
                    (0.35, 0.18),
                    (0.38, 0.48),
                    (0.35, 0.78),
                    (0.30, 0.96),
                ],
                segments=18,
            )
        )
        # Raised hoops
        for hy in (0.22, 0.74):
            parts.append(lathe([(0.375, hy - 0.03), (0.375, hy + 0.03)], segments=18, cap_bottom=False, cap_top=False))

    elif key == "monitor_desk":
        parts.append(build_3d_asset("table"))
        # Monitor stand + screen
        parts.append(box_mesh(0.24, 0.03, 0.18, (0.0, 0.80, -0.14)))
        parts.append(box_mesh(0.06, 0.22, 0.05, (0.0, 0.91, -0.16)))
        parts.append(box_mesh(0.68, 0.40, 0.04, (0.0, 1.12, -0.14)))
        # Keyboard
        parts.append(box_mesh(0.42, 0.025, 0.15, (0.0, 0.80, 0.14)))

    elif key == "bookshelf":
        # Back panel + sides
        parts.append(box_mesh(1.00, 1.90, 0.04, (0.0, 0.95, -0.16)))
        parts.append(box_mesh(0.05, 1.90, 0.36, (-0.48, 0.95, 0.0)))
        parts.append(box_mesh(0.05, 1.90, 0.36, (0.48, 0.95, 0.0)))
        # 5 horizontal shelves
        for sy in (0.04, 0.50, 0.96, 1.42, 1.88):
            parts.append(box_mesh(1.00, 0.05, 0.36, (0.0, sy, 0.0)))
        # Staggered book blocks on middle shelves
        parts.append(box_mesh(0.30, 0.30, 0.24, (-0.24, 0.68, 0.0)))
        parts.append(box_mesh(0.22, 0.26, 0.24, (0.12, 0.66, 0.0)))
        parts.append(box_mesh(0.34, 0.32, 0.24, (0.16, 1.15, 0.0)))

    elif key == "char_blocky_hero":
        # Compact 1:3.6 Roblox/voxel hero (inspired by blocky character Shorts)
        # Legs + chunky boots
        for lx in (-0.17, 0.17):
            parts.append(box_mesh(0.28, 0.62, 0.28, (lx, 0.31, 0.0)))
            parts.append(box_mesh(0.30, 0.14, 0.36, (lx, 0.07, 0.04)))
        # Hoodie torso + kangaroo pocket + rear hood + white drawstrings
        parts.append(box_mesh(0.68, 0.68, 0.36, (0.0, 0.96, 0.0)))
        parts.append(box_mesh(0.42, 0.20, 0.06, (0.0, 0.78, 0.19)))
        parts.append(box_mesh(0.46, 0.18, 0.18, (0.0, 1.24, -0.22)))
        parts.append(tube_along_path([(-0.08, 1.26, 0.19), (-0.09, 1.02, 0.21)], radius=0.018, radial_segments=6))
        parts.append(tube_along_path([(0.08, 1.26, 0.19), (0.09, 1.02, 0.21)], radius=0.018, radial_segments=6))
        # Arms
        for ax in (-0.48, 0.48):
            parts.append(box_mesh(0.24, 0.62, 0.26, (ax, 0.95, 0.0)))
        # Rounded-cylinder/blocky head + blocky hair cap
        parts.append(lathe([(0.24, 1.32), (0.27, 1.40), (0.27, 1.72), (0.24, 1.80)], segments=16))
        parts.append(box_mesh(0.58, 0.18, 0.56, (0.0, 1.79, -0.02)))
        parts.append(box_mesh(0.56, 0.26, 0.14, (0.0, 1.62, -0.24)))

    elif key == "char_death_knight":
        # Horned Skeleton / Death Knight (inspired by blocky character Shorts)
        for lx in (-0.18, 0.18):
            parts.append(box_mesh(0.26, 0.66, 0.28, (lx, 0.33, 0.0)))
        # Armored torso + rib collar + cape
        parts.append(box_mesh(0.74, 0.72, 0.40, (0.0, 1.02, 0.0)))
        parts.append(box_mesh(0.66, 0.14, 0.44, (0.0, 1.34, 0.0)))
        parts.append(box_mesh(0.68, 1.05, 0.05, (0.0, 0.82, -0.24)))
        # Spiked shoulder pauldrons & arms
        for side in (-1.0, 1.0):
            parts.append(box_mesh(0.26, 0.62, 0.26, (side * 0.52, 0.98, 0.0)))
            parts.append(lathe([(0.18, 0.0), (0.12, 0.12), (0.01, 0.30)], segments=8))
            parts[-1] = transform_mesh(parts[-1], translate=(side * 0.54, 1.32, 0.0))
        # Skull head + swept horns
        parts.append(box_mesh(0.48, 0.48, 0.48, (0.0, 1.62, 0.0)))
        for side in (-1.0, 1.0):
            horn = [(side * 0.22, 1.78, 0.0), (side * 0.36, 1.92, 0.04), (side * 0.42, 2.12, 0.10)]
            parts.append(tube_along_path(horn, radius=0.045, radial_segments=8))

    elif key == "char_stylized_cartoon":
        # 1:5.5 stylized cartoon character (inspired by stylized cartoon Shorts)
        for lx in (-0.14, 0.14):
            parts.append(lathe([(0.09, 0.08), (0.08, 0.44), (0.11, 0.76)], segments=12))
            parts[-1] = transform_mesh(parts[-1], translate=(lx, 0.0, 0.0))
            parts.append(box_mesh(0.20, 0.12, 0.32, (lx, 0.06, 0.06)))
        # Vest torso
        parts.append(lathe([(0.20, 0.74), (0.26, 1.02), (0.24, 1.32), (0.12, 1.38)], segments=14))
        for side in (-1.0, 1.0):
            arm = lathe([(0.065, 0.0), (0.075, 0.28), (0.08, 0.52)], segments=10)
            parts.append(transform_mesh(arm, translate=(side * 0.31, 0.80, 0.0)))
        # Enlarged stylized head + nose + flat cap
        parts.append(lathe([(0.01, 1.36), (0.18, 1.44), (0.23, 1.60), (0.20, 1.78), (0.01, 1.84)], segments=16))
        parts.append(box_mesh(0.08, 0.10, 0.10, (0.0, 1.60, 0.23)))
        parts.append(lathe([(0.25, 1.78), (0.26, 1.86), (0.18, 1.92), (0.01, 1.93)], segments=14))
        parts.append(box_mesh(0.32, 0.03, 0.18, (0.0, 1.79, 0.24)))

    elif key == "char_semi_realistic":
        # 1:7 semi-realistic human proportions (inspired by semi-realistic Shorts)
        for lx in (-0.12, 0.12):
            leg = lathe([(0.055, 0.06), (0.068, 0.46), (0.092, 0.88)], segments=12)
            parts.append(transform_mesh(leg, translate=(lx, 0.0, 0.0)))
            parts.append(box_mesh(0.13, 0.08, 0.26, (lx, 0.04, 0.05)))
        # Tapered torso + shirt collar
        parts.append(lathe([(0.16, 0.86), (0.18, 1.16), (0.22, 1.44), (0.08, 1.50)], segments=16))
        for side in (-1.0, 1.0):
            arm = lathe([(0.048, 0.0), (0.056, 0.32), (0.068, 0.62)], segments=10)
            parts.append(transform_mesh(arm, translate=(side * 0.26, 0.84, 0.0)))
        # Neck + proportioned head + hair volume
        parts.append(lathe([(0.06, 1.48), (0.06, 1.56)], segments=10))
        parts.append(lathe([(0.01, 1.55), (0.10, 1.60), (0.125, 1.70), (0.115, 1.80), (0.01, 1.84)], segments=16))
        parts.append(lathe([(0.132, 1.72), (0.135, 1.81), (0.09, 1.86), (0.01, 1.87)], segments=14))

    mesh = merge_meshes(parts)
    if abs(scale - 1.0) > 1e-5:
        mesh = transform_mesh(mesh, scale=scale)
    return mesh


ENVIRONMENT_KITS_3D: dict[str, str] = {
    "street_block": "Urban street block with modular buildings, streetlamps, stylized car, and sidewalk.",
    "cozy_room": "Interior room with workstation monitor desk, chair, bookshelf, and table.",
    "park_clearing": "Undulating procedural terrain with stylized trees, streetlamp, and crates.",
    "studio_stage": "Minimalist presenter stage with desk, chair, and backdrop props.",
}


def build_3d_environment_kit(kit_name: str) -> dict[str, Any]:
    """Build a modular v2.0 3D environment kit returning instances + merged ``(N, 8)`` mesh."""
    key = kit_name.strip().lower()
    if key not in ENVIRONMENT_KITS_3D:
        raise ValueError(f"Unknown 3D environment kit '{kit_name}'. Choose from: {', '.join(sorted(ENVIRONMENT_KITS_3D))}")

    instances: list[dict[str, Any]] = []
    if key == "street_block":
        instances = [
            {"asset": "building_modular", "translate": (-4.5, 0.0, -5.0), "rotate_y_deg": 0.0},
            {"asset": "building_modular", "translate": (4.5, 0.0, -5.0), "rotate_y_deg": 0.0},
            {"asset": "streetlamp", "translate": (-2.4, 0.0, -1.8), "rotate_y_deg": 0.0},
            {"asset": "streetlamp", "translate": (2.4, 0.0, -1.8), "rotate_y_deg": 180.0},
            {"asset": "car_stylized", "translate": (0.0, 0.0, 1.2), "rotate_y_deg": 15.0},
            {"asset": "crate", "translate": (-3.0, 0.0, -2.8), "rotate_y_deg": 20.0},
        ]
    elif key == "cozy_room":
        instances = [
            {"asset": "monitor_desk", "translate": (0.0, 0.0, -1.8), "rotate_y_deg": 0.0},
            {"asset": "chair", "translate": (0.0, 0.0, -0.9), "rotate_y_deg": 180.0},
            {"asset": "bookshelf", "translate": (-2.0, 0.0, -2.0), "rotate_y_deg": 25.0},
            {"asset": "table", "translate": (2.0, 0.0, -1.2), "rotate_y_deg": -20.0},
        ]
    elif key == "park_clearing":
        instances = [
            {"asset": "tree_stylized", "translate": (-3.2, 0.0, -3.5), "rotate_y_deg": 10.0},
            {"asset": "tree_stylized", "translate": (3.4, 0.0, -3.0), "rotate_y_deg": 75.0},
            {"asset": "streetlamp", "translate": (-1.5, 0.0, -1.5), "rotate_y_deg": 0.0},
            {"asset": "barrel", "translate": (1.8, 0.0, -1.2), "rotate_y_deg": 0.0},
        ]
    else:  # studio_stage
        instances = [
            {"asset": "table", "translate": (0.0, 0.0, -1.5), "rotate_y_deg": 0.0},
            {"asset": "chair", "translate": (-0.9, 0.0, -1.2), "rotate_y_deg": 35.0},
            {"asset": "chair", "translate": (0.9, 0.0, -1.2), "rotate_y_deg": -35.0},
        ]

    parts = [
        transform_mesh(
            build_3d_asset(inst["asset"]),
            translate=inst["translate"],
            rotate_y_deg=inst.get("rotate_y_deg", 0.0),
        )
        for inst in instances
    ]
    if key == "park_clearing":
        parts.insert(0, terrain_grid(width=14.0, depth=14.0, nx=16, nz=16, amplitude=0.25))

    return {
        "kit": key,
        "description": ENVIRONMENT_KITS_3D[key],
        "instances": instances,
        "mesh": merge_meshes(parts),
    }


def register_3d_asset(renderer: Any, name: str, *, mesh_name: str | None = None, scale: float = 1.0) -> str:
    """Build a named procedural 3D asset and register it directly onto a ModernGL ``Renderer``."""
    reg_name = mesh_name or f"asset3d_{name}"
    mesh = build_3d_asset(name, scale=scale)
    renderer.register_mesh(reg_name, mesh)
    return reg_name
