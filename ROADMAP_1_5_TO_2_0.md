# PyReels Roadmap: v1.5 (Native 2D Shorts Powerhouse) -> v2.0 (Revolutionary 2D/3D AI Video Engine)

> **Vision:** Make **PyReels** the definitive open-source, CLI/JSON-driven, AI-operable video engine capable of producing the vast majority of viral YouTube Shorts (1080×1920, <=60s) — both **2D animation / motion graphics** (zero GPU required) and **stylized 3D cinema** (ModernGL on consumer GPUs like RX 580).

---

## 1. Market & Technical Research Summary (YouTube Shorts AI Video Sector)

Deep research into high-retention (50–65%+ watch time) faceless YouTube Shorts formats reveals that **80%+ of viral AI Shorts** fall into six repeatable production archetypes:

1. **Stickman / Doodle Storytime** — Minimalist high-contrast characters, expressive poses, snappy camera cuts, squash-and-stretch props, speech bubbles.
2. **2D Vector Explainers & "Did You Know?" Facts** — Clean flat-vector / flat-vector aesthetics, parallax backgrounds, animated icons, bold kinetic headers, dynamic counters.
3. **Interactive Quiz & Countdown Shorts** — Shrinking progress bar, A/B/C/D option cards, tension particles, timed answer highlight + confetti burst.
4. **Animated Ranking, Comparison & Tier Bars** — Growing horizontal/vertical bars, live number roll-up, glowing #1 winner reveal.
5. **Two-Character Dialogue & Comedy Sketches** — Split or stage framing, lip-synced characters, expressive eyebrows/eyes, timed speech bubbles, comic reactions.
6. **Kinetic Typography & Viral Quotes** — Word-by-word karaoke highlights, beat-synced camera punch-ins, speed lines, ambient orbs.

**Mandatory Retention Engineering Rules:**
- **First-Frame Hook (`<= 1.5s`):** Immediate visual motion, bold hook headline, and contrast shift from frame 0.
- **Word-by-Word Highlighted Captions:** Centered in the safe zone (avoiding YouTube Shorts bottom/right UI overlap).
- **30–45s Sweet Spot:** Fast visual pacing (a visual change or camera beat every 1.5–3.0 seconds).

---

## 2. PyReels v1.5.0 — Native 2D Animation & Viral Shorts Engine (Delivered Now)

Up to v1.4, PyReels' 2D layer (`pyreels/layers2d.py`) only supported static overlays (titles, lower-thirds, karaoke captions, simple counters). It lacked a true 2D scene graph, 2D camera, 2D character rigs, keyframed animation, and particle FX.

**PyReels v1.5.0 introduces first-class `mode: "2d"`:**

### 2.1 Declarative 2D Scene Engine (`pyreels/engine2d.py`)
- **2D Virtual Camera:** Keyframed `x`, `y`, `zoom`, `rotation`, procedural `shake`, actor `follow`, and **multi-layer parallax** (`screen_pos = world_pos - cam_pos * parallax`).
- **2× Supersampled Anti-Aliased Rendering:** Renders crisp vector primitives at configurable supersampling (default 2× for 1080p, 1× for fast previews) via Pillow + NumPy -> FFmpeg H.264, with **zero OpenGL/GPU dependency**.
- **Rich 2D Primitives (16+ types):** `rect`, `rounded_rect`, `circle`, `ellipse`, `line`, `polyline`, `polygon`, `arrow`, `star`, `speech_bubble`, `text`, `progress_bar`, `bar_chart`, `counter_card`, `split_panel`, `image`.
- **Animation & Physics:**
  - Keyframed properties (`x`, `y`, `scale_x`, `scale_y`, `rotation`, `opacity`, `value`, `progress`) with easing (`linear`, `ease_in`, `ease_out`, `ease_in_out`, `elastic`, `overshoot`, `bounce`).
  - Volume-preserving **Squash & Stretch** (`sx * sy = 1`).
  - Built-in 2D physics modifiers: `bounce_arc` (damped bouncing ball with ground squash), `spring_follow`, `orbit_2d`.
