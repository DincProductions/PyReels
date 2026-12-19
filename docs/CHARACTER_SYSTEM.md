# Character System 2.0 (`pyreels/character.py`)

PyReels v1.2 introduces a parametric, multi-style character system with persistent JSON identity (`character_id`) that shares the Universal Skeleton across styles.

## Supported Styles
- `blocky` (Roblox-inspired stylized proportions)
- `stylized_cartoon` (expressive larger head & rounded silhouettes)
- `low_poly` (faceted low-poly proportions)
- `semi_realistic` (balanced realistic head-to-body ratio)
- `gltf` (imported glTF 2.0 rigged character via `gltf_src`)

## CLI Usage
```bash
pyreels character create --name Alex --style semi_realistic --preset survivor --height 1.03 --outer-layer jacket -o alex.character.json --json
pyreels character inspect alex.character.json --json
pyreels character validate alex.character.json --json
```

## Example Character JSON
```json
{
  "schema_version": "1.2",
  "name": "Maya",
  "style": "stylized_cartoon",
  "anatomy": {"build": "average", "height": 0.96, "weight": 0.94, "muscle_density": 0.3, "shoulder_width": 0.96, "arm_length": 1.0, "leg_length": 1.02},
  "face": {"head_shape": "oval", "jaw_structure": "soft", "eye_size": 1.1, "eye_spacing": 1.0, "brow_shape": "thin", "nose_size": 0.85, "mouth_width": 0.95},
  "appearance": {"haircut": "curls", "hair_color": [0.15, 0.08, 0.08], "skin_color": [0.72, 0.45, 0.32], "eye_color": [44, 87, 98]},
  "clothing": {"outer_layer": "jacket", "bottoms": "cargo", "footwear": "boots"},
  "accessories": {"glasses": false, "pack": true, "hat": "beanie"}
}
```
