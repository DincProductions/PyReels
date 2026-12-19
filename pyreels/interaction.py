"""Character Interaction & Contact System — Sockets, Contact Constraints, Two-Character Sync & Prop Solvers."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np


@dataclass
class SceneProp:
    id: str
    mesh: str = "rbox"
    pos: list[float] = field(default_factory=lambda: [0.0, 0.5, 0.0])
    size: list[float] = field(default_factory=lambda: [0.16, 0.22, 0.16])
    color: list[float] = field(default_factory=lambda: [0.82, 0.26, 0.18])
    roughness: float = 0.45
    metallic: float = 0.15
    emission: float = 0.0
    attached_to: str | None = None
    socket: str = "r_hand"
    grip_offset: list[float] = field(default_factory=lambda: [0.0, -0.05, 0.08])


@dataclass(frozen=True)
class ContactConstraint:
    name: str
    actor_a: str
    socket_a: str
    world_target: tuple[float, float, float]
    actor_b: str | None = None
    socket_b: str | None = None
    max_error_m: float = 0.05


def _mat_translate(x: float, y: float, z: float) -> np.ndarray:
    m = np.eye(4, dtype="f4")
    m[:3, 3] = [x, y, z]
    return m


def _mat_scale(sx: float, sy: float, sz: float) -> np.ndarray:
    m = np.eye(4, dtype="f4")
    m[0, 0], m[1, 1], m[2, 2] = sx, sy, sz
    return m


def _smooth(u: float) -> float:
    u = max(0.0, min(1.0, float(u)))
    return u * u * (3.0 - 2.0 * u)


class InteractionSystem:
    """Manages scene props, hand/body socket attachments, and object transfers."""

    def __init__(self, props: list[SceneProp] | None = None) -> None:
        self.props: dict[str, SceneProp] = {p.id: p for p in (props or [])}

    def add_prop(self, prop: SceneProp) -> None:
        self.props[prop.id] = prop

    def attach(self, prop_id: str, actor_id: str, socket: str = "r_hand", grip_offset: list[float] | None = None) -> None:
        p = self.props[prop_id]
        p.attached_to = actor_id
        p.socket = socket
        if grip_offset is not None:
            p.grip_offset = list(grip_offset)

    def detach(self, prop_id: str, world_pos: list[float] | None = None) -> None:
        p = self.props[prop_id]
        p.attached_to = None
        if world_pos is not None:
            p.pos = [float(v) for v in world_pos]

    def transfer(self, prop_id: str, from_actor: str, to_actor: str, to_socket: str = "r_hand") -> None:
        p = self.props[prop_id]
        if p.attached_to is not None and p.attached_to != from_actor:
            raise ValueError(f"Prop '{prop_id}' is attached to '{p.attached_to}', not '{from_actor}'.")
        p.attached_to = to_actor
        p.socket = to_socket

    def world_matrix(self, prop_id: str, actor_sockets: dict[str, dict[str, np.ndarray]]) -> np.ndarray:
        p = self.props[prop_id]
        if p.attached_to and p.attached_to in actor_sockets:
            sock_map = actor_sockets[p.attached_to]
            if p.socket in sock_map:
                base = np.asarray(sock_map[p.socket], dtype="f4")
                return base @ _mat_translate(*p.grip_offset)
        return _mat_translate(*p.pos)

    def draw_objects(self, actor_sockets: dict[str, dict[str, np.ndarray]]) -> list[dict[str, Any]]:
        objs: list[dict[str, Any]] = []
        for pid, p in self.props.items():
            wm = self.world_matrix(pid, actor_sockets)
            objs.append(
                {
                    "mesh": p.mesh,
                    "model": wm @ _mat_scale(*p.size),
                    "color": tuple(p.color),
                    "roughness": p.roughness,
                    "metallic": p.metallic,
                    "emission": p.emission,
                    "prop_id": pid,
                }
            )
        return objs


# --- Synchronized Physical Interaction Solvers ---

def solve_pick_up_from_table(actor_pos: list[float], prop_pos: list[float], t: float, start: float, end: float) -> dict[str, Any]:
    """Reach -> grasp -> lift solver for picking an object from a surface."""
    u = _smooth((t - start) / max(1e-5, end - start))
    ap = np.asarray(actor_pos, dtype=float)
    pp = np.asarray(prop_pos, dtype=float)
    carry_pos = ap + np.array([0.22, 1.38, 0.44])
    if u < 0.5:
        k = _smooth(u * 2.0)
        hand_world = (ap + np.array([0.28, 1.25, 0.25])) * (1.0 - k) + pp * k
        attached = False
    else:
        k = _smooth((u - 0.5) * 2.0)
        hand_world = pp * (1.0 - k) + carry_pos * k
        attached = True
    return {"hand_target_world": hand_world.tolist(), "attached": attached, "grip_curl": 0.92 if attached else 0.25}


def solve_door_open(hinge_pos: list[float], handle_offset_local: list[float], t: float, start: float, end: float, *, max_angle_deg: float = 75.0) -> dict[str, Any]:
    """Swing a hinged door and compute exact world-space handle position for hand IK."""
    u = _smooth((t - start) / max(1e-5, end - start))
    ang = math.radians(max_angle_deg * u)
    hx, hy, hz = hinge_pos
    ox, oy, oz = handle_offset_local
    c, s = math.cos(ang), math.sin(ang)
    wx = hx + ox * c + oz * s
    wy = hy + oy
    wz = hz - ox * s + oz * c
    return {"door_angle_deg": round(max_angle_deg * u, 2), "handle_world": [round(wx, 4), round(wy, 4), round(wz, 4)]}


def solve_sit_on_chair(seat_pos: list[float], seat_height: float = 0.52, actor_yaw: float = 0.0) -> dict[str, Any]:
    """Compute exact pelvis height and foot placement for sitting on a chair without sinking or floating."""
    sx, _, sz = seat_pos
    c, s = math.cos(actor_yaw), math.sin(actor_yaw)
    return {
        "pelvis_pos": [round(sx, 4), round(seat_height + 0.06, 4), round(sz, 4)],
        "hip_y_offset": round((seat_height + 0.06) - 0.986, 4),
        "l_foot_world": [round(sx - 0.19 * c + 0.36 * s, 4), 0.14, round(sz + 0.19 * s + 0.36 * c, 4)],
        "r_foot_world": [round(sx + 0.19 * c + 0.36 * s, 4), 0.14, round(sz - 0.19 * s + 0.36 * c, 4)],
    }


def solve_two_char_handshake(pos_a: list[float], pos_b: list[float], t: float, start: float, end: float) -> dict[str, Any]:
    """Synchronized two-character handshake with shared midpoint contact constraint."""
    u = max(0.0, min(1.0, (t - start) / max(1e-5, end - start)))
    pa, pb = np.asarray(pos_a, dtype=float), np.asarray(pos_b, dtype=float)
    mid = (pa + pb) * 0.5
    shake_y = 1.24 + 0.07 * math.sin(2.0 * math.pi * 3.0 * u) * math.sin(math.pi * u)
    contact = [round(float(mid[0]), 4), round(shake_y, 4), round(float(mid[2]), 4)]
    return {
        "contact_world": contact,
        "constraint": ContactConstraint("handshake", "a", "r_hand", tuple(contact), "b", "r_hand"),
        "hand_a_world": contact,
        "hand_b_world": contact,
    }


def solve_two_char_hug(pos_a: list[float], pos_b: list[float], t: float, start: float, end: float) -> dict[str, Any]:
    """Synchronized mutual hug targets around each other's upper back."""
    u = math.sin(math.pi * max(0.0, min(1.0, (t - start) / max(1e-5, end - start))))
    pa, pb = np.asarray(pos_a, dtype=float), np.asarray(pos_b, dtype=float)
    return {
        "wrap_weight": round(u, 4),
        "a_hands_target": [round(float(pb[0]), 4), 1.48, round(float(pb[2]), 4)],
        "b_hands_target": [round(float(pa[0]), 4), 1.48, round(float(pa[2]), 4)],
    }


