"""Procedural Acting System — Deterministic seeded micro-behaviors, blinks, breathing, gaze, gestures, reflexes & personality."""
from __future__ import annotations

from dataclasses import dataclass
from math import cos, exp, pi, sin
from typing import Any

import numpy as np

from .facial import FacialState, compose_facial_state, emotion_body_modifiers
from .rig import solve_look_at

PERSONALITY_PROFILES: dict[str, dict[str, float]] = {
    "calm":      {"blink_rate": 0.28, "head_amp": 0.65, "gesture_amp": 0.65, "shift_amp": 0.55, "saccade_rate": 0.45},
    "energetic": {"blink_rate": 0.36, "head_amp": 1.25, "gesture_amp": 1.35, "shift_amp": 1.15, "saccade_rate": 0.90},
    "nervous":   {"blink_rate": 0.58, "head_amp": 1.35, "gesture_amp": 1.10, "shift_amp": 1.30, "saccade_rate": 1.45},
    "confident": {"blink_rate": 0.24, "head_amp": 0.85, "gesture_amp": 1.05, "shift_amp": 0.70, "saccade_rate": 0.55},
    "tired":     {"blink_rate": 0.18, "head_amp": 0.45, "gesture_amp": 0.35, "shift_amp": 0.40, "saccade_rate": 0.30},
}