- **Deterministic 2D Particle & FX System:** `confetti`, `sparks`, `speed_lines`, `burst` (comic impact), `rain`, `snow`, `orbs` (ambient bokeh).

### 2.2 Native 2D Character Rig & IK (`pyreels/rig2d.py`)
- **4 Distinct 2D Art Styles** sharing one unified skeletal/cutout rig:
  1. `stickman` — High-contrast viral storytime style with rounded joints, expressive face, optional accessories.
  2. `cartoon_blob` — Soft, rounded animation-studio silhouette with squashy torso and thick outlines.
  3. `flat_vector` — Clean geometric explainer style (layered torso, sleeves, collar, hair, subtle shading).
  4. `chibi` — Oversized expressive head, compact body, big anime/cartoon eyes.
- **2D Two-Bone Analytic IK:** Accurate knee/elbow bending with pole direction control for ground-locked feet and prop reaching.
- **18 Native 2D Actions:** `idle`, `walk` (authentic Contact -> Down -> Passing -> Up cycle), `run`, `jump`, `wave`, `point`, `talk`, `surprised`, `celebrate`, `think`, `sad`, `angry`, `laugh`, `shrug`, `reach`, `sit`, `dance`, `nod`.
- **2D Facial Rig & Lip Sync:** Natural periodic blinking, directional eye gaze, 10+ expressions, and full **13-viseme mouth shapes** (`sil`, `A`, `E`, `I`, `O`, `U`, `MBP`, `FV`, `L`, `SZ`, `TD`, `KG`, `WQ`) compatible with PyReels' lip sync engine.

### 2.3 Viral YouTube Shorts Templates (`pyreels/shorts_templates.py` & CLI)
- **6 Instant Production Templates:** `stickman_story`, `explainer_facts`, `quiz_countdown`, `ranking_bars`, `dialogue_sketch`, `kinetic_quote`.
- **CLI Integration:**
  - `pyreels template list --json`
  - `pyreels template create <template_name> --out project.json --title "..." --json`
  - Seamless support across `validate`, `estimate`, `preview`, `lint`, and chunked resumable `render`.

---

## 3. Deep 3D Gap Analysis: Modeling, Asset Library & Drawing Techniques

Before building v2.0, we audited PyReels' current 3D pipeline (`pyreels/render.py`, `pyreels/shaders.py`, `pyreels/character.py`, `pyreels/set_builder.py`, `projects/town/`). Here are the exact structural gaps holding back 3D visual quality:

### Gap 1: Over-Reliance on Box/Cylinder/Sphere Primitives
- **Problem:** `set_builder.py` and scene props are assembled mostly from raw axis-aligned cubes, cylinders, and spheres. Without bevels, profiles, curved tubes, or organic surfaces, props look blocky even under PBR lighting.
- **Fix (Drawing & Modeling Techniques):**
  - **Lathe / Surface of Revolution:** Generate smooth vases, lampshades, wheels, bottles, cups, pillars, and stylized tree trunks from 2D `(radius, height)` profiles with analytic normals.
  - **2D-to-3D Extrusion with Bevel:** Turn arbitrary 2D polygons (arrows, signage, furniture panels, car silhouettes, architectural moldings) into solid 3D meshes with crisp side + cap normals.
  - **Swept Tubes Along 3D Curves:** Use parallel-transport frames (Bishop frames, avoiding Frenet-Serret twist flips) to generate pipes, cables, railings, branches, arches, and character accessories.
  - **Procedural Heightfield Terrain:** Multi-octave value/Simplex noise grids with smooth vertex normals and tiled UVs for roads, hills, parks, and ground planes.

### Gap 2: No Built-In Reusable 3D Asset Library
- **Problem:** AI agents had to manually assemble dozens of boxes in `custom_sets` just to make a chair, streetlamp, car, or tree.
- **Fix:** Ship a core, zero-external-dependency **Procedural 3D Asset Library** (`pyreels/modeling3d.py`) producing interleaved `(N, 8)` `pos + norm + uv` float32 vertex buffers directly compatible with `Renderer.register_mesh()`.

