"""Machine-readable capability catalog so AI agents never need to read source code."""
from __future__ import annotations

from typing import Any

from .errors import API_VERSION, SCHEMA_VERSION

# Canonical sets (including Stage 4 general sets and legacy town sets)
SET_CATALOG: dict[str, dict[str, Any]] = {
    "studio": {"description": "Clean neutral studio backdrop with three-point lighting.", "category": "general"},
    "violet": {"description": "Stylized violet/neon studio stage for dramatic showcase shots.", "category": "general"},
    "room": {"description": "Parametric interior room with walls, floor, desk, and warm lamp.", "category": "general", "aliases": ["oda"]},
    "street": {"description": "Urban street with asphalt road, sidewalks, lamps, and buildings.", "category": "general", "aliases": ["sokak"]},
    "office": {"description": "Modern office workspace with desk, monitor, chair, and window light.", "category": "general", "aliases": ["ofis"]},
    "nature": {"description": "Outdoor park/nature clearing with ground, trees, rocks, and sky.", "category": "general", "aliases": ["doga", "doğa"]},
    "none": {"description": "Empty 3D stage for pure 2D motion-graphics mode.", "category": "motion_graphics"},
    "ext": {"description": "Town exterior street / prison compound establishing set.", "category": "town"},
    "pano": {"description": "Panopticon multi-tier circular hall with central watchtower.", "category": "town"},
    "yard": {"description": "Fenced prison yard with sunlit concrete ground.", "category": "town"},
    "cafe": {"description": "Interior cafeteria / dining hall with tables.", "category": "town"},
    "shop": {"description": "Workshop / carpentry bay with benches and tools.", "category": "town"},
    "cell": {"description": "Confined prison cell with bunk and barred doorway.", "category": "town"},
    "pipes": {"description": "Underground utility pipe corridor for escape sequences.", "category": "town"},
}

MOOD_CATALOG: dict[str, str] = {
    "neutral": "Calm resting face.",
    "worried": "Raised inner brows, tense mouth.",
    "focus": "Lowered brows, determined gaze.",
    "shock": "Wide eyes, open mouth surprise.",
    "angry": "Furrowed brows, tense angry expression.",
    "tired": "Heavy eyelids, fatigued expression.",
    "exert": "Strained brows and clenched jaw during effort.",
    "smirk": "Confident asymmetric smile.",
    "happy": "Bright smile with lifted cheeks.",
}

COSTUME_CATALOG: dict[str, str] = {
    "josh": "Teal hoodie, dark jeans, red sneakers, swept brown hair.",
    "night": "Violet hoodie, dark pants, curls, glasses.",
    "athletic": "Sportswear jersey and trainers (parametric preset).",
    "formal": "Blazer, shirt, and dark trousers (parametric preset).",
    "streetwear": "Oversized hoodie, cargo pants, bright sneakers (parametric preset).",
    "survivor": "Tactical olive jacket, cargo pants, rugged boots (parametric preset).",
}

from .people import PEOPLE,FABRICS,STAGES
COSTUME_CATALOG.update({k:'Parametric human '+k.replace('_',' ') for k in PEOPLE})

HAIRCUT_CATALOG: dict[str, str] = {
    **{k:k.title() for k in ('ponytail','pigtails','bob','bun','silver','tuft','buzz')},
    "swept": "Layered swept spikes.",
    "crop": "Short cropped top.",
    "curls": "Clustered curly volume.",
}

PROP_CATALOG: dict[str, str] = {
    "phone": "Handheld smartphone.",
    "crate": "Heavy wooden crate carried with both hands.",
    "basketball": "Basketball for dribble/toss actions.",
    "dumbbells": "Pair of dumbbells for bicep_curl.",
    "hammer": "Workshop hammer in hand.",
}

