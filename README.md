# PyReels 1.4 Lite · Yüz ve karakter animasyonu

Arşivi yeni bir dizine çıkarın. Python 3.12 kullanarak KURULUM.bat ve STUDIO.bat dosyalarını sırayla açın. Bağımlılıklar zaten kuruluysa STUDIO.bat yeterlidir.

**Karakter → Yüz ve saç demosu** menüsünde altı plan vardır. İlk iki planda ses, göz ve dudak hareketleri birlikte görülür. Diğer planlarda yaş çizgileri, sakal, uzun saç ve iri vücut kalıbı görülebilir. Oynatma sırasında sadece mevcut plan dönüyorsa “Planı tekrarla” seçimini kapatın.

**Karakter → Karakter tasarla** penceresinde yaşı, kumaşı, vücut tipini, sakalı ve kırışıklık yoğunluğunu ayarlayın. Modeli uyguladıktan sonra Ctrl+Z ve Ctrl+Y ile işlemi geri alıp yineleyebilirsiniz. JSON kopyasını kaydetmek ayarları kalıcı yapar.

## Oyuncu örneği

Aşağıdaki nesneyi bir planın actors dizisinde kullanın.

~~~json
{
  "id": "deniz",
  "action": "idle",
  "character": {
    "preset": "man",
    "age": 52,
    "build": "athletic",
    "fabric": "plaid",
    "beard": "short",
    "wrinkles": 0.48
  },
  "blinks": [0.83, 3.55],
  "look": [[0, [-0.7, 0]], [1, [0.6, -0.2]], [2, [0, 0]]],
  "wind": 0.34,
  "secondary": 1.0
}
~~~

- **Gözler** ayrı 3B yüzeylerden oluşur. Göz akı, iris, göz bebeği ve ışık yansımaları göz kapaklarının altında kalır. look bakış yönünü, blinks plan içindeki kapanma zamanlarını saniye olarak belirler.
- **Mimikler** kaş, yanak, çene ve dudak bölgesinde matematiksel ağırlıklarla yüz geometrisini hareket ettirir. Bunlar stilize deformasyonlardır. Anatomik kas ve doku simülasyonu yapılmaz.
- **Sakal** için auto, none, stubble, short ve full kullanılabilir. Otomatik mod erkek karakterlerde 18 yaşından itibaren kirli, 26 yaşından itibaren kısa, 55 yaşından itibaren dolgun sakal uygular. Yaş eşikleri sanatsal tercihtir. 18 yaşın altında sakal kapalıdır. Renk yaşla açılır. Kıl dokusu çeneyle birlikte hareket eder. Kısa ve dolgun sakal çene hacmini de değiştirir.
- **Kırışıklıklar** cinsiyetten bağımsızdır. Otomatik ayarda 30 yaş civarında belirmeye başlar. Alın, göz çevresi ve ağız yanlarındaki çizgiler mimiklerle değişir. Studio’daki −1 veya JSON’daki null otomatik ayardır. 0 kapatır ve 1 en belirgin düzeydir.
- **Saç** bob, ponytail, pigtails ve bun modellerindeki serbest tutamlarda baş hareketi, sönüm, yerçekimi ve rüzgârla bükülür. wind değerini 0 yaparak rüzgârı, secondary değerini 0 yaparak ikincil hareketi kapatabilirsiniz. Kısa geçmiş her karede yeniden hesaplanır. Basit omuz sınırı vardır. Tam saç-gövde çarpışması bulunmadığından keskin dönüşlerde kesişmeler olabilir.
- **Kıyafet** slim, average, athletic ve heavy kalıplarıyla gövde, kol ve pantolon ağlarını değiştirir. Omuz ve bel kesitleri ağırlık ve kas yoğunluğuna göre de ayarlanır. Dinamik kumaş simülasyonu uygulanmaz.

Yeni özellikler prosedürel character modelleri içindir. Eski tip Josh sahnelerini dönüştürmek için karakter tasarımından bir model seçin veya oyuncuya character alanı ekleyin. Dışarıdan yüklenmiş GLB modelleri kendi yüz ve iskelet yapılarını kullanır.

## Komut satırı

~~~powershell
python -m pyreels character create --preset man --age 52 --build athletic --beard short --wrinkles 0.48 -o kisi.json --json
python -m pyreels validate projects/town/portrait14.json --json
python -m projects.town.director --project projects/town/portrait14.json --width 720 --fps 30 --output demo.mp4
~~~

---

# PyReels 1.3 Lite