@dataclass
class ProceduralActor:
    """Deterministic micro-acting engine. Same seed + inputs always produce identical output."""

    seed: int = 42
    personality: str = "calm"
    fatigue: float = 0.0  # 0.0 = fresh, 1.0 = exhausted

    def __post_init__(self) -> None:
        rng = np.random.default_rng(int(self.seed))
        # Incommensurate phases & frequencies prevent mechanical looping
        self._phases = rng.uniform(0.0, 2.0 * pi, size=12)
        self._freqs = np.array([0.41, 0.67, 1.13, 1.79, 0.29, 0.53, 0.89, 1.43, 0.23, 0.37, 0.71, 1.27])
        # Pre-generate deterministic irregular blink timestamps up to 180s
        prof = PERSONALITY_PROFILES.get(self.personality, PERSONALITY_PROFILES["calm"])
        mean_gap = 1.0 / max(0.12, prof["blink_rate"])
        blinks: list[float] = []
        cursor = float(rng.uniform(0.6, 1.8))
        while cursor < 180.0:
            blinks.append(cursor)
            if rng.random() < 0.14:  # occasional natural double-blink
                blinks.append(cursor + 0.24)
            cursor += float(rng.uniform(mean_gap * 0.55, mean_gap * 1.45))
        self._blinks = blinks

    def _wave(self, t: float, idx: int) -> float:
        p = self._phases[idx]
        f = self._freqs[idx]
        return 0.62 * sin(t * f + p) + 0.38 * cos(t * f * 1.61803 + p * 0.7)

    def blink_at(self, t: float) -> float:
        """Natural asymmetric blink envelope (fast close 60ms, slower open 115ms)."""
        best = 0.0
        for bt in self._blinks:
            dt = t - bt
            if -0.065 <= dt <= 0.13:
                if dt < 0.0:
                    val = 1.0 - abs(dt) / 0.065
                elif dt < 0.02:
                    val = 1.0
                else:
                    val = max(0.0, 1.0 - (dt - 0.02) / 0.11)
                best = max(best, val * val * (3.0 - 2.0 * val))
        return round(best, 4)

    def evaluate(
        self,
        t: float,
        *,
        speaking: bool = False,
        speech_intensity: float = 0.0,
        listening: bool = False,
        emotion: str = "neutral",
        emotion_intensity: float = 0.6,
        head_pos: tuple[float, float, float] = (0.0, 2.0, 0.0),
        actor_yaw: float = 0.0,
        look_target: tuple[float, float, float] | None = None,
        reflex_events: list[tuple[float, float]] | None = None,
        lip_channels: dict[str, float] | None = None,
    ) -> dict[str, Any]:
        """Compute deterministic micro-acting pose additives + facial state at time t."""
        prof = PERSONALITY_PROFILES.get(self.personality, PERSONALITY_PROFILES["calm"])
        fat = float(max(0.0, min(1.0, self.fatigue)))
        vigour = 1.0 - 0.55 * fat

        # 1. Natural blinking + breathing
        blink = self.blink_at(t)
        breath = (0.45 + 0.45 * sin(t * (1.85 + 0.6 * fat) + self._phases[0])) * (1.0 + 0.4 * fat)

        # 2. Micro head motion, weight shifting, and fatigue slump
        head_yaw = 0.075 * prof["head_amp"] * vigour * self._wave(t, 1)
        head_pitch = 0.045 * prof["head_amp"] * vigour * self._wave(t, 2) + 0.14 * fat
        head_roll = 0.05 * prof["head_amp"] * vigour * self._wave(t, 3)
        hip_x = 0.028 * prof["shift_amp"] * self._wave(t, 4)
        spine_roll = 0.032 * prof["shift_amp"] * self._wave(t, 5)
        spine_pitch = 0.16 * fat

        # 3. Eye saccades + look-at target (e.g., looking at speaker)
        eye_x = 0.18 * prof["saccade_rate"] * self._wave(t, 6)
        eye_y = 0.10 * prof["saccade_rate"] * self._wave(t, 7)
        if look_target is not None:
            gaze = solve_look_at(head_pos, look_target, actor_yaw=actor_yaw)
            head_yaw += gaze["head_yaw"]
            head_pitch += gaze["head_pitch"]
            eye_x = float(max(-1.0, min(1.0, gaze["eye_x"] + 0.06 * self._wave(t, 6))))
            eye_y = float(max(-1.0, min(1.0, gaze["eye_y"] + 0.04 * self._wave(t, 7))))

        # 4. Speaking hand gestures & listening reaction nods
        pose_add: dict[str, Any] = {
            "breath": round(breath, 4),
            "hip_x": round(hip_x, 4),
            "spine_roll": round(spine_roll, 4),
            "spine_pitch": round(spine_pitch, 4),
            "head_yaw": round(head_yaw, 4),
            "head_pitch": round(head_pitch, 4),
            "head_roll": round(head_roll, 4),
        }
        if speaking and speech_intensity > 0.05:
            amp = prof["gesture_amp"] * vigour * float(speech_intensity)
            pose_add["r_elbow"] = round(0.32 * amp * (0.5 + 0.5 * self._wave(t, 8)), 4)
            pose_add["l_elbow"] = round(0.24 * amp * (0.5 + 0.5 * self._wave(t, 9)), 4)
            pose_add["r_wrist"] = round(0.22 * amp * self._wave(t, 10), 4)
            pose_add["head_pitch"] = round(pose_add["head_pitch"] + 0.06 * amp * self._wave(t, 11), 4)
        elif listening:
            # Periodic listener acknowledgment nods
            nod_env = max(0.0, self._wave(t * 0.7, 10)) ** 3
            pose_add["head_pitch"] = round(pose_add["head_pitch"] + 0.14 * nod_env, 4)

        # 5. Startle / sudden event reflexes (fast attack, exponential recovery)
        reflex_boost = 0.0
        for ev_t, ev_inten in (reflex_events or []):
            dt = t - float(ev_t)
            if 0.0 <= dt <= 1.2:
                env = min(1.0, dt / 0.08) * exp(-3.2 * dt) * float(ev_inten)
                reflex_boost = max(reflex_boost, env)
                pose_add["hip_y"] = round(pose_add.get("hip_y", 0.0) - 0.14 * env, 4)
                pose_add["spine_pitch"] = round(pose_add["spine_pitch"] - 0.18 * env, 4)
                pose_add["l_lift"] = round(pose_add.get("l_lift", 0.0) + 0.06 * env, 4)
                pose_add["r_lift"] = round(pose_add.get("r_lift", 0.0) + 0.06 * env, 4)

        # 6. Compose facial state & emotion posture coupling
        exprs = {emotion: float(emotion_intensity)}
        if reflex_boost > 0.15:
            exprs["surprise"] = min(1.0, reflex_boost)
        if fat > 0.45:
            exprs["tired"] = fat
        facial = compose_facial_state(exprs, blink=blink, gaze=(eye_x, eye_y), lip_channels=lip_channels)
        body_mods = emotion_body_modifiers(facial)
        pose_add["spine_pitch"] = round(pose_add["spine_pitch"] + body_mods["spine_pitch"], 4)
        pose_add["head_pitch"] = round(pose_add["head_pitch"] + body_mods["head_pitch"], 4)
        pose_add["head_roll"] = round(pose_add["head_roll"] + body_mods["head_roll"], 4)

        return {
            "pose_additive": pose_add,
            "facial": facial,
            "blink": blink,
            "gaze": [round(eye_x, 4), round(eye_y, 4)],
            "reflex": round(reflex_boost, 4),
        }
