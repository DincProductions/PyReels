"""Mesh builders. Each row is position, outward unit normal and UV."""

import math
import numpy as np


def unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


def lock(start, control, tip, radius, axis=(0, 0, 1)):
    """Tapered, ridged elliptical sections along a quadratic Bezier spine."""
    a, b, c = map(np.array, (start, control, tip))
    grid = []
    angles = np.arange(12) * math.pi / 6
    for u in np.linspace(0, 1, 11):
        center = a * (1 - u) ** 2 + b * 2 * u * (1 - u) + c * u * u
        tangent = unit((b - a) * (1 - u) + (c - b) * u)
        x = unit(np.cross(axis, tangent))
        y = np.cross(tangent, x)
        width = radius * (0.38 + 0.83 * math.sin(math.pi * u**0.8)) * (1 - u**3 * 0.98)
        grid.append(
            [
                center + width * (math.cos(t) * x + 0.76 * math.sin(t) * y) * (1 + 0.065 * math.cos(t * 4))
                for t in angles
            ]
        )
    grid = np.array(grid)
    normals = np.cross(np.roll(grid, -1, axis=1) - np.roll(grid, 1, axis=1), np.gradient(grid, axis=0))
    normals /= np.maximum(1e-9, np.linalg.norm(normals, axis=-1, keepdims=True))
    vertices = np.concatenate([grid, normals, np.zeros((*grid.shape[:2], 2))], axis=-1)
    return np.array(
        [
            vertices[i + v, (j + h) % 12]
            for i in range(10)
            for j in range(12)
            for h, v in ((0, 0), (1, 0), (1, 1), (0, 0), (1, 1), (0, 1))
        ],
        dtype="f4",
    )


def hair():
    # Each group shares its material so the full hairstyle takes three draws.
    groups = [[], [], []]
    for i, (control, tip, r, z) in enumerate(
        [
            ((-0.14, 0.59, 0.18), (-0.40, 0.45, 0.16), 0.102, 0.08),
            ((-0.18, 0.52, 0.32), (-0.47, 0.31, 0.23), 0.104, 0.16),
            ((-0.10, 0.48, 0.42), (-0.39, 0.16, 0.34), 0.106, 0.26),
            ((-0.17, 0.30, 0.43), (-0.38, 0.105, 0.36), 0.090, 0.29),
            ((-0.012, 0.37, 0.46), (-0.185, 0.135, 0.395), 0.075, 0.32),
            ((0.135, 0.40, 0.42), (0.176, 0.115, 0.38), 0.065, 0.30),
            ((0.29, 0.41, 0.39), (0.39, 0.18, 0.335), 0.082, 0.26),
            ((0.32, 0.46, 0.28), (0.46, 0.245, 0.17), 0.092, 0.18),
            ((0.17, 0.52, 0.10), (0.32, 0.45, 0.12), 0.057, 0.07),
            ((0.054, 0.55, 0.09), (-0.084, 0.62, 0.04), 0.075, 0.03),
            ((-0.045, 0.55, 0.04), (-0.255, 0.57, -0.035), 0.074, 0.01),
            ((-0.04, 0.43, 0.44), (-0.29, 0.31, 0.42), 0.060, 0.30),
        ]
    ):
        groups[[0, 1, 0, 1, 2, 1, 2, 0, 2, 1, 2, 2][i]].append(lock((0.095, 0.309, z), control, tip, r))
    for side in (-1, 1):
        for j in range(4):
            z = 0.19 - j * 0.133
            groups[j % 2].append(
                lock(
                    (0.23 * side, 0.32, z),
                    (0.404 * side, 0.209, z + 0.028),
                    ((0.34 + 0.025 * (j % 2)) * side, -0.065 - j * 0.032, z - 0.07),
                    0.102,
                )
            )
        for j in range(3):
            z = 0.12 - j * 0.18
            groups[(1 + j) % 3].append(
                lock((0.06 * side, 0.365, z), (0.30 * side, 0.51, z), (0.43 * side, 0.19, z - 0.14), 0.119)
            )
    for j in range(5):
        x = (j - 2) * 0.135
        groups[j % 2].append(
            lock((x * 0.55, 0.355, -0.05), (x, 0.40, -0.465), (x * 1.12, -0.172, -0.31), 0.126, (1, 0, 0))
        )
    return {"hair" + str(i): np.concatenate(g) for i, g in enumerate(groups)}


def loft(sections):
    """Convex cross sections ordered back to front. Hard creases for folded metal."""
    out = []

    def triangle(a, b, c):
        n = unit(np.cross(np.subtract(b, a), np.subtract(c, a)))
        if np.linalg.norm(n) > 0.5:
            out.extend([(*p, *n, 0.0, 0.0) for p in (a, b, c)])

    for back, front in zip(sections, sections[1:]):
        for i in range(len(front)):
            triangle(back[i - 1], back[i], front[i])
            triangle(back[i - 1], front[i], front[i - 1])
    for ring in [sections[0][::-1], sections[-1]]:
        for i in range(2, len(ring)):
            triangle(ring[0], ring[i - 1], ring[i])
    return np.array(out, dtype="f4")


def sportscar():
    # z, width/2, belt line, fender ridge, center line
    shell = []
    for z, w, b, h, c in [
        (-2.36, 0.95, 0.65, 0.75, 0.76),
        (-1.5, 1.105, 0.77, 0.921, 0.81),
        (-0.73, 1.02, 0.68, 0.79, 0.78),
        (0.66, 0.995, 0.64, 0.76, 0.77),
        (1.45, 1.08, 0.71, 0.881, 0.716),
        (1.93, 1.045, 0.567, 0.737, 0.62),
        (2.337, 0.96, 0.44, 0.535, 0.49),
    ]:
        half = [
            (0.85 * w, 0.188, z),
            (w, 0.34, z),
            (w, b, z),
            (0.867 * w, h, z),
            (0.62 * w, c + 0.026, z),
            (0.47 * w, c, z),
        ]
        shell.append(half + [(-x, y, z) for x, y, z in reversed(half)])
    cab = []
    for z, w, top, h in [
        (-1.82, 0.85, 0.68, 0.824),
        (-0.72, 0.91, 0.702, 1.235),
        (0.15, 0.89, 0.683, 1.224),
        (1.29, 0.815, 0.786, 0.753),
    ]:
        cab.append(
            [
                (w, 0.65, z),
                (top, h - 0.04, z),
                (0.82 * top, h, z),
                (-0.82 * top, h, z),
                (-top, h - 0.04, z),
                (-w, 0.65, z),
            ]
        )
    return {"shell": loft(shell), "canopy": loft(cab)}


def meshes():
    return {**hair(), **sportscar()}
