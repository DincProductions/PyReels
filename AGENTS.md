# AGENTS.md — PyReels 1.5.1 Agent Playbook

PyReels 1.5.1 is a file-and-CLI **2D & 3D video production engine** designed for AI agents to produce vertical YouTube Shorts (`1080x1920`, `<= 300s`, recommended `<= 60s`) with zero servers, zero WebSockets, and versioned JSON I/O.

## 1. Choosing the Right Mode
| Mode | When to Use | GPU Needed? | Key Features |
|---|---|---:|---|
| **`mode: "2d"`** | Viral 2D explainers, stickman/blocky storytime, quizzes, animated ranking bar charts, dialogue sketches, painterly anime scenes | **No (100% CPU)** | 2D virtual camera + parallax, 17 vector primitives, frame-by-frame flat 2D characters (`blocky_2d` presets: `noob`, `bacon`, `acorn`, `guest`), 12 particle/FX types, browser-grade `subtitles`, 2× supersampling. |
| **`mode: "3d"`** | Full 3D character animation, PBR environments, shadows, volumetric lighting, lip-synced 3D portraits, procedural 3D props/kits | Yes (or Mesa software) | ModernGL 3.3 PBR, 105+ actions, 13-viseme lip sync, `"assets": [{"asset3d": "prop_crate", "material": "brick"}]`, modular kits (`street_block`, `cozy_room`, `park_clearing`, `studio_stage`). |
| **`mode: "3d"` + `actors2d`** | **Flat Cel Hybrid** (flat 2D illustrated characters composited onto shaded 3D rooms/props with floor-locked scaling & shadows) | Yes (or Mesa software) | 3D camera-to-2D floor projection (`style: "flat_cel_hybrid"`), contact ground shadows, `quick_1word` punchy captions. |
| **`mode: "motion_graphics"`** | Minimalist text/title/counter/karaoke-caption-only videos over solid gradients or images | **No (100% CPU)** | Lightweight overlay-only layer pipeline (`layers2d.py`). |

## 2. Golden Command Sequence
Always pass `--json` to get versioned (`api_version: "1.1"`) machine-readable stdout and structured stderr (never raw tracebacks).

1. **Check environment first:**
   ```bash
   pyreels doctor --json
   ```
   - Inspect `ready.render_3d`, `ready.render_2d`, and `opengl.mode` (`hardware_gpu` vs `software`).
   - On headless Linux without a GPU, run 3D commands with `LIBGL_ALWAYS_SOFTWARE=1 EGL_PLATFORM=surfaceless`. For `mode: "2d"`, no OpenGL is required.
2. **Discover capabilities, templates, 3D assets, and schema (do NOT read source code):**
   ```bash
   pyreels capabilities --json
   pyreels template list --json
   pyreels assets3d list --json
   pyreels schema --json
   ```
3. **Author your project** (pick one):
   - **Fastest 2D Shorts scaffold:** `pyreels template create ranking_bars -o project.json --title "TOP 5 FACTS" --json`
     - Built-in templates: `stickman_story`, `explainer_facts`, `quiz_countdown`, `ranking_bars`, `dialogue_sketch`, `kinetic_quote`, `ghibli_anime`.
   - **Story compiler:** `pyreels compile story.json -o project.json --json`
   - **Direct JSON:** Write `project.json` directly (3D, 2D, hybrid `actors2d`, or `motion_graphics`).
4. **Validate before rendering (returns ALL errors at once with JSON Pointers and suggestions):**
   ```bash
   pyreels validate project.json --json
   ```
5. **Estimate render time & inspect fast preview (contact sheet + low-res MP4 + serverless `preview.html`):**
   ```bash
   pyreels estimate project.json --json
   pyreels preview project.json -o preview_out --json
   ```
6. **Lint framing (AOV mask), camera collisions, subtitles, audio loudness, and Shorts rules:**
   ```bash
   pyreels lint project.json --json
   ```
7. **Render final MP4 (chunked & resumable via `manifest.json` + frame cache):**
   ```bash
   pyreels render project.json -o final.mp4 --max-seconds 240 --json
   ```
   - If `status == "in_progress"`, re-run the exact same command; cached PNG frames are reused automatically until `status == "complete"`.
   - On software Mesa (~0.4s/frame at 270px for 3D), iterate with `preview` and run final `1080x1920` 3D `render` on a GPU machine.

