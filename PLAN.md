# PyEngine 1.0 RC1 -> 1.1.0 ("AI-Operable Video Engine") — Uygulama Planı

Bu belge, PyEngine'in insan arayüzü odaklı 1.0 RC1 sürümünden, yapay zekâ ajanlarının (Claude, ChatGPT, Cursor, Antigravity vb.) yalnızca dosya ve CLI + versiyonlu JSON girdi/çıktı üzerinden güvenle yönetebileceği **PyEngine 1.1.0** sürümüne yükseltilmesinin modül bazlı planıdır.

## Temel Kısıtlar ve Korunacak Garantiler
- **Test Regresyonu Yok:** Mevcut 42 birim testi (`python -m unittest discover -v`, Linux Mesa'da `LIBGL_ALWAYS_SOFTWARE=1 EGL_PLATFORM=surfaceless`) ve `tests/golden/*.png` görsel karşılaştırmaları her aşama sonunda yeşil kalır.
- **Salt Veri Proje JSON'u & Güvenlik:** Proje JSON'undan kod çalıştırma, keyfi dosya yolu veya ağ çağrısı yapılmaz. Tüm dış dosya referansları (`audio`, `voice`, `environment`, `assets[].src`, `actors[].bvh`, `layers[].src` vb.) proje dizini altında **path allowlist** ile doğrulanır (`..` veya proje kökü dışına çıkış reddedilir).
- **Platform Bağımsızlık:** Windows-only bağımlılıklar (SAPI, `.bat`) tek yol değildir; eksik bileşenlerde net hata + alternatif önerisi verilir.
- **Opsiyonel Paket Dayanıklılığı:** `mediapipe`, `faster-whisper`, `pybullet`, `numba` yoksa import/çalışma çökmez; açık JSON hata mesajı ve kurulum önerisi döner.
- **Geriye Uyumluluk:** Eski 1.0 proje JSON'ları (`schema_version` olmayanlar) otomatik migration katmanıyla 1.1'e yükseltilerek çalışmaya devam eder.
- **Önizleme / Final Ayrımı:** Önizleme düşük çözünürlük + kontak sayfası + tek dosya `preview.html` ile hızlı çalışır; final render parçalı/devam edilebilir (`resumable`) manifest + kare önbelleği kullanır.

---

## Aşama 1: Yapay Zekâ Kullanılabilirliği (En Yüksek Öncelik)

### Yeni / Güncellenecek Dosyalar
1. **`AGENTS.md`** (repo kökü):
   - Ajanın okuyacağı tek sayfalık kılavuz: motorun kapsamı, önerilen komut sırası (`doctor -> capabilities -> schema -> validate -> estimate -> preview -> lint -> render`), çıkış kodları, sık yapılan hatalar ve 20 sn'lik örnek akış.
2. **`pyengine/errors.py`**:
   - Yapılandırılmış çıkış kodları (`EXIT_OK=0`, `EXIT_VALIDATION=2`, `EXIT_IO=3`, `EXIT_ENV=4`, `EXIT_LINT=5`, `EXIT_RENDER=6`, `EXIT_INTERNAL=1`).
   - Makine okunur `stderr` JSON hata zarfı (`{"ok": false, "api_version": "1.1", "error": {...}}`) — kullanıcıya ham traceback sızmaz.
3. **`pyengine/schema.py`**:
   - `SCHEMA_VERSION = "1.1"` ve tam JSON Schema (`draft 2020-12`) üreteci (`project_schema()`).
   - 1.0 -> 1.1 otomatik `migrate_project(data)` (eski `rc.json`, `motion_lab.json` vb. sorunsuz çalışır).
   - `validate_project(data, project_dir)` — TÜM hataları tek seferde toplar:
     - JSON Pointer yolu (`/shots/0/actors/0/action`),
     - geçersiz değer,
     - geçerli seçenekler listesi,
     - `difflib.get_close_matches` tabanlı `"did_you_mean"` önerisi,
     - Path allowlist güvenlik doğrulaması (proje dizini dışına çıkan yolları reddeder).
4. **`pyengine/capabilities.py`**:
   - Kaynak kodu okumadan keşfedilebilir makine-okunur katalog: tüm `actions` (49 eylem + grup/açıklama/varsayılan ifade/aksesuar), `moods`, `sets`, `costumes`, `haircuts`, `props`, `camera_moves`, `post_effects`, `layer_types`, `templates` ve parametre aralıkları.
5. **`pyengine/doctor.py`**:
   - Platform, Python, OpenGL/EGL/Mesa (yazılım vs donanım GPU tespiti), `ffmpeg` yolu ve sürümü, sistem fontları, çekirdek ve opsiyonel paketler (`mediapipe`, `faster_whisper`, `pybullet`, `numba`) ile eksik bileşenlerde öneriler.
6. **`pyengine/preview.py`**:
   - Zaman damgalı etiketli kontak sayfası (`contact_sheet.png`), düşük çözünürlüklü önizleme klibi (`preview.mp4`), ve **sunucusuz tek dosya `preview.html`** (gömülü base64 kontak sayfası + kare zaman damgaları + shot tablosu).
7. **`pyengine/lint.py`**:
   - AOV maskesi (`renderer.passes(...)`) üzerinden oyuncunun kadrajda olup olmadığı, ortalama yatay/dikey merkezleme, kapanma (occlusion) oranı,
   - Kamera-geometri kesişimi / aşırı yakınlık (`depth` buffer tabanlı),
   - Altyazı taşması (satır uzunluğu ve güvenli alan),
   - Ses seviyesi / sessizlik tespiti (RMS / LUFS yakınsaması),
   - Süre limiti (`<= 60 sn` Shorts kontrolü).
8. **`pyengine/render_runner.py`**:
   - Parçalı ve devam edilebilir (`resumable`) render motoru: `manifest.json` + `frames/frame_XXXXXX.png` kare önbelleği.
   - `--max-seconds` (örn. 240 sn) veya `--chunk-frames` parametresiyle 300 sn komut sınırı olan ortamlarda tekrar çağrılarak kaldığı yerden devam eder ve tüm kareler bitince `ffmpeg` ile sesli `.mp4` birleştirir.
   - `estimate_render(...)`: 3 gerçek kareyi ölçüp hedef çözünürlük/fps için gerçekçi süre tahmini verir.
9. **`pyengine/cli.py`** & **`pyproject.toml`**:
   - `[project.scripts]` altında `pyengine = "pyengine.cli:main"`.
   - Tüm alt komutlar: `doctor`, `capabilities`, `schema`, `validate`, `estimate`, `preview`, `lint`, `render` (Aşama 2'de `compile` eklenir).
   - Tüm komutlarda `--json` desteği ve `"api_version": "1.1"` sürüm alanı.
10. **Testler:** `tests/test_cli_v11.py` (her CLI komutu için birim testi + örnek çıktı doğrulaması).

---

## Aşama 2: Mantık ve Senaryo Planlama

### Yeni / Güncellenecek Dosyalar
1. **`pyengine/story.py`**:
   - İki seviyeli format: `story.json` (sahne, replik, duygu, kamera adı, vurgu, tür şablonu) -> `compile_story(...)` -> geçerli 1.1 proje JSON'u.
   - Beat tabanlı yapı: `hook` (ilk `<= 3 sn`) -> `body` -> `cta`.
   - 4 yerleşik tür şablonu: `story` (`hikâye`), `facts` (`bilgi/gerçekler`), `sketch` (`skeç/diyalog`), `quiz`.
   - Otomatik süre hesabı: ses dosyası varsa gerçek süre (`ffprobe`/PCM uzunluğu), yoksa kelime sayısından (`~2.6 kelime/sn`, alt/üst sınırlarla) tahmin.
2. **`pyengine/cli.py`**:
   - `pyengine compile <story.json> -o <project.json> [--json]` alt komutu.
3. **`projects/town/automation.py`**:
   - Kural tabanlı Türkçe kalıpların genişletilmesi (duygular, mekanlar, kamera hareketleri, quiz/bilgi/diyalog kalıpları).
   - Şema kısıtlı çıktı doğrulaması (`constrain_plan_output`): yalnızca izinli alanlar ve değerler kalır.
   - Çapraz platform TTS hata/alternatif mesajları (Windows SAPI yoksa Linux/macOS için açık öneri).
4. **`pyengine/lint.py`**:
   - Shorts lint kuralları: `9:16` en-boy oranı, Shorts güvenli alan (üst/alt/sağ UI kaplamaları), `<= 60 sn`, ilk 3 sn kuralı (`hook` shot süresi / görsel hareketlilik), `-14 LUFS` hedef ses yüksekliği kontrolü.
5. **Testler:** `tests/test_story_v11.py`.

---

## Aşama 3: Animasyon

### Yeni / Güncellenecek Dosyalar
1. **`pyengine/camera_moves.py`**:
   - Adlandırılmış kamera hamleleri: `close-up`, `over-shoulder`, `push-in`, `whip-pan`, `top-down` (`tepeden`), `wide`, `orbit`, `static`.
   - Oyuncu/hedef konumuna göre `eye` ve `target` keyframe eğrilerine derlenir.
   - `projects/town/timeline.py` içinde shot `camera.move` desteği.
2. **`pyengine/animation.py`** & **`projects/town/layers.py`**:
   - Genelleştirilmiş oyunculuk ön ayarları (`ACTING_PRESETS`) ve durum geçiş kuralları (`make_state_machine(...)`), `rc.json` dışındaki herhangi bir projede `preset` / `transitions` ile kullanılabilir.
3. **`pyengine/physics.py`**:
   - `XPBDCache` (`bake`, `save`, `load`, `sample(t)`): XPBD kumaş/saç simülasyonunu önceden pişirip (bake) zaman çizelgesinden rastgele kareye seek edilebilir hale getirir; rig soketlerine (`head`, `chest`, `r_hand`, vb.) sabitlenebilir (`pin_socket`).
4. **`pyengine/skeleton.py`** & **`projects/town/studio.py`** & **`pyengine/motion.py`**:
   - Genel iskelet tanımı (`GenericSkeleton`): herhangi bir glTF 2.0 `skins` + `nodes` hiyerarşisini okuyup standart eklem haritası üretir; `retarget` ve Studio eklem editörü Josh'a sabit bağlı olmadan herhangi bir glTF iskeletiyle çalışabilir.
5. **Testler:** `tests/test_animation_v11.py`.

---

## Aşama 4: Modelleme ve İçerik

### Yeni / Güncellenecek Dosyalar
1. **`pyengine/character.py`**:
   - Parametrik karakter oluşturucu (`CharacterSpec`, `build_character_costume`, `character_presets`): vücut oranı (`build`: slim/athletic/heavy), kıyafet renkleri/stili, saç tipi, cilt/göz rengi, aksesuarlar (gözlük, sırt çantası, kulaklık, şapka). Josh'a sabit bağlı değil.
2. **`pyengine/gltf.py`**:
   - Güçlendirilmiş glTF 2.0 yükleyici:
     - `normalTexture`, `occlusionTexture`, `metallicRoughnessTexture` (ORM) okuma ve meta veri desteği,
     - `alphaMode` (`OPAQUE`, `MASK`, `BLEND`) ve `alphaCutoff`,
     - Çoklu UV (`TEXCOORD_0`, `TEXCOORD_1`),
     - Temel KHR uzantıları: `KHR_texture_transform`, `KHR_materials_unlit`,
     - `inspect_gltf(path)`: desteklenmeyen uzantıları/özellikleri toplayıp `validate` çıktısında açık uyarı olarak bildirir.
3. **`pyengine/set_builder.py`** & **`projects/town/sets_v9.py`**:
   - JSON'dan set kuran `SetBuilder` (primitifler: `box`, `cyl`, `sphere`, `plane` + glTF prop yerleşimi + ışık şablonu).
   - 4 yeni genel set: `room` (`oda`), `street` (`sokak`), `office` (`ofis`), `nature` (`doğa`).
4. **`pyengine/layers2d.py`** & **`projects/town/director.py`**:
   - 2B katman sistemi: kelime vurgulu altyazı (`karaoke_caption`), başlık (`title`), alt bant (`lower_third`), görsel/video bindirme (`image`/`video`), sayaç (`counter`).
   - 3B karaktersiz `"motion_graphics"` modu: `mode: "motion_graphics"` veya `actors: []` + `set: "none"` ile saf 2B hareketli grafik / bilgi Shorts üretimi.
5. **Testler:** `tests/test_modeling_v11.py`.

---

## Aşama 5: Kayıt, Temizlik, Paketleme ve Kabul Testi

1. **Sürüm ve Kayıtlar:**
   - `pyproject.toml` sürümü `1.1.0`, `CHANGELOG.md` (`1.0.0rc1 -> 1.1.0`), `docs/AGENT_LOG.md` (her aşama sonunda güncellenir).
2. **Legacy Temizliği:**
   - Eski `v7`/`v8`/`v9` modülleri `legacy/` altına taşınır; mevcut `projects.town.*` importları ve 42 testin tamamı ince uyumluluk yönlendirmeleriyle kırılmadan geçmeye devam eder.
3. **Paket Hafifletme (`lite` zip < 5 MB):**
   - Büyük demo `.mp4`/`.wav` dosyaları `assets-demo/` klasörüne ayrılır (test fixture'ları korunur).
   - `PyEngine_v1.1_lite.zip` üretilir ve `< 5 MB` boyutu doğrulanır.
4. **Otomatik Kabul Testi (`scripts/acceptance_test.py`):**
   - Sadece `AGENTS.md` akışını izleyerek temiz bir geçici dizinde:
     `pyengine doctor --json` -> `pyengine capabilities --json` -> 20 sn'lik proje JSON üretimi -> `pyengine validate --json` -> `pyengine preview --json` -> (GPU/GL mevcutsa) `pyengine render --json`
   - Tüm ölçümler ve gerçek sonuçlar `docs/AGENT_LOG.md` dosyasına kaydedilir.
