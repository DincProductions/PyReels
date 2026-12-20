# Third-Party Assets, Fonts, Media & Libraries

This file documents the licenses and provenance of bundled assets and runtime dependencies used by **PyReels 1.5.1**.

## 1. Bundled Fonts
| Asset | Path | License | Notes |
|---|---|---|---|
| **Oswald Bold** | `pyreels/town/fonts/Oswald_700Bold.ttf` | **SIL Open Font License 1.1 (OFL-1.1)** | Full license text bundled at `pyreels/town/fonts/OFL.txt`. |
| **System Fallback Fonts** | OS-installed (`Segoe UI`, `Arial`, `DejaVu Sans`, `Liberation Sans`) | OS / Upstream font license | Loaded at runtime from host OS; not redistributed in PyReels. |

## 2. Bundled 3D Models, Motions & HDRIs
| Asset | Path | License / Origin | Notes |
|---|---|---|---|
| **Procedural 3D Models & Character Rigs** | `pyreels/modeling3d.py`, `pyreels/town/models3d.py`, `pyreels/town/rig_v9.py` | **MIT** (Original PyReels code) | Generated procedurally in NumPy; no external mesh files required. |
| **Procedural PBR Materials** | `pyreels/materials_v2.py` | **MIT** (Original PyReels code) | Albedo, roughness, and normal maps generated procedurally in NumPy. |
| **Sample glTF Fixture (`pip.glb`)** | `pyreels/town/pip.glb` | **MIT** (PyReels test fixture) | Minimal synthetic GLB used for glTF loader & skinning tests. |
| **Sample BVH Fixture (`reach.bvh`)** | `pyreels/town/reach.bvh` | **MIT** (PyReels test fixture) | Minimal synthetic BVH motion clip used for BVH retargeting tests. |
| **HDRI Environments** | None bundled in lite package | User-supplied | Optional user `.hdr` files referenced via `"environment"` in project JSON (e.g., CC0 HDRIs from Poly Haven). |

## 3. Bundled Audio Assets
| Asset | Path | License / Origin | Notes |
|---|---|---|---|
| **Demo Narration / Sync Audio (`narration_demo.wav`)** | `demos/flat_cel_hybrid_v15/narration_demo.wav` | **MIT** (Procedurally synthesized) | Synthesized locally in NumPy for audio-subtitle sync verification. |
| **Town Demo Audio (`mix.wav`, `people_mix.mp3`, `elevenlabs_vo.mp3`)** | `pyreels/town/` | **Project sample assets** | Local voice/mix fixtures bundled with the `pyreels.town` sample backend; verify commercial redistribution rights before shipping third-party TTS outputs in commercial products. |

## 4. Core Python Dependencies
| Package | License | Role |
|---|---|---|
| **NumPy** | BSD-3-Clause | Vector math, procedural meshes, PBR textures, audio PCM analysis |
| **Pillow (PIL)** | HPND (MIT-CMU) | 2D vector rendering, supersampled subtitles, image I/O |
| **ModernGL** | MIT | OpenGL 3.3+ PBR/shadow/AOV 3D rendering |
| **imageio-ffmpeg** | BSD-2-Clause | Bundled FFmpeg binary bridge (FFmpeg itself is LGPL/GPL per upstream build) |

## 5. Optional Dependencies
| Package | License | Extra |
|---|---|---|
| **PyBullet** | zlib | `[physics]` |
| **faster-whisper** | MIT | `[caption]` |
| **MediaPipe** | Apache-2.0 | `[capture]` |
| **Numba** | BSD-2-Clause | `[jit]` |
