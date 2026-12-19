# PyReels v1.2 AI Agent Guide

AI agents operate PyReels entirely via files and CLI commands with `--json` output (versioned envelope `{"tool": "pyreels", "api_version": "1.1", "ok": true, ...}`). Never inspect source code when `capabilities` and `schema` provide everything.

## Full Agent Production Pipeline
1. `pyreels doctor --json` — Verify GPU/software GL, ffmpeg, fonts, optional packages.
2. `pyreels capabilities --json` — Discover all 105 actions, moods, sets, costumes, camera moves, 2D layers.
3. `pyreels character create --name Alex --style semi_realistic --preset survivor -o alex.character.json --json`
4. `pyreels lipsync generate dialogue.wav --transcript "..." -o dialogue_lipsync.json --json`
5. `pyreels validate project.json --json` — Check JSON schema, paths, and typos.
6. `pyreels animation validate project.json --auto-fix -o project_fixed.json --json` — 14-rule Animation QC (foot sliding, floating, intersection, snapping, invalid joints, missing lip sync).
7. `pyreels preview project.json -o preview_out --json` — Inspect timestamped `contact_sheet.png` and serverless `preview.html`.
8. `pyreels lint project.json --json` — Visual AOV framing (`HEAD_CROPPED`, `CAMERA_TOO_CLOSE`, `OVEREXPOSED`, Shorts rules).
9. `pyreels render project.json -o final.mp4 --width 1080 --height 1920 --fps 30 --max-seconds 240 --json` — Chunked, resumable final render.