### Gap 3: Flat / Plastic 3D Shading & Silhouette Readability
- **Problem:** Standard PBR on low/mid-poly procedural meshes often looks overly smooth or "plastic" on mobile Shorts screens, where strong silhouettes and stylized color ramps perform much better.
- **Fix (v2.0 Rendering Techniques):**
  - **Stylized PBR + Toon Ramp Quantization:** Optional 3-band / smoothstep diffuse ramp for anime/cartoon 3D look.
  - **Fresnel Rim Lighting:** View-dependent edge glow to separate characters from dark/busy backgrounds on small phone screens.
  - **Inverted-Hull / Screen-Space Outlines:** Crisp ink outlines using the existing depth + normal AOV passes (`passes()`).
  - **Procedural Micro-Surface Textures:** Triplanar / world-space noise normal perturbation (wood grain, brushed metal, concrete, fabric weave) generated in NumPy without external texture packs.

### Gap 4: Heavy Multi-Character & Crowd Instancing
- **Problem:** Rendering 10+ background props or crowd characters currently issues individual draw calls per mesh.
- **Fix (v2.0 Performance):** Instanced VBOs for foliage, streetlights, buildings, and background crowd figures to keep 1080×1920 @ 30 FPS smooth on RX 580 8 GB.

### Gap 5: Disconnected 2D and 3D Worlds (No 2.5D Hybrid)
- **Problem:** Creators must choose either 3D or 2D motion graphics.
- **Fix (v2.0 Hybrid):** Allow `engine2d` elements (animated speech bubbles, comic impact bursts, animated data callouts, 2D characters) to track 3D world coordinates projected through the 3D camera matrix.

---

## 4. PyReels v2.0.0 — Revolutionary Roadmap (Kickoff Included in v1.5!)

| Phase | Milestone | Status | Key Deliverables |
|---|---|---|---|
| **v1.5.0** | **Native 2D Engine & Viral Shorts Suite** | **Completed** | `engine2d.py`, `rig2d.py` (4 styles, 2D IK, 18 actions, 13 visemes), `shorts_templates.py` (6 templates), `mode: "2d"` full CLI/preview/lint/render pipeline. |
| **v2.0 Phase 1** | **3D Procedural Modeling & Core Asset Library** | **Kicked Off Now** | `pyreels/modeling3d.py`: `lathe`, `extrude_polygon`, `tube_along_path`, `terrain_grid`, `merge_meshes` + **10 built-in 3D assets** (`chair`, `table`, `streetlamp`, `tree_stylized`, `car_stylized`, `building_modular`, `crate`, `barrel`, `monitor_desk`, `bookshelf`) + CLI `pyreels assets3d list`. |
| **v2.0 Phase 2** | **Stylized 3D Shaders & Procedural PBR Materials** | Planned | Toon ramp + Fresnel rim shader, AOV edge-detection outlines, procedural NumPy PBR material generator (concrete, wood, metal, brick, grass). |
| **v2.0 Phase 3** | **Modular 3D Environment Kits & Instancing** | Planned | City block, cyberpunk alley, cozy room, forest park, and studio kits built from `modeling3d` assets + GPU instancing for RX 580. |
| **v2.0 Phase 4** | **2.5D Hybrid Compositing (3D Camera -> 2D Callouts)** | Planned | Project 3D actor/socket positions into `engine2d` screen space for world-locked speech bubbles, health bars, arrows, and comic FX. |
| **v2.0 Phase 5** | **AI Director Auto-Pacing & Audio-First Shorts** | Planned | Automatic beat/cut detection from voiceover WAV/MP3, auto-framing, auto-B-roll insertion, and one-command script-to-Short pipeline. |

---

## 5. Quality & Compatibility Guarantees
- **Backward Compatible:** All v1.0–v1.4 3D and `motion_graphics` projects continue to run unchanged.
- **Zero Cloud/API Lock-In:** 100% local execution via Python, NumPy, Pillow, ModernGL, and FFmpeg.
- **AI-Agent First:** Every new 2D primitive, rig style, 2D action, Shorts template, and 3D procedural asset is discoverable via `pyreels capabilities --json` and validated via `pyreels validate --json`.
