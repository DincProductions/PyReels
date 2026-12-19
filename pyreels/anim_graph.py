"""Animation Engine 2.0 — Layered Animation Graph, Additive Blending, 1D/2D Blend Trees, State Machines, Masks, Events & Easing."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable

import numpy as np


def ease(u: float, mode: str = "ease_in_out") -> float:
    u = float(max(0.0, min(1.0, u)))
    if mode == "linear":
        return u
    if mode == "ease_in":
        return u * u * u
    if mode == "ease_out":
        return 1.0 - (1.0 - u) ** 3
    if mode == "ease_in_out" or mode == "cubic":
        return u * u * (3.0 - 2.0 * u)
    if mode == "bounce":
        if u < 1.0 / 2.75:
            return 7.5625 * u * u
        if u < 2.0 / 2.75:
            u -= 1.5 / 2.75
            return 7.5625 * u * u + 0.75
        if u < 2.5 / 2.75:
            u -= 2.25 / 2.75
            return 7.5625 * u * u + 0.9375
        u -= 2.625 / 2.75
        return 7.5625 * u * u + 0.984375
    return u


MASK_PREDICATES: dict[str, Callable[[str], bool]] = {
    "full_body": lambda k: True,
    "body": lambda k: True,
    "upper_body": lambda k: not (k.startswith(("hip_", "pelvis_")) or k.endswith(("_foot", "_pitch", "_knee", "_ankle", "_hip_x", "_hip_z")) and k[1:2] == "_"),
    "lower_body": lambda k: k.startswith(("hip_", "pelvis_")) or (k.endswith(("_foot", "_pitch", "_knee", "_ankle", "_hip_x", "_hip_z")) and k[1:2] == "_"),
    "left_arm": lambda k: k.startswith("l_") and any(x in k for x in ("sh_", "elbow", "wrist", "goal", "pole", "curl", "tool", "twist", "lift")),
    "right_arm": lambda k: k.startswith("r_") and any(x in k for x in ("sh_", "elbow", "wrist", "goal", "pole", "curl", "tool", "twist", "lift")),
    "head": lambda k: k.startswith("head_"),
    "face": lambda k: k.startswith(("jaw", "eye", "blink", "smile", "brow")),
}


def mix_poses(base: dict[str, Any], overlay: dict[str, Any], weight: float, *, mask: str = "full_body", additive: bool = False) -> dict[str, Any]:
    """Blend or additively layer two pose dictionaries under an AnimationMask."""
    w = float(max(0.0, min(1.0, weight)))
    if w <= 1e-6:
        return dict(base)
    pred = MASK_PREDICATES.get(mask, MASK_PREDICATES["full_body"])
    out = dict(base)
    for k, v in overlay.items():
        if not pred(k):
            continue
        if isinstance(v, bool):
            if not additive and w >= 0.5:
                out[k] = v
            continue
        if isinstance(v, (list, tuple, np.ndarray)):
            bv = np.asarray(out.get(k, [0.0] * len(v)), dtype=float)
            ov = np.asarray(v, dtype=float)
            out[k] = (bv + ov * w).tolist() if additive else (bv * (1.0 - w) + ov * w).tolist()
        elif isinstance(v, (int, float)):
            bv = float(out.get(k, 0.0))
            out[k] = bv + float(v) * w if additive else bv * (1.0 - w) + float(v) * w
    return out


@dataclass
class AnimationEvent:
    time: float
    name: str
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class AnimationLayer:
    name: str
    evaluator: Callable[[float, float], dict[str, Any]]
    weight: float = 1.0
    mask: str = "full_body"
    additive: bool = False
    start: float = 0.0
    end: float = 1e9
    fade: float = 0.15


class BlendTree1D:
    """1D parameter blend tree (e.g. speed: 0=idle -> 1=walk -> 2=run -> 3=sprint)."""

    def __init__(self, points: list[tuple[float, Callable[[float, float], dict[str, Any]]]]) -> None:
        self.points = sorted(points, key=lambda x: x[0])

    def evaluate(self, param: float, t: float, duration: float) -> dict[str, Any]:
        if not self.points:
            return {}
        if param <= self.points[0][0]:
            return self.points[0][1](t, duration)
        for (a, fa), (b, fb) in zip(self.points, self.points[1:]):
            if param <= b:
                u = (param - a) / max(1e-6, b - a)
                return mix_poses(fa(t, duration), fb(t, duration), u)
        return self.points[-1][1](t, duration)


class BlendTree2D:
    """2D inverse-distance weighted blend tree (e.g. speed x turn_angle)."""

    def __init__(self, points: list[tuple[float, float, Callable[[float, float], dict[str, Any]]]]) -> None:
        self.points = list(points)

    def evaluate(self, x: float, y: float, t: float, duration: float) -> dict[str, Any]:
        if not self.points:
            return {}
        dists = [math.hypot(x - px, y - py) for px, py, _ in self.points]
        for i, d in enumerate(dists):
            if d < 1e-5:
                return self.points[i][2](t, duration)
        inv = [1.0 / (d * d) for d in dists]
        tot = sum(inv)
        weights = [w / tot for w in inv]
        acc: dict[str, Any] = {}
        accum_w = 0.0
        for (_, _, fn), w in zip(self.points, weights):
            pose = fn(t, duration)
            if accum_w == 0.0:
                acc = dict(pose)
            else:
                acc = mix_poses(acc, pose, w / (accum_w + w))
            accum_w += w
        return acc


class AnimationGraph:
    """Multi-layer animation graph supporting override layers, additive layers, masks, and events."""

    def __init__(self) -> None:
        self.layers: list[AnimationLayer] = []
        self.events: list[AnimationEvent] = []

    def add_layer(self, layer: AnimationLayer) -> None:
        self.layers.append(layer)

    def add_event(self, time: float, name: str, payload: dict[str, Any] | None = None) -> None:
        self.events.append(AnimationEvent(float(time), name, payload or {}))

    def fired_events(self, t_prev: float, t_now: float) -> list[AnimationEvent]:
        return [ev for ev in self.events if t_prev < ev.time <= t_now]

    def evaluate(self, t: float, duration: float) -> dict[str, Any]:
        pose: dict[str, Any] = {}
        for layer in self.layers:
            if not (layer.start <= t <= layer.end):
                continue
            w = layer.weight
            if layer.fade > 0 and layer.end < 1e8:
                fi = ease((t - layer.start) / layer.fade, "ease_in_out")
                fo = ease((layer.end - t) / layer.fade, "ease_in_out")
                w *= min(fi, fo)
            if w <= 1e-6:
                continue
            lp = layer.evaluator(t - layer.start, min(duration, layer.end - layer.start))
            pose = mix_poses(pose, lp, w, mask=layer.mask, additive=layer.additive)
        return pose
