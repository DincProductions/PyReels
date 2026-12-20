"""PyReels v2.0 Phase 2 — Procedural PBR Material Generator & Stylized AOV Outline / Toon Post-Filter."""
from __future__ import annotations

from typing import Any

import numpy as np
from PIL import Image

PBR_MATERIAL_KINDS = (
    "wood",
    "concrete",
    "brick",
    "fabric_hoodie",
    "brushed_metal",
    "grass",
)


def _height_to_normal(h: np.ndarray, strength: float = 2.2) -> np.ndarray:
    """Convert a 2D float heightfield [0..1] into a tangent-space RGB normal map uint8."""
    dy, dx = np.gradient(h.astype(np.float32))
    nx = -dx * strength
    ny = -dy * strength
    nz = np.ones_like(h, dtype=np.float32)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= nlen
    ny /= nlen
    nz /= nlen
    rgb = np.stack([(nx * 0.5 + 0.5), (ny * 0.5 + 0.5), (nz * 0.5 + 0.5)], axis=-1)
    return (rgb * 255.0).clip(0, 255).astype(np.uint8)


def generate_pbr_material(
    kind: str,
    *,
    size: int = 256,
    seed: int = 42,
) -> dict[str, Image.Image]:
    """Generate procedural ``albedo``, ``roughness``, and ``normal`` PIL images with zero external assets."""
    k = kind.strip().lower()
    if k not in PBR_MATERIAL_KINDS:
        raise ValueError(f"Unknown PBR material '{kind}'. Choose from: {', '.join(PBR_MATERIAL_KINDS)}")

    s = max(32, int(size))
    rng = np.random.default_rng(seed)
    y, x = np.meshgrid(np.linspace(0.0, 1.0, s, dtype=np.float32), np.linspace(0.0, 1.0, s, dtype=np.float32), indexing="ij")
    noise = rng.uniform(0.0, 1.0, size=(s, s)).astype(np.float32)

    if k == "wood":
        rings = np.sin((x * 16.0 + np.sin(y * 6.0) * 0.4 + noise * 0.15) * np.pi) * 0.5 + 0.5
        grain = 0.7 * rings + 0.3 * noise
        albedo = np.stack([128 + grain * 55, 82 + grain * 42, 46 + grain * 24], axis=-1)
        rough = 0.55 + (1.0 - grain) * 0.25
        height = grain * 0.6

    elif k == "concrete":
        speck = 0.65 * noise + 0.35 * (np.sin(x * 22.0) * np.cos(y * 22.0) * 0.5 + 0.5)
        base = 128 + (speck - 0.5) * 44
        albedo = np.stack([base, base * 0.99, base * 0.97], axis=-1)
        rough = 0.78 + speck * 0.18
        height = speck

    elif k == "brick":
        rows = 8
        cols = 4
        ry = (y * rows) % 1.0
        row_idx = np.floor(y * rows)
        rx = (x * cols + (row_idx % 2) * 0.5) % 1.0
        mortar = (ry < 0.10) | (rx < 0.06)
        brick_tone = 0.82 + 0.18 * noise
        r = np.where(mortar, 185.0, 165.0 * brick_tone)
        g = np.where(mortar, 180.0, 74.0 * brick_tone)
        b = np.where(mortar, 172.0, 58.0 * brick_tone)
        albedo = np.stack([r, g, b], axis=-1)
        rough = np.where(mortar, 0.92, 0.72 + 0.15 * noise)
        height = np.where(mortar, 0.15, 0.85 + 0.15 * noise)

    elif k == "fabric_hoodie":
        weave = (np.sin(x * s * 0.9) * np.sin(y * s * 0.9)) * 0.5 + 0.5
        f = 0.7 * weave + 0.3 * noise
        albedo = np.stack([42 + f * 24, 128 + f * 32, 198 + f * 28], axis=-1)
        rough = 0.85 + 0.12 * f
        height = f * 0.5

    elif k == "brushed_metal":
        streaks = rng.uniform(0.0, 1.0, size=(s, 1)).astype(np.float32)
        streaks = np.broadcast_to(streaks, (s, s)) * 0.75 + noise * 0.25
        base = 165 + streaks * 48
        albedo = np.stack([base * 0.96, base * 0.98, base], axis=-1)
        rough = 0.22 + streaks * 0.20
        height = streaks * 0.4

    else:  # grass
        blades = 0.55 * noise + 0.45 * (np.sin(x * 40.0 + y * 15.0) * 0.5 + 0.5)
        albedo = np.stack([52 + blades * 34, 118 + blades * 62, 42 + blades * 28], axis=-1)
        rough = 0.82 + 0.14 * blades
        height = blades

    albedo_img = Image.fromarray(albedo.clip(0, 255).astype(np.uint8), mode="RGB")
    rough_img = Image.fromarray((rough * 255.0).clip(0, 255).astype(np.uint8), mode="L")
    normal_img = Image.fromarray(_height_to_normal(height), mode="RGB")
    return {"albedo": albedo_img, "roughness": rough_img, "normal": normal_img}


def apply_stylized_post_outline(
    rgb: np.ndarray,
    depth: np.ndarray | None = None,
    *,
    edge_threshold: float = 0.08,
    outline_color: tuple[int, int, int] = (18, 20, 28),
    toon_levels: int = 0,
) -> np.ndarray:
    """Apply optional cel/toon quantization and depth-based crisp ink outlines (v2.0 Stylized 3D)."""
    out = rgb.astype(np.float32, copy=True)

    if toon_levels and toon_levels >= 2:
        lv = float(toon_levels)
        out = np.round((out / 255.0) * lv) / lv * 255.0

    if depth is not None and depth.shape[:2] == rgb.shape[:2]:
        d = depth.astype(np.float32)
        gx = np.abs(np.diff(d, axis=1, prepend=d[:, :1]))
        gy = np.abs(np.diff(d, axis=0, prepend=d[:1, :]))
        edge = (gx + gy) > float(edge_threshold)
        out[edge] = np.asarray(outline_color, dtype=np.float32)

    return out.clip(0, 255).astype(np.uint8)