def solve_object_handoff(pos_a: list[float], pos_b: list[float], t: float, start: float, end: float) -> dict[str, Any]:
    """Two-character object transfer: giver extends to midpoint -> handoff at u=0.5 -> receiver pulls back."""
    u = max(0.0, min(1.0, (t - start) / max(1e-5, end - start)))
    pa, pb = np.asarray(pos_a, dtype=float), np.asarray(pos_b, dtype=float)
    mid = (pa + pb) * 0.5 + np.array([0.0, 1.38, 0.0])
    owner = "a" if u < 0.5 else "b"
    if u < 0.5:
        k = _smooth(u * 2.0)
        ha = (pa + np.array([0.2, 1.32, 0.2])) * (1.0 - k) + mid * k
        hb = (pb + np.array([-0.2, 1.25, -0.2])) * (1.0 - k) + mid * k
    else:
        k = _smooth((u - 0.5) * 2.0)
        ha = mid * (1.0 - k) + (pa + np.array([0.24, 1.15, 0.15])) * k
        hb = mid * (1.0 - k) + (pb + np.array([-0.18, 1.36, -0.18])) * k
    return {
        "owner": owner,
        "transferred": u >= 0.5,
        "contact_world": [round(float(x), 4) for x in mid],
        "hand_a_world": [round(float(x), 4) for x in ha],
        "hand_b_world": [round(float(x), 4) for x in hb],
    }


