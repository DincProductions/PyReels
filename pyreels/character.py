"""Character System 2.0 — Parametric multi-style character generator with persistent JSON identity."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .backends import get_backend
from .people import PEOPLE,FABRICS,preset,year,actor_profile

CHARACTER_STYLES = (
    "blocky",
    "stylized_cartoon",
    "low_poly",
    "semi_realistic",
    "gltf",
)

HEAD_SHAPES = ("oval", "round", "square", "angular")
JAW_STRUCTURES = ("soft", "balanced", "strong")
BROW_SHAPES = ("arched", "flat", "thick", "thin")
HAIRCUTS = ("swept", "crop", "curls", "ponytail", "buzz", "bob", "bun", "silver", "tuft", "pigtails")
OUTER_LAYERS = ("none", "hoodie", "jacket", "vest", "coat")
BOTTOMS_STYLES = ("jeans", "cargo", "trousers", "shorts")
FOOTWEAR_STYLES = ("sneakers", "boots", "formal_shoes")
HAT_STYLES = ("none", "beanie", "cap")

BUILD_SCALES = {
    "slim": 0.94,
    "average": 1.0,
    "athletic": 1.05,
    "heavy": 1.12,
}

STYLE_PROFILES: dict[str, dict[str, Any]] = {
    "blocky": {"head_scale": (1.0, 1.0, 1.0), "limb_roundness": 0.35, "roughness": 0.62, "body_mesh": "soft"},
    "stylized_cartoon": {"head_scale": (1.14, 1.10, 1.08), "limb_roundness": 0.85, "roughness": 0.56, "body_mesh": "soft"},
    "low_poly": {"head_scale": (0.96, 1.02, 0.96), "limb_roundness": 0.15, "roughness": 0.74, "body_mesh": "rbox"},
    "semi_realistic": {"head_scale": (0.86, 0.96, 0.90), "limb_roundness": 0.72, "roughness": 0.52, "body_mesh": "soft"},
    "gltf": {"head_scale": (1.0, 1.0, 1.0), "limb_roundness": 1.0, "roughness": 0.55, "body_mesh": "gltf"},
}

CHARACTER_PRESETS: dict[str, dict[str, Any]] = {
    "josh": {
        "name": "Josh",
        "style": "blocky",
        "build": "average",
        "height": 1.0,
        "weight": 1.0,
        "muscle_density": 0.35,
        "shoulder_width": 1.0,
        "arm_length": 1.0,
        "leg_length": 1.0,
        "head_shape": "square",
        "jaw_structure": "balanced",
        "eye_size": 1.0,
        "eye_spacing": 1.0,
        "brow_shape": "arched",
        "nose_size": 0.9,
        "mouth_width": 1.0,
        "shirt": (0.033, 0.624, 0.656),
        "trim": (0.021, 0.32, 0.39),
        "edge": (0.14, 0.83, 0.79),
        "jeans": (0.095, 0.125, 0.195),
        "shoes": (0.89, 0.10, 0.14),
        "hair": (0.365, 0.155, 0.085),
        "skin": (0.97, 0.76, 0.575),
        "eyes": (131, 65, 24),
        "freckles": True,
        "haircut": "swept",
        "outer_layer": "hoodie",
        "bottoms": "jeans",
        "footwear": "sneakers",
        "hat": "none",
        "glasses": False,
    },
    "night": {
        "name": "Night",
        "style": "stylized_cartoon",
        "build": "average",
        "height": 0.98,
        "weight": 0.95,
        "muscle_density": 0.3,
        "shoulder_width": 0.96,
        "arm_length": 1.0,
        "leg_length": 1.02,
        "head_shape": "oval",
        "jaw_structure": "soft",
        "eye_size": 1.12,
        "eye_spacing": 1.0,
        "brow_shape": "thin",
        "nose_size": 0.85,
        "mouth_width": 0.95,
        "shirt": (0.21, 0.17, 0.46),
        "trim": (0.094, 0.083, 0.26),
        "edge": (0.83, 0.61, 1.0),
        "jeans": (0.12, 0.105, 0.19),
        "shoes": (0.34, 0.24, 0.61),
        "hair": (0.155, 0.085, 0.082),
        "skin": (0.72, 0.45, 0.32),
        "eyes": (44, 87, 98),
        "freckles": False,
        "haircut": "curls",
        "outer_layer": "jacket",
        "bottoms": "cargo",
        "footwear": "boots",
        "hat": "none",
        "glasses": True,
    },
    "athletic": {
        "name": "Athletic",
        "style": "semi_realistic",
        "build": "athletic",
        "height": 1.06,
        "weight": 1.04,
        "muscle_density": 0.82,
        "shoulder_width": 1.14,
        "arm_length": 1.04,
        "leg_length": 1.05,
        "head_shape": "angular",
        "jaw_structure": "strong",
        "eye_size": 0.95,
        "eye_spacing": 1.0,
        "brow_shape": "thick",
        "nose_size": 1.05,
        "mouth_width": 1.02,
        "shirt": (0.86, 0.20, 0.18),
        "trim": (0.16, 0.18, 0.24),
        "edge": (0.98, 0.82, 0.22),
        "jeans": (0.11, 0.13, 0.17),
        "shoes": (0.95, 0.95, 0.96),
        "hair": (0.12, 0.09, 0.08),
        "skin": (0.88, 0.66, 0.50),
        "eyes": (55, 92, 62),
        "freckles": False,
        "haircut": "crop",
        "outer_layer": "vest",
        "bottoms": "cargo",
        "footwear": "sneakers",
        "hat": "none",
        "glasses": False,
    },
    "formal": {
        "name": "Formal",
        "style": "semi_realistic",
        "build": "average",
        "height": 1.03,
        "weight": 0.98,
        "muscle_density": 0.4,
        "shoulder_width": 1.04,
        "arm_length": 1.0,
        "leg_length": 1.03,
        "head_shape": "oval",
        "jaw_structure": "balanced",
        "eye_size": 0.95,
        "eye_spacing": 1.0,
        "brow_shape": "flat",
        "nose_size": 1.0,
        "mouth_width": 0.98,
        "shirt": (0.14, 0.17, 0.24),
        "trim": (0.90, 0.92, 0.95),
        "edge": (0.76, 0.18, 0.22),
        "jeans": (0.09, 0.10, 0.13),
        "shoes": (0.12, 0.09, 0.08),
        "hair": (0.22, 0.14, 0.09),
        "skin": (0.94, 0.74, 0.58),
        "eyes": (56, 86, 132),
        "freckles": False,
        "haircut": "swept",
        "outer_layer": "coat",
        "bottoms": "trousers",
        "footwear": "formal_shoes",
        "hat": "none",
        "glasses": True,
    },
    "streetwear": {
        "name": "Streetwear",
        "style": "stylized_cartoon",
        "build": "slim",
        "height": 0.97,
        "weight": 0.92,
        "muscle_density": 0.3,
        "shoulder_width": 0.98,
        "arm_length": 1.0,
        "leg_length": 1.0,
        "head_shape": "round",
        "jaw_structure": "soft",
        "eye_size": 1.1,
        "eye_spacing": 1.02,
        "brow_shape": "arched",
        "nose_size": 0.9,
        "mouth_width": 1.04,
        "shirt": (0.95, 0.54, 0.12),
        "trim": (0.12, 0.12, 0.15),
        "edge": (0.18, 0.92, 0.78),
        "jeans": (0.18, 0.21, 0.16),
        "shoes": (0.96, 0.82, 0.18),
        "hair": (0.10, 0.10, 0.12),
        "skin": (0.64, 0.42, 0.30),
        "eyes": (78, 52, 34),
        "freckles": False,
        "haircut": "curls",
        "outer_layer": "jacket",
        "bottoms": "cargo",
        "footwear": "sneakers",
        "hat": "beanie",
        "glasses": False,
    },
    "survivor": {
        "name": "Survivor",
        "style": "semi_realistic",
        "build": "athletic",
        "height": 1.02,
        "weight": 0.96,
        "muscle_density": 0.62,
        "shoulder_width": 1.05,
        "arm_length": 1.02,
        "leg_length": 1.03,
        "head_shape": "angular",
        "jaw_structure": "strong",
        "eye_size": 0.98,
        "eye_spacing": 1.0,
        "brow_shape": "flat",
        "nose_size": 1.0,
        "mouth_width": 0.98,
        "shirt": (0.18, 0.26, 0.22),
        "trim": (0.11, 0.14, 0.13),
        "edge": (0.78, 0.58, 0.24),
        "jeans": (0.16, 0.15, 0.13),
        "shoes": (0.22, 0.16, 0.11),
        "hair": (0.18, 0.12, 0.08),
        "skin": (0.86, 0.68, 0.54),
        "eyes": (72, 102, 84),
        "freckles": False,
        "haircut": "crop",
        "outer_layer": "jacket",
        "bottoms": "cargo",
        "footwear": "boots",
        "hat": "none",
        "glasses": False,
    },
}


CHARACTER_PRESETS.update({key:{**CHARACTER_PRESETS['josh'],**preset(key)} for key in PEOPLE})


def _to_rgb01(val: Any, default: tuple[float, float, float]) -> tuple[float, float, float]:
    if isinstance(val, str) and val.startswith("#") and len(val) == 7:
        return (int(val[1:3], 16) / 255.0, int(val[3:5], 16) / 255.0, int(val[5:7], 16) / 255.0)
    if isinstance(val, (list, tuple)) and len(val) == 3:
        nums = [float(x) for x in val]
        if any(x > 1.0 for x in nums):
            nums = [x / 255.0 for x in nums]
        return (max(0.0, min(1.0, nums[0])), max(0.0, min(1.0, nums[1])), max(0.0, min(1.0, nums[2])))
    return default


def _to_rgb255(val: Any, default: tuple[int, int, int]) -> tuple[int, int, int]:
    if isinstance(val, str) and val.startswith("#") and len(val) == 7:
        return (int(val[1:3], 16), int(val[3:5], 16), int(val[5:7], 16))
    if isinstance(val, (list, tuple)) and len(val) == 3:
        nums = [float(x) for x in val]
        if all(0.0 <= x <= 1.0 for x in nums):
            nums = [x * 255.0 for x in nums]
        return (int(round(nums[0])), int(round(nums[1])), int(round(nums[2])))
    return default


def _clamp(val: Any, lo: float, hi: float, default: float) -> float:
    try:
        return max(lo, min(hi, float(val)))
    except (TypeError, ValueError):
        return default


def _legacy_haircut(haircut: str) -> str:
    """Map v1.2 extended haircuts to town rig base haircut when using legacy procedural rig."""
    if haircut in ("swept", "crop", "curls"):
        return haircut
    return {"ponytail": "swept", "buzz": "crop", "bob": "curls"}.get(haircut, "swept")


@dataclass
class CharacterSpec:
    # Identity & style
    character_id: str = ""
    name: str = "Character"
    style: str = "blocky"
    gltf_src: str | None = None
    beard: str = 'auto'
    wrinkles: float | None = None
    age: float = 30
    gender: str = "neutral"
    fabric: str = "knit"
    # Anatomy & body proportions
    build: str = "average"
    height: float = 1.0
    weight: float = 1.0
    muscle_density: float = 0.35
    shoulder_width: float = 1.0
    arm_length: float = 1.0
    leg_length: float = 1.0
    # Head & facial structure
    head_shape: str = "oval"
    jaw_structure: str = "balanced"
    eye_size: float = 1.0
    eye_spacing: float = 1.0
    brow_shape: str = "arched"
    nose_size: float = 1.0
    mouth_width: float = 1.0
    # Clothing & accessories
    haircut: str = "swept"
    outer_layer: str = "hoodie"
    bottoms: str = "jeans"
    footwear: str = "sneakers"
    hat: str = "none"
    pack: bool = False
    headphones: bool = False
    watch: bool = False
    # Runtime costume object (compatible with TownBackend)
    costume: Any = field(default_factory=lambda: get_backend("town").get_costume_class()())

    def __post_init__(self) -> None:
        if not self.character_id:
            sig = f"{self.name}|{self.age}|{self.gender}|{self.style}|{self.head_shape}|{self.haircut}|{self.height:.2f}|{self.costume.skin}"
            self.character_id = "chr_" + hashlib.sha1(sig.encode("utf-8")).hexdigest()[:10]

    @property
    def scale_multiplier(self) -> float:
        return round(BUILD_SCALES.get(self.build, 1.0) * self.height, 4)

    def proportion_modifiers(self) -> dict[str, Any]:
        """Compute per-region 3D proportion & material modifiers shared across styles."""
        prof = STYLE_PROFILES.get(self.style, STYLE_PROFILES["blocky"])
        hs = prof["head_scale"]
        shape_mod = {
            "oval": (0.94, 1.06, 0.96),
            "round": (1.06, 1.0, 1.04),
            "square": (1.02, 0.98, 1.0),
            "angular": (0.92, 1.05, 0.98),
        }.get(self.head_shape, (1.0, 1.0, 1.0))
        torso_w = self.weight * (0.92 + 0.16 * self.muscle_density) * self.shoulder_width
        torso_d = self.weight * (0.94 + 0.12 * self.muscle_density)
        return {
            "style": self.style,
            "height": self.height,
            "torso_scale": (round(torso_w, 3), 1.0, round(torso_d, 3)),
            "shoulder_width": round(self.shoulder_width, 3),
            "arm_length": round(self.arm_length, 3),
            "leg_length": round(self.leg_length, 3),
            "head_scale": tuple(round(a * b, 3) for a, b in zip(hs, shape_mod)),
            "roughness": prof["roughness"],
            "body_mesh": prof["body_mesh"],
            "outer_layer": self.outer_layer,
            "footwear": self.footwear,
            "hat": self.hat,
        }

    def facial_anatomy(self) -> dict[str, Any]:
        """Return persistent facial feature geometry parameters for Facial Animation Engine."""
        return {
            "head_shape": self.head_shape,
            "jaw_structure": self.jaw_structure,
            "eye_size": self.eye_size,
            "eye_spacing": self.eye_spacing,
            "brow_shape": self.brow_shape,
            "nose_size": self.nose_size,
            "mouth_width": self.mouth_width,
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "1.2",
            "character_id": self.character_id,
            "name": self.name,
            "style": self.style,
            "gltf_src": self.gltf_src,
            "anatomy": {
                "age": self.age, "gender": self.gender,
                "build": self.build,
                "height": self.height,
                "weight": self.weight,
                "muscle_density": self.muscle_density,
                "shoulder_width": self.shoulder_width,
                "arm_length": self.arm_length,
                "leg_length": self.leg_length,
            },
            "face": self.facial_anatomy(),
            "appearance": {
                "haircut": self.haircut, "beard":self.beard, "wrinkles":self.wrinkles,
                "hair_color": list(self.costume.hair),
                "skin_color": list(self.costume.skin),
                "eye_color": list(self.costume.eyes),
                "freckles": bool(self.costume.freckles),
            },
            "clothing": {
                "fabric": self.fabric,
                "shirt": list(self.costume.shirt),
                "trim": list(self.costume.trim),
                "edge": list(self.costume.edge),
                "jeans": list(self.costume.jeans),
                "shoes": list(self.costume.shoes),
                "outer_layer": self.outer_layer,
                "bottoms": self.bottoms,
                "footwear": self.footwear,
            },
            "accessories": {
                "glasses": bool(self.costume.glasses),
                "pack": self.pack,
                "headphones": self.headphones,
                "hat": self.hat,
                "watch": self.watch,
            },
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CharacterSpec":
        flat: dict[str, Any] = {}
        for k in ("character_id", "name", "style", "gltf_src", "preset"):
            if k in data:
                flat[k] = data[k]
        for section in ("anatomy", "face", "appearance", "clothing", "accessories"):
            sub = data.get(section)
            if isinstance(sub, dict):
                flat.update(sub)
        # Allow flat keys as well
        for k, v in data.items():
            if k not in ("anatomy", "face", "appearance", "clothing", "accessories", "schema_version"):
                flat.setdefault(k, v)
        if "hair_color" in flat:
            flat["hair"] = flat["hair_color"]
        if "skin_color" in flat:
            flat["skin"] = flat["skin_color"]
        if "eye_color" in flat:
            flat["eyes"] = flat["eye_color"]
        return build_character({"character": flat})


def validate_character(data: Any) -> dict[str, Any]:
    """Validate a Character System 2.0 JSON object and report all errors."""
    errors: list[dict[str, Any]] = []
    if not isinstance(data, dict):
        return {"valid": False, "errors": [{"path": "/", "message": "Character definition must be a JSON object."}]}

    style = data.get("style", "blocky")
    if style not in CHARACTER_STYLES:
        errors.append({"path": "/style", "message": f"Invalid style '{style}'.", "valid_options": list(CHARACTER_STYLES)})
    if style == "gltf" and not data.get("gltf_src"):
        errors.append({"path": "/gltf_src", "message": "style='gltf' requires 'gltf_src'."})

    anat = data.get("anatomy", data)
    try:year(anat.get('age',data.get('age',30)))
    except ValueError as exc:errors.append({'path':'/anatomy/age','message':str(exc)})
    if anat.get('gender',data.get('gender','neutral')) not in ('female','male','neutral'):
        errors.append({'path':'/anatomy/gender','message':'Use female, male or neutral'})
    if data.get('clothing',data).get('fabric',data.get('fabric','knit')) not in FABRICS:
        errors.append({'path':'/clothing/fabric','message':'Invalid fabric','valid_options':list(FABRICS)})
    for k, lo, hi in (
        ("height", 0.65, 1.45),
        ("weight", 0.65, 1.55),
        ("muscle_density", 0.0, 1.0),
        ("shoulder_width", 0.75, 1.40),
        ("arm_length", 0.80, 1.25),
        ("leg_length", 0.80, 1.25),
    ):
        if k in anat:
            v = anat[k]
            if not isinstance(v, (int, float)) or not (lo <= float(v) <= hi):
                errors.append({"path": f"/anatomy/{k}", "message": f"'{k}' must be in [{lo}, {hi}].", "invalid_value": v})

    face = data.get("face", data)
    if "head_shape" in face and face["head_shape"] not in HEAD_SHAPES:
        errors.append({"path": "/face/head_shape", "message": "Invalid head_shape.", "valid_options": list(HEAD_SHAPES)})
    if "jaw_structure" in face and face["jaw_structure"] not in JAW_STRUCTURES:
        errors.append({"path": "/face/jaw_structure", "message": "Invalid jaw_structure.", "valid_options": list(JAW_STRUCTURES)})
    if "brow_shape" in face and face["brow_shape"] not in BROW_SHAPES:
        errors.append({"path": "/face/brow_shape", "message": "Invalid brow_shape.", "valid_options": list(BROW_SHAPES)})

    app = data.get("appearance", data)
    if anat.get('build',data.get('build','average')) not in tuple(BUILD_SCALES):
        errors.append(dict(path='/anatomy/build',message='Unknown build'))
    if app.get("beard","auto") not in ('auto','none','stubble','short','full'):
        errors.append(dict(path='/appearance/beard',message='Unknown beard'))
    w=app.get('wrinkles')
    if w is not None and (type(w) not in (int,float) or not 0<=w<=1):
        errors.append(dict(path='/appearance/wrinkles',message='Use 0 to 1 or null'))
    if "haircut" in app and app["haircut"] not in HAIRCUTS:
        errors.append({"path": "/appearance/haircut", "message": "Invalid haircut.", "valid_options": list(HAIRCUTS)})

    cloth = data.get("clothing", data)
    if "outer_layer" in cloth and cloth["outer_layer"] not in OUTER_LAYERS:
        errors.append({"path": "/clothing/outer_layer", "message": "Invalid outer_layer.", "valid_options": list(OUTER_LAYERS)})
    if "bottoms" in cloth and cloth["bottoms"] not in BOTTOMS_STYLES:
        errors.append({"path": "/clothing/bottoms", "message": "Invalid bottoms.", "valid_options": list(BOTTOMS_STYLES)})
    if "footwear" in cloth and cloth["footwear"] not in FOOTWEAR_STYLES:
        errors.append({"path": "/clothing/footwear", "message": "Invalid footwear.", "valid_options": list(FOOTWEAR_STYLES)})

    acc = data.get("accessories", data)
    if "hat" in acc and acc["hat"] not in HAT_STYLES:
        errors.append({"path": "/accessories/hat", "message": "Invalid hat.", "valid_options": list(HAT_STYLES)})

    return {"valid": len(errors) == 0, "errors": errors}


def save_character(spec: CharacterSpec, path: Path | str) -> Path:
    out = Path(path).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(spec.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def load_character(path: Path | str) -> CharacterSpec:
    p = Path(path).resolve()
    data = json.loads(p.read_text(encoding="utf-8-sig"))
    return CharacterSpec.from_dict(data)


def build_character(actor_cfg: dict[str, Any]) -> CharacterSpec:
    """Create a parametric CharacterSpec from actor config ('character' or 'costume' preset/dict)."""
    Costume = get_backend("town").get_costume_class()
    base_key = "josh"
    if isinstance(actor_cfg.get("costume"), str) and actor_cfg["costume"] in CHARACTER_PRESETS:
        base_key = actor_cfg["costume"]

    char_dict: dict[str, Any] = {}
    if isinstance(actor_cfg.get("costume"), dict):
        char_dict.update(actor_cfg["costume"])
    if isinstance(actor_cfg.get("character"), dict):
        c_raw = actor_cfg["character"]
        if c_raw.get("preset") in CHARACTER_PRESETS:
            base_key = c_raw["preset"]
        # Flatten nested v1.2 sections if passed inline
        for sec in ("anatomy", "face", "appearance", "clothing", "accessories"):
            if isinstance(c_raw.get(sec), dict):
                char_dict.update(c_raw[sec])
        char_dict.update({k: v for k, v in c_raw.items() if k not in ("anatomy", "face", "appearance", "clothing", "accessories")})

    if 'preset' not in char_dict and 'costume' not in actor_cfg and ('age' in char_dict or 'gender' in char_dict):
        base_key=actor_profile(year(char_dict.get('age',30)),char_dict.get('gender'))
    merged = dict(CHARACTER_PRESETS[base_key])
    merged.update(char_dict)
    if year(merged.get('age',30))>45:
        if not any(k in char_dict for k in ('hair_color','hair')) and base_key in PEOPLE:
            grey=min(1.,(year(merged['age'])-45)/32)
            merged['hair']=[v*(1-grey)+.86*grey for v in _to_rgb01(merged['hair'],(.25,.16,.1))]
    if "hair_color" in merged:
        merged["hair"] = merged["hair_color"]
    if "skin_color" in merged:
        merged["skin"] = merged["skin_color"]
    if "eye_color" in merged:
        merged["eyes"] = merged["eye_color"]

    for key,value in actor_cfg.get("colors",{}).items():
        if key in ("shirt","trim","edge","jeans","shoes","skin","hair","eyes"):merged[key]=value
    if "hair" in actor_cfg and isinstance(actor_cfg["hair"], str):
        merged["haircut"] = actor_cfg["hair"]
    if "glasses" in actor_cfg:
        merged["glasses"] = bool(actor_cfg["glasses"])

    haircut = str(merged.get("haircut", "swept"))
    style = str(merged.get("style", "blocky"))
    if style not in CHARACTER_STYLES:
        style = "blocky"

    costume = Costume(
        shirt=_to_rgb01(merged.get("shirt"), CHARACTER_PRESETS[base_key]["shirt"]),
        trim=_to_rgb01(merged.get("trim"), CHARACTER_PRESETS[base_key]["trim"]),
        edge=_to_rgb01(merged.get("edge"), CHARACTER_PRESETS[base_key]["edge"]),
        jeans=_to_rgb01(merged.get("jeans"), CHARACTER_PRESETS[base_key]["jeans"]),
        shoes=_to_rgb01(merged.get("shoes"), CHARACTER_PRESETS[base_key]["shoes"]),
        hair=_to_rgb01(merged.get("hair"), CHARACTER_PRESETS[base_key]["hair"]),
        skin=_to_rgb01(merged.get("skin"), CHARACTER_PRESETS[base_key]["skin"]),
        eyes=_to_rgb255(merged.get("eyes"), CHARACTER_PRESETS[base_key]["eyes"]),
        freckles=bool(merged.get("freckles", False)),
        haircut=haircut,
        glasses=bool(merged.get("glasses", False)),
    )
    return CharacterSpec(
        character_id=str(merged.get("character_id", "")),
        name=str(merged.get("name", actor_cfg.get("id", base_key.title()))),
        style=style,
        beard=merged.get('beard','auto'),wrinkles=merged.get('wrinkles'),
        age=year(merged.get('age',30)),
        gender=merged.get('gender','neutral'),
        fabric=merged.get('fabric','knit'),
        gltf_src=merged.get("gltf_src"),
        build=str(merged.get("build", "average")),
        height=_clamp(merged.get("height", 1.0), 0.65, 1.45, 1.0),
        weight=_clamp(merged.get("weight", 1.0), 0.65, 1.55, 1.0),
        muscle_density=_clamp(merged.get("muscle_density", 0.35), 0.0, 1.0, 0.35),
        shoulder_width=_clamp(merged.get("shoulder_width", 1.0), 0.75, 1.40, 1.0),
        arm_length=_clamp(merged.get("arm_length", 1.0), 0.80, 1.25, 1.0),
        leg_length=_clamp(merged.get("leg_length", 1.0), 0.80, 1.25, 1.0),
        head_shape=str(merged.get("head_shape", "oval")),
        jaw_structure=str(merged.get("jaw_structure", "balanced")),
        eye_size=_clamp(merged.get("eye_size", 1.0), 0.7, 1.4, 1.0),
        eye_spacing=_clamp(merged.get("eye_spacing", 1.0), 0.8, 1.25, 1.0),
        brow_shape=str(merged.get("brow_shape", "arched")),
        nose_size=_clamp(merged.get("nose_size", 1.0), 0.6, 1.5, 1.0),
        mouth_width=_clamp(merged.get("mouth_width", 1.0), 0.75, 1.3, 1.0),
        haircut=haircut,
        outer_layer=str(merged.get("outer_layer", "hoodie")),
        bottoms=str(merged.get("bottoms", "jeans")),
        footwear=str(merged.get("footwear", "sneakers")),
        hat=str(merged.get("hat", "none")),
        pack=bool(actor_cfg.get("pack", merged.get("pack", False))),
        headphones=bool(actor_cfg.get("headphones", actor_cfg.get("phones", merged.get("headphones", False)))),
        watch=bool(merged.get("watch", False)),
        costume=costume,
    )
