"""Animation Timeline & Event System — Stateless seekable events (attach/detach/transfer/emotion/camera/IK/time_scale)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .interaction import InteractionSystem, SceneProp


VALID_EVENT_TYPES = {
    "attach",
    "detach",
    "transfer_prop",
    "emotion_transition",
    "camera_target",
    "ik_target",
    "audio_cue",
    "time_scale",
}


@dataclass
class TimelineState:
    time_scale: float = 1.0
    emotions: dict[str, tuple[str, float]] = field(default_factory=dict)  # actor_id -> (emotion, intensity)
    camera_target_override: list[float] | None = None
    ik_targets: dict[str, dict[str, list[float]]] = field(default_factory=dict)  # actor_id -> {side: [x,y,z]}
    audio_cues_fired: list[dict[str, Any]] = field(default_factory=list)
    interactions: InteractionSystem = field(default_factory=InteractionSystem)


def evaluate_timeline_events(
    events: list[dict[str, Any]] | None,
    t: float,
    *,
    initial_props: list[dict[str, Any]] | None = None,
) -> TimelineState:
    """Statelessly replay ordered timeline events up to time t (100% seekable)."""
    state = TimelineState()
    for p in (initial_props or []):
        state.interactions.add_prop(
            SceneProp(
                id=str(p["id"]),
                mesh=str(p.get("mesh", "rbox")),
                pos=[float(x) for x in p.get("pos", [0.0, 0.5, 0.0])],
                size=[float(x) for x in p.get("size", [0.16, 0.22, 0.16])],
                color=[float(x) for x in p.get("color", [0.82, 0.26, 0.18])],
                roughness=float(p.get("roughness", 0.45)),
                metallic=float(p.get("metallic", 0.15)),
                emission=float(p.get("emission", 0.0)),
                attached_to=p.get("attached_to"),
                socket=str(p.get("socket", "r_hand")),
                grip_offset=[float(x) for x in p.get("grip_offset", [0.0, -0.05, 0.08])],
            )
        )

    ordered = sorted((events or []), key=lambda e: float(e.get("time", 0.0)))
    for ev in ordered:
        ev_t = float(ev.get("time", 0.0))
        if ev_t > t + 1e-9:
            break
        etype = str(ev.get("type", ""))
        if etype == "attach" and ev.get("prop") in state.interactions.props:
            state.interactions.attach(
                str(ev["prop"]),
                str(ev["actor"]),
                socket=str(ev.get("socket", "r_hand")),
                grip_offset=ev.get("grip_offset"),
            )
        elif etype == "detach" and ev.get("prop") in state.interactions.props:
            state.interactions.detach(str(ev["prop"]), world_pos=ev.get("pos"))
        elif etype == "transfer_prop" and ev.get("prop") in state.interactions.props:
            state.interactions.transfer(
                str(ev["prop"]),
                str(ev["from_actor"]),
                str(ev["to_actor"]),
                to_socket=str(ev.get("socket", "r_hand")),
            )
        elif etype == "emotion_transition":
            state.emotions[str(ev["actor"])] = (str(ev["emotion"]), float(ev.get("intensity", 0.8)))
        elif etype == "camera_target" and isinstance(ev.get("target"), list) and len(ev["target"]) == 3:
            state.camera_target_override = [float(x) for x in ev["target"]]
        elif etype == "ik_target":
            aid = str(ev["actor"])
            side = str(ev.get("side", "r"))
            state.ik_targets.setdefault(aid, {})[side] = [float(x) for x in ev["pos"]]
        elif etype == "audio_cue":
            state.audio_cues_fired.append({"time": ev_t, "cue": ev.get("cue", ""), "gain": float(ev.get("gain", 1.0))})
        elif etype == "time_scale":
            state.time_scale = max(0.1, min(4.0, float(ev.get("scale", 1.0))))
    return state
