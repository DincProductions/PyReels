"""PyReels v1.5 Viral YouTube Shorts 2D Project Templates (6 high-retention formats)."""
from __future__ import annotations

from typing import Any

SHORTS_TEMPLATES: dict[str, dict[str, Any]] = {
    "stickman_story": {
        "name": "stickman_story",
        "title": "Stickman Storytime Short",
        "description": "High-contrast stickman walks in, interacts with a bouncing prop, reacts with speech bubble and confetti.",
        "duration_s": 12.0,
        "styles": ["stickman"],
    },
    "explainer_facts": {
        "name": "explainer_facts",
        "title": "Roblox 2D Explainer / Did You Know?",
        "description": "Roblox-style 2D host with grid/star parallax background, live counter card, and bold fact reveal.",
        "duration_s": 12.0,
        "styles": ["blocky_2d"],
    },
    "quiz_countdown": {
        "name": "quiz_countdown",
        "title": "Interactive Quiz & Countdown",
        "description": "Shrinking countdown progress bar, A/B/C/D choice cards, tension speed lines, and confetti answer reveal.",
        "duration_s": 10.0,
        "styles": ["blocky_2d"],
    },
    "ranking_bars": {
        "name": "ranking_bars",
        "title": "Animated Ranking & Comparison Bars",
        "description": "Top-5 animated horizontal bar chart with live count-up, Roblox host reaction, and #1 winner burst.",
        "duration_s": 12.0,
        "styles": ["blocky_2d"],
    },
    "dialogue_sketch": {
        "name": "dialogue_sketch",
        "title": "Two-Character Comedy Dialogue",
        "description": "Two expressive Roblox 2D characters exchanging timed lip-synced speech bubbles with dynamic camera zoom.",
        "duration_s": 12.0,
        "styles": ["blocky_2d"],
    },
    "kinetic_quote": {
        "name": "kinetic_quote",
        "title": "Kinetic Typography & Viral Quote",
        "description": "High-energy motion graphics quote with ambient bokeh orbs, speed lines, and punch-in beats.",
        "duration_s": 10.0,
        "styles": ["none"],
    },
    "ghibli_anime": {
        "name": "ghibli_anime",
        "title": "Painterly Anime / Anime World + Roblox 2D Short",
        "description": "Hand-painted painterly anime village, volumetric clouds, drifting sakura/fireflies, sunbeams, Roblox 2D characters & cinematic subtitles.",
        "duration_s": 10.0,
        "styles": ["blocky_2d"],
    },
}


def list_shorts_templates() -> list[dict[str, Any]]:
    """Return metadata for all built-in viral YouTube Shorts 2D templates."""
    return [dict(v) for v in SHORTS_TEMPLATES.values()]


