# Animation System 2.0 & Universal Rigging (`pyreels/rig.py`, `anim_graph.py`, `actions_v12.py`, `acting.py`)

## 105 Available Actions
Run `pyreels animation list --json` (or `--category Locomotion`) to discover all 105 actions across:
- **Locomotion:** `idle`, `walk`, `fast_walk`, `run`, `sprint`, `backward_walk`, `sidestep`, `turn_in_place`, `jump`, `land`, `crouch`, `crawl`, `limp`, `stumble`, `jog`, `tiptoe`, `climb`, `vault`, `slide`, `backpedal`, `dash`, `sneak`, `retreat`, `heavy_walk`
- **Social Interaction:** `wave`, `point`, `handshake`, `hug`, `nod`, `shake_head`, `shrug`, `facepalm`, `clap`, `sit`, `stand_up`, `talk`, `talk_excited`, `talk_whisper`, `listen`, `beckon`, `stop_gesture`, `thumbs_up`, `whisper`, `salute`, `bow`, `present`, `high_five`, `knock`
- **Emotional Acting:** `nervous`, `terrified`, `angry`, `crying`, `laughing`, `disappointed`, `confused`, `excited`, `exhausted`, `suspicious`, `embarrassed`, `shocked`, `relieved`, `startled`, `defeated`, `panic`, `flinch`, `cry`, `laugh`, `celebrate`, `think`, `shiver`, `dizzy`
- **Object Interaction:** `pick_up`, `put_down`, `carry`, `push`, `pull`, `open_door`, `close_door`, `drink`, `eat`, `use_phone`, `hold_flashlight`, `enter_vehicle`, `exit_vehicle`, `hand_off`, `inspect_item`, `phone`, `call`, `check_watch`, `dribble`, `toss`, `bicep_curl`

## Animation Graph 2.0 (Python API)
```python
from pyreels.anim_graph import AnimationGraph, AnimationLayer
graph = AnimationGraph()
graph.add_layer(AnimationLayer("walk", walk_fn, mask="full_body"))
graph.add_layer(AnimationLayer("wave", wave_fn, mask="right_arm"))
graph.add_layer(AnimationLayer("look", look_fn, mask="head", additive=True))
pose = graph.evaluate(t=1.2, duration=4.0)
```

## Deterministic Procedural Acting
```python
from pyreels.acting import ProceduralActor
actor = ProceduralActor(seed=42, personality="nervous", fatigue=0.15)
out = actor.evaluate(t=1.5, speaking=True, speech_intensity=0.8, emotion="fear", look_target=(1.2, 2.0, 2.0))
```
