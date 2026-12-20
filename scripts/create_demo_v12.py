"""Generate the PyReels v1.2 Cinematic Acceptance Demo (Abandoned Market, 32s) with local dialogue audio + lip sync cache."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pyreels.character import build_character, save_character
from pyreels.lipsync import generate_lipsync

DEMO_DIR = ROOT / "demos" / "abandoned_market_v12"
DEMO_DIR.mkdir(parents=True, exist_ok=True)


def _generate_dialogue_wav(out_wav: Path) -> None:
    script = (
        "Is anyone there? Stay back! "
        "Wait, don't run, I'm not with them. "
        "Take these supplies. Hurry, something is coming, run!"
    )
    if os.name == "nt":
        from pyreels.town.automation import speak

        speak(script, out_wav)
    else:
        # Cross-platform deterministic formant-like speech WAV fallback
        import math, wave
        import numpy as np

        sr = 16000
        t = np.linspace(0, 12.0, sr * 12, endpoint=False)
        env = np.clip(np.sin(2 * math.pi * 0.4 * t) ** 2, 0, 1)
        sig = 0.45 * env * (np.sin(2 * math.pi * 220 * t) + 0.5 * np.sin(2 * math.pi * 660 * t))
        pcm = (np.clip(sig, -1, 1) * 32767).astype("<i2")
        with wave.open(str(out_wav), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(pcm.tobytes())


def main() -> int:
    # 1. Save persistent Character System 2.0 JSONs
    alex = build_character({"character": {"name": "Alex", "preset": "survivor", "style": "semi_realistic", "height": 1.03, "pack": True}})
    maya = build_character({"character": {"name": "Maya", "preset": "night", "style": "stylized_cartoon", "height": 0.96, "haircut": "curls", "glasses": False}})
    save_character(alex, DEMO_DIR / "alex.character.json")
    save_character(maya, DEMO_DIR / "maya.character.json")

    # 2. Generate local dialogue audio + 13-viseme lip sync cache
    wav_path = DEMO_DIR / "dialogue.wav"
    _generate_dialogue_wav(wav_path)
    ls = generate_lipsync(
        wav_path,
        fps=30.0,
        transcript="Is anyone there? Stay back! Wait, don't run, I'm not with them. Take these supplies. Hurry, something is coming, run!",
    )
    ls.save_cache(DEMO_DIR / "dialogue_lipsync.json")

    # 3. Build Abandoned Market custom set + 32s 7-shot cinematic project
    market_set = {
        "primitives": [
            # Dusty tiled floor
            {"type": "box", "pos": [0, -0.05, 0], "size": [18, 0.1, 22], "color": [0.14, 0.15, 0.17], "roughness": 0.78},
            # Back wall & side walls
            {"type": "box", "pos": [0, 2.6, -5.2], "size": [18, 5.4, 0.25], "color": [0.18, 0.20, 0.23], "roughness": 0.88},
            {"type": "box", "pos": [-5.2, 2.6, 0], "size": [0.25, 5.4, 20], "color": [0.16, 0.18, 0.21], "roughness": 0.88},
            {"type": "box", "pos": [5.2, 2.6, 0], "size": [0.25, 5.4, 20], "color": [0.16, 0.18, 0.21], "roughness": 0.88},
            # Left & right market shelves
            {"type": "rbox", "pos": [-2.6, 1.1, -1.8], "size": [0.9, 2.2, 4.8], "color": [0.24, 0.22, 0.20], "roughness": 0.75},
            {"type": "rbox", "pos": [2.8, 1.1, -2.0], "size": [0.9, 2.2, 4.8], "color": [0.22, 0.24, 0.26], "roughness": 0.75},
            # Checkout counter
            {"type": "rbox", "pos": [-2.2, 0.48, 1.8], "size": [1.8, 0.96, 0.9], "color": [0.28, 0.24, 0.20], "roughness": 0.65},
            # Dim moonlight window strip on back wall
            {"type": "box", "pos": [0, 3.3, -5.05], "size": [4.5, 1.0, 0.06], "color": [0.35, 0.52, 0.76], "emission": 0.85},
            # Dim red EXIT sign
            {"type": "box", "pos": [3.4, 3.6, -5.04], "size": [0.85, 0.32, 0.06], "color": [0.95, 0.18, 0.16], "emission": 1.4},
        ],
        "lighting": {
            "light_dir": [0.30, -0.82, -0.48],
            "light_color": [0.58, 0.66, 0.82],
            "sky_top": [0.04, 0.06, 0.12],
            "sky_horizon": [0.10, 0.14, 0.22],
            "sky_ambient": [0.14, 0.17, 0.24],
            "ground_ambient": [0.08, 0.09, 0.11],
            "pt_pos": [[0.0, 3.4, 1.5], [-2.0, 2.2, -1.5], [3.2, 3.4, -4.6]],
            "pt_col": [[0.55, 0.65, 0.82], [0.45, 0.42, 0.34], [0.55, 0.14, 0.12]],
        },
    }

    project = {
        "schema_version": "1.1",
        "branding": False,
        "mode": "3d",
        "width": 1080,
        "height": 1920,
        "fps": 30,
        "voice": "dialogue.wav",
        "custom_sets": {"abandoned_market": market_set},
        "shots": [
            {
                "index": "01",
                "title": "ABANDONED MARKET",
                "subtitle": "Midnight. Searching the empty aisles.",
                "set": "abandoned_market",
                "duration": 3.0,
                "camera": {"move": "push-in", "fov": 50},
                "actors": [
                    {
                        "id": "alex",
                        "costume": "survivor",
                        "action": "hold_flashlight",
                        "prop": "flashlight",
                        "mood": [[0.0, "focus"], [2.2, "worried"]],
                        "pos": [0.0, 0.0, 0.0],
                        "pack": True,
                    }
                ],
                "layers": [{"type": "title", "text": "ABANDONED MARKET", "start": 0.0, "end": 2.4, "y": 0.10}],
            },
            {
                "index": "02",
                "title": "THE SOUND",
                "subtitle": "Is anyone there?!",
                "set": "abandoned_market",
                "duration": 4.5,
                "camera": {"eye": [0.95, 1.95, 3.7], "target": [0.0, 1.65, 0.0], "fov": 50},
                "actors": [
                    {
                        "id": "alex",
                        "costume": "survivor",
                        "action": "startled",
                        "transitions": [{"at": 1.6, "to": "terrified", "fade": 0.35}],
                        "prop": "flashlight",
                        "mood": [[0.0, "shock"], [2.0, "worried"]],
                        "speech": [[1.2, 3.8]],
                        "pos": [0.0, 0.0, 0.0],
                        "pack": True,
                    }
                ],
                "layers": [{"type": "karaoke_caption", "text": "Is anyone there? Stay back!", "emphasis": ["anyone", "back"], "start": 1.0, "end": 4.2, "y": 0.76}],
            },
            {
                "index": "03",
                "title": "STRANGER",
                "subtitle": "Wait, I'm not with them!",
                "set": "abandoned_market",
                "duration": 5.0,
                "camera": {"eye": [0.0, 1.95, 4.9], "target": [0.0, 1.60, 0.0], "fov": 50},
                "actors": [
                    {
                        "id": "alex",
                        "costume": "survivor",
                        "action": "hold_flashlight",
                        "prop": "flashlight",
                        "mood": [[0.0, "shock"], [2.5, "focus"]],
                        "pos": [-0.85, 0.0, 0.2],
                        "yaw": 55,
                        "pack": True,
                    },
                    {
                        "id": "maya",
                        "costume": "night",
                        "action": "stop_gesture",
                        "mood": [[0.0, "worried"], [2.5, "neutral"]],
                        "speech": [[1.0, 4.5]],
                        "pos": [0.85, 0.0, -0.2],
                        "yaw": -55,
                    },
                ],
                "layers": [{"type": "karaoke_caption", "text": "Wait, don't run, I'm not with them.", "emphasis": ["Wait", "not"], "start": 0.8, "end": 4.6, "y": 0.76}],
            },
            {
                "index": "04",
                "title": "THE EXCHANGE",
                "subtitle": "We need to get out of here.",
                "set": "abandoned_market",
                "duration": 6.0,
                "camera": {"eye": [0.1, 1.95, 4.3], "target": [0.0, 1.65, 0.0], "fov": 48},
                "actors": [
                    {
                        "id": "alex",
                        "costume": "survivor",
                        "action": "talk",
                        "mood": [[0.0, "focus"], [3.0, "worried"]],
                        "speech": [[0.3, 2.8]],
                        "pos": [-0.72, 0.0, 0.0],
                        "yaw": 68,
                        "pack": True,
                    },
                    {
                        "id": "maya",
                        "costume": "night",
                        "action": "nod",
                        "transitions": [{"at": 2.8, "to": "talk", "fade": 0.3}],
                        "mood": [[0.0, "focus"], [3.0, "worried"]],
                        "speech": [[3.0, 5.6]],
                        "pos": [0.72, 0.0, 0.0],
                        "yaw": -68,
                    },
                ],
                "layers": [{"type": "karaoke_caption", "text": "Take these supplies before they find us.", "emphasis": ["supplies"], "start": 0.4, "end": 5.6, "y": 0.76}],
            },
            {
                "index": "05",
                "title": "SUPPLIES",
                "subtitle": "Grabbing the last supply pack.",
                "set": "abandoned_market",
                "duration": 4.5,
                "camera": {"eye": [1.1, 1.85, 3.8], "target": [0.0, 1.45, 0.2], "fov": 50},
                "props": [
                    {"id": "supply_box", "mesh": "rbox", "pos": [0.22, 0.18, 0.55], "size": [0.22, 0.16, 0.20], "color": [0.85, 0.32, 0.16]}
                ],
                "events": [
                    {"time": 2.2, "type": "attach", "prop": "supply_box", "actor": "alex", "socket": "r_hand", "grip_offset": [0.0, -0.05, 0.09]}
                ],
                "actors": [
                    {
                        "id": "alex",
                        "costume": "survivor",
                        "action": "pick_up",
                        "mood": [[0.0, "focus"]],
                        "pos": [0.0, 0.0, 0.0],
                        "pack": True,
                    }
                ],
            },
            {
                "index": "06",
                "title": "HAND OFF",
                "subtitle": "Here — hold onto this!",
                "set": "abandoned_market",
                "duration": 4.5,
                "camera": {"eye": [0.0, 1.92, 4.4], "target": [0.0, 1.62, 0.0], "fov": 48},
                "props": [
                    {"id": "supply_box", "mesh": "rbox", "attached_to": "alex", "socket": "r_hand", "grip_offset": [0.0, -0.05, 0.09], "size": [0.22, 0.16, 0.20], "color": [0.85, 0.32, 0.16]}
                ],
                "events": [
                    {"time": 2.2, "type": "transfer_prop", "prop": "supply_box", "from_actor": "alex", "to_actor": "maya", "socket": "r_hand"}
                ],
                "actors": [
                    {
                        "id": "alex",
                        "costume": "survivor",
                        "action": "hand_off",
                        "mood": [[0.0, "focus"], [2.2, "worried"]],
                        "pos": [-0.62, 0.0, 0.0],
                        "yaw": 80,
                        "pack": True,
                    },
                    {
                        "id": "maya",
                        "costume": "night",
                        "action": "hand_off",
                        "mood": [[0.0, "focus"], [2.2, "happy"]],
                        "pos": [0.62, 0.0, 0.0],
                        "yaw": -80,
                    },
                ],
            },
            {
                "index": "07",
                "title": "RUN!",
                "subtitle": "Something is coming — RUN!",
                "set": "abandoned_market",
                "duration": 4.5,
                "camera": {"eye": [0.0, 2.05, 5.6], "target": [0.0, 1.55, 0.0], "fov": 52},
                "actors": [
                    {
                        "id": "alex",
                        "costume": "survivor",
                        "action": "sprint",
                        "distance": 3.5,
                        "mood": [[0.0, "shock"], [1.0, "exert"]],
                        "pos": [-0.85, 0.0, -1.5],
                        "yaw": 0,
                        "pack": True,
                    },
                    {
                        "id": "maya",
                        "costume": "night",
                        "action": "sprint",
                        "distance": 3.5,
                        "mood": [[0.0, "shock"], [1.0, "exert"]],
                        "pos": [0.85, 0.0, -1.6],
                        "yaw": 0,
                    },
                ],
                "layers": [{"type": "karaoke_caption", "text": "Hurry! Something is coming — RUN!", "emphasis": ["Hurry!", "RUN!"], "start": 0.2, "end": 4.2, "y": 0.76}],
            },
        ],
    }

    proj_path = DEMO_DIR / "abandoned_market.json"
    proj_path.write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"DEMO_CREATED={proj_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
