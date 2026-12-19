## 1.3.0 · 2026-12-20

- 300s production limit, with 60s guidance.
- Automatic audio to 3D character dialogue, time-correct sampling and padded audio.
- Procedural people, age-dependent joints, transported curve hair, textile maps, garment details and Studio tools.

# Changelog

## [1.2.0] — Advanced Character & Animation System
### Added
- **Character System 2.0 (`pyreels/character.py`):** Parametric anatomy, 5 styles (`blocky`, `stylized_cartoon`, `low_poly`, `semi_realistic`, `gltf`), layered clothing/accessories, persistent `character_id`, JSON save/load/validate.
- **Universal Skeleton & Rigging 2.0 (`pyreels/rig.py`):** 26-bone hierarchy, FK + Two-Bone IK + FABRIK IK, joint constraints, pole vectors, foot placement, look-at, quaternion SLERP, root motion, skeleton retargeting, and 3D skeleton debug visualizer.
- **Facial Animation Engine (`pyreels/facial.py`):** 21 independent channels, simultaneous multi-expression blending, `[0, 1]` intensity, posture coupling, glTF/ARKit morph targets, and `paint_face_v2`.
- **Automatic Lip Sync (`pyreels/lipsync.py`):** WAV/MP3/OGG, 13 canonical visemes, local spectral formant classifier, transcript-aligned mode, explicit low-accuracy amplitude fallback, coarticulation, cache, manual editing.
- **Animation Engine 2.0 (`pyreels/anim_graph.py`, `actions_v12.py`):** 56 new actions (**105 total** across Locomotion, Social Interaction, Emotional Acting, Object Interaction), layered Animation Graph (additive, masks, 1D/2D blend trees, events, easing).
- **Procedural Acting (`pyreels/acting.py`):** Deterministic seeded micro-acting (irregular blinks, breathing, gaze, gestures, reflexes, fatigue, 5 personality profiles).
- **Character Interaction & Timeline Events (`pyreels/interaction.py`, `timeline_events.py`):** Socket attachments, contact constraints, 9 interaction solvers (pick-up, door, chair, handshake, hug, object hand-off, vehicle, flashlight, phone) and seekable timeline events.
- **AI Agent CLI Expansion (`pyreels/cli.py`):** `character create|inspect|validate`, `animation list|preview|validate`, `lipsync generate|inspect`, `rig inspect|validate`.
- **Advanced Animation QC (`pyreels/anim_qc.py`):** 14 animation quality checks + safe deterministic `auto_fix`.
- **Performance & Optimization (`pyreels/perf.py`):** `low`/`medium`/`high` presets, `PoseCache` (18.3x measured lookup speedup), LOD selection, frustum culling, RX 580 benchmark (`scripts/benchmark_v12.py`).
- **Cinematic Acceptance Demo (`demos/abandoned_market_v12/`):** 32s two-character night market demo with flashlight, dialogue + lip sync, object pick-up/hand-off, and sprint escape rendered at 1080×1920 30 FPS.

## [1.1.1] — PyEngine -> PyReels Yeniden Adlandırma & Stabilizasyon
### Changed
- **Yeniden Adlandırma (`PyEngine -> PyReels`):** Paket, CLI ve import adı `pyreels` olarak değiştirildi (`pyproject.toml`: `name = "pyreels"`, `version = "1.1.1"`, CLI: `pyreels` / `python -m pyreels`).
- **Paketleme:** `projects` ve `projects.town` (GLSL, JSON, font, GLB, BVH, ses verileri dahil) kuruluma dahil edildi; temiz venv + repo dışı kurulum testi (`scripts/install_check.py`) eklendi.
- **Rozet ve Branding:** Ekrana basılan rozet `PYREELS / <pyreels.__version__>` olarak dinamik okunur ve proje JSON'unda `{"branding": false}` ile kapatılabilir.

### Migration Notes (`pyengine` -> `pyreels`)
- **Python import:** Eski `import pyengine` ve `from pyengine.<modül> import ...` çağrıları `DeprecationWarning` yayıp otomatik olarak `pyreels`'e yönlendirilir. Yeni kodda `import pyreels` kullanın.
- **CLI:** Eski `pyengine` komutu yüklü kalır, `stderr` üzerinden uyarı basıp `pyreels`'e yönlendirir. Yeni kullanımda `pyreels <komut> --json` kullanın.
- **Proje JSON'ları:** Eski 1.0 ve 1.1 proje JSON'ları değişiklik gerekmeden çalışmaya devam eder (`schema_version: "1.1"`).

