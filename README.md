<p align="center"><img src="docs/media/pyreels.png" width="294" alt="PyReels"></p>

# PyReels 1.5.1

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![AI-Operable](https://img.shields.io/badge/AI--Operable-llms.txt%20%7C%20JSON%20CLI-56ebce.svg)](llms.txt)

**PyReels** is a local, zero-server, AI-operable **2D & 3D video production engine** built in Python for vertical YouTube Shorts (`1080×1920`, `30 FPS`, up to `300s`).

Give PyReels to any AI agent (ChatGPT, Claude, Gemini, Cursor, Antigravity), choose **built-in 3D characters, custom glTF models, or pure 2D characters**, attach your **ElevenLabs (or any WAV/MP3/OGG) voiceover**, and render broadcast-ready MP4 videos straight from JSON + CLI.

---

## Key Features in 1.5.1

### 1. Native 2D Animation & Viral Shorts Engine (`mode: "2d"` — Zero GPU)
- **100% CPU Vector Pipeline:** 2× supersampled anti-aliased rendering with virtual 2D camera (`x`, `y`, `zoom`, `shake`, `follow`, multi-layer `parallax`), 17 vector primitives (`bar_chart`, `progress_bar`, `speech_bubble`, `counter_card`, `split_panel`, `rig2d`, etc.), 8 easing curves, 2D physics (`bounce_arc`, `orbit_2d`, `float_bob`), and 12 deterministic particle/FX types (`confetti`, `sparks`, `speed_lines`, `burst`, `rain`, `snow`, `orbs`, `sakura`, `fireflies`, `sunbeams`, `steam`, `leaves`).
- **Frame-by-Frame Pure Flat 2D Characters (`pyreels/cel2d.py`):** Classic stepped 2D cartoon cels (no bent 3D IK joints) with built-in blocky presets (`noob`, `bacon`, `acorn`, `guest`) plus 8 selectable 2D styles (`blocky_2d`, `flat_cel_hybrid`, `stickman`, `neon_stickman`, `cartoon_blob`, `flat_vector`, `chibi`, `anime_ghibli`).
- **Painterly Anime 2D Scenery (`pyreels/anime2d.py`):** 4 atmospheric themes (`summer_day`, `golden_hour`, `twilight_sakura`, `starry_night`), drifting cumulus clouds, village cottages, swaying foliage, and warm film bloom grade.
- **7 Instant Shorts Templates (`pyreels template`):** `stickman_story`, `explainer_facts`, `quiz_countdown`, `ranking_bars`, `dialogue_sketch`, `kinetic_quote`, `ghibli_anime`.

### 2. Browser-Grade 2D Subtitles (`pyreels/subtitles.py`)
- Works in **both 2D and 3D** projects via `"subtitles"`.
- **7 Presets:** `hormozi_pop`, `quick_1word` (1–2 words flashed per beat), `clean_cinematic`, `neon_pill`, `explainer_box`, `comic_burst`, `minimal_glow`.
- 2×/3× supersampled typography, Gaussian drop shadows, thick outlines, balanced multi-line wrapping, active-word spring pop, and optional local headless Chrome/Edge HTML+CSS rendering (`"backend": "chromium"`).

### 3. 3D Voxel-Blocky Characters, 56 Joint Actions & 13-Viseme Lip Sync (`pyreels/voxel_char3d.py`)
- **8 Built-in 3D Voxel Presets (`voxel_actors`):** `hero_hoodie`, `king_royal`, `guard_cap`, `student_jacket`, `knight_armor`, `villager`, `elder_glasses`, `tall_creature`.
- **56 Articulated 3D Joint Animations** across 5 categories (`locomotion`, `celebration_summon`, `social_dialogue`, `emotional_acting`, `combat_action`).
- **256×256 Dynamic Decal Faces & Outfits:** Hoodie drawstrings/pockets, stitched zip-jackets, royal coats, stitched denim pants, 11 expressions (`worried`, `smug`, `angry`, `shocked`, etc.), `sweat_drop`, `tear_drop`, `glasses`, `scarf`, and **13-viseme automatic lip sync** from local WAV/MP3/OGG voiceovers.

### 4. 2D-over-3D Flat Cel Hybrid (`pyreels/hybrid25d.py`, `pyreels/flat_cel_hybrid.py`)
- Composite 100% flat 2D illustrated cel characters (`actors2d`) directly onto shaded ModernGL 3D rooms and props using exact 3D camera-to-2D floor projection — characters scale cleanly while staying strictly locked to the 3D floor plane with contact shadows.

### 5. Procedural 3D Asset Library, PBR Materials & Environment Kits (`pyreels/modeling3d.py`, `pyreels/materials_v2.py`)
- **14 Built-in Procedural 3D Assets** (`crate`/`prop_crate`, `barrel`, `chair`, `table`, `streetlamp`, `tree_stylized`, `car_stylized`, `building_modular`, `monitor_desk`, `bookshelf`, plus 4 character archetypes) built with `lathe`, `extrude_polygon`, `tube_along_path`, and `terrain_grid`.
- **6 Procedural NumPy PBR Materials:** `wood`, `concrete`, `brick`, `fabric_hoodie`, `brushed_metal`, `grass` — usable directly in JSON via `"assets": [{"asset3d": "prop_crate", "material": "brick"}]`.
- **4 Modular 3D Environment Kits:** `street_block`, `cozy_room`, `park_clearing`, `studio_stage`.

### 6. Full 3D Cinema & AI-Operable CLI
- **105+ Parametric 3D Actions**, 26-bone FK/IK/FABRIK rigging, glTF 2.0 & BVH support, procedural human portraits (`1.4.0`), and resumable chunked FFmpeg rendering (`manifest.json` + frame cache).
- **Token-Optimized AI Onboarding:** Shipped with [`llms.txt`](llms.txt) (~700 tokens) and [`AGENTS.md`](AGENTS.md) so AI agents operate PyReels via `--json` CLI without reading source code.

---

## Installation

Python **3.11+** is required.

PyPI currently provides 1.4.0. To install 1.5.1, use a source checkout and `pip install .`.

```bash
pip install pyreels
# Or from source:
pip install .
```

Verify your environment (OpenGL GPU/Mesa, FFmpeg, fonts):

```bash
pyreels doctor --json
```

---

## Quick Start

### A. 2D Viral Short in 3 Commands (Zero GPU)
```bash
pyreels template create ranking_bars -o short.json --title "TOP 5 FACTS" --json
pyreels preview short.json -o preview_out --json
pyreels render short.json -o short_1080p.mp4 --width 1080 --height 1920 --fps 30 --json
```

### B. 3D Voxel Short with Voiceover & Lip Sync
```bash
pyreels validate demos/voxel_3d_showcase_v151/project.json --json
pyreels preview demos/voxel_3d_showcase_v151/project.json -o preview_3d --no-clip --json
pyreels render demos/voxel_3d_showcase_v151/project.json -o voxel_1080p.mp4 --width 1080 --height 1920 --fps 30 --json
```

### C. Explore Capabilities & Built-in Libraries
```bash
pyreels capabilities --json
pyreels template list --json
pyreels assets3d list --json
pyreels schema --json
```

---

## Ideal AI Agent Workflow (See [`llms.txt`](llms.txt))

1. Give your AI agent `llms.txt` (or the PyReels folder).
2. Tell the AI whether to use **PyReels' built-in 3D characters** (`voxel_actors` / `actors`), **custom glTF models** (`assets[].src`), or **2D characters** (`mode: "2d"` / `actors2d`).
3. Drop your **ElevenLabs (or any local WAV/MP3/OGG)** voiceover into the project folder (`"voice": "vo.mp3"`).
4. Let the AI run `validate` → `preview` (inspect `contact_sheet.png`) → `lint` → `render`.

---

## Running Tests

```bash
# Linux headless (software Mesa):
LIBGL_ALWAYS_SOFTWARE=1 EGL_PLATFORM=surfaceless python -m unittest discover -v

# Windows PowerShell:
python -m unittest discover -v
```

---

## Documentation & Licensing
- **AI Quick-Start (Token-Optimized):** [`llms.txt`](llms.txt)
- **Full Agent Playbook:** [`AGENTS.md`](AGENTS.md)
- **Roadmap (1.5 → 2.0):** [`ROADMAP_1_5_TO_2_0.md`](ROADMAP_1_5_TO_2_0.md)
- **Changelog:** [`CHANGELOG.md`](CHANGELOG.md)
- **License:** MIT ([`LICENSE`](LICENSE)) — see [`THIRD_PARTY.md`](THIRD_PARTY.md) for bundled font, fixture, and dependency licenses.
