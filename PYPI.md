# PyReels 1.5.1

PyReels is a local, zero-server Python engine for **2D animation, 3D character animation, 2D-over-3D hybrid Shorts, and browser-grade subtitles**, designed for both creators and AI agents (`llms.txt` + `--json` CLI).

## Install

Python 3.11 or newer is required. Use a virtual environment. 3D rendering requires an OpenGL 3.3 driver (or software Mesa); native `mode: "2d"` runs 100% on CPU.

```sh
python -m pip install pyreels
python -m pyreels doctor --json
```

## Quick Start

```sh
# 2D Viral Short (zero GPU)
python -m pyreels template create ranking_bars -o short.json --json
python -m pyreels render short.json --width 1080 --height 1920 --fps 30 -o short.mp4 --json

# 3D Talking Character from local audio (e.g. ElevenLabs MP3/WAV)
python -m pyreels lipsync project speech.mp3 --model woman -o film/project.json --json
python -m pyreels validate film/project.json --json
python -m pyreels render film/project.json --width 1080 --height 1920 --fps 30 -o film.mp4 --json

# Interactive Studio Editor
python -m pyreels.town.studio
```

Voice processing and 13-viseme lip sync run 100% locally. Projects support up to 300 seconds (recommended <= 60s for Shorts). MIT licensed; see `LICENSE` and `THIRD_PARTY.md`.
