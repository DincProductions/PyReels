# PyReels v1.2 Performance Report (Real Hardware Measurements)

Measured on target hardware using `python scripts/benchmark_v12.py` (zero fabricated values):

- **GPU:** AMD Radeon RX 580 2048SP (8 GB VRAM, OpenGL 3.3 Core)
- **Scene:** `projects/town/rc.json` (PBR + Shadow + SSAO + DoF + Bloom + glTF skinning)

## Quality Presets (Measured)
| Preset | Resolution | Measured ms/frame | Effective FPS |
|---|---|---:|---:|
| `low` | `540×960` | **43.83 ms** | **22.82 FPS** |
| `medium` | `720×1280` | **53.66 ms** | **18.64 FPS** |
| `high` | `1080×1920` | **58.68 ms** | **17.04 FPS** |

## CPU Optimization Measurements
- **PoseCache (`pyreels/perf.py`):** 600 pose lookups across 30 frames (`95%` hit rate):
  - Uncached: `191.71 ms`
  - Cached: `10.45 ms` (**18.3× speedup**)
- **Frustum Culling (`frustum_cull_sphere`):** 500 spheres tested -> 412 visible, 88 culled behind/outside frustum in `< 1 ms`.

## Known Limitations
- Full GPU vertex-shader skinning (moving glTF bone palette from NumPy CPU skinning to a GLSL vertex shader UBO/SSBO) is not yet implemented; CPU NumPy skinning + optional Numba JIT remains active.
- Linux software Mesa (`llvmpipe`) performance (~400 ms/frame at 270px) was not re-benchmarked on this Windows RX 580 machine.
