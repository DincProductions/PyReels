# Changelog

All notable changes to **PyReels** are documented here in reverse chronological order.

## [1.5.1] · 2026-12-20 — Packaging, Licensing, Render Wiring & Stabilization
### Fixed & Changed
- **Licensing & Metadata:** Added root `LICENSE` (MIT) and `THIRD_PARTY.md` documenting bundled fonts (OFL-1.1), models, fixtures, audio, and dependencies. Updated `pyproject.toml` with `setuptools>=77`, `license = "MIT"`, and `license-files = ["LICENSE"]`.
- **Package Consolidation:** Moved top-level `projects/town/` under `pyreels/town/` (`pyreels.town`) and legacy `pyengine/` compatibility logic under `pyreels/compat.py` (`pyreels.compat`), retaining a single-file `pyengine.py` shim + `pyengine` CLI entrypoint with `DeprecationWarning` forwarding.
- **3D Asset Library & PBR Material Render Wiring:** Wired `pyreels/modeling3d.py` (`assets3d` + `ENVIRONMENT_KITS_3D`) and `pyreels/materials_v2.py` (`PBR_MATERIAL_KINDS`) directly into the ModernGL 3D render pipeline (`pyreels/town/timeline.py` & `pyreels/schema.py`). Shots now support `"assets": [{"asset3d": "prop_crate", "material": "brick", "pos": [...]}]` and environment kit sets (`street_block`, `cozy_room`, `park_clearing`, `studio_stage`); verified visually via `demos/assets3d_proof_v151/preview/contact_sheet.png`.
- **Generic Naming & Version Consistency:** Renamed the 2D-over-3D flat cel module and demo to generic `flat_cel_hybrid` (`pyreels/flat_cel_hybrid.py`, `demos/flat_cel_hybrid_v15/`), removed third-party creator/channel names from code and docs, and normalized all version tags to `1.5.1`.
- **Documentation:** Updated `AGENTS.md` to 1.5.1 (2D engine, `template` CLI, mode selection guide, `assets3d`, example workflow) and restored strict chronological order in `CHANGELOG.md` including the `1.4.0` release entry.
- **Audio–Subtitle Sync Test:** Bundled `demos/flat_cel_hybrid_v15/narration_demo.wav` for the multi-shot hybrid demo and added `tests/test_audio_subtitle_sync.py` measuring exact audio–subtitle sync drift in milliseconds.

## [1.5.0] · 2026-12-20 — Native 2D Shorts Engine & v2.0 3D Library Kickoff
### Added
- **Native 2D Animation Engine (`pyreels/engine2d.py`, `mode: "2d"`):** Zero-GPU declarative 2D vector scene graph with 2× supersampled anti-aliasing, 2D virtual camera (`x`, `y`, `zoom`, `shake`, `follow`, multi-layer `parallax`), 17 primitives, 8 easing curves, 2D physics (`bounce_arc`, `orbit_2d`, `float_bob`), and 12 deterministic particle/FX types with `back`/`front` layering.
- **Frame-by-Frame Pure Flat 2D Characters (`pyreels/cel2d.py`) & 2D Rig (`pyreels/rig2d.py`):** Default pure flat 2D stepped cel characters (`noob`, `bacon`, `acorn`, `guest`) plus 8 selectable 2D styles (`blocky_2d`, `flat_cel_hybrid`, `stickman`, `neon_stickman`, `cartoon_blob`, `flat_vector`, `chibi`, `anime_ghibli`), 18 actions, 10 expressions, and 13-viseme lip sync.
- **Painterly Anime 2D Scenery (`pyreels/anime2d.py`):** 4 atmospheric themes (`summer_day`, `golden_hour`, `twilight_sakura`, `starry_night`), drifting cumulus clouds, village cottages, swaying foliage, atmospheric FX (`sakura`, `fireflies`, `sunbeams`, `steam`, `leaves`), and warm film bloom grade.
- **Browser-Grade 2D Subtitle Engine (`pyreels/subtitles.py`):** 7 presets (`hormozi_pop`, `clean_cinematic`, `neon_pill`, `explainer_box`, `comic_burst`, `minimal_glow`, `quick_1word`), 2×/3× supersampled typography, Gaussian drop shadows, active-word spring pop, and optional local headless Chromium/Edge backend (`backend: "chromium"`).
- **2D-over-3D Hybrid Compositor (`pyreels/hybrid25d.py`, `pyreels/flat_cel_hybrid.py`):** Real ModernGL camera-to-2D floor projection with floor-anchored scaling and contact shadows.
- **Viral YouTube Shorts 2D Templates (`pyreels/shorts_templates.py`):** 7 instant production formats + CLI `pyreels template list|create`.
- **v2.0 3D Procedural Modeling & PBR Materials (`pyreels/modeling3d.py`, `pyreels/materials_v2.py`):** `lathe`, `extrude_polygon`, `tube_along_path`, `terrain_grid`, 14 built-in 3D assets, 4 modular 3D environment kits, 6 procedural NumPy PBR materials, depth-AOV stylized outline post-filter, and CLI `pyreels assets3d list|inspect`.