## 3. 2D Engine & Subtitle Quick Reference (`mode: "2d"`)
- **Subtitles (`subtitles` array at root or per-shot):**
  - Presets: `hormozi_pop`, `clean_cinematic`, `neon_pill`, `explainer_box`, `comic_burst`, `minimal_glow`, `quick_1word` (1–2 words flashed at a time).
  - Example: `{"preset": "quick_1word", "text": "WAIT FOR THE END!", "start": 0.0, "end": 3.0}`.
  - Optional `"backend": "chromium"` uses a local headless Chrome/Edge binary if installed (falls back cleanly to the 2×/3× supersampled renderer).
- **2D Characters (`type: "rig2d"`):**
  - Default style is pure flat 2D frame-by-frame blocky (`style: "blocky_2d"`, presets: `noob`, `bacon`, `acorn`, `guest`).
  - Other styles: `flat_cel_hybrid`, `stickman`, `neon_stickman`, `cartoon_blob`, `flat_vector`, `chibi`, `anime_ghibli`.
- **3D Procedural Assets & PBR Materials (`mode: "3d"`):**
  - Add `"assets": [{"asset3d": "prop_crate", "material": "brick", "pos": [-1.0, 0, 0]}]` or set `"set": "street_block"` (`cozy_room`, `park_clearing`, `studio_stage`).

## 4. Exit Codes
| Code | Meaning |
|---:|---|
| `0` | Success (`ok: true`) |
| `1` | Unexpected internal error |
| `2` | Validation or JSON syntax error (`validate` / pre-flight) |
| `3` | Missing input file or I/O error |
| `4` | Environment not ready (`doctor` found missing GL/ffmpeg) |
| `5` | Lint error (`lint` found blocking framing/Shorts/camera issue) |
| `6` | Render failure |

## 5. Rules & Common Mistakes
- **Project JSON is pure data:** No code execution, no URLs (`http://`, `file://`), and no paths escaping the project directory (`../secret` or absolute paths are blocked by the path allowlist).
- **Use relative paths** for `audio`, `voice`, `environment`, `assets[].src`, `actors[].bvh`, and 2D image overlays.
- **Shorts compliance:** Keep `width=1080, height=1920` (9:16), total duration `<= 300s` (recommended `<= 60s`), first shot hook `<= 3.5s`, captions inside vertical safe zone `y in [0.12, 0.82]`, audio near `-14 LUFS`.
- **Legacy 1.0 compatibility:** Older 1.0 project JSONs without `schema_version` are auto-migrated in memory to `1.1`.
- **Optional packages (`mediapipe`, `faster-whisper`, `pybullet`, `numba`):** Not required for core rendering. Check `doctor --json` before invoking mocap/whisper/rigid-body features.

## 6. Minimal 20-Second Project Example (3D)
```json
{
  "schema_version": "1.1",
  "mode": "3d",
  "width": 1080,
  "height": 1920,
  "fps": 30,
  "shots": [
    {
      "title": "HOOK",
      "subtitle": "Everyone froze when the alarm rang.",
      "set": "studio",
      "duration": 3.0,
      "camera": {"move": "push-in", "fov": 48},
      "actors": [{"id": "hero", "action": "panic", "mood": "shock", "pos": [0, 0, 0]}]
    },
    {
      "title": "ACTION",
      "subtitle": "I had ten seconds to make a choice.",
      "set": "room",
      "duration": 10.0,
      "camera": {"move": "over-shoulder", "fov": 50},
      "actors": [{"id": "hero", "action": "think", "mood": "focus", "pos": [0, 0, 0]}]
    },
    {
      "title": "PAYOFF",
      "subtitle": "Follow for Part 2!",
      "set": "violet",
      "duration": 7.0,
      "camera": {"move": "close-up", "fov": 50},
      "actors": [{"id": "hero", "action": "present", "mood": "smirk", "pos": [0, 0, 0]}]
    }
  ]
}
```
