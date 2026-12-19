# AGENTS.md — PyReels 1.3 Agent Playbook

PyReels 1.3 is a file-and-CLI 3D/2D video engine designed for AI agents to produce vertical YouTube Shorts (`1080x1920`, `<= 300s, recommended <= 60s`) with zero servers, zero WebSockets, and versioned JSON I/O.

## 1. Golden Command Sequence
Always pass `--json` to get versioned (`api_version: "1.1"`) machine-readable stdout and structured stderr (never raw tracebacks).

1. **Check environment first:**
   ```bash
   pyreels doctor --json
   ```
   - Inspect `ready.render_3d`, `ready.render_2d`, and `opengl.mode` (`hardware_gpu` vs `software`).
   - On headless Linux without a GPU, run with `LIBGL_ALWAYS_SOFTWARE=1 EGL_PLATFORM=surfaceless`.
2. **Discover valid actions, moods, sets, costumes, camera moves, and effects (do NOT read source code):**
   ```bash
   pyreels capabilities --json
   pyreels schema --json
   ```
3. **Author your project** (either directly as `project.json` or via `story.json` -> `pyreels compile story.json -o project.json --json`).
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
   - On software Mesa (~0.4s/frame at 270px), iterate with `preview` and run final `1080x1920` `render` on a GPU machine.

## 2. Exit Codes
| Code | Meaning |
|---:|---|
| `0` | Success (`ok: true`) |
| `1` | Unexpected internal error |
| `2` | Validation or JSON syntax error (`validate` / pre-flight) |
| `3` | Missing input file or I/O error |
| `4` | Environment not ready (`doctor` found missing GL/ffmpeg) |
| `5` | Lint error (`lint` found blocking framing/Shorts/camera issue) |
| `6` | Render failure |

## 3. Rules & Common Mistakes
- **Project JSON is pure data:** No code execution, no URLs (`http://`, `file://`), and no paths escaping the project directory (`../secret` or absolute paths are blocked by the path allowlist).
- **Use relative paths** for `audio`, `voice`, `environment`, `assets[].src`, `actors[].bvh`, and 2D image overlays.
- **Shorts compliance:** Keep `width=1080, height=1920` (9:16), total duration `<= 300s, recommended <= 60s`, first shot hook `<= 3.5s`, captions inside vertical safe zone `y in [0.12, 0.82]`, audio near `-14 LUFS`.
- **Legacy 1.0 compatibility:** Older 1.0 project JSONs without `schema_version` are auto-migrated in memory to `1.1`.
- **Optional packages (`mediapipe`, `faster-whisper`, `pybullet`, `numba`):** Not required for core rendering. Check `doctor --json` before invoking mocap/whisper/rigid-body features.

## 4. Minimal 20-Second Project Example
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