def solve_enter_vehicle(door_pos: list[float], seat_pos: list[float], t: float, start: float, end: float) -> dict[str, Any]:
    """Three-stage enter vehicle solver: open door (0..0.35), step in (0.35..0.7), sit (0.7..1.0)."""
    u = max(0.0, min(1.0, (t - start) / max(1e-5, end - start)))
    dp, sp = np.asarray(door_pos, dtype=float), np.asarray(seat_pos, dtype=float)
    if u < 0.35:
        return {"phase": "open_door", "door_angle_deg": round(70.0 * _smooth(u / 0.35), 2), "actor_pos": dp.tolist()}
    if u < 0.70:
        k = _smooth((u - 0.35) / 0.35)
        return {"phase": "step_in", "door_angle_deg": 70.0, "actor_pos": (dp * (1.0 - k) + sp * k).tolist()}
    k = _smooth((u - 0.70) / 0.30)
    return {"phase": "seated", "door_angle_deg": round(70.0 * (1.0 - k), 2), "actor_pos": sp.tolist()}


def build_flashlight_prop(hand_matrix: np.ndarray) -> tuple[list[dict[str, Any]], tuple[float, float, float]]:
    """Build a flashlight prop attached to hand socket + world-space light emitter position."""
    m = np.asarray(hand_matrix, dtype="f4")
    body = {
        "mesh": "cyl",
        "model": m @ _mat_translate(0.0, -0.02, 0.14) @ _mat_scale(0.075, 0.075, 0.32),
        "color": (0.12, 0.14, 0.18),
        "roughness": 0.35,
        "metallic": 0.75,
        "emission": 0.0,
    }
    lens = {
        "mesh": "sphere",
        "model": m @ _mat_translate(0.0, -0.02, 0.32) @ _mat_scale(0.095, 0.095, 0.095),
        "color": (1.0, 0.96, 0.84),
        "roughness": 0.15,
        "metallic": 0.0,
        "emission": 3.4,
    }
    light_pos = tuple(float(v) for v in (m @ np.array([0.0, -0.02, 0.45, 1.0], dtype="f4"))[:3])
    return [body, lens], light_pos


def build_phone_prop(hand_matrix: np.ndarray) -> list[dict[str, Any]]:
    """Build a smartphone prop aligned to a hand socket."""
    m = np.asarray(hand_matrix, dtype="f4")
    return [
        {
            "mesh": "rbox",
            "model": m @ _mat_translate(0.0, -0.04, 0.08) @ _mat_scale(0.09, 0.16, 0.014),
            "color": (0.08, 0.09, 0.12),
            "roughness": 0.25,
            "metallic": 0.65,
            "emission": 0.0,
        },
        {
            "mesh": "box",
            "model": m @ _mat_translate(0.0, -0.04, 0.089) @ _mat_scale(0.078, 0.142, 0.004),
            "color": (0.35, 0.78, 0.98),
            "roughness": 0.15,
            "metallic": 0.0,
            "emission": 1.6,
        },
    ]
