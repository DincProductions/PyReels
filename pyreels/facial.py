"""Facial Animation Engine — 21 independent channels, multi-expression layering, blendshapes, posture coupling & procedural renderer."""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields
from math import pi, sin
from typing import Any

import numpy as np
from PIL import Image, ImageDraw


@dataclass
class FacialState:
    blink: float = 0.0
    wink_left: float = 0.0
    wink_right: float = 0.0
    squint: float = 0.0
    eye_wide: float = 0.0
    brow_raise: float = 0.0
    brow_furrow: float = 0.0
    smile: float = 0.0
    smirk_asym: float = 0.0
    sadness: float = 0.0
    fear: float = 0.0
    anger: float = 0.0
    surprise: float = 0.0
    crying: float = 0.0
    jaw_open: float = 0.0
    lip_round: float = 0.0
    lip_pucker: float = 0.0
    lip_funnel: float = 0.0
    cheek_puff: float = 0.0
    gaze_x: float = 0.0
    gaze_y: float = 0.0

    def clamped(self) -> "FacialState":
        d = asdict(self)
        for k, v in d.items():
            if k in ("gaze_x", "gaze_y", "smirk_asym"):
                d[k] = float(max(-1.0, min(1.0, v)))
            else:
                d[k] = float(max(0.0, min(1.0, v)))
        return FacialState(**d)

    def mix(self, other: "FacialState", u: float) -> "FacialState":
        u = float(max(0.0, min(1.0, u)))
        return FacialState(
            **{
                f.name: getattr(self, f.name) * (1.0 - u) + getattr(other, f.name) * u
                for f in fields(self)
            }
        ).clamped()

    def to_morph_targets(self) -> dict[str, float]:
        """Map facial channels to standard glTF / ARKit morph target weights + viseme channels."""
        return {
            "eyeBlinkLeft": max(self.blink, self.wink_left),
            "eyeBlinkRight": max(self.blink, self.wink_right),
            "eyeSquintLeft": self.squint,
            "eyeSquintRight": self.squint,
            "eyeWideLeft": self.eye_wide,
            "eyeWideRight": self.eye_wide,
            "browInnerUp": max(self.brow_raise, self.sadness * 0.8, self.fear * 0.9),
            "browDownLeft": max(self.brow_furrow, self.anger * 0.9),
            "browDownRight": max(self.brow_furrow, self.anger * 0.9),
            "mouthSmileLeft": max(0.0, self.smile + max(0.0, -self.smirk_asym) * 0.6),
            "mouthSmileRight": max(0.0, self.smile + max(0.0, self.smirk_asym) * 0.6),
            "mouthFrownLeft": max(self.sadness, self.crying * 0.9),
            "mouthFrownRight": max(self.sadness, self.crying * 0.9),
            "jawOpen": self.jaw_open,
            "mouthPucker": self.lip_pucker,
            "mouthFunnel": max(self.lip_funnel, self.lip_round * 0.85),
            "cheekPuff": self.cheek_puff,
            "AA": min(1.0, self.jaw_open * (1.0 - 0.5 * self.lip_round)),
            "OH": min(1.0, self.lip_round * 0.9 + self.lip_funnel * 0.5),
            "EE": min(1.0, self.smile * 0.65 + self.jaw_open * 0.35),
            "SS": min(1.0, self.squint * 0.25 + (1.0 - self.jaw_open) * self.smile * 0.5),
        }


