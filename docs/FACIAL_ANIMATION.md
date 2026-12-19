# Facial Animation Engine (`pyreels/facial.py`)

PyReels v1.2 provides 21 independent facial channels (`blink`, `wink_left`, `wink_right`, `squint`, `eye_wide`, `brow_raise`, `brow_furrow`, `smile`, `smirk_asym`, `sadness`, `fear`, `anger`, `surprise`, `crying`, `jaw_open`, `lip_round`, `lip_pucker`, `lip_funnel`, `cheek_puff`, `gaze_x`, `gaze_y`).

## Simultaneous Layered Expressions
```python
from pyreels.facial import compose_facial_state, emotion_body_modifiers, paint_face_v2

state = compose_facial_state(
    {"fear": 0.85},
    blink=0.4,
    gaze=(0.35, -0.1),
    lip_channels={"jaw_open": 0.68, "lip_round": 0.3},
)
morph_weights = state.to_morph_targets()     # glTF / ARKit morphs
body_offsets = emotion_body_modifiers(state) # Emotion -> spine/head/breath posture
face_img = paint_face_v2(state)              # 768x768 procedural face
```