## [1.4.0] · 2026-12-19 — Portrait Human Detail & Cloth/Hair Dynamics
### Added
- **High-Detail 3D Human Portraits (`pyreels/town/portrait14.py`, `human_detail.py`):** Expressive age-dependent facial geometry, eye geometry, beard/hair sculpting, and facial controls (`tests/test_v14.py`).
- **Garment & Hair Motion (`pyreels/town/dynamics14.py`):** Secondary cloth/dress and hair motion (bob, ponytail, pigtails, bun) integrated into the 3D character timeline.
- **PyPI Packaging (`PYPI.md`):** Initial `pip install pyreels` distribution layout and documentation (`docs/PYREELS_1_4_TR.md`).

## [1.3.0] · 2026-12-19 — Extended Production Limits & Automatic Dialogue
### Added
- Extended production duration limit to 300s (with 60s Shorts guidance) via `pyreels/limits.py`.
- Automatic audio-to-3D character dialogue (`pyreels/dialogue.py`), time-correct sampling, and padded audio export.
- Procedural people presets (`pyreels/people.py`), age-dependent joints, textile maps, and Studio people tools (`docs/PYREELS_1_3_TR.md`).

## [1.2.0] — Advanced Character & Animation System
### Added
- **Character System 2.0 (`pyreels/character.py`):** Parametric anatomy, 5 styles (`blocky`, `stylized_cartoon`, `low_poly`, `semi_realistic`, `gltf`), layered clothing/accessories, persistent `character_id`, JSON save/load/validate.
- **Universal Skeleton & Rigging 2.0 (`pyreels/rig.py`):** 26-bone hierarchy, FK + Two-Bone IK + FABRIK IK, joint constraints, pole vectors, foot placement, look-at, quaternion SLERP, root motion, skeleton retargeting, and 3D skeleton debug visualizer.
- **Facial Animation Engine (`pyreels/facial.py`):** 21 independent channels, simultaneous multi-expression blending, `[0, 1]` intensity, posture coupling, glTF/ARKit morph targets, and `paint_face_v2`.
- **Automatic Lip Sync (`pyreels/lipsync.py`):** WAV/MP3/OGG, 13 canonical visemes, local spectral formant classifier, transcript-aligned mode, explicit low-accuracy amplitude fallback, coarticulation, cache, manual editing.
- **Animation Engine 2.0 (`pyreels/anim_graph.py`, `actions_v12.py`):** 56 new actions (**105 total** across Locomotion, Social Interaction, Emotional Acting, Object Interaction), layered Animation Graph (additive, masks, 1D/2D blend trees, events, easing).
- **Procedural Acting (`pyreels/acting.py`):** Deterministic seeded micro-acting (irregular blinks, breathing, gaze, gestures, reflexes, fatigue, 5 personality profiles).
- **Character Interaction & Timeline Events (`pyreels/interaction.py`, `timeline_events.py`):** Socket attachments, contact constraints, 9 interaction solvers and seekable timeline events.
- **AI Agent CLI Expansion (`pyreels/cli.py`):** `character create|inspect|validate`, `animation list|preview|validate`, `lipsync generate|inspect`, `rig inspect|validate`.
- **Advanced Animation QC (`pyreels/anim_qc.py`):** 14 animation quality checks + safe deterministic `auto_fix`.
- **Performance & Optimization (`pyreels/perf.py`):** `low`/`medium`/`high` presets, `PoseCache`, LOD selection, frustum culling, RX 580 benchmark (`scripts/benchmark_v12.py`).

## [1.1.1] — PyEngine -> PyReels Rename & Stabilization
### Changed
- **Rename (`PyEngine -> PyReels`):** Package, CLI, and import name changed to `pyreels`.
- **Packaging:** Included town backend assets in wheel/sdist build; added clean-venv outside-repo install check (`scripts/install_check.py`).
- **Badge & Branding:** Dynamic `PYREELS / <pyreels.__version__>` badge toggleable via `{"branding": false}`.

### Migration Notes (`pyengine` -> `pyreels`)
- **Python import:** Legacy `import pyengine` and `from pyengine.<module> import ...` emit `DeprecationWarning` and forward to `pyreels` via `pyreels.compat`.
- **CLI:** Legacy `pyengine` command prints a deprecation warning to `stderr` and forwards to `pyreels`.
- **Project JSONs:** Legacy 1.0 and 1.1 project JSONs remain compatible (`schema_version: "1.1"`).

## [1.1.0] — "AI-Operable Video Engine"
### Added
- Unified AI-operable CLI with versioned `--json` envelopes (`doctor`, `capabilities`, `schema`, `validate`, `estimate`, `preview`, `lint`, `render`, `compile`), structured exit codes (`0..6`), `AGENTS.md`, named camera moves, generalized acting presets, seekable XPBD bake/cache, generic glTF skeleton, parametric character generator, upgraded glTF 2.0 loader, JSON set builder, and 2D overlay layers (`motion_graphics` mode).

### Migration Notes (1.0 -> 1.1)
- Legacy 1.0 project JSONs without `schema_version` are automatically upgraded in memory to `schema_version: "1.1"`.
- All file paths in project JSONs must be relative paths inside the project folder.

## [1.0.0rc1]
- Initial modular 3D renderer, glTF skin/morph, BVH retargeting, AOV passes, clustered lighting, and NLE exporter.