EMOTION_PRESETS: dict[str, dict[str, float]] = {
    "neutral": {},
    "happy": {"smile": 0.92, "brow_raise": 0.20, "jaw_open": 0.18, "cheek_puff": 0.15},
    "smirk": {"smile": 0.52, "smirk_asym": 0.78, "squint": 0.15},
    "sad": {"sadness": 0.88, "brow_raise": 0.42, "squint": 0.15},
    "worried": {"sadness": 0.60, "fear": 0.32, "brow_raise": 0.45},
    "fear": {"fear": 0.92, "eye_wide": 0.88, "brow_raise": 0.82, "jaw_open": 0.42, "lip_funnel": 0.35},
    "terrified": {"fear": 1.0, "eye_wide": 1.0, "brow_raise": 0.95, "jaw_open": 0.72, "lip_funnel": 0.55},
    "anger": {"anger": 0.95, "brow_furrow": 0.92, "squint": 0.45, "jaw_open": 0.24},
    "angry": {"anger": 0.95, "brow_furrow": 0.92, "squint": 0.45, "jaw_open": 0.24},
    "surprise": {"surprise": 0.95, "eye_wide": 0.92, "brow_raise": 0.90, "jaw_open": 0.62, "lip_round": 0.65},
    "shock": {"surprise": 1.0, "fear": 0.45, "eye_wide": 1.0, "brow_raise": 0.95, "jaw_open": 0.72, "lip_round": 0.75},
    "crying": {"crying": 0.95, "sadness": 0.90, "squint": 0.55, "brow_raise": 0.65, "jaw_open": 0.35},
    "focus": {"brow_furrow": 0.55, "squint": 0.28},
    "tired": {"squint": 0.52, "sadness": 0.22, "jaw_open": 0.12},
    "exert": {"brow_furrow": 0.68, "squint": 0.48, "jaw_open": 0.34, "cheek_puff": 0.22},
    "confused": {"brow_raise": 0.42, "brow_furrow": 0.38, "smirk_asym": -0.35},
    "suspicious": {"squint": 0.62, "brow_furrow": 0.55, "smirk_asym": 0.25},
    "embarrassed": {"smile": 0.35, "sadness": 0.28, "cheek_puff": 0.30, "gaze_y": -0.35},
}


def compose_facial_state(
    expressions: dict[str, float] | list[tuple[str, float]] | None = None,
    *,
    blink: float = 0.0,
    wink_left: float = 0.0,
    wink_right: float = 0.0,
    gaze: tuple[float, float] = (0.0, 0.0),
    lip_channels: dict[str, float] | None = None,
    overrides: dict[str, float] | None = None,
) -> FacialState:
    """Blend multiple simultaneous emotions (each with 0..1 intensity), blink/wink, gaze, and lip sync."""
    acc: dict[str, float] = {f.name: 0.0 for f in fields(FacialState)}
    pairs = expressions.items() if isinstance(expressions, dict) else (expressions or [])
    for emo, intensity in pairs:
        w = max(0.0, min(1.0, float(intensity)))
        preset = EMOTION_PRESETS.get(str(emo).lower(), {})
        for k, v in preset.items():
            acc[k] = min(1.0, acc[k] + v * w) if k != "smirk_asym" else max(-1.0, min(1.0, acc[k] + v * w))

    # Overlay speech/viseme mouth shapes without erasing emotions
    if lip_channels:
        for k in ("jaw_open", "lip_round", "lip_pucker", "lip_funnel"):
            if k in lip_channels:
                acc[k] = max(acc[k] * 0.35, float(lip_channels[k]))
        if "smile" in lip_channels:
            acc["smile"] = min(1.0, max(acc["smile"], float(lip_channels["smile"]) * 0.55))

    acc["blink"] = max(acc["blink"], float(blink))
    acc["wink_left"] = max(acc["wink_left"], float(wink_left))
    acc["wink_right"] = max(acc["wink_right"], float(wink_right))
    acc["gaze_x"] = float(gaze[0])
    acc["gaze_y"] = float(gaze[1])

    if overrides:
        for k, v in overrides.items():
            if k in acc:
                acc[k] = float(v)

    return FacialState(**acc).clamped()


def sample_facial_track(keyframes: list[tuple[float, FacialState]], t: float) -> FacialState:
    """Smooth natural cubic interpolation between timestamped FacialState keyframes."""
    if not keyframes:
        return FacialState()
    ordered = sorted(keyframes, key=lambda x: x[0])
    if t <= ordered[0][0]:
        return ordered[0][1]
    if t >= ordered[-1][0]:
        return ordered[-1][1]
    for (t0, f0), (t1, f1) in zip(ordered, ordered[1:]):
        if t <= t1:
            u = (t - t0) / max(1e-6, t1 - t0)
            u = u * u * (3.0 - 2.0 * u)
            return f0.mix(f1, u)
    return ordered[-1][1]


