# PyReels

PyReels is a local Python engine for vertical 3D character animation and 2D motion graphics. It includes an editor, automatic voice-driven lip sync, procedural characters and an FFmpeg video exporter.

## Install

Python 3.11 or newer is required. Use a virtual environment. The editor requires Tk and an OpenGL 3.3 graphics driver.

```sh
python -m pip install pyreels
python -m pyreels doctor --json
python -m projects.town.studio
```

## Create a talking character

```sh
python -m pyreels lipsync project speech.mp3 --model woman -o film/project.json --json
python -m pyreels validate film/project.json --json
python -m pyreels render film/project.json --width 720 --height 1280 --fps 30 -o film.mp4 --json
```

Voice processing runs locally. Lip sync is an acoustic approximation. Projects support up to 300 seconds. The Studio interface is in Turkish.
