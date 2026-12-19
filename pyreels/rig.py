"""Universal Skeleton & Rigging 2.0: 26-bone hierarchy, FK/IK, Two-Bone IK, FABRIK, constraints, look-at, SLERP, root motion, retargeting & debug draw."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable

import numpy as np
from scipy.spatial.transform import Rotation, Slerp


def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-9 else np.array([0.0, 1.0, 0.0], dtype=float)


def quat_slerp(q0: np.ndarray | list[float], q1: np.ndarray | list[float], u: float) -> np.ndarray:
    """Quaternion spherical linear interpolation (xyzw convention)."""
    u = float(max(0.0, min(1.0, u)))
    r = Rotation.from_quat([np.asarray(q0, dtype=float), np.asarray(q1, dtype=float)])
    return Slerp([0.0, 1.0], r)([u]).as_quat()[0]


def mat_slerp(m0: np.ndarray, m1: np.ndarray, u: float) -> np.ndarray:
    """Interpolate two 4x4 rigid transforms via translation lerp + quaternion SLERP."""
    u = float(max(0.0, min(1.0, u)))
    out = np.eye(4, dtype="f4")
    out[:3, 3] = (1.0 - u) * m0[:3, 3] + u * m1[:3, 3]
    q0 = Rotation.from_matrix(m0[:3, :3]).as_quat()
    q1 = Rotation.from_matrix(m1[:3, :3]).as_quat()
    out[:3, :3] = Rotation.from_quat(quat_slerp(q0, q1, u)).as_matrix()
    return out


@dataclass(frozen=True)
class JointConstraint:
    """Anatomical Euler angle limits in radians (XYZ order)."""

    min_angles: tuple[float, float, float] = (-math.pi, -math.pi, -math.pi)
    max_angles: tuple[float, float, float] = (math.pi, math.pi, math.pi)

    def clamp_euler(self, xyz: tuple[float, float, float] | np.ndarray) -> tuple[float, float, float]:
        return (
            float(max(self.min_angles[0], min(self.max_angles[0], xyz[0]))),
            float(max(self.min_angles[1], min(self.max_angles[1], xyz[1]))),
            float(max(self.min_angles[2], min(self.max_angles[2], xyz[2]))),
        )


@dataclass(frozen=True)
class BoneDef:
    name: str
    parent: str | None
    offset: tuple[float, float, float]
    constraint: JointConstraint = field(default_factory=JointConstraint)


@dataclass(frozen=True)
class AttachmentPoint:
    name: str
    bone: str
    local_offset: tuple[float, float, float] = (0.0, 0.0, 0.0)
    local_euler: tuple[float, float, float] = (0.0, 0.0, 0.0)

    def world_matrix(self, world_bones: dict[str, np.ndarray]) -> np.ndarray:
        parent_m = world_bones[self.bone]
        local = np.eye(4, dtype="f4")
        local[:3, :3] = Rotation.from_euler("xyz", self.local_euler).as_matrix()
        local[:3, 3] = self.local_offset
        return parent_m @ local


@dataclass
class RootMotion:
    delta_pos: np.ndarray = field(default_factory=lambda: np.zeros(3, dtype=float))
    delta_yaw: float = 0.0

    def apply(self, pos: np.ndarray, yaw: float) -> tuple[np.ndarray, float]:
        c, s = math.cos(yaw), math.sin(yaw)
        dx = self.delta_pos[0] * c + self.delta_pos[2] * s
        dz = -self.delta_pos[0] * s + self.delta_pos[2] * c
        return np.asarray(pos, dtype=float) + np.array([dx, self.delta_pos[1], dz]), float(yaw + self.delta_yaw)


# Default 26-bone Universal Humanoid Skeleton (Y-up, +Z forward, meters)
UNIVERSAL_BONES: tuple[BoneDef, ...] = (
    BoneDef("pelvis", None, (0.0, 0.986, 0.0)),
    BoneDef("spine", "pelvis", (0.0, 0.10, 0.0), JointConstraint((-0.6, -0.8, -0.5), (1.1, 0.8, 0.5))),
    BoneDef("chest", "spine", (0.0, 0.36, 0.0), JointConstraint((-0.4, -0.6, -0.4), (0.6, 0.6, 0.4))),
    BoneDef("neck", "chest", (0.0, 0.503, 0.0), JointConstraint((-0.6, -0.9, -0.45), (0.7, 0.9, 0.45))),
    BoneDef("head", "neck", (0.0, 0.358, 0.008), JointConstraint((-0.65, -1.1, -0.45), (0.75, 1.1, 0.45))),
    BoneDef("jaw", "head", (0.0, -0.14, 0.14), JointConstraint((0.0, -0.1, -0.1), (0.65, 0.1, 0.1))),
    BoneDef("l_eye", "head", (-0.11, 0.04, 0.28), JointConstraint((-0.45, -0.55, -0.1), (0.45, 0.55, 0.1))),
    BoneDef("r_eye", "head", (0.11, 0.04, 0.28), JointConstraint((-0.45, -0.55, -0.1), (0.45, 0.55, 0.1))),
    BoneDef("l_shoulder", "chest", (-0.435, 0.301, 0.0), JointConstraint((-0.5, -0.5, -0.5), (0.5, 0.5, 0.5))),
    BoneDef("l_upper_arm", "l_shoulder", (0.0, 0.0, 0.0), JointConstraint((-2.8, -1.6, -2.9), (1.6, 1.6, 0.6))),
    BoneDef("l_forearm", "l_upper_arm", (0.0, -0.38, 0.0), JointConstraint((-2.7, -0.1, -0.1), (0.0, 0.1, 0.1))),
    BoneDef("l_hand", "l_forearm", (0.0, -0.39, 0.0), JointConstraint((-1.35, -1.6, -0.8), (1.35, 1.6, 0.8))),
    BoneDef("l_fingers", "l_hand", (0.0, -0.12, 0.02), JointConstraint((0.0, -0.2, -0.2), (1.6, 0.2, 0.2))),
    BoneDef("r_shoulder", "chest", (0.435, 0.301, 0.0), JointConstraint((-0.5, -0.5, -0.5), (0.5, 0.5, 0.5))),
    BoneDef("r_upper_arm", "r_shoulder", (0.0, 0.0, 0.0), JointConstraint((-2.8, -1.6, -0.6), (1.6, 1.6, 2.9))),
    BoneDef("r_forearm", "r_upper_arm", (0.0, -0.38, 0.0), JointConstraint((-2.7, -0.1, -0.1), (0.0, 0.1, 0.1))),
    BoneDef("r_hand", "r_forearm", (0.0, -0.39, 0.0), JointConstraint((-1.35, -1.6, -0.8), (1.35, 1.6, 0.8))),
    BoneDef("r_fingers", "r_hand", (0.0, -0.12, 0.02), JointConstraint((0.0, -0.2, -0.2), (1.6, 0.2, 0.2))),
    BoneDef("l_thigh", "pelvis", (-0.172, -0.04, 0.0), JointConstraint((-2.1, -0.9, -1.2), (0.9, 0.9, 0.4))),
    BoneDef("l_shin", "l_thigh", (0.0, -0.42, 0.0), JointConstraint((0.0, -0.1, -0.1), (2.75, 0.1, 0.1))),
    BoneDef("l_ankle", "l_shin", (0.0, -0.42, 0.0), JointConstraint((-0.9, -0.4, -0.5), (1.0, 0.4, 0.5))),
    BoneDef("l_foot", "l_ankle", (0.0, -0.14, 0.10)),
    BoneDef("r_thigh", "pelvis", (0.172, -0.04, 0.0), JointConstraint((-2.1, -0.9, -0.4), (0.9, 0.9, 1.2))),
    BoneDef("r_shin", "r_thigh", (0.0, -0.42, 0.0), JointConstraint((0.0, -0.1, -0.1), (2.75, 0.1, 0.1))),
    BoneDef("r_ankle", "r_shin", (0.0, -0.42, 0.0), JointConstraint((-0.9, -0.4, -0.5), (1.0, 0.4, 0.5))),
    BoneDef("r_foot", "r_ankle", (0.0, -0.14, 0.10)),
)


def solve_two_bone_ik(
    root: np.ndarray | list[float],
    target: np.ndarray | list[float],
    pole_vector: np.ndarray | list[float],
    l1: float,
    l2: float,
    *,
    min_bend: float = 0.02,
    max_bend: float = 2.75,
) -> tuple[np.ndarray, np.ndarray]:
    """Analytic two-bone IK with pole vector projection and anatomical knee/elbow bend clamping."""
    a = np.asarray(root, dtype=float)
    b = np.asarray(target, dtype=float)
    pole = np.asarray(pole_vector, dtype=float)

    # Clamp reachable distance based on anatomical bend angle limits
    min_d = math.sqrt(max(1e-8, l1 * l1 + l2 * l2 - 2.0 * l1 * l2 * math.cos(math.pi - max_bend)))
    max_d = math.sqrt(max(1e-8, l1 * l1 + l2 * l2 - 2.0 * l1 * l2 * math.cos(math.pi - min_bend)))

    vec = b - a
    raw_d = float(np.linalg.norm(vec))
    n = vec / raw_d if raw_d > 1e-8 else np.array([0.0, -1.0, 0.0])
    d = max(min_d, min(max_d, raw_d))

    along = (l1 * l1 - l2 * l2 + d * d) / (2.0 * d)
    perp_sq = max(0.0, l1 * l1 - along * along)

    bend = pole - np.dot(pole, n) * n
    if float(np.linalg.norm(bend)) < 1e-6:
        fallback = np.eye(3)[int(np.argmin(np.abs(n)))]
        bend = np.cross(n, fallback)
    bend = _unit(bend)

    mid = a + n * along + bend * math.sqrt(perp_sq)
    end = a + n * d
    return mid, end


def solve_fabrik(
    positions: list[np.ndarray] | np.ndarray,
    target: np.ndarray | list[float],
    *,
    iterations: int = 12,
    tolerance: float = 1e-4,
    pole_vector: np.ndarray | list[float] | None = None,
) -> np.ndarray:
    """FABRIK multi-bone IK solver preserving exact segment lengths."""
    pts = np.array(positions, dtype=float, copy=True)
    if len(pts) < 2:
        return pts
    lengths = np.linalg.norm(pts[1:] - pts[:-1], axis=1)
    total_len = float(lengths.sum())
    root = pts[0].copy()
    tgt = np.asarray(target, dtype=float)

    dist = float(np.linalg.norm(tgt - root))
    if dist >= total_len - 1e-6:
        direction = _unit(tgt - root)
        for i in range(len(lengths)):
            pts[i + 1] = pts[i] + direction * lengths[i]
        return pts

    for _ in range(max(1, iterations)):
        if float(np.linalg.norm(pts[-1] - tgt)) <= tolerance:
            break
        # Backward pass: pull tip to target
        pts[-1] = tgt
        for i in range(len(pts) - 2, -1, -1):
            d = _unit(pts[i] - pts[i + 1])
            pts[i] = pts[i + 1] + d * lengths[i]
        # Forward pass: re-anchor root
        pts[0] = root
        for i in range(len(lengths)):
            d = _unit(pts[i + 1] - pts[i])
            pts[i + 1] = pts[i] + d * lengths[i]

    if pole_vector is not None and len(pts) == 3:
        mid, end = solve_two_bone_ik(pts[0], pts[2], pole_vector, float(lengths[0]), float(lengths[1]))
        pts[1], pts[2] = mid, end
    return pts


def solve_look_at(
    head_pos: np.ndarray | list[float],
    target_pos: np.ndarray | list[float],
    actor_yaw: float = 0.0,
    *,
    max_head_yaw: float = 1.05,
    max_head_pitch: float = 0.62,
) -> dict[str, Any]:
    """Distribute look-at gaze naturally across neck (15%), head (45%), and eyes (40%)."""
    hp = np.asarray(head_pos, dtype=float)
    tp = np.asarray(target_pos, dtype=float)
    d = tp - hp
    c, s = math.cos(-actor_yaw), math.sin(-actor_yaw)
    local_x = d[0] * c + d[2] * s
    local_z = -d[0] * s + d[2] * c
    horiz = max(1e-5, math.hypot(local_x, local_z))
    raw_yaw = math.atan2(local_x, local_z)
    raw_pitch = -math.atan2(d[1], horiz)

    clamped_yaw = max(-max_head_yaw, min(max_head_yaw, raw_yaw))
    clamped_pitch = max(-max_head_pitch, min(max_head_pitch, raw_pitch))
    return {
        "neck_yaw": round(clamped_yaw * 0.18, 4),
        "neck_pitch": round(clamped_pitch * 0.18, 4),
        "head_yaw": round(clamped_yaw * 0.52, 4),
        "head_pitch": round(clamped_pitch * 0.52, 4),
        "eye_x": round(max(-1.0, min(1.0, raw_yaw * 0.65)), 4),
        "eye_y": round(max(-1.0, min(1.0, -raw_pitch * 0.75)), 4),
    }


def solve_foot_placement(
    ankle_world: np.ndarray | list[float],
    ground_fn: Callable[[float, float], float],
    *,
    ankle_height: float = 0.14,
) -> dict[str, Any]:
    """Snap foot onto ground heightfield and compute sole pitch/roll without penetration."""
    ax, ay, az = [float(v) for v in ankle_world]
    h0 = float(ground_fn(ax, az))
    hf = float(ground_fn(ax, az + 0.10))
    hb = float(ground_fn(ax, az - 0.10))
    hr = float(ground_fn(ax + 0.08, az))
    hl = float(ground_fn(ax - 0.08, az))
    snapped_y = max(ay, h0 + ankle_height)
    pitch = -math.atan2(hf - hb, 0.20)
    roll = math.atan2(hr - hl, 0.16)
    return {
        "ankle": [round(ax, 4), round(snapped_y, 4), round(az, 4)],
        "ground_y": round(h0, 4),
        "pitch": round(pitch, 4),
        "roll": round(roll, 4),
        "planted": abs(snapped_y - (h0 + ankle_height)) < 0.02,
    }


class UniversalSkeleton:
    """Hierarchical 26-bone rig supporting FK, IK, constraints, attachments, retargeting & debug draw."""

    def __init__(self, bones: tuple[BoneDef, ...] = UNIVERSAL_BONES, *, height_scale: float = 1.0, arm_scale: float = 1.0, leg_scale: float = 1.0, shoulder_scale: float = 1.0) -> None:
        self.bones: dict[str, BoneDef] = {b.name: b for b in bones}
        self.order: list[str] = [b.name for b in bones]
        self.height_scale = float(height_scale)
        self.arm_scale = float(arm_scale)
        self.leg_scale = float(leg_scale)
        self.shoulder_scale = float(shoulder_scale)
        self.attachments: dict[str, AttachmentPoint] = {
            "r_hand_grip": AttachmentPoint("r_hand_grip", "r_hand", (0.0, -0.06, 0.06)),
            "l_hand_grip": AttachmentPoint("l_hand_grip", "l_hand", (0.0, -0.06, 0.06)),
            "head_top": AttachmentPoint("head_top", "head", (0.0, 0.34, 0.0)),
            "chest_front": AttachmentPoint("chest_front", "chest", (0.0, 0.05, 0.22)),
            "back_pack": AttachmentPoint("back_pack", "chest", (0.0, 0.05, -0.24)),
        }

    def scaled_offset(self, bone: BoneDef) -> np.ndarray:
        ox, oy, oz = bone.offset
        if bone.name in ("l_shoulder", "r_shoulder"):
            ox *= self.shoulder_scale
        if any(tok in bone.name for tok in ("upper_arm", "forearm", "hand", "fingers")):
            oy *= self.arm_scale
        if any(tok in bone.name for tok in ("thigh", "shin", "ankle", "foot")):
            oy *= self.leg_scale
        return np.array([ox, oy, oz], dtype=float) * self.height_scale

    def validate_hierarchy(self) -> dict[str, Any]:
        errors: list[str] = []
        visited: set[str] = set()
        for name in self.order:
            b = self.bones[name]
            if b.parent is not None and b.parent not in self.bones:
                errors.append(f"Bone '{name}' references missing parent '{b.parent}'.")
            if b.parent is not None and b.parent not in visited:
                errors.append(f"Bone '{name}' appears before parent '{b.parent}' (cycle or bad order).")
            visited.add(name)
        return {"valid": len(errors) == 0, "bone_count": len(self.bones), "errors": errors}

    def evaluate_fk(
        self,
        rotations_euler: dict[str, tuple[float, float, float]] | None = None,
        *,
        root_pos: tuple[float, float, float] | np.ndarray = (0.0, 0.0, 0.0),
        root_yaw: float = 0.0,
        clamp_constraints: bool = True,
    ) -> dict[str, np.ndarray]:
        """Compute world 4x4 bone matrices via Forward Kinematics with anatomical joint clamping."""
        rots = rotations_euler or {}
        world: dict[str, np.ndarray] = {}
        root_m = np.eye(4, dtype="f4")
        root_m[:3, :3] = Rotation.from_euler("y", float(root_yaw)).as_matrix()
        root_m[:3, 3] = np.asarray(root_pos, dtype="f4")

        for name in self.order:
            b = self.bones[name]
            local = np.eye(4, dtype="f4")
            local[:3, 3] = self.scaled_offset(b).astype("f4")
            if name in rots:
                ang = b.constraint.clamp_euler(rots[name]) if clamp_constraints else rots[name]
                local[:3, :3] = Rotation.from_euler("xyz", ang).as_matrix().astype("f4")
            parent_m = world[b.parent] if b.parent is not None else root_m
            world[name] = parent_m @ local
        return world

    def bone_length(self, child_name: str) -> float:
        return float(np.linalg.norm(self.scaled_offset(self.bones[child_name])))

    def retarget_targets(self, other: "UniversalSkeleton", targets: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
        """Retarget world/actor-space limb targets from another skeleton proportion to this skeleton."""
        ratio = self.height_scale / max(1e-5, other.height_scale)
        return {k: np.asarray(v, dtype=float) * ratio for k, v in targets.items()}

    def inspect(self) -> dict[str, Any]:
        return {
            "bone_count": len(self.bones),
            "bones": [
                {
                    "name": b.name,
                    "parent": b.parent,
                    "offset": [round(float(x), 4) for x in self.scaled_offset(b)],
                    "constraint_min": list(b.constraint.min_angles),
                    "constraint_max": list(b.constraint.max_angles),
                }
                for b in (self.bones[n] for n in self.order)
            ],
            "attachments": sorted(self.attachments.keys()),
            "hierarchy_valid": self.validate_hierarchy()["valid"],
        }


def build_skeleton_debug_objects(world_bones: dict[str, np.ndarray], skeleton: UniversalSkeleton | None = None) -> list[dict[str, Any]]:
    """Produce 3D draw records (joint spheres + bone cylinders) for skeleton debug visualization."""
    skel = skeleton or UniversalSkeleton()
    objs: list[dict[str, Any]] = []
    for name in skel.order:
        if name not in world_bones:
            continue
        m = world_bones[name]
        pos = m[:3, 3]
        # Joint sphere
        jm = np.eye(4, dtype="f4")
        jm[:3, 3] = pos
        jm[:3, :3] *= 0.055
        col = (0.18, 0.95, 0.82) if name.startswith("r_") else ((0.95, 0.45, 0.25) if name.startswith("l_") else (0.98, 0.90, 0.24))
        objs.append({"mesh": "sphere", "model": jm, "color": col, "roughness": 0.35, "metallic": 0.0, "emission": 0.8, "no_shadow": True})

        parent = skel.bones[name].parent
        if parent and parent in world_bones:
            p0 = world_bones[parent][:3, 3]
            vec = pos - p0
            length = float(np.linalg.norm(vec))
            if length > 1e-4:
                mid = (p0 + pos) * 0.5
                y = vec / length
                ref = np.array([1.0, 0.0, 0.0], dtype="f4") if abs(y[0]) < 0.9 else np.array([0.0, 0.0, 1.0], dtype="f4")
                z = np.cross(ref, y)
                z /= max(1e-6, float(np.linalg.norm(z)))
                x = np.cross(y, z)
                bm = np.eye(4, dtype="f4")
                bm[:3, 0] = x * 0.025
                bm[:3, 1] = y * length
                bm[:3, 2] = z * 0.025
                bm[:3, 3] = mid
                objs.append({"mesh": "cyl", "model": bm, "color": col, "roughness": 0.4, "metallic": 0.0, "emission": 0.5, "no_shadow": True})
    return objs