CAMERA_MOVE_CATALOG: dict[str, dict[str, Any]] = {
    "static": {"description": "Fixed camera framing the target.", "params": {"distance": [1.5, 12.0], "height": [0.5, 4.0]}},
    "close-up": {"description": "Tight portrait shot on actor face/upper chest.", "params": {"distance": [1.4, 2.8], "height": [1.5, 2.2]}},
    "over-shoulder": {"description": "Framing from behind one shoulder toward the subject.", "params": {"side": [-1.0, 1.0], "distance": [2.0, 4.0]}},
    "push-in": {"description": "Smooth dolly forward toward subject over shot duration.", "params": {"start_distance": [3.5, 8.0], "end_distance": [1.6, 3.5]}},
    "whip-pan": {"description": "Fast horizontal pan transition across the scene.", "params": {"angle_deg": [-90.0, 90.0]}},
    "top-down": {"description": "Overhead bird's-eye view looking down.", "aliases": ["tepeden"], "params": {"height": [4.0, 12.0]}},
    "wide": {"description": "Wide establishing shot showing full body and set.", "params": {"distance": [5.0, 14.0], "height": [1.4, 4.0]}},
    "orbit": {"description": "Gentle arc around the subject.", "params": {"angle_deg": [-60.0, 60.0], "distance": [2.5, 7.0]}},
}

POST_EFFECT_CATALOG: dict[str, dict[str, Any]] = {
    "dof_str": {"type": "number", "range": [0.0, 3.0], "default": 0.0, "description": "Depth-of-field blur strength."},
    "bloom": {"type": "number", "range": [0.0, 1.0], "default": 0.14, "description": "HDR bloom glow intensity."},
    "toon": {"type": "number", "range": [0.0, 1.0], "default": 0.0, "description": "Cel/toon shading blend factor."},
    "vignette": {"type": "number", "range": [0.0, 1.0], "default": 0.25, "description": "Edge darkening vignette."},
    "exposure": {"type": "number", "range": [0.2, 3.0], "default": 1.0, "description": "Filmic exposure multiplier."},
    "grain": {"type": "number", "range": [0.0, 0.2], "default": 0.02, "description": "Subtle film grain."},
}

LAYER2D_CATALOG: dict[str, dict[str, Any]] = {
    "karaoke_caption": {"description": "Word-highlighted Shorts caption inside safe area.", "params": ["text", "words", "start", "end", "y", "highlight_color"]},
    "title": {"description": "Bold top/center hook title card.", "params": ["text", "start", "end", "y", "color", "bg_color"]},
    "lower_third": {"description": "Bottom-left speaker/topic banner.", "params": ["title", "subtitle", "start", "end", "accent_color"]},
    "counter": {"description": "Animated numeric counter (from -> to).", "params": ["from", "to", "prefix", "suffix", "start", "end", "y"]},
    "image": {"description": "Local PNG/JPG image overlay (path allowlisted).", "params": ["src", "x", "y", "width", "opacity", "start", "end"]},
}

STORY_TEMPLATES: dict[str, str] = {
    "story": "Narrative hook (<=3s) -> escalation/turning point -> payoff/CTA.",
    "facts": "Curiosity hook -> rapid numbered facts with counters -> follow CTA.",
    "sketch": "Two-beat comedy/dialogue setup -> punchline reaction -> CTA.",
    "quiz": "Question hook -> countdown timer -> reveal + explanation CTA.",
}


def _load_actions() -> dict[str, dict[str, Any]]:
    from .actions_v12 import V12_ACTION_CATALOG
    from .backends import get_backend

    ACTIONS, GEAR, GROUPS, MOOD = get_backend("town").get_action_metadata()

    group_of: dict[str, str] = {}
    for gname, names in GROUPS.items():
        for act in names.split():
            group_of[act] = gname

    out: dict[str, dict[str, Any]] = {}
    for act in sorted(ACTIONS):
        out[act] = {
            "group": group_of.get(act, "Eski"),
            "default_mood": MOOD.get(act, "neutral"),
            "default_prop": GEAR.get(act),
            "params": {
                "cycles": {"type": "number", "range": [0.1, 20.0], "default": 1.0},
                "phase": {"type": "number", "range": [0.0, 10.0], "default": 0.0},
                "distance": {"type": "number", "range": [0.1, 30.0], "optional": True},
                "mirror": {"type": "boolean", "default": False},
            },
        }
    for act, meta in sorted(V12_ACTION_CATALOG.items()):
        out[act] = {
            "group": meta["category"],
            "default_mood": meta.get("default_mood", "neutral"),
            "default_prop": None,
            "v12": True,
            "params": {
                "cycles": {"type": "number", "range": [0.1, 20.0], "default": 1.0},
                "phase": {"type": "number", "range": [0.0, 10.0], "default": 0.0},
                "distance": {"type": "number", "range": [0.1, 30.0], "optional": True},
                "mirror": {"type": "boolean", "default": False},
            },
        }
    return out