## [1.1.0] — "AI-Operable Video Engine"
### Added
- **Unified AI-Operable CLI (`pyengine` / `python -m pyengine`)** with versioned `--json` envelopes (`api_version: "1.1"`, `schema_version: "1.1"`), structured exit codes (`0..6`), and machine-readable `stderr` (zero raw tracebacks):
  - `doctor`: OpenGL hardware GPU vs software Mesa check, `ffmpeg`, system fonts, core & optional packages (`mediapipe`, `faster_whisper`, `pybullet`, `numba`).
  - `capabilities`: complete machine-readable catalog of 49 actions, 8 moods, sets, costumes, haircuts, props, camera moves, post effects, 2D layers, and story templates.
  - `schema`: JSON Schema (`draft 2020-12`) for PyEngine 1.1 projects.
  - `validate`: reports ALL errors at once with JSON Pointer paths, valid choices, `"did_you_mean"` suggestions, strict project-folder path allowlist, and automatic 1.0 -> 1.1 migration notes.
  - `estimate`: real per-frame timing probe extrapolated to target resolution/FPS.
  - `preview`: timestamp-labeled contact sheet (`contact_sheet.png`), low-res preview clip (`preview.mp4`), and serverless single-file `preview.html`.
  - `lint`: AOV mask framing/centering/occlusion, depth-based camera-geometry intersection, subtitle overflow, audio RMS/LUFS/silence, and YouTube Shorts rules (`9:16`, safe area, `<=60s`, first-3s hook, `-14 LUFS`).
  - `render`: chunked, resumable frame-cached renderer (`manifest.json` + `frames/frame_XXXXXX.png`) for 300s timeout environments.
  - `compile`: two-tier `story.json` -> `project.json` compiler with beat planning (`hook -> body -> cta`), 4 templates (`story`, `facts`, `sketch`, `quiz`), and audio/word-count duration estimation.
- **`AGENTS.md`**: single-page AI agent playbook.
- **Named Camera Moves (`pyengine/camera_moves.py`)**: `close-up`, `over-shoulder`, `push-in`, `whip-pan`, `top-down` (`tepeden`), `wide`, `orbit`, `static`.
- **Generalized Acting Presets & Transitions (`pyengine/animation.py`)**: `ACTING_PRESETS`, `make_state_machine`, `apply_acting_preset`.
- **XPBD Bake & Seekable Cache (`pyengine/physics.py`)**: `XPBDCache` with rig-socket pinning.
- **Generic glTF Skeleton (`pyengine/skeleton.py`)**: `GenericSkeleton` decoupled from Josh for any glTF 2.0 rig.
- **Parametric Character Generator (`pyengine/character.py`)**: body build, colors, haircuts, accessories decoupled from Josh.
- **Upgraded glTF 2.0 Loader (`pyengine/gltf.py`)**: multi-UV (`TEXCOORD_0`/`TEXCOORD_1`), `KHR_texture_transform`, `KHR_materials_unlit`, `alphaMode` (`OPAQUE`/`MASK`/`BLEND`), normal/ORM/occlusion map inspection, and explicit unsupported extension reporting in `validate`.
- **JSON Set Builder (`pyengine/set_builder.py`)**: primitive-based custom sets plus 4 general sets (`room`/`oda`, `street`/`sokak`, `office`/`ofis`, `nature`/`doğa`).
- **2D Layer System & Motion Graphics Mode (`pyengine/layers2d.py`)**: word-highlighted `karaoke_caption`, `title`, `lower_third`, `counter`, `image`, plus 3D-characterless `mode: "motion_graphics"`.
- **Legacy & Lite Packaging**: archived legacy `v7`/`v8`/`v9` modules under `legacy/` (with compatibility shims), moved heavy demo media to `assets-demo/`, and produced `< 5 MB` `PyEngine_v1.1_lite.zip`.

### Migration Notes (1.0 -> 1.1)
- Legacy 1.0 project JSONs without `schema_version` are automatically upgraded in memory to `schema_version: "1.1"` during `validate` and runtime.
- All file paths in project JSONs must now be relative paths inside the project folder (URLs and `..` traversal are blocked).
- Windows-only SAPI TTS is no longer a hard assumption; non-Windows platforms receive clear cross-platform alternatives.

## [1.0.0rc1]
- Initial modular 3D renderer, glTF skin/morph, BVH retargeting, AOV passes, clustered lighting, and NLE exporter.
