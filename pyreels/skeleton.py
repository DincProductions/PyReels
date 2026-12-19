"""Generic skeleton format decoupled from Josh so motion tools and Studio work on any glTF rig."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

CANONICAL_ALIASES: dict[str, tuple[str, ...]] = {
    "Hips": ("hips", "pelvis", "root", "hip"),
    "Spine": ("spine", "spine1", "chest", "torso"),
    "Head": ("head", "skull", "neck"),
    "LeftArm": ("leftarm", "leftupperarm", "l_upperarm", "l_arm", "arm_l", "upperarm_l"),
    "LeftForeArm": ("leftforearm", "leftlowerarm", "l_forearm", "l_el", "forearm_l"),
    "LeftHand": ("lefthand", "l_hand", "hand_l", "wrist_l"),
    "RightArm": ("rightarm", "rightupperarm", "r_upperarm", "r_arm", "arm_r", "upperarm_r"),
    "RightForeArm": ("rightforearm", "rightlowerarm", "r_forearm", "r_el", "forearm_r"),
    "RightHand": ("righthand", "r_hand", "hand_r", "wrist_r"),
    "LeftUpLeg": ("leftupleg", "leftthigh", "l_thigh", "thigh_l"),
    "LeftLeg": ("leftleg", "leftshin", "l_shin", "shin_l", "calf_l"),
    "LeftFoot": ("leftfoot", "l_foot", "foot_l", "ankle_l"),
    "RightUpLeg": ("rightupleg", "rightthigh", "r_thigh", "thigh_r"),
    "RightLeg": ("rightleg", "rightshin", "r_shin", "shin_r", "calf_r"),
    "RightFoot": ("rightfoot", "r_foot", "foot_r", "ankle_r"),
}


def _norm_joint(name: str) -> str:
    return name.split(":")[-1].removeprefix("mixamorig").lower().replace("-", "").replace(" ", "")


@dataclass
class JointDef:
    index: int
    name: str
    parent: int | None
    canonical: str | None = None
    rest_translation: tuple[float, float, float] = (0.0, 0.0, 0.0)


@dataclass
class GenericSkeleton:
    """Engine-agnostic skeleton representation usable with any glTF 2.0 skin or custom JSON rig."""

    name: str
    joints: list[JointDef] = field(default_factory=list)

    @property
    def joint_names(self) -> list[str]:
        return [j.name for j in self.joints]

    def canonical_map(self) -> dict[str, str]:
        return {j.canonical: j.name for j in self.joints if j.canonical}

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "joint_count": len(self.joints),
            "canonical_map": self.canonical_map(),
            "joints": [
                {
                    "index": j.index,
                    "name": j.name,
                    "parent": j.parent,
                    "canonical": j.canonical,
                    "rest_translation": list(j.rest_translation),
                }
                for j in self.joints
            ],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "GenericSkeleton":
        joints = [
            JointDef(
                index=int(j["index"]),
                name=str(j["name"]),
                parent=j.get("parent"),
                canonical=j.get("canonical") or _guess_canonical(str(j["name"])),
                rest_translation=tuple(float(v) for v in j.get("rest_translation", (0.0, 0.0, 0.0))),
            )
            for j in data.get("joints", [])
        ]
        return cls(name=str(data.get("name", "custom_rig")), joints=joints)

    @classmethod
    def from_gltf(cls, path: Path | str, skin_index: int = 0) -> "GenericSkeleton":
        from .gltf import Asset

        asset = Asset(path)
        skins = asset.doc.get("skins", [])
        if skins:
            skin = skins[skin_index]
            joint_nodes = list(skin.get("joints", []))
            node_to_local = {nid: idx for idx, nid in enumerate(joint_nodes)}
            joints = []
            for local_idx, nid in enumerate(joint_nodes):
                node = asset.nodes[nid]
                jname = node.get("name") or f"node_{nid}"
                p_nid = asset.parent.get(nid)
                p_local = node_to_local.get(p_nid)
                t = tuple(float(v) for v in node.get("translation", (0.0, 0.0, 0.0)))
                joints.append(JointDef(local_idx, jname, p_local, _guess_canonical(jname), t))
            return cls(name=skin.get("name") or Path(path).stem, joints=joints)

        # Fallback: expose node hierarchy even if unskinned
        joints = []
        for idx, node in enumerate(asset.nodes):
            jname = node.get("name") or f"node_{idx}"
            t = tuple(float(v) for v in node.get("translation", (0.0, 0.0, 0.0)))
            joints.append(JointDef(idx, jname, asset.parent.get(idx), _guess_canonical(jname), t))
        return cls(name=Path(path).stem, joints=joints)

    def sample_world_positions(self, asset, t: float, clip: int = 0) -> dict[str, np.ndarray]:
        """Extract canonical joint 3D positions from a glTF Asset at time t for retargeting."""
        _, world = asset.pose(t, clip=clip)
        name_to_node = {
            (n.get("name") or f"node_{i}"): i for i, n in enumerate(asset.nodes)
        }
        out: dict[str, np.ndarray] = {}
        for j in self.joints:
            if j.name in name_to_node and name_to_node[j.name] in world:
                pos = world[name_to_node[j.name]][:3, 3]
                out[j.name] = pos
                if j.canonical:
                    out[j.canonical] = pos
        return out


def _guess_canonical(name: str) -> str | None:
    norm = _norm_joint(name)
    for canon, aliases in CANONICAL_ALIASES.items():
        if norm == canon.lower() or norm in aliases:
            return canon
    return None