def get_capabilities() -> dict[str, Any]:
    """Return the complete machine-readable capability manifest."""
    return {
        "engine": "PyReels",
        "api_version": API_VERSION,
        "schema_version": SCHEMA_VERSION,
        "defaults": {
            "width": 1080,
            "height": 1920,
            "fps": 30,
            "max_shorts_duration_s": 300.0,
            "max_duration_s": 300.0,
            "recommended_duration_s": 60.0,
            "target_lufs": -14.0,
        },
        "actions": _load_actions(),
        "moods": MOOD_CATALOG,
        "sets": SET_CATALOG,
        "costumes": COSTUME_CATALOG,
        "humans":{"presets":list(PEOPLE),"age_years":[0,110],"stages":STAGES,"fabrics":list(FABRICS)},
        "haircuts": HAIRCUT_CATALOG,
        "props": PROP_CATALOG,
        "camera_moves": CAMERA_MOVE_CATALOG,
        "post_effects": POST_EFFECT_CATALOG,
        "layers_2d": LAYER2D_CATALOG,
        "story_templates": STORY_TEMPLATES,
        "modes": ["3d", "motion_graphics", "2d"],
        "engine_2d": _load_engine2d_caps(),
        "assets_3d": _load_assets3d_caps(),
    }


def _load_engine2d_caps() -> dict[str, Any]:
    from .engine2d import EASE2D_MODES, PARTICLE2D_TYPES, PRIMITIVE2D_TYPES
    from .rig2d import (
        RIG2D_ACCESSORIES,
        RIG2D_ACTIONS,
        RIG2D_EXPRESSIONS,
        RIG2D_HAIR_STYLES,
        RIG2D_STYLES,
        RIG2D_VISEMES,
    )
    from .anime2d import ANIME_FX_TYPES, GHIBLI_THEMES
    from .shorts_templates import list_shorts_templates
    from .subtitles import SUBTITLE_PRESETS

    return {
        "primitives": list(PRIMITIVE2D_TYPES),
        "particles_fx": list(PARTICLE2D_TYPES),
        "anime_fx": list(ANIME_FX_TYPES),
        "ghibli_themes": list(GHIBLI_THEMES.keys()),
        "easing_modes": list(EASE2D_MODES),
        "rig2d_styles": list(RIG2D_STYLES),
        "rig2d_hair_styles": list(RIG2D_HAIR_STYLES),
        "rig2d_actions": list(RIG2D_ACTIONS),
        "rig2d_expressions": list(RIG2D_EXPRESSIONS),
        "rig2d_visemes": list(RIG2D_VISEMES),
        "rig2d_accessories": list(RIG2D_ACCESSORIES),
        "subtitle_presets": list(SUBTITLE_PRESETS.keys()),
        "shorts_templates": [t["name"] for t in list_shorts_templates()],
    }


def _load_assets3d_caps() -> dict[str, Any]:
    from .materials_v2 import PBR_MATERIAL_KINDS
    from .modeling3d import ENVIRONMENT_KITS_3D, list_3d_assets
    from .voxel_char3d import VOXEL_ACTION_CATEGORIES, VOXEL_ACTIONS, VOXEL_EXPRESSIONS, VOXEL_PRESETS, VOXEL_VISEMES

    return {
        "assets": list_3d_assets(),
        "environment_kits": dict(ENVIRONMENT_KITS_3D),
        "pbr_materials": list(PBR_MATERIAL_KINDS),
        "voxel_3d": {
            "presets": list(VOXEL_PRESETS.keys()),
            "action_count": len(VOXEL_ACTIONS),
            "action_categories": {k: list(v) for k, v in VOXEL_ACTION_CATEGORIES.items()},
            "expressions": list(VOXEL_EXPRESSIONS),
            "visemes": list(VOXEL_VISEMES),
        },
    }
