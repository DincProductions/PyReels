# PyReels v1.2.0 — Advanced Character & Animation System Architecture (`PLAN_1_2.md`)

## Phase A — Source Audit Summary (v1.1.1 Baseline)
- **Mevcut Çekirdek:** `pyreels/` (ModernGL PBR+SSAO+DoF+Volumetrics+Shadow+AOV, `backends/` kayıt sistemi, `cli.py`, `schema.py`, `lint.py`, `preview.py`, `render_runner.py`, `story.py`, `camera_moves.py`, `character.py`, `set_builder.py`, `layers2d.py`, `gltf.py`, `physics.py`, `skeleton.py`, `animation.py`, `motion.py`, `nle.py`).
- **Mevcut Eksikler (v1.2 Hedefleri):**
  1. `character.py` yalnızca renk/saç/build ölçeği sunuyor; anatomi parametreleri, 5 stil ve bağımsız JSON karakter kaydı yok.
  2. İskelet sistemi sadece `rig_v9.py` two-bone IK ile sınırlı; FABRIK, eklem kısıtları, look-at, quaternion interpolasyon, root motion, iskelet debug çizimi yok.
  3. Yüz animasyonu 9 sabit ruh hali + basit enerji takibi (`Voice`); 16+ bağımsız yüz kanalı, eşzamanlı duygu katmanlama ve 13-viseme fonem/formant tabanlı otomatik lip sync yok.
  4. Eylem sayısı 49; 100+ kaliteli eylem, Animation Graph 2.0 (katman/additive/maske/event) ve deterministik Procedural Acting yok.
  5. İki karakterli temas/nesne aktarma, zaman çizelgesi attach/detach olayları ve animasyon kalite kontrolü (`anim_qc.py`) yok.

## Phase B — Character System 2.0 & Universal Skeleton/Rigging 2.0
- `pyreels/character.py`: 20+ anatomik/görsel parametre, 5 stil (`blocky`, `stylized_cartoon`, `low_poly`, `semi_realistic`, `gltf`), kalıcı `character_id`, JSON `save_character`/`load_character`/`validate_character`.
- `pyreels/rig.py`: 20+ kemikli hiyerarşik `UniversalSkeleton`, FK + Two-Bone IK (pole vector + joint constraints) + FABRIK IK, Foot Placement, Hand Targeting, Look-At Constraints, Bone Attachment Points, Quaternion SLERP, Root Motion, Skeleton Retargeting ve 3D Skeleton Debug Visualizer.

## Phase C — Facial Animation Engine & Automatic Lip Sync
- `pyreels/facial.py`: 16+ yüz kanalı, çoklu ifade eşzamanlı katmanlama, `[0, 1]` duygu yoğunluğu, doğal interpolasyon, duygu->duruş eşlemesi, blendshape/morph çıktısı + gelişmiş prosedürel yüz çizici.
- `pyreels/lipsync.py`: WAV/MP3/OGG okuma, 13 viseme (`SIL`, `AA`, `EE`, `IH`, `OH`, `OU`, `MBP`, `FV`, `L`, `SZ`, `TD`, `KG`, `WQ`), yerel spektral formant/ZCR/flux sınıflandırıcı + isteğe bağlı metin destekli hizalama + açık işaretli düşük doğruluklu genlik fallback'ı, coarticulation, sessizlik algılama, cache (`save`/`load`), manuel düzenleme.

## Phase D — Animation Engine 2.0 & Procedural Acting System
- `pyreels/anim_graph.py`: katmanlar, additive katmanlar, 1D/2D blend trees, state machines, transition blending, maskeler, olaylar, root motion, easing eğrileri.
- `pyreels/actions_v12.py`: 100+ benzersiz, kaliteli prosedürel eylem (Locomotion, Social Interaction, Emotional Acting, Object Interaction).
- `pyreels/acting.py`: deterministik seed'li mikro davranış motoru (göz kırpma, nefes, mikro kafa, göz hareketi, ağırlık aktarımı, konuşma jesti, dinleyici tepkisi, konuşana bakma, refleks, yorgunluk, kişilik profilleri).

## Phase E — Character Interaction & Timeline Events
- `pyreels/interaction.py`: `AttachmentSocket`, `ContactConstraint`, nesne alma/bırakma/taşıma/aktarma, kapı açma, oturma, el sıkışma, sarılma, araç binme/inme, el feneri, telefon.
- `pyreels/timeline_events.py`: çoklu katman, easing, `attach`/`detach`/`transfer_prop`/`emotion`/`camera_target`/`ik_target` olayları ve `time_scale`; `timeline.py` & `schema.py` entegrasyonu.

## Phase F — AI Agent CLI Integration & Animation QC
- `pyreels/cli.py`: `character create|inspect|validate`, `animation list|preview|validate`, `lipsync generate|inspect`, `rig inspect|validate` (`--json` destekli).
- `pyreels/anim_qc.py`: 14 animasyon kalite kontrol kuralı (foot sliding, ground penetration, floating, joint rotation, limb stretch, snapping, hand-object misalignment, character intersection, missing lip sync, audio desync, excessive facial deform, eye movement, hierarchy, curves) + güvenli deterministik `auto_fix`.

## Phase G — Performance & Optimization + Regression Suite
- `pyreels/perf.py`: kalite ön ayarları (`low`/`medium`/`high`), iskelet/poz önbellekleme, frustum culling, karakter LOD, doku önbelleği istatistikleri ve gerçek RX 580 benchmark betiği (`scripts/benchmark_v12.py`).

## Phase H — Cinematic Acceptance Demo, Full Docs & Release Packaging
- `demos/abandoned_market_v12/`: 35 sn sinematik demo (terk edilmiş market, el feneri, korku dönüşü, diyalog + lip sync + jestler, nesne alma ve diğer karaktere aktarma, birlikte kaçış). Önce düşük çözünürlüklü görsel inceleme, ardından RX 580 üzerinde 1080×1920 30 FPS final render.
- 10 dokümantasyon dosyası (`README.md`, `CHANGELOG.md`, `docs/API_REFERENCE.md`, `CHARACTER_SYSTEM.md`, `ANIMATION_SYSTEM.md`, `FACIAL_ANIMATION.md`, `LIP_SYNC.md`, `AI_AGENT_GUIDE.md`, `MIGRATION_GUIDE.md`, `PERFORMANCE_REPORT.md`).
- Sürüm `1.2.0`, `PyReels_v1_2_lite.zip`, tam test + geriye dönük uyumluluk doğrulaması.