def emotion_body_modifiers(state: FacialState) -> dict[str, float]:
    """Derive subtle additive body posture modifiers from active emotional state."""
    return {
        "spine_pitch": round(0.18 * state.sadness + 0.14 * state.crying - 0.12 * state.fear - 0.08 * state.surprise + 0.10 * state.anger, 4),
        "head_pitch": round(0.22 * state.sadness + 0.18 * state.crying - 0.14 * state.surprise + 0.08 * state.anger, 4),
        "head_roll": round(0.12 * state.sadness - 0.08 * state.smirk_asym, 4),
        "shoulder_lift": round(0.06 * state.fear + 0.05 * state.anger - 0.04 * state.sadness, 4),
        "breath_rate": round(1.0 + 0.85 * state.fear + 0.55 * state.anger + 0.45 * state.crying, 3),
    }


def to_legacy_face(state: FacialState):
    """Bridge FacialState to backend Face dataclass for seamless backward-compatible rendering."""
    from .backends import get_backend

    Face, _ = get_backend("town").get_face_helpers()

    wide = max(0.35, min(1.35, 1.0 + 0.32 * state.eye_wide - 0.42 * state.squint))
    brow = max(-0.6, min(0.85, 0.72 * state.brow_raise - 0.52 * state.brow_furrow))
    tilt = max(-1.0, min(1.0, 0.95 * state.anger + 0.7 * state.brow_furrow - 0.85 * state.sadness - 0.45 * state.fear))
    smile = max(-0.8, min(1.0, state.smile - 0.75 * state.sadness - 0.55 * state.anger - 0.35 * state.fear))
    roundness = min(1.0, max(state.lip_round, state.lip_pucker * 0.9, state.lip_funnel * 0.85))
    return Face(
        wide=float(wide),
        brow=float(brow),
        tilt=float(tilt),
        smile=float(smile),
        jaw=float(state.jaw_open),
        roundness=float(roundness),
        asym=float(state.smirk_asym),
        x=float(state.gaze_x),
        y=float(state.gaze_y),
        blink=float(max(state.blink, 0.5 * (state.wink_left + state.wink_right))),
    )