[Windows ve Türkçe kullanım kılavuzu](README_TR.md)

Projects can run for up to 300 seconds. 60 seconds is recommended. Use the **ElevenLabs / Ses** menu or run `python -m pyreels lipsync project speech.mp3 --model woman -o film/project.json --json`. Eight age-based character presets and seven fabrics are demonstrated in `projects/town/people.json`.

## Previous release notes

# PyReels v1.2.0 — AI-Operable 3D & 2D Video Production Engine

PyReels is a standalone, Python + ModernGL 3D & 2D video engine built for AI agents and automated pipelines to produce cinematic short films and vertical YouTube Shorts (`1080×1920`, 30 FPS) with zero external 3D suites (no Blender/Unity/Unreal required) and zero mandatory cloud APIs.

## Key Features (v1.2.0)
- **Character System 2.0 (`pyreels/character.py`):** Full parametric anatomy (`height`, `weight`, `muscle_density`, `shoulder_width`, `arm_length`, `leg_length`, head/jaw/eye/brow/nose/mouth), 5 styles (`blocky`, `stylized_cartoon`, `low_poly`, `semi_realistic`, `gltf`), layered clothing/accessories, and persistent JSON identity.
- **Universal Skeleton & Rigging 2.0 (`pyreels/rig.py`):** 26-bone hierarchy, FK + Two-Bone IK (pole vector + anatomical constraints) + FABRIK multi-bone IK, foot placement, hand targeting, look-at distribution, quaternion SLERP, root motion, skeleton retargeting, and 3D skeleton debug visualization.
- **Facial Animation Engine (`pyreels/facial.py`):** 21 independent facial channels, simultaneous multi-expression layering (fear + speaking + blinking + gaze), `[0, 1]` emotion intensity, posture coupling, glTF/ARKit morph targets, and procedural `paint_face_v2`.
- **Automatic Lip Sync (`pyreels/lipsync.py`):** Local WAV/MP3/OGG decoding (ElevenLabs-ready), 13 canonical visemes (`SIL`, `AA`, `EE`, `IH`, `OH`, `OU`, `MBP`, `FV`, `L`, `SZ`, `TD`, `KG`, `WQ`), spectral formant + transcript-aligned + explicit amplitude fallback modes, coarticulation, JSON caching, and manual viseme overrides.
- **Animation Engine 2.0 & Procedural Acting (`pyreels/anim_graph.py`, `actions_v12.py`, `acting.py`):** **105 distinct actions**, multi-layer Animation Graph (override, additive, 1D/2D blend trees, masks, events, easing), and deterministic seeded micro-acting (blinks, breathing, gaze, speaking gestures, reflexes, personality, fatigue).
- **Character Interaction & Timeline Events (`pyreels/interaction.py`, `timeline_events.py`):** Sockets, contact constraints, pick-up, door opening, chair sitting, two-character handshake/hug/object hand-off, vehicle entry, flashlight & phone props, and seekable timeline events.
- **AI Agent CLI & Animation QC (`pyreels/cli.py`, `anim_qc.py`, `lint.py`):** Full `--json` CLI (`doctor`, `capabilities`, `schema`, `validate`, `estimate`, `preview`, `lint`, `render`, `compile`, `character`, `animation`, `lipsync`, `rig`) + 14-rule Animation QC with safe deterministic `--auto-fix`.

## Quick Start
```bash
pip install .
pyreels doctor --json
pyreels character create --name Alex --style semi_realistic --preset survivor -o alex.character.json --json
pyreels animation list --json
pyreels lipsync generate voice.mp3 -o voice_lipsync.json --json
pyreels validate project.json --json
pyreels animation validate project.json --json
pyreels preview project.json -o preview_out --json
pyreels lint project.json --json
pyreels render project.json -o final.mp4 --width 1080 --height 1920 --fps 30 --json
```

## Documentation
- [API Reference](docs/API_REFERENCE.md)
- [Character System 2.0](docs/CHARACTER_SYSTEM.md)
- [Animation System 2.0](docs/ANIMATION_SYSTEM.md)
- [Facial Animation Engine](docs/FACIAL_ANIMATION.md)
- [Automatic Lip Sync](docs/LIP_SYNC.md)
- [AI Agent Guide](docs/AI_AGENT_GUIDE.md) & [AGENTS.md](AGENTS.md)
- [Migration Guide](docs/MIGRATION_GUIDE.md)
- [Performance Report](docs/PERFORMANCE_REPORT.md)
- [Changelog](CHANGELOG.md)
