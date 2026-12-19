"""Default 'town' backend wrapping projects.town.* behind a stable interface."""
from __future__ import annotations

from pathlib import Path
from typing import Any


class TownBackend:
    """Adapter bridging pyreels core modules to the bundled projects.town implementation."""

    name = "town"

    def create_engine(self, width: int, height: int):
        from projects.town.director import TownRenderer, old

        return old.setup_engine(width, height, TownRenderer)

    def load_project(self, engine, project_path: Path | str):
        from projects.town.timeline import Project

        return Project(engine, Path(project_path))

    def apply_overlays(self, rgb, t: float, proj, clean: bool):
        from projects.town.director import overlays

        return overlays(rgb, t, proj, clean)

    def get_action_metadata(self) -> tuple[set[str], dict[str, str], dict[str, str], dict[str, str]]:
        from projects.town.performance import ACTIONS, GEAR, GROUPS, MOOD

        return ACTIONS, GEAR, GROUPS, MOOD

    def get_costume_class(self):
        from projects.town.rig_v9 import Costume

        return Costume

    def get_default_stage_style(self) -> dict[str, Any]:
        from projects.town.sets_v9 import stage

        return dict(stage()[1])

    def get_mat4_ops(self):
        from projects.town.models3d import (
            mat4_rot_x,
            mat4_rot_y,
            mat4_rot_z,
            mat4_scale,
            mat4_translate,
        )

        return mat4_translate, mat4_rot_x, mat4_rot_y, mat4_rot_z, mat4_scale

    def get_motion_helpers(self):
        from projects.town.motion_v8 import ramp, travel
        from projects.town.timeline_v8 import pose_at as classic

        return ramp, travel, classic

    def get_pose_and_skeleton(self):
        from projects.town.layers import pose_at
        from projects.town.rig_v9 import skeleton

        return pose_at, skeleton

    def get_face_helpers(self):
        from projects.town.face_v8 import Face, base

        return Face, base
