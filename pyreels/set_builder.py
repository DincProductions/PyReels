"""JSON set builder (primitives + lighting + general sets: room, street, office, nature)."""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from .backends import get_backend


def _prim(
    mesh: str,
    pos: list[float] | tuple[float, float, float],
    size: list[float] | tuple[float, float, float],
    color: list[float] | tuple[float, float, float],
    *,
    rot_deg: list[float] | tuple[float, float, float] = (0.0, 0.0, 0.0),
    roughness: float = 0.65,
    metallic: float = 0.0,
    emission: float = 0.0,
    surface: int = 0,
    no_shadow: bool = False,
) -> dict[str, Any]:
    mat4_translate, mat4_rot_x, mat4_rot_y, mat4_rot_z, mat4_scale = get_backend("town").get_mat4_ops()
    rx, ry, rz = [math.radians(float(a)) for a in rot_deg]
    model = (
        mat4_translate(*pos)
        @ mat4_rot_y(ry)
        @ mat4_rot_x(rx)
        @ mat4_rot_z(rz)
        @ mat4_scale(*size)
    )
    return {
        "mesh": mesh,
        "model": np.asarray(model, dtype="f4"),
        "color": tuple(float(c) for c in color),
        "roughness": float(roughness),
        "metallic": float(metallic),
        "emission": float(emission),
        "surface": int(surface),
        "no_shadow": bool(no_shadow),
    }


def _base_style(**overrides) -> dict[str, Any]:
    style = get_backend("town").get_default_stage_style()
    for k, v in overrides.items():
        if v is None:
            continue
        if k in ("pt_pos", "pt_col"):
            style[k] = [tuple(x) for x in v]
        elif isinstance(v, list):
            style[k] = tuple(v)
        else:
            style[k] = v
    if "sky_horizon" in overrides and "fog_color" not in overrides:
        style["fog_color"] = tuple(overrides["sky_horizon"])
    return style


