"""JSON Schema (draft 2020-12), 1.0->1.1 migration, path allowlist, and full multi-error validation."""
from __future__ import annotations

import copy
import difflib
import json
import math
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .capabilities import (
    CAMERA_MOVE_CATALOG,
    COSTUME_CATALOG,
    HAIRCUT_CATALOG,
    LAYER2D_CATALOG,
    MOOD_CATALOG,
    POST_EFFECT_CATALOG,
    SET_CATALOG,
    _load_actions,
)
from .errors import SCHEMA_VERSION

SUPPORTED_SCHEMA_VERSIONS = {"1.0", "1.1"}


def _all_valid_sets() -> set[str]:
    from .modeling3d import ENVIRONMENT_KITS_3D

    valid = set(SET_CATALOG.keys()) | set(ENVIRONMENT_KITS_3D.keys())
    for meta in SET_CATALOG.values():
        for alias in meta.get("aliases", []):
            valid.add(alias)
    return valid


def _all_valid_camera_moves() -> set[str]:
    valid = set(CAMERA_MOVE_CATALOG.keys())
    for meta in CAMERA_MOVE_CATALOG.values():
        for alias in meta.get("aliases", []):
            valid.add(alias)
    return valid


def project_schema() -> dict[str, Any]:
    """Return a JSON Schema (draft 2020-12) describing PyReels 1.1 project JSON."""
    actions = sorted(_load_actions().keys())
    moods = sorted(MOOD_CATALOG.keys())
    sets = sorted(_all_valid_sets())
    costumes = sorted(COSTUME_CATALOG.keys())
    haircuts = sorted(HAIRCUT_CATALOG.keys())
    cam_moves = sorted(_all_valid_camera_moves())
    layer_types = sorted(LAYER2D_CATALOG.keys())

    vec3 = {
        "type": "array",
        "items": {"type": "number"},
        "minItems": 3,
        "maxItems": 3,
    }
    curve_or_vec3 = {
        "oneOf": [
            vec3,
            {"type": "array", "minItems": 1},
            {
                "type": "object",
                "required": ["keys"],
                "properties": {
                    "mode": {"type": "string", "enum": ["step", "linear", "smooth", "spline", "bezier"]},
                    "keys": {"type": "array", "minItems": 1},
                },
            },
        ]
    }

    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://pyreels.local/schemas/project-1.1.schema.json",
        "title": "PyReels 1.1 Project",
        "type": "object",
        "required": ["shots"],
        "properties": {
            "schema_version": {"type": "string", "enum": ["1.0", "1.1"], "default": SCHEMA_VERSION},
            "branding": {"type": "boolean", "default": True, "description": "Show or hide the PyReels version badge overlay."},
            "mode": {"type": "string", "enum": ["3d", "motion_graphics", "2d"], "default": "3d"},
            "width": {"type": "integer", "minimum": 120, "maximum": 4096, "default": 1080},
            "height": {"type": "integer", "minimum": 120, "maximum": 4096, "default": 1920},
            "fps": {"type": "integer", "minimum": 12, "maximum": 120, "default": 30},
            "audio": {"type": ["string", "null"], "description": "Relative path under project directory."},
            "speaker": {"type":"string","description":"Actor ID for automatic global voice sync."},
            "transcript": {"type":"string"},
            "lip_sync": {"type":"boolean"},
            "voice": {"type": ["string", "null"], "description": "Relative path under project directory."},
            "environment": {"type": ["string", "null"], "description": "Relative HDR path under project directory."},
            "custom_sets": {"type": "object", "description": "Inline JSON set-builder definitions."},
            "layers": {
                "type": "array",
                "description": "Global 2D overlay layers.",
                "items": {
                    "type": "object",
                    "required": ["type"],
                    "properties": {
                        "type": {"type": "string", "enum": layer_types},
                        "start": {"type": "number", "minimum": 0},
                        "end": {"type": "number", "minimum": 0},
                    },
                },
            },
            "shots": {
                "type": "array",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "required": ["duration"],
                    "properties": {
                        "index": {"type": "string"},
                        "title": {"type": "string"},
                        "subtitle": {"type": "string"},
                        "set": {"type": "string", "enum": sets},
                        "duration": {"type": "number", "exclusiveMinimum": 0, "maximum": 300},
                        "camera": {
                            "type": "object",
                            "properties": {
                                "move": {"type": "string", "enum": cam_moves},
                                "eye": curve_or_vec3,
                                "target": curve_or_vec3,
                                "fov": {"type": "number", "minimum": 15, "maximum": 120, "default": 46},
                                "focus_actor": {"type": "string"},
                            },
                        },
                        "actors": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "id": {"type": "string"},
                                    "action": {"type": "string", "enum": actions, "default": "idle"},
                                    "mood": {
                                        "oneOf": [
                                            {"type": "string", "enum": moods},
                                            {"type": "array"},
                                        ]
                                    },
                                    "costume": {"oneOf": [{"type": "string", "enum": costumes}, {"type": "object"}]},
                                    "character": {"type": "object"},
                                    "hair": {"type": "string", "enum": haircuts},
                                    "pos": vec3,
                                    "yaw": {"type": ["number", "array", "object"]},
                                    "scale": {"type": "number", "minimum": 0.2, "maximum": 5.0},
                                    "cycles": {"type": "number", "exclusiveMinimum": 0},
                                    "bvh": {"type": "string"},
                                    "glasses": {"type": "boolean"},
                                    "pack": {"type": "boolean"},
                                    "phones": {"type": "boolean"},
                                    "preset": {"type": "string"},
                                },
                            },
                        },
                        "assets": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "required": ["src"],
                                "properties": {
                                    "id": {"type": "string"},
                                    "src": {"type": "string"},
                                    "pos": vec3,
                                    "scale": {"type": "number", "exclusiveMinimum": 0},
                                },
                            },
                        },
                        "layers": {"type": "array"},
                        "post": {
                            "type": "object",
                            "properties": {
                                k: {"type": "number", "minimum": v["range"][0], "maximum": v["range"][1]}
                                for k, v in POST_EFFECT_CATALOG.items()
                            },
                        },
                    },
                },
            },
        },
    }


