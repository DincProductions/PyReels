"""Default 'town' backend wrapping pyreels.town.* behind a stable interface."""
from __future__ import annotations

from pathlib import Path
from typing import Any


class TownBackend:
    """Adapter bridging pyreels core modules to the bundled pyreels.town implementation."""

    name = "town"

    def create_engine(self, width: int, height: int):
        from pyreels.town.director import TownRenderer, old

        return old.setup_engine(width, height, TownRenderer)

    def load_project(self, engine, project_path: Path | str):
        from pyreels.town.timeline import Project

        return Project(engine, Path(project_path))

    def apply_overlays(self, rgb, t: float, proj, clean: bool):
        from pyreels.town.director import overlays

        return overlays(rgb, t, proj, clean)

    def get_action_metadata(self) -> tuple[set[str], dict[str, str], dict[str, str], dict[str, str]]:
        from pyreels.town.performance import ACTIONS, GEAR, GROUPS, MOOD

        return ACTIONS, GEAR, GROUPS, MOOD

    def get_costume_class(self):
        from pyreels.town.rig_v9 import Costume

        return Costume

    def get_default_stage_style(self) -> dict[str, Any]:
        from pyreels.town.sets_v9 import stage

        return dict(stage()[1])

    def get_mat4_ops(self):
        from pyreels.town.models3d import (
            mat4_rot_x,
            mat4_rot_y,
            mat4_rot_z,
            mat4_scale,
            mat4_translate,
        )

        return mat4_translate, mat4_rot_x, mat4_rot_y, mat4_rot_z, mat4_scale

    def get_motion_helpers(self):
        from pyreels.town.motion_v8 import ramp, travel
        from pyreels.town.timeline_v8 import pose_at as classic

        return ramp, travel, classic

    def get_pose_and_skeleton(self):
        from pyreels.town.layers import pose_at
        from pyreels.town.rig_v9 import skeleton

        return pose_at, skeleton

    def get_face_helpers(self):
        from pyreels.town.face_v8 import Face, base

        return Face, base