def build_set_from_spec(spec: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Build a renderable (objects, style) tuple directly from a JSON set definition."""
    objs: list[dict[str, Any]] = []
    mesh_map = {"box": "box", "cube": "box", "rbox": "rbox", "soft": "soft", "cyl": "cyl", "sphere": "sphere", "plane": "box"}
    for item in spec.get("primitives", []):
        mtype = mesh_map.get(str(item.get("type", "box")).lower(), "cube")
        objs.append(
            _prim(
                mtype,
                item.get("pos", [0, 0, 0]),
                item.get("size", [1, 1, 1]),
                item.get("color", [0.6, 0.6, 0.6]),
                rot_deg=item.get("rot", [0, 0, 0]),
                roughness=item.get("roughness", 0.65),
                metallic=item.get("metallic", 0.0),
                emission=item.get("emission", 0.0),
                surface=item.get("surface", 0),
                no_shadow=item.get("no_shadow", False),
            )
        )
    style = _base_style(**(spec.get("lighting") or {}))
    return objs, style


def build_room_set() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """General interior room set ('room' / 'oda')."""
    return build_set_from_spec(
        {
            "primitives": [
                {"type": "box", "pos": [0, -0.05, 0], "size": [10, 0.1, 10], "color": [0.32, 0.24, 0.18], "roughness": 0.72},
                {"type": "box", "pos": [0, 2.2, -3.2], "size": [10, 4.6, 0.2], "color": [0.76, 0.74, 0.70], "roughness": 0.85},
                {"type": "box", "pos": [-4.2, 2.2, 0], "size": [0.2, 4.6, 10], "color": [0.70, 0.68, 0.65], "roughness": 0.85},
                {"type": "box", "pos": [4.2, 2.2, 0], "size": [0.2, 4.6, 10], "color": [0.70, 0.68, 0.65], "roughness": 0.85},
                # Desk + lamp
                {"type": "rbox", "pos": [-1.8, 0.42, -2.3], "size": [1.8, 0.84, 0.9], "color": [0.40, 0.28, 0.18], "roughness": 0.55},
                {"type": "cyl", "pos": [-2.3, 1.05, -2.3], "size": [0.12, 0.45, 0.12], "color": [0.2, 0.22, 0.26], "metallic": 0.6},
                {"type": "sphere", "pos": [-2.3, 1.32, -2.3], "size": [0.28, 0.24, 0.28], "color": [1.0, 0.88, 0.65], "emission": 2.2},
                # Bookshelf
                {"type": "rbox", "pos": [2.2, 1.25, -2.7], "size": [1.4, 2.5, 0.5], "color": [0.28, 0.20, 0.14], "roughness": 0.6},
            ],
            "lighting": {
                "light_dir": [0.25, -0.85, -0.45],
                "light_color": [1.05, 0.96, 0.85],
                "sky_top": [0.18, 0.20, 0.26],
                "sky_horizon": [0.36, 0.34, 0.32],
                "pt_pos": [[-2.3, 1.6, -2.1], [1.6, 2.8, 1.8]],
                "pt_col": [[1.4, 1.05, 0.62], [0.55, 0.65, 0.82]],
            },
        }
    )


def build_street_set() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """General urban street set ('street' / 'sokak')."""
    prims = [
        {"type": "box", "pos": [0, -0.05, 0], "size": [24, 0.1, 28], "color": [0.14, 0.15, 0.17], "roughness": 0.78},
        {"type": "box", "pos": [-4.5, 0.08, 0], "size": [4.0, 0.16, 28], "color": [0.42, 0.43, 0.45], "roughness": 0.85},
        {"type": "box", "pos": [4.5, 0.08, 0], "size": [4.0, 0.16, 28], "color": [0.42, 0.43, 0.45], "roughness": 0.85},
        # Buildings left & right
        {"type": "box", "pos": [-8.2, 4.5, -5.0], "size": [4.2, 9.0, 12.0], "color": [0.34, 0.38, 0.44], "roughness": 0.82},
        {"type": "box", "pos": [8.2, 5.2, -4.0], "size": [4.2, 10.4, 14.0], "color": [0.44, 0.36, 0.32], "roughness": 0.82},
        # Street lamps
        {"type": "cyl", "pos": [-3.0, 2.2, -3.0], "size": [0.12, 4.4, 0.12], "color": [0.16, 0.18, 0.22], "metallic": 0.7},
        {"type": "sphere", "pos": [-3.0, 4.5, -3.0], "size": [0.32, 0.32, 0.32], "color": [1.0, 0.90, 0.68], "emission": 2.6},
        {"type": "cyl", "pos": [3.0, 2.2, -6.0], "size": [0.12, 4.4, 0.12], "color": [0.16, 0.18, 0.22], "metallic": 0.7},
        {"type": "sphere", "pos": [3.0, 4.5, -6.0], "size": [0.32, 0.32, 0.32], "color": [1.0, 0.90, 0.68], "emission": 2.6},
    ]
    return build_set_from_spec(
        {
            "primitives": prims,
            "lighting": {
                "light_dir": [0.45, -0.75, -0.48],
                "light_color": [1.18, 1.08, 0.95],
                "sky_top": [0.14, 0.32, 0.62],
                "sky_horizon": [0.68, 0.76, 0.86],
                "pt_pos": [[-3.0, 4.3, -3.0], [3.0, 4.3, -6.0]],
                "pt_col": [[1.2, 0.98, 0.62], [1.2, 0.98, 0.62]],
            },
        }
    )


def build_office_set() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """General modern office set ('office' / 'ofis') with balanced exposure."""
    return build_set_from_spec(
        {
            "primitives": [
                {"type": "box", "pos": [0, -0.05, 0], "size": [12, 0.1, 12], "color": [0.22, 0.25, 0.30], "roughness": 0.72},
                {"type": "box", "pos": [0, 2.4, -3.4], "size": [12, 4.8, 0.2], "color": [0.46, 0.50, 0.55], "roughness": 0.82},
                # Window panel (soft daylight, no blown highlights)
                {"type": "box", "pos": [0, 2.5, -3.28], "size": [3.8, 1.9, 0.05], "color": [0.55, 0.68, 0.80], "emission": 0.42},
                # Workstation desk + monitor
                {"type": "rbox", "pos": [0, 0.40, -1.6], "size": [2.2, 0.80, 0.95], "color": [0.52, 0.54, 0.58], "roughness": 0.55},
                {"type": "box", "pos": [0, 1.15, -1.85], "size": [0.95, 0.56, 0.06], "color": [0.09, 0.11, 0.15], "roughness": 0.3},
                {"type": "box", "pos": [0, 1.15, -1.81], "size": [0.88, 0.49, 0.02], "color": [0.18, 0.54, 0.78], "emission": 0.55},
            ],
            "lighting": {
                "light_dir": [0.28, -0.86, 0.42],
                "light_color": [0.76, 0.78, 0.82],
                "sky_top": [0.22, 0.30, 0.44],
                "sky_horizon": [0.40, 0.46, 0.54],
                "sky_ambient": [0.18, 0.20, 0.24],
                "ground_ambient": [0.10, 0.11, 0.12],
                "pt_pos": [[0.0, 2.8, 1.6], [0.0, 1.4, -1.5]],
                "pt_col": [[0.42, 0.46, 0.52], [0.20, 0.36, 0.52]],
            },
        }
    )


def build_nature_set() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """General outdoor nature set ('nature' / 'doğa')."""
    prims = [
        {"type": "box", "pos": [0, -0.05, 0], "size": [36, 0.1, 36], "color": [0.22, 0.42, 0.18], "roughness": 0.92},
        # Rocks
        {"type": "sphere", "pos": [-2.4, 0.3, -2.5], "size": [0.9, 0.6, 0.8], "color": [0.44, 0.45, 0.46], "roughness": 0.88},
        {"type": "sphere", "pos": [2.8, 0.25, -3.2], "size": [1.1, 0.5, 0.9], "color": [0.40, 0.41, 0.42], "roughness": 0.88},
    ]
    for tx, tz, h in [(-3.8, -4.5, 3.8), (3.6, -5.2, 4.2), (-1.6, -7.8, 4.6), (2.2, -8.5, 3.6)]:
        prims.append({"type": "cyl", "pos": [tx, h * 0.35, tz], "size": [0.36, h * 0.7, 0.36], "color": [0.32, 0.21, 0.13], "roughness": 0.9})
        prims.append({"type": "sphere", "pos": [tx, h * 0.85, tz], "size": [2.2, 2.0, 2.2], "color": [0.16, 0.44, 0.18], "roughness": 0.85})
    return build_set_from_spec(
        {
            "primitives": prims,
            "lighting": {
                "light_dir": [0.48, -0.78, -0.40],
                "light_color": [1.24, 1.18, 1.02],
                "sky_top": [0.16, 0.44, 0.82],
                "sky_horizon": [0.72, 0.84, 0.94],
                "sky_ambient": [0.34, 0.44, 0.54],
                "ground_ambient": [0.18, 0.24, 0.14],
            },
        }
    )


def general_sets() -> dict[str, tuple[list[dict[str, Any]], dict[str, Any]]]:
    room = build_room_set()
    street = build_street_set()
    office = build_office_set()
    nature = build_nature_set()
    none_set = ([], _base_style())
    return {
        "room": room,
        "oda": room,
        "street": street,
        "sokak": street,
        "office": office,
        "ofis": office,
        "nature": nature,
        "doga": nature,
        "doğa": nature,
        "none": none_set,
    }