def migrate_project(data: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Upgrade a 1.0 project dict to 1.1 in memory without breaking 1.0 fields."""
    notes: list[str] = []
    out = copy.deepcopy(data)
    ver = str(out.get("schema_version", "1.0"))
    if "schema_version" not in out:
        out["schema_version"] = SCHEMA_VERSION
        notes.append("Added schema_version='1.1' (migrated from legacy 1.0 format).")
    elif ver == "1.0":
        out["schema_version"] = SCHEMA_VERSION
        notes.append("Upgraded schema_version from '1.0' to '1.1'.")
    if "mode" not in out:
        out["mode"] = "3d"
    for i, shot in enumerate(out.get("shots", [])):
        if isinstance(shot, dict) and "set" not in shot:
            shot["set"] = "none" if out["mode"] == "motion_graphics" else "studio"
            notes.append(f"Shot {i}: defaulted missing 'set' to '{shot['set']}'.")
    return out, notes


def check_safe_path(raw_path: str, project_dir: Path) -> tuple[bool, str | None, Path | None]:
    """Enforce path allowlist: no URLs, no absolute escapes, must stay under project_dir."""
    if not isinstance(raw_path, str) or not raw_path.strip():
        return False, "Path must be a non-empty string.", None
    parsed = urlparse(raw_path)
    if parsed.scheme in ("http", "https", "ftp", "file", "data"):
        return False, f"Network or URI schemes are disallowed in project paths: '{raw_path}'.", None
    p = Path(raw_path)
    if p.is_absolute():
        return False, f"Absolute paths are disallowed for security: '{raw_path}'. Use a relative path inside the project folder.", None
    base = project_dir.resolve()
    resolved = (base / p).resolve()
    if not resolved.is_relative_to(base):
        return False, f"Path escapes project directory (path traversal blocked): '{raw_path}'.", None
    return True, None, resolved


def _suggest(value: str, valid_choices: set[str] | list[str]) -> list[str]:
    if not isinstance(value, str):
        return []
    return difflib.get_close_matches(value, sorted(valid_choices), n=3, cutoff=0.45)


def _err(
    pointer: str,
    message: str,
    *,
    invalid_value: Any = None,
    valid_options: list[str] | None = None,
    did_you_mean: list[str] | None = None,
) -> dict[str, Any]:
    item: dict[str, Any] = {"path": pointer, "message": message}
    if invalid_value is not None:
        item["invalid_value"] = invalid_value
    if valid_options is not None:
        item["valid_options"] = valid_options
    if did_you_mean:
        item["did_you_mean"] = did_you_mean
    return item


def _check_vec3(val: Any, pointer: str, errors: list[dict[str, Any]]) -> None:
    if not isinstance(val, list) or len(val) != 3 or not all(isinstance(v, (int, float)) for v in val):
        errors.append(_err(pointer, "Expected a 3-element numeric vector [x, y, z].", invalid_value=val))


def _check_curve_or_vec3(val: Any, pointer: str, errors: list[dict[str, Any]]) -> None:
    if isinstance(val, list):
        if len(val) == 3 and all(isinstance(v, (int, float)) for v in val):
            return
        if val and all(isinstance(row, list) and len(row) >= 2 and isinstance(row[0], (int, float)) for row in val):
            times = [row[0] for row in val]
            if any(b <= a for a, b in zip(times, times[1:])):
                errors.append(_err(pointer, "Keyframe times must be strictly increasing.", invalid_value=times))
            return
        errors.append(_err(pointer, "Expected [x,y,z] vector or keyframe list [[t,[x,y,z]], ...].", invalid_value=val))
    elif isinstance(val, dict):
        keys = val.get("keys")
        mode = val.get("mode", "bezier")
        if mode not in ("step", "linear", "smooth", "spline", "bezier"):
            errors.append(
                _err(
                    f"{pointer}/mode",
                    "Invalid curve interpolation mode.",
                    invalid_value=mode,
                    valid_options=["step", "linear", "smooth", "spline", "bezier"],
                    did_you_mean=_suggest(str(mode), ["step", "linear", "smooth", "spline", "bezier"]),
                )
            )
        if not isinstance(keys, list) or not keys:
            errors.append(_err(f"{pointer}/keys", "Curve 'keys' must be a non-empty list.", invalid_value=keys))
        else:
            times = [r[0] for r in keys if isinstance(r, list) and len(r) >= 2 and isinstance(r[0], (int, float))]
            if len(times) != len(keys):
                errors.append(_err(f"{pointer}/keys", "Each keyframe must be [time, value, ...]."))
            elif any(b <= a for a, b in zip(times, times[1:])):
                errors.append(_err(f"{pointer}/keys", "Keyframe times must be strictly increasing.", invalid_value=times))
    else:
        errors.append(_err(pointer, "Expected [x,y,z] vector, keyframe list, or curve dict.", invalid_value=val))


def validate_project(
    data: Any,
    project_dir: Path | str | None = None,
    *,
    check_files: bool = True,
) -> dict[str, Any]:
    """Validate project data and return ALL errors and warnings at once."""
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    if not isinstance(data, dict):
        return {
            "valid": False,
            "schema_version": SCHEMA_VERSION,
            "errors": [_err("/", "Project root must be a JSON object.", invalid_value=type(data).__name__)],
            "warnings": [],
            "migration_notes": [],
        }

    migrated, migration_notes = migrate_project(data)
    base_dir = Path(project_dir).resolve() if project_dir is not None else Path.cwd().resolve()

    sv = str(data.get("schema_version", "1.0"))
    if sv not in SUPPORTED_SCHEMA_VERSIONS:
        errors.append(
            _err(
                "/schema_version",
                f"Unsupported schema_version '{sv}'.",
                invalid_value=sv,
                valid_options=sorted(SUPPORTED_SCHEMA_VERSIONS),
            )
        )

    mode = migrated.get("mode", "3d")
    if mode not in ("3d", "motion_graphics", "2d"):
        errors.append(
            _err(
                "/mode",
                "Invalid project mode.",
                invalid_value=mode,
                valid_options=["3d", "motion_graphics", "2d"],
                did_you_mean=_suggest(str(mode), ["3d", "motion_graphics", "2d"]),
            )
        )

    # Top-level file paths (path allowlist)
    for key in ("audio", "voice", "environment"):
        val = migrated.get(key)
        if val is not None:
            ok, reason, resolved = check_safe_path(val, base_dir)
            if not ok:
                errors.append(_err(f"/{key}", reason or "Invalid path.", invalid_value=val))
            elif check_files and resolved is not None and not resolved.is_file():
                errors.append(_err(f"/{key}", f"Referenced file does not exist: '{val}'.", invalid_value=val))

    # Dimensions & fps
    for dim, lo, hi in (("width", 120, 4096), ("height", 120, 4096), ("fps", 12, 120)):
        if dim in migrated:
            v = migrated[dim]
            if not isinstance(v, int) or isinstance(v, bool) or not (lo <= v <= hi):
                errors.append(_err(f"/{dim}", f"'{dim}' must be an integer between {lo} and {hi}.", invalid_value=v))

    # Shots
    shots = migrated.get("shots")
    if not isinstance(shots, list) or len(shots) == 0:
        errors.append(_err("/shots", "'shots' must be a non-empty list.", invalid_value=shots))
        return {
            "valid": False,
            "schema_version": SCHEMA_VERSION,
            "errors": errors,
            "warnings": warnings,
            "migration_notes": migration_notes,
        }

    valid_actions = set(_load_actions().keys())
    valid_moods = set(MOOD_CATALOG.keys())
    valid_sets = _all_valid_sets() | set((migrated.get("custom_sets") or {}).keys())
    valid_costumes = set(COSTUME_CATALOG.keys())
    valid_haircuts = set(HAIRCUT_CATALOG.keys())
    valid_cam_moves = _all_valid_camera_moves()
    valid_layers = set(LAYER2D_CATALOG.keys())

    total_duration = 0.0
    if not isinstance(migrated.get('lip_sync',True),bool):errors.append(_err('/lip_sync','Use a boolean.'))
    if not isinstance(migrated.get('transcript',''),str):errors.append(_err('/transcript','Expected text.'))
    speakers=set()
    for si, shot in enumerate(shots):
        sp = f"/shots/{si}"
        if not isinstance(shot, dict):
            errors.append(_err(sp, "Shot must be a JSON object.", invalid_value=type(shot).__name__))
            continue

        dur = shot.get("duration")
        if not isinstance(dur, (int, float)) or isinstance(dur, bool) or not math.isfinite(dur) or dur <= 0:
            errors.append(_err(f"{sp}/duration", "Shot 'duration' must be a positive number (seconds).", invalid_value=dur))
        else:
            total_duration += float(dur)

        sname = shot.get("set")
        if sname not in valid_sets:
            errors.append(
                _err(
                    f"{sp}/set",
                    f"Unknown set '{sname}'.",
                    invalid_value=sname,
                    valid_options=sorted(valid_sets),
                    did_you_mean=_suggest(str(sname), valid_sets),
                )
            )

        # Camera
        cam = shot.get("camera")
        if cam is not None:
            if not isinstance(cam, dict):
                errors.append(_err(f"{sp}/camera", "'camera' must be an object.", invalid_value=type(cam).__name__))
            else:
                if "move" in cam and cam["move"] is not None:
                    mv = cam["move"]
                    if mv not in valid_cam_moves:
                        errors.append(
                            _err(
                                f"{sp}/camera/move",
                                f"Unknown camera move '{mv}'.",
                                invalid_value=mv,
                                valid_options=sorted(valid_cam_moves),
                                did_you_mean=_suggest(str(mv), valid_cam_moves),
                            )
                        )
                if "eye" in cam:
                    _check_curve_or_vec3(cam["eye"], f"{sp}/camera/eye", errors)
                if "target" in cam:
                    _check_curve_or_vec3(cam["target"], f"{sp}/camera/target", errors)
                if "fov" in cam:
                    fov = cam["fov"]
                    if not isinstance(fov, (int, float)) or not (15 <= fov <= 120):
                        errors.append(_err(f"{sp}/camera/fov", "Camera 'fov' must be between 15 and 120 degrees.", invalid_value=fov))
        elif mode != "motion_graphics" and sname != "none":
            errors.append(_err(f"{sp}/camera", "Missing 'camera' object for 3D shot."))

        # Actors
        actors = shot.get("actors", [])
        if not isinstance(actors, list):
            errors.append(_err(f"{sp}/actors", "'actors' must be a list.", invalid_value=type(actors).__name__))
            actors = []
        ids=[a.get('id') for a in actors if isinstance(a,dict) and isinstance(a.get('id'),str)]
        speakers.update(ids)
        if 'speaker' in shot and shot['speaker'] not in ids:errors.append(_err(sp+'/speaker','Unknown actor for this shot.'))
        for ai, actor in enumerate(actors):
            ap = f"{sp}/actors/{ai}"
            if not isinstance(actor, dict):
                errors.append(_err(ap, "Actor must be an object.", invalid_value=type(actor).__name__))
                continue
            intensity=actor.get('speech_intensity',1.)
            if type(intensity) not in (int,float) or not 0<=intensity<=1.5:
                errors.append(_err(ap+'/speech_intensity','Use 0 to 1.5'))
            if 'speak' in actor and not isinstance(actor['speak'],bool):
                errors.append(_err(ap+'/speak','Use a boolean.'))
            if 'speech' in actor:
                intervals=actor['speech']
                if not isinstance(intervals,list) or not all(isinstance(row,list) and len(row)==2 and all(type(n) in (float,int) and math.isfinite(n) for n in row) and 0<=row[0]<row[1] for row in intervals):
                    errors.append(_err(ap+'/speech','Expected [[start,end], ...] in shot seconds.'))
            act = actor.get("action", "idle")
            if act not in valid_actions:
                errors.append(
                    _err(
                        f"{ap}/action",
                        f"Unknown action '{act}'.",
                        invalid_value=act,
                        valid_options=sorted(valid_actions),
                        did_you_mean=_suggest(str(act), valid_actions),
                    )
                )
            mood = actor.get("mood")
            if isinstance(mood, str) and mood not in valid_moods:
                errors.append(
                    _err(
                        f"{ap}/mood",
                        f"Unknown mood '{mood}'.",
                        invalid_value=mood,
                        valid_options=sorted(valid_moods),
                        did_you_mean=_suggest(mood, valid_moods),
                    )
                )
            elif isinstance(mood, list):
                for mi, entry in enumerate(mood):
                    if not (isinstance(entry, list) and len(entry) >= 2 and isinstance(entry[0], (int, float))):
                        errors.append(_err(f"{ap}/mood/{mi}", "Mood keyframe must be [time, mood_name].", invalid_value=entry))
                    elif entry[1] not in valid_moods:
                        errors.append(
                            _err(
                                f"{ap}/mood/{mi}/1",
                                f"Unknown mood '{entry[1]}'.",
                                invalid_value=entry[1],
                                valid_options=sorted(valid_moods),
                                did_you_mean=_suggest(str(entry[1]), valid_moods),
                            )
                        )
            if "character" in actor:
                from .character import validate_character,CHARACTER_PRESETS
                char=actor["character"]
                if not isinstance(char,dict) or any(not isinstance(char.get(k,{}),dict) for k in ('appearance','anatomy','face','clothing','accessories')):
                    errors.append(_err(ap+'/character','Expected a character object with object-valued sections.'))
                else:
                    if "preset" in char and (not isinstance(char["preset"],str) or char["preset"] not in CHARACTER_PRESETS):
                        errors.append(_err(ap+'/character/preset','Unknown character preset.'))
                    for issue in validate_character(char)['errors']:
                        errors.append(_err(ap+'/character'+issue['path'],issue['message']))
            costume = actor.get("costume")
            if isinstance(costume, str) and costume not in valid_costumes:
                errors.append(
                    _err(
                        f"{ap}/costume",
                        f"Unknown costume '{costume}'.",
                        invalid_value=costume,
                        valid_options=sorted(valid_costumes),
                        did_you_mean=_suggest(costume, valid_costumes),
                    )
                )
            hair = actor.get("hair")
            if hair is not None and hair not in valid_haircuts:
                errors.append(
                    _err(
                        f"{ap}/hair",
                        f"Unknown haircut '{hair}'.",
                        invalid_value=hair,
                        valid_options=sorted(valid_haircuts),
                        did_you_mean=_suggest(str(hair), valid_haircuts),
                    )
                )
            if "pos" in actor:
                _check_vec3(actor["pos"], f"{ap}/pos", errors)
            if "bvh" in actor and actor["bvh"] is not None:
                ok, reason, resolved = check_safe_path(actor["bvh"], base_dir)
                if not ok:
                    errors.append(_err(f"{ap}/bvh", reason or "Invalid BVH path.", invalid_value=actor["bvh"]))
                elif check_files and resolved is not None and not resolved.is_file():
                    errors.append(_err(f"{ap}/bvh", f"BVH file not found: '{actor['bvh']}'.", invalid_value=actor["bvh"]))

        # Assets (glTF / GLB or procedural asset3d + materials_v2)
        from .materials_v2 import PBR_MATERIAL_KINDS
        from .modeling3d import ASSETS_3D_CATALOG

        assets = shot.get("assets", [])
        if not isinstance(assets, list):
            errors.append(_err(f"{sp}/assets", "'assets' must be a list."))
            assets = []
        for gi, asset in enumerate(assets):
            gp = f"{sp}/assets/{gi}"
            if not isinstance(asset, dict):
                errors.append(_err(gp, "Asset must be an object."))
                continue
            if "asset3d" in asset:
                a3d = str(asset["asset3d"]).strip().lower()
                a3d_norm = a3d[5:] if a3d.startswith("prop_") and a3d[5:] in ASSETS_3D_CATALOG else a3d
                if a3d_norm not in ASSETS_3D_CATALOG:
                    valid_a3d = sorted(ASSETS_3D_CATALOG.keys())
                    errors.append(_err(f"{gp}/asset3d", f"Unknown procedural 3D asset '{asset['asset3d']}'.", invalid_value=asset["asset3d"], valid_options=valid_a3d, did_you_mean=_suggest(a3d, valid_a3d)))
                mat = asset.get("material")
                if mat is not None and str(mat).strip().lower() not in PBR_MATERIAL_KINDS:
                    errors.append(_err(f"{gp}/material", f"Unknown procedural PBR material '{mat}'.", invalid_value=mat, valid_options=list(PBR_MATERIAL_KINDS)))
                continue
            src = asset.get("src")
            ok, reason, resolved = check_safe_path(src, base_dir)
            if not ok:
                errors.append(_err(f"{gp}/src", reason or "Invalid asset path.", invalid_value=src))
            elif check_files and resolved is not None:
                if not resolved.is_file():
                    errors.append(_err(f"{gp}/src", f"Asset file not found: '{src}'.", invalid_value=src))
                elif resolved.suffix.lower() in (".gltf", ".glb"):
                    from .gltf import inspect_gltf

                    info = inspect_gltf(resolved)
                    for w in info.get("warnings", []):
                        warnings.append({"path": f"{gp}/src", "message": w})
                    for e in info.get("errors", []):
                        errors.append(_err(f"{gp}/src", e, invalid_value=src))

        # Post effects
        post = shot.get("post")
        if post is not None:
            if not isinstance(post, dict):
                errors.append(_err(f"{sp}/post", "'post' must be an object."))
            else:
                for pk, pv in post.items():
                    if pk not in POST_EFFECT_CATALOG:
                        warnings.append(
                            {
                                "path": f"{sp}/post/{pk}",
                                "message": f"Unknown post parameter '{pk}'.",
                                "did_you_mean": _suggest(pk, POST_EFFECT_CATALOG.keys()),
                            }
                        )
                    elif not isinstance(pv, (int, float)) or isinstance(pv, bool):
                        errors.append(_err(f"{sp}/post/{pk}", f"Post parameter '{pk}' must be numeric.", invalid_value=pv))
                    else:
                        lo, hi = POST_EFFECT_CATALOG[pk]["range"]
                        if not (lo <= pv <= hi):
                            errors.append(
                                _err(
                                    f"{sp}/post/{pk}",
                                    f"Post parameter '{pk}' out of range [{lo}, {hi}].",
                                    invalid_value=pv,
                                )
                            )

        # Shot-level 2D layers
        for li, layer in enumerate(shot.get("layers", []) or []):
            lp = f"{sp}/layers/{li}"
            if not isinstance(layer, dict):
                errors.append(_err(lp, "2D layer must be an object."))
                continue
            ltype = layer.get("type")
            if ltype not in valid_layers:
                errors.append(
                    _err(
                        f"{lp}/type",
                        f"Unknown 2D layer type '{ltype}'.",
                        invalid_value=ltype,
                        valid_options=sorted(valid_layers),
                        did_you_mean=_suggest(str(ltype), valid_layers),
                    )
                )
            if ltype == "image" and "src" in layer:
                ok, reason, resolved = check_safe_path(layer["src"], base_dir)
                if not ok:
                    errors.append(_err(f"{lp}/src", reason or "Invalid image path.", invalid_value=layer["src"]))
                elif check_files and resolved is not None and not resolved.is_file():
                    errors.append(_err(f"{lp}/src", f"Overlay image not found: '{layer['src']}'.", invalid_value=layer["src"]))

    # Top-level 2D layers
    for li, layer in enumerate(migrated.get("layers", []) or []):
        lp = f"/layers/{li}"
        if not isinstance(layer, dict):
            errors.append(_err(lp, "2D layer must be an object."))
            continue
        ltype = layer.get("type")
        if ltype not in valid_layers:
            errors.append(
                _err(
                    f"{lp}/type",
                    f"Unknown 2D layer type '{ltype}'.",
                    invalid_value=ltype,
                    valid_options=sorted(valid_layers),
                    did_you_mean=_suggest(str(ltype), valid_layers),
                )
            )

    if 'speaker' in migrated and (not isinstance(migrated['speaker'],str) or migrated['speaker'] not in speakers):
        errors.append(_err('/speaker','Expected the ID of an actor in this project.'))
    from .limits import duration, RECOMMENDED_SECONDS
    if shots and not any('/duration' in str(e.get('path','')) for e in errors) and all(isinstance(s,dict) for s in shots):
        try:total_duration=duration(shots)
        except ValueError as exc:errors.append(_err('/shots',str(exc)))
    if RECOMMENDED_SECONDS < total_duration <= 300:
        warnings.append(
            {
                "path": "/shots",
                "message": f"Total duration is {total_duration:.2f}s (recommended 60s, maximum 300s).",
            }
        )

    return {
        "valid": len(errors) == 0,
        "schema_version": SCHEMA_VERSION,
        "shot_count": len(shots),
        "total_duration_s": round(total_duration, 3),
        "errors": errors,
        "warnings": warnings,
        "migration_notes": migration_notes,
    }


def load_and_validate(project_path: Path | str, *, check_files: bool = True) -> tuple[dict[str, Any], dict[str, Any]]:
    path = Path(project_path).resolve()
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    report = validate_project(raw, path.parent, check_files=check_files)
    migrated, _ = migrate_project(raw) if isinstance(raw, dict) else ({}, [])
    return migrated, report