def build_shorts_template(
    template_name: str,
    *,
    title: str | None = None,
    branding: bool = False,
) -> dict[str, Any]:
    """Generate a ready-to-render PyReels v1.5 ``mode: '2d'`` project dict."""
    key = template_name.strip().lower()
    if key not in SHORTS_TEMPLATES:
        raise ValueError(f"Unknown template '{template_name}'. Choose from: {', '.join(sorted(SHORTS_TEMPLATES))}")

    base: dict[str, Any] = {
        "schema_version": "1.1",
        "mode": "2d",
        "branding": bool(branding),
        "width": 1080,
        "height": 1920,
        "fps": 30,
    }

    if key == "stickman_story":
        headline = title or "WAIT FOR IT..."
        base["shots"] = [
            {
                "index": "01",
                "title": "Walk In & Bounce",
                "set": "none",
                "duration": 6.0,
                "background": {"top": "#F8FAFC", "bottom": "#E2E8F0", "grid": True, "grid_color": [15, 23, 42, 18]},
                "camera2d": {"x": {"keys": [[0.0, 0.48], [6.0, 0.52]]}, "y": 0.50, "zoom": {"keys": [[0.0, 1.0], [5.0, 1.08]]}},
                "elements": [
                    {"type": "rect", "x": 0.5, "y": 0.78, "w": 1.2, "h": 0.012, "fill": "#1E293B", "z": 1},
                    {"type": "text", "x": 0.5, "y": 0.14, "text": headline, "font_size": 0.072, "fill": "#0F172A", "outline": "#FFFFFF", "z": 10},
                    {
                        "id": "hero",
                        "type": "rig2d",
                        "style": "stickman",
                        "size": 0.28,
                        "x": {"keys": [[0.0, 0.16], [3.2, 0.42], [6.0, 0.42]], "ease": "ease_out"},
                        "y": 0.775,
                        "facing": 1,
                        "action": [[0.0, "walk"], [3.2, "surprised"], [4.8, "wave"]],
                        "expression": [[0.0, "happy"], [3.2, "surprised"], [4.8, "excited"]],
                        "accessory": "scarf",
                        "accent": "#EF4444",
                        "z": 5,
                    },
                    {
                        "id": "ball",
                        "type": "circle",
                        "r": 0.055,
                        "x": 0.78,
                        "y": 0.72,
                        "fill": "#F97316",
                        "outline": "#1E293B",
                        "highlight": True,
                        "physics": {"type": "bounce_arc", "start": 1.2, "ground_y": 0.725, "height": 0.30, "period": 0.95, "damping": 0.70, "vx": -0.05},
                        "z": 6,
                    },
                    {
                        "type": "speech_bubble",
                        "target_id": "hero",
                        "start": 3.2,
                        "end": 5.8,
                        "text": "WHOA! Did you see that?!",
                        "font_size": 0.036,
                        "z": 12,
                    },
                ],
            },
            {
                "index": "02",
                "title": "Victory Celebration",
                "set": "none",
                "duration": 6.0,
                "background": {"top": "#FFFBEB", "bottom": "#FEF3C7"},
                "camera2d": {"x": 0.5, "y": 0.5, "zoom": {"keys": [[0.0, 1.0], [1.5, 1.15], [6.0, 1.05]]}},
                "elements": [
                    {"type": "rect", "x": 0.5, "y": 0.78, "w": 1.2, "h": 0.012, "fill": "#1E293B", "z": 1},
                    {"type": "text", "x": 0.5, "y": 0.16, "text": "MADE WITH PYREELS 1.5", "font_size": 0.056, "fill": "#B45309", "z": 10},
                    {
                        "id": "hero2",
                        "type": "rig2d",
                        "style": "stickman",
                        "size": 0.30,
                        "x": 0.5,
                        "y": 0.775,
                        "action": "celebrate",
                        "expression": "laughing",
                        "accessory": "crown",
                        "z": 5,
                    },
                    {"type": "speech_bubble", "target_id": "hero2", "start": 0.4, "end": 5.8, "text": "FOLLOW FOR PART 2!", "font_size": 0.040, "z": 12},
                ],
                "fx2d": [
                    {"type": "burst", "layer": "back", "x": 0.5, "y": 0.52, "radius": 0.32, "color": [253, 224, 71, 140], "start": 0.0, "end": 6.0},
                    {"type": "confetti", "count": 65, "seed": 7, "start": 0.0, "end": 6.0},
                ],
            },
        ]
        return base

    if key == "explainer_facts":
        headline = title or "DID YOU KNOW?"
        base["shots"] = [
            {
                "index": "01",
                "title": "Fact Hook",
                "set": "none",
                "duration": 6.0,
                "background": {"top": "#0B1120", "bottom": "#1E1B4B", "stars": 48, "grid": True},
                "camera2d": {"x": 0.5, "y": 0.5, "zoom": {"keys": [[0.0, 0.96], [6.0, 1.06]]}},
                "elements": [
                    {"type": "text", "x": 0.5, "y": 0.14, "text": headline, "font_size": 0.075, "fill": "#38BDF8", "z": 10},
                    {
                        "type": "counter_card",
                        "x": 0.5,
                        "y": 0.32,
                        "value": {"keys": [[0.2, 0], [3.5, 86400]], "ease": "ease_out"},
                        "suffix": " / DAY",
                        "label": "HEARTBEATS PER DAY",
                        "fill": "#34D399",
                        "z": 8,
                    },
                    {
                        "id": "host",
                        "type": "rig2d",
                        "style": "blocky_2d",
                        "hair_style": "spiky",
                        "size": 0.30,
                        "x": 0.5,
                        "y": 0.80,
                        "shirt": "#1EA7B8",
                        "hair": "#5C3A21",
                        "pants": "#1E293B",
                        "accessory": "glasses",
                        "action": [[0.0, "talk"], [3.6, "point"]],
                        "expression": [[0.0, "excited"], [3.6, "happy"]],
                        "speaking": True,
                        "z": 6,
                    },
                ],
                "fx2d": [{"type": "orbs", "layer": "back", "count": 18, "color": [56, 189, 248, 45]}],
            },
            {
                "index": "02",
                "title": "Comparison Reveal",
                "set": "none",
                "duration": 6.0,
                "background": {"top": "#0F172A", "bottom": "#172554", "stars": 40},
                "elements": [
                    {"type": "text", "x": 0.5, "y": 0.14, "text": "COMPARE THE SCALE", "font_size": 0.062, "fill": "#FDE047", "z": 10},
                    {
                        "type": "split_panel",
                        "x": 0.5,
                        "y": 0.42,
                        "left_text": "100,000x / DAY",
                        "right_text": "35M / YEAR",
                        "left_color": "#2563EB",
                        "right_color": "#DB2777",
                        "z": 6,
                    },
                    {
                        "id": "host2",
                        "type": "rig2d",
                        "style": "blocky_2d",
                        "hair_style": "spiky",
                        "size": 0.26,
                        "x": 0.5,
                        "y": 0.82,
                        "shirt": "#1EA7B8",
                        "hair": "#5C3A21",
                        "accessory": "glasses",
                        "action": "celebrate",
                        "expression": "excited",
                        "z": 8,
                    },
                ],
                "fx2d": [{"type": "sparks", "x": 0.5, "y": 0.42, "count": 32, "start": 0.5, "end": 4.0}],
            },
        ]
        return base

    if key == "quiz_countdown":
        headline = title or "99% GET THIS WRONG!"
        base["shots"] = [
            {
                "index": "01",
                "title": "Quiz Question",
                "set": "none",
                "duration": 6.0,
                "background": {"top": "#1E1B4B", "bottom": "#312E81", "grid": True},
                "elements": [
                    {"type": "text", "x": 0.5, "y": 0.12, "text": headline, "font_size": 0.064, "fill": "#FACC15", "z": 10},
                    {"type": "text", "x": 0.5, "y": 0.21, "text": "Which planet spins backwards?", "font_size": 0.044, "fill": "#FFFFFF", "z": 10},
                    {
                        "type": "progress_bar",
                        "x": 0.5,
                        "y": 0.29,
                        "progress": {"keys": [[0.0, 1.0], [5.8, 0.0]], "ease": "linear"},
                        "fill": "#F43F5E",
                        "label": "TIME LEFT",
                        "z": 9,
                    },
                    {"type": "rounded_rect", "x": 0.5, "y": 0.41, "w": 0.78, "h": 0.08, "fill": "#1E293B", "outline": "#38BDF8", "z": 4},
                    {"type": "text", "x": 0.5, "y": 0.41, "text": "A) Mars", "font_size": 0.044, "fill": "#F8FAFC", "z": 5},
                    {"type": "rounded_rect", "x": 0.5, "y": 0.52, "w": 0.78, "h": 0.08, "fill": "#1E293B", "outline": "#38BDF8", "z": 4},
                    {"type": "text", "x": 0.5, "y": 0.52, "text": "B) Venus", "font_size": 0.044, "fill": "#F8FAFC", "z": 5},
                    {"type": "rounded_rect", "x": 0.5, "y": 0.63, "w": 0.78, "h": 0.08, "fill": "#1E293B", "outline": "#38BDF8", "z": 4},
                    {"type": "text", "x": 0.5, "y": 0.63, "text": "C) Jupiter", "font_size": 0.044, "fill": "#F8FAFC", "z": 5},
                    {"id": "qhost", "type": "rig2d", "style": "blocky_2d", "hair_style": "spiky", "shirt": "#1EA7B8", "hair": "#5C3A21", "size": 0.20, "x": 0.5, "y": 0.88, "action": "think", "expression": "thinking", "z": 7},
                ],
                "fx2d": [{"type": "speed_lines", "count": 28, "start": 3.5, "end": 6.0, "color": [250, 204, 21, 90]}],
            },
            {
                "index": "02",
                "title": "Answer Reveal",
                "set": "none",
                "duration": 4.0,
                "background": {"top": "#064E3B", "bottom": "#022C22"},
                "camera2d": {"x": 0.5, "y": 0.5, "zoom": {"keys": [[0.0, 1.0], [0.8, 1.12], [4.0, 1.05]]}},
                "elements": [
                    {"type": "text", "x": 0.5, "y": 0.18, "text": "CORRECT ANSWER:", "font_size": 0.056, "fill": "#A7F3D0", "z": 10},
                    {"type": "rounded_rect", "x": 0.5, "y": 0.36, "w": 0.80, "h": 0.13, "fill": "#10B981", "outline": "#FFFFFF", "z": 6},
                    {"type": "text", "x": 0.5, "y": 0.36, "text": "B) VENUS!", "font_size": 0.072, "fill": "#FFFFFF", "z": 7},
                    {"id": "qhost2", "type": "rig2d", "style": "blocky_2d", "hair_style": "spiky", "shirt": "#1EA7B8", "hair": "#5C3A21", "size": 0.24, "x": 0.5, "y": 0.82, "action": "celebrate", "expression": "excited", "accessory": "crown", "z": 8},
                ],
                "fx2d": [{"type": "confetti", "count": 75, "seed": 22}],
            },
        ]
        return base

    if key == "ranking_bars":
        headline = title or "TOP 5 FASTEST ANIMALS"
        base["shots"] = [
            {
                "index": "01",
                "title": "Animated Top 5 Chart",
                "set": "none",
                "duration": 12.0,
                "background": {"top": "#090D16", "bottom": "#1E293B", "grid": True},
                "camera2d": {"x": 0.5, "y": 0.5, "zoom": {"keys": [[0.0, 0.98], [8.0, 1.04], [12.0, 1.06]]}},
                "elements": [
                    {"type": "text", "x": 0.5, "y": 0.12, "text": headline, "font_size": 0.060, "fill": "#38BDF8", "z": 10},
                    {
                        "type": "bar_chart",
                        "x": 0.5,
                        "y": 0.44,
                        "w": 0.84,
                        "h": 0.46,
                        "reveal_duration": 4.2,
                        "max_value": 400,
                        "suffix": " km/h",
                        "items": [
                            {"label": "#1 Peregrine Falcon", "value": 389, "color": "#FACC15"},
                            {"label": "#2 Golden Eagle", "value": 320, "color": "#38BDF8"},
                            {"label": "#3 Mexican Bat", "value": 160, "color": "#A78BFA"},
                            {"label": "#4 Cheetah", "value": 120, "color": "#34D399"},
                            {"label": "#5 Sailfish", "value": 110, "color": "#FB7185"},
                        ],
                        "z": 6,
                    },
                    {
                        "id": "rhost",
                        "type": "rig2d",
                        "style": "blocky_2d",
                        "hair_style": "spiky",
                        "size": 0.20,
                        "x": 0.5,
                        "y": 0.88,
                        "shirt": "#1EA7B8",
                        "hair": "#5C3A21",
                        "action": [[0.0, "point"], [4.5, "celebrate"]],
                        "expression": [[0.0, "excited"], [4.5, "laughing"]],
                        "z": 8,
                    },
                ],
                "fx2d": [
                    {"type": "confetti", "count": 55, "start": 4.5, "end": 12.0, "seed": 99},
                ],
            }
        ]
        return base

    if key == "dialogue_sketch":
        headline = title or "WHEN CODE WORKS FIRST TRY"
        base["shots"] = [
            {
                "index": "01",
                "title": "Two Character Banter",
                "set": "none",
                "duration": 12.0,
                "background": {"top": "#1E293B", "bottom": "#0F172A", "grid": True},
                "camera2d": {
                    "x": {"keys": [[0.0, 0.5], [2.0, 0.42], [5.5, 0.58], [9.0, 0.5]]},
                    "y": 0.52,
                    "zoom": {"keys": [[0.0, 1.0], [2.0, 1.12], [5.5, 1.12], [9.0, 1.0]]},
                },
                "elements": [
                    {"type": "rect", "x": 0.5, "y": 0.82, "w": 1.4, "h": 0.015, "fill": "#334155", "z": 1},
                    {"type": "text", "x": 0.5, "y": 0.12, "text": headline, "font_size": 0.054, "fill": "#F8FAFC", "z": 10},
                    {
                        "id": "alex",
                        "type": "rig2d",
                        "style": "blocky_2d",
                        "hair_style": "spiky",
                        "size": 0.26,
                        "x": 0.30,
                        "y": 0.815,
                        "facing": 1,
                        "shirt": "#1EA7B8",
                        "hair": "#5C3A21",
                        "accessory": "headphones",
                        "action": [[0.0, "talk"], [4.2, "surprised"], [8.2, "celebrate"]],
                        "expression": [[0.0, "happy"], [4.2, "surprised"], [8.2, "excited"]],
                        "speaking": True,
                        "z": 5,
                    },
                    {
                        "id": "mia",
                        "type": "rig2d",
                        "style": "blocky_2d",
                        "hair_style": "braid",
                        "size": 0.25,
                        "x": 0.72,
                        "y": 0.815,
                        "facing": -1,
                        "shirt": "#EC4899",
                        "hair": "#3B241A",
                        "action": [[0.0, "idle"], [4.2, "talk"], [8.2, "laugh"]],
                        "expression": [[0.0, "skeptical"], [4.2, "excited"], [8.2, "laughing"]],
                        "z": 5,
                    },
                    {"type": "speech_bubble", "target_id": "alex", "start": 0.4, "end": 4.0, "text": "Zero bugs on run #1!", "font_size": 0.034, "z": 12},
                    {"type": "speech_bubble", "target_id": "mia", "start": 4.3, "end": 8.0, "text": "Did you save the file?", "font_size": 0.034, "z": 12},
                    {"type": "speech_bubble", "target_id": "alex", "start": 8.3, "end": 11.8, "text": "...oh no.", "font_size": 0.038, "z": 12},
                ],
                "fx2d": [{"type": "sparks", "x": 0.5, "y": 0.52, "start": 8.2, "end": 10.5, "count": 28}],
            }
        ]
        return base

    if key == "ghibli_anime":
        headline = title or "A quiet summer afternoon in the valley..."
        base["ghibli_grade"] = True
        base["shots"] = [
            {
                "index": "01",
                "title": "Summer Valley",
                "set": "none",
                "duration": 3.0,
                "background": {"style": "ghibli", "theme": "summer_day", "village": True, "trees": True},
                "camera2d": {"x": {"keys": [[0.0, 0.44], [3.0, 0.56]]}, "y": 0.50, "zoom": {"keys": [[0.0, 1.0], [3.0, 1.06]]}},
                "elements": [
                    {
                        "id": "mei",
                        "type": "rig2d",
                        "style": "blocky_2d",
                        "preset": "noob",
                        "size": 0.28,
                        "x": {"keys": [[0.0, 0.34], [3.0, 0.52]]},
                        "y": 0.80,
                        "facing": 1,
                        "action": "walk",
                        "expression": "happy",
                        "z": 5,
                    }
                ],
                "fx2d": [
                    {"type": "sunbeams", "layer": "back", "count": 18},
                    {"type": "leaves", "count": 16, "seed": 11},
                ],
                "subtitles": [{"preset": "clean_cinematic", "text": headline, "start": 0.0, "end": 3.0, "y": 0.87}],
            },
            {
                "index": "02",
                "title": "Golden Hour Sakura",
                "set": "none",
                "duration": 3.5,
                "background": {"style": "ghibli", "theme": "golden_hour", "village": True, "trees": True},
                "camera2d": {"x": {"keys": [[0.0, 0.52], [3.5, 0.48]]}, "y": 0.50, "zoom": {"keys": [[0.0, 1.02], [3.5, 1.10]]}},
                "elements": [
                    {
                        "id": "mei2",
                        "type": "rig2d",
                        "style": "blocky_2d",
                        "preset": "bacon",
                        "size": 0.30,
                        "x": 0.50,
                        "y": 0.80,
                        "facing": 1,
                        "action": "wave",
                        "expression": "excited",
                        "z": 5,
                    }
                ],
                "fx2d": [
                    {"type": "sunbeams", "layer": "back", "count": 20},
                    {"type": "sakura", "count": 32, "seed": 24},
                ],
                "subtitles": [{"preset": "clean_cinematic", "text": "Golden clouds drift softly above the hills.", "start": 0.0, "end": 3.5, "y": 0.87}],
            },
            {
                "index": "03",
                "title": "Twilight Fireflies",
                "set": "none",
                "duration": 3.5,
                "background": {"style": "ghibli", "theme": "twilight_sakura", "village": True, "trees": True},
                "camera2d": {"x": 0.50, "y": 0.50, "zoom": {"keys": [[0.0, 1.0], [3.5, 1.08]]}},
                "elements": [
                    {
                        "id": "mei3",
                        "type": "rig2d",
                        "style": "blocky_2d",
                        "preset": "noob",
                        "size": 0.29,
                        "x": 0.36,
                        "y": 0.80,
                        "facing": 1,
                        "action": "talk",
                        "expression": "happy",
                        "speaking": True,
                        "z": 5,
                    },
                    {
                        "id": "sora",
                        "type": "rig2d",
                        "style": "blocky_2d",
                        "preset": "bacon",
                        "size": 0.29,
                        "x": 0.64,
                        "y": 0.80,
                        "facing": -1,
                        "action": "nod",
                        "expression": "happy",
                        "z": 5,
                    },
                ],
                "fx2d": [
                    {"type": "sakura", "count": 26, "seed": 33},
                    {"type": "fireflies", "count": 28, "seed": 44},
                ],
                "subtitles": [{"preset": "clean_cinematic", "text": "And when twilight arrives, the fireflies awaken.", "start": 0.0, "end": 3.5, "y": 0.87}],
            },
        ]
        return base

    # kinetic_quote
    headline = title or "BUILD FAST. SHIP BOLD."
    base["shots"] = [
        {
            "index": "01",
            "title": "Kinetic Quote Beat",
            "set": "none",
            "duration": 10.0,
            "background": {"top": "#09090B", "bottom": "#18181B", "stars": 30},
            "camera2d": {"x": 0.5, "y": 0.5, "zoom": {"keys": [[0.0, 0.92], [1.2, 1.08], [5.0, 1.02], [10.0, 1.12]]}},
            "elements": [
                {"type": "star", "x": 0.5, "y": 0.25, "r": 0.07, "fill": "#FACC15", "rotation": {"keys": [[0.0, 0], [10.0, 180]], "ease": "linear"}, "z": 4},
                {"type": "text", "x": 0.5, "y": 0.46, "text": headline, "font_size": 0.072, "fill": "#FFFFFF", "outline": "#38BDF8", "z": 10},
                {"type": "progress_bar", "x": 0.5, "y": 0.62, "progress": {"keys": [[0.0, 0.0], [10.0, 1.0]], "ease": "linear"}, "fill": "#38BDF8", "z": 8},
                {"type": "text", "x": 0.5, "y": 0.72, "text": "PYREELS 1.5 MOTION ENGINE", "font_size": 0.036, "fill": "#94A3B8", "z": 9},
            ],
            "fx2d": [
                {"type": "orbs", "layer": "back", "count": 22, "color": [56, 189, 248, 55]},
                {"type": "speed_lines", "count": 32, "start": 0.0, "end": 2.0, "color": [250, 204, 21, 95]},
            ],
        }
    ]
    return base
