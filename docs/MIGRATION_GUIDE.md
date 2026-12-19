# PyReels Migration Guide (1.0 -> 1.1.1 -> 1.2.0)

## From PyEngine 1.0 / 1.1.0 to PyReels 1.2.0
- **Package & CLI name:** Replace `import pyengine` with `import pyreels`, and `pyengine <cmd>` with `pyreels <cmd>`. The legacy `pyengine` shim remains installed and emits a `DeprecationWarning` while forwarding transparently.
- **Project JSON compatibility:** All v1.0, v1.1.0, and v1.1.1 project JSON files (`rc.json`, `motion_lab.json`, `showcase.json`, etc.) continue to validate and render without modification.
- **New optional v1.2 fields:**
  - `branding: false` to hide the version badge overlay.
  - `actors[].character` (full Character System 2.0 dict) and 56 new v1.2 actions (`hold_flashlight`, `pick_up`, `hand_off`, `sprint`, `talk`, `startled`, `terrified`, etc.).
  - `shots[].props` and `shots[].events` (`attach`, `detach`, `transfer_prop`, `emotion_transition`, `camera_target`, `ik_target`, `time_scale`).
  - `shots[].debug_skeleton: true` to overlay 3D skeleton debug bones/joints.