def paint_face_v2(
    state: FacialState,
    *,
    anatomy: dict[str, Any] | None = None,
    skin: tuple[int, int, int] = (249, 194, 147),
    iris: tuple[int, int, int] = (131, 65, 24),
    freckles: bool = False,
) -> Image.Image:
    """Enhanced 768x768 procedural face renderer supporting independent wink, crying tears, nose, cheek puff & brow styles."""
    from .backends import get_backend

    _, face_base = get_backend("town").get_face_helpers()

    anat = anatomy or {}
    eye_size = float(anat.get("eye_size", 1.0))
    eye_spacing = float(anat.get("eye_spacing", 1.0))
    brow_shape = str(anat.get("brow_shape", "arched"))
    nose_size = float(anat.get("nose_size", 1.0))
    mouth_width_scale = float(anat.get("mouth_width", 1.0))

    im = face_base(skin).copy()
    d = ImageDraw.Draw(im)
    ink = (38, 19, 23)

    def oval(x, y, a, b, col, ctx=d):
        ctx.ellipse((x - a, y - b, x + a, y + b), fill=col)

    # Subtle cheek blush/puff when smiling or cheek_puff active
    if state.cheek_puff > 0.05 or state.smile > 0.3:
        blush_col = (min(255, skin[0] + 12), max(0, skin[1] - 28), max(0, skin[2] - 24))
        rad = int(34 + 22 * state.cheek_puff)
        for s in (-1, 1):
            oval(384 + s * 195, 505, rad, int(rad * 0.65), blush_col)

    # Eyes (independent left/right blink & wink!)
    for s, wink in ((-1, state.wink_left), (1, state.wink_right)):
        x = 384 + int(s * 139 * eye_spacing)
        eye_closed = max(state.blink, wink)
        wide = max(0.35, min(1.38, (1.0 + 0.32 * state.eye_wide - 0.42 * state.squint) * eye_size))
        cy = 405 + 15 * (1.0 - wide) + 16 * eye_closed
        h = max(0.0, 65.0 * wide * (1.0 - eye_closed))
        if freckles:
            for dx, dy, r in ((37, 92, 4), (59, 86, 3), (50, 105, 3)):
                oval(x + s * dx, cy + dy - 16 * eye_closed, r, r, (193, 115, 75))
        if h > 3.0:
            w = int(76 * eye_size)
            mask = Image.new("L", (180, 200))
            md = ImageDraw.Draw(mask)
            oval(90, 100, w, h, 255, md)
            eye = Image.new("RGB", mask.size, (255, 249, 234))
            ed = ImageDraw.Draw(eye)
            ix = 90 + state.gaze_x * 28 - s * 5
            iy = 100 + state.gaze_y * 24 - 10 * eye_closed
            oval(ix, iy, int(52 * eye_size), int(60 * eye_size), (40, 20, 23), ed)
            oval(ix, iy, int(45 * eye_size), int(53 * eye_size), iris, ed)
            oval(ix, iy - 4, int(33 * eye_size), int(42 * eye_size), (22, 14, 25), ed)
            oval(ix - 16, iy - 24, 14, 14, (255, 255, 255), ed)
            oval(x, cy - 3, w + 5, h + 8, ink)
            im.paste(eye, (int(x - 90), int(cy - 100)), mask)
        else:
            d.line([(x + j, cy + 9 * (1 - (j / 76) ** 2)) for j in range(-76, 77)], ink, width=12)

        # Crying tear drops
        if state.crying > 0.2:
            tear_col = (135, 215, 252)
            ty = int(cy + h + 22 + 18 * state.crying)
            oval(x - s * 28, ty, int(10 * state.crying), int(18 * state.crying), tear_col)

        # Eyebrows with configurable shape
        thick = {"thin": 0.68, "flat": 0.95, "arched": 1.0, "thick": 1.38}.get(brow_shape, 1.0)
        arch_amp = 4.0 if brow_shape == "flat" else 18.0
        brow_h = 0.72 * state.brow_raise - 0.52 * state.brow_furrow
        tilt = 0.95 * state.anger + 0.65 * state.brow_furrow - 0.85 * state.sadness - 0.45 * state.fear
        edge, back = [], []
        for i in range(25):
            u = i / 24.0
            bx = x + s * (168 * u - 84)
            by = 299 - 40 * brow_h + tilt * (0.5 - u) * 62 - arch_amp * sin(pi * u) - s * 16 * state.smirk_asym
            r = (0.85 + 0.25 * sin(pi * u) - 0.70 * u ** 4) * 15 * thick
            edge.append((bx, by - r))
            back.append((bx, by + r))
        d.polygon(edge + back[::-1], (62, 28, 20))

    # Subtle stylized nose bridge + shadow
    if nose_size > 0.5:
        n_col = (max(0, skin[0] - 28), max(0, skin[1] - 24), max(0, skin[2] - 20))
        nw = int(16 * nose_size)
        nh = int(10 * nose_size)
        oval(384, 488, nw, nh, n_col)

    # Mouth (jaw_open, smile/frown, lip_round, lip_pucker, smirk_asym)
    smile_net = state.smile - 0.75 * state.sadness - 0.55 * state.anger - 0.35 * state.fear
    roundness = min(1.0, max(state.lip_round, state.lip_pucker * 0.95, state.lip_funnel * 0.85))
    mw = (76 + 26 * max(0.0, smile_net)) * (1.0 - 0.52 * roundness) * mouth_width_scale
    jaw = 68.0 * state.jaw_open
    top, bottom = [], []
    for j in range(-40, 41):
        u = j / 40.0
        mx = 384 + u * mw
        my = 567 - (u * u - 0.36) * 36 * smile_net - 15 * state.smirk_asym * u - 0.28 * jaw
        top.append((mx, my - 0.22 * jaw * (1 - u * u)))
        bottom.append((mx, my + jaw * max(0.0, 1 - u * u) ** 0.65))
    outline = top + bottom[::-1]
    if jaw > 6:
        d.polygon(outline, (69, 22, 37))
        for i in range(80):
            mx, my = top[i]
            low = bottom[i][1]
            if roundness < 0.54:
                d.line((mx, my, mx, min(low, my + min(16, jaw * 0.48))), fill=(255, 248, 224), width=4)
    d.line(outline + [outline[0]], fill=ink, width=8, joint="curve")
    return im
