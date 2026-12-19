# PyEngine 1.1 — Agent Geliştirme Kaydı (AGENT_LOG)

## Aşama 1: Yapay Zekâ Kullanılabilirliği (Tamamlandı)
- **Yapılanlar:**
  - Tek sayfalık ajan kılavuzu `AGENTS.md` ve uygulama planı `PLAN.md` üretildi.
  - Birleşik `pyengine` CLI (`pyengine/cli.py`, `pyengine/__main__.py`, `pyproject.toml` console script) oluşturuldu; tüm komutlar `--json` ile `api_version: "1.1"` zarfı döndürür, ham traceback sızdırmaz, yapılandırılmış çıkış kodları (0..6) kullanır.
  - `doctor`: OpenGL (donanım GPU vs yazılım Mesa), `ffmpeg`, sistem fontları, çekirdek ve opsiyonel paketler (`mediapipe`, `faster_whisper`, `pybullet`, `numba`) kontrolü.
  - `capabilities`: 49 eylem, 8 ifade, setler, kostümler, kamera hamleleri, post efektler, 2B katmanlar ve hikâye şablonları kaynak kod okumadan keşfedilebilir.
  - `schema` & `validate`: JSON Schema (draft 2020-12), 1.0 -> 1.1 otomatik migration, proje dizini path allowlist (URL / `..` / mutlak yol engeli), tüm hataları JSON Pointer + geçerli seçenekler + `"did_you_mean"` ile tek seferde raporlama.
  - `estimate`, `preview` (zaman damgalı kontak sayfası + düşük çözünürlüklü MP4 + sunucusuz tek dosya `preview.html`), `lint` (AOV maskesi kadraj/kapanma, derinlik kamera-geometri kesişimi, altyazı, ses seviyesi, Shorts kuralları), parçalı/devam edilebilir `render` (`manifest.json` + kare önbelleği).
  - Opsiyonel paketler (`pybullet`, `mediapipe`, `faster_whisper`) eksik olduğunda açık kurulum mesajı verecek şekilde korundu.
- **Değişen / Eklenen Dosyalar:** `PLAN.md`, `AGENTS.md`, `pyproject.toml`, `pyengine/errors.py`, `pyengine/capabilities.py`, `pyengine/schema.py`, `pyengine/doctor.py`, `pyengine/render_runner.py`, `pyengine/preview.py`, `pyengine/lint.py`, `pyengine/cli.py`, `pyengine/__main__.py`, `pyengine/gltf.py`, `pyengine/physics.py`, `pyengine/motion.py`, `pyengine/nle.py`, `projects/town/timeline.py`, `tests/test_cli_v11.py`.
- **Test Sonucu:** `python -m unittest discover -v` -> **48/48 geçti** (42 mevcut + 6 yeni CLI/uçtan uca test; GPU: `AMD Radeon RX 580 2048SP`).
- **Bilinen Notlar:** Bu Windows ortamında `setuptools` kurulu olmadığından `pip install -e . --no-build-isolation` çalışmadı; `python -m pyengine ...` doğrudan çalışıyor ve `pyproject.toml` `[project.scripts]` standart kurulum ortamları için tanımlı.

## Aşama 2: Mantık ve Senaryo Planlama (Tamamlandı)
- **Yapılanlar:**
  - İki seviyeli hikâye derleyici (`pyengine/story.py`) ve `pyengine compile <story.json> -o <project.json> --json` komutu eklendi.
  - Beat tabanlı planlama (`hook` <= 3 sn -> `body` -> `cta`) ve 4 tür şablonu (`story`/`hikâye`, `facts`/`bilgi`, `sketch`/`skeç`, `quiz`) uygulandı.
  - Süre hesabı: ses dosyası varsa gerçek PCM uzunluğu ölçülür, yoksa kelime sayısından otomatik tahmin edilir ve Shorts 60 sn sınırına sığdırılır.
  - `projects/town/automation.py` içindeki Türkçe kural kalıpları (34 eylem, 18 duygu, 11 set, kamera hamleleri) genişletildi, şema kısıtlı `constrain_plan_output` eklendi ve Windows dışı işletim sistemleri için çapraz platform TTS alternatif mesajı eklendi.
  - Shorts lint kuralları (`9:16`, güvenli alan `[0.12, 0.82]`, `<= 60 sn`, ilk 3 sn hook, `-14 LUFS`) `pyengine/lint.py` içinde doğrulandı.
- **Değişen / Eklenen Dosyalar:** `pyengine/story.py`, `projects/town/automation.py`, `tests/test_story_v11.py`.
- **Test Sonucu:** `python -m unittest discover -v` -> **53/53 geçti** (+5 yeni Aşama 2 testi).

## Aşama 3: Animasyon (Tamamlandı)
- **Yapılanlar:**
  - Adlandırılmış kamera hamleleri (`pyengine/camera_moves.py`: `close-up`, `over-shoulder`, `push-in`, `whip-pan`, `top-down`/`tepeden`, `wide`, `orbit`, `static`) `eye`/`target` eğrilerine derlenir ve `timeline.py` tarafından doğrudan desteklenir.
  - Genelleştirilmiş oyunculuk ön ayarları (`ACTING_PRESETS`) ve durum geçiş kuralları (`make_state_machine`, `apply_acting_preset`) `pyengine/animation.py` içine eklendi ve herhangi bir projede `preset` / `transitions` ile kullanılabilir hale getirildi.
  - XPBD zaman çizelgesi önbelleği (`XPBDCache.bake`, `sample`, `save`, `load`) `pyengine/physics.py` içine eklendi; kumaş/saç simülasyonları rig soketlerine sabitlenebilir ve rastgele kareye seek edilebilir.
  - Genel iskelet formatı (`pyengine/skeleton.py`: `GenericSkeleton.from_gltf`, `from_dict`, `sample_world_positions`) ve `pyengine/motion.py` içinde `retarget_gltf` eklendi; Josh'a sabit bağlı olmadan herhangi bir glTF iskeletiyle çalışır.
- **Değişen / Eklenen Dosyalar:** `pyengine/camera_moves.py`, `pyengine/skeleton.py`, `pyengine/animation.py`, `pyengine/physics.py`, `pyengine/motion.py`, `projects/town/timeline.py`, `tests/test_animation_v11.py`.
- **Test Sonucu:** **57/57 geçti** (+4 yeni Aşama 3 testi).

## Aşama 4: Modelleme ve İçerik (Tamamlandı)
- **Yapılanlar:**
  - Parametrik karakter oluşturucu (`pyengine/character.py`: `build`, kıyafet/saç/cilt/göz renkleri, gözlük/sırt çantası/kulaklık, `josh`/`night`/`athletic`/`formal`/`streetwear` ön ayarları) Josh'a sabit bağlı olmadan `timeline.py` ile bağlandı.
  - glTF 2.0 içe aktarma (`pyengine/gltf.py`) güçlendirildi: `TEXCOORD_0`/`TEXCOORD_1` çoklu UV, `KHR_texture_transform`, `KHR_materials_unlit`, `alphaMode` (`OPAQUE`/`MASK`/`BLEND`), normal/ORM/occlusion doku kayıtları ve `inspect_gltf` üzerinden desteklenmeyen uzantıların `validate` içinde açıkça raporlanması.
  - JSON tabanlı `SetBuilder` (`pyengine/set_builder.py`) ve 4 yeni genel set (`room`/`oda`, `street`/`sokak`, `office`/`ofis`, `nature`/`doğa`, ayrıca `none`) eklendi ve `custom_sets` desteği `timeline.py`'a bağlandı.
  - 2B katman sistemi (`pyengine/layers2d.py`: kelime vurgulu `karaoke_caption`, `title`, `lower_third`, `counter`, `image`) ve 3B karaktersiz `"motion_graphics"` modu eklendi.
- **Değişen / Eklenen Dosyalar:** `pyengine/character.py`, `pyengine/set_builder.py`, `pyengine/layers2d.py`, `pyengine/gltf.py`, `projects/town/timeline.py`, `tests/test_modeling_v11.py`.
- **Test Sonucu:** `python -m unittest discover -v` -> **61/61 geçti** (+4 yeni Aşama 4 testi, golden PNG testleri dahil).

## Aşama 5: Kayıt, Legacy Temizliği, Lite Paket ve Kabul Testi (Tamamlandı)
- **Yapılanlar:**
  - `pyproject.toml` sürümü `1.1.0` olarak güncellendi, `CHANGELOG.md` (`1.0.0rc1 -> 1.1.0`) ve şema migration notları eklendi.
  - Arşivlik eski dosyalar (`showcase.py`, `catalog.py`, `commands.txt`, `IN_MY_TOWN_005_BIG_EYE_2050_EN.srt`, `audio_meta_v7.json`) `legacy/` altına taşındı; mevcut testlerin kullandığı aktif modüller ve küçük JSON fixture'ları korundu.
  - Büyük demo medya dosyaları (`demo.mp4`, `proxy.mp4`, `master_audio_v7.wav`, `motion_score.wav`, `motion_sheet.jpg`, toplam ~22.2 MB) `assets-demo/` klasörüne ayrıldı ve `projects/town/edit.json` yolları güncellendi.
  - `PyEngine_v1.1_lite.zip` üretildi -> **3.22 MB** (`< 5 MB` hedefi sağlandı).
  - Otomatik kabul testi (`scripts/acceptance_test.py`) sadece `AGENTS.md` akışını izleyerek temiz geçici dizinde çalıştırıldı:
    - `doctor --json`: `exit_code=0`, `0.538s`, GPU: `AMD Radeon RX 580 2048SP` (`hardware_gpu`)
    - `capabilities --json`: `exit_code=0`, `1.036s`, `49` eylem keşfedildi
    - 20 sn'lik 3 planlı Shorts projesi üretildi (`studio` + `room` + `violet`, `push-in`/`over-shoulder`/`close-up`, `shock_to_focus` preset, `streetwear` parametrik karakter)
    - `validate --json`: `exit_code=0`, `valid=true`, `duration_s=20.0`, `1.041s`
    - `preview --json`: `exit_code=0`, `contact_sheet.png` + `preview.html` + `preview.mp4` üretildi, `5.483s`
    - `lint --json`: `exit_code=0`, `passed=true`, `warnings=0`, `2.144s`
    - `render --json`: `exit_code=0`, `status="complete"`, `300` kare (20 sn @ 15fps, 270x480), `1.87 MB` MP4, `17.598s`
- **Doğrulanamayan / Ortam Notları:**
  - Bu Windows makinesinde donanım GPU (`AMD Radeon RX 580 2048SP`) bulunduğundan yazılım Mesa (`LIBGL_ALWAYS_SOFTWARE=1 EGL_PLATFORM=surfaceless`) Linux CI ortamında doğrulanmalıdır (`.github/workflows/ci.yml` korundu).
  - Opsiyonel paketler (`mediapipe`, `faster_whisper`, `pybullet`, `numba`) bu ortamda kurulu değildir; eksik olduklarında çökme yerine açıklayıcı hata mesajı verdikleri kodla ve `doctor` çıktısıyla doğrulandı.
  - `setuptools` kurulu olmadığından `pip install -e . --no-build-isolation` bu ortamda atlandı; CLI `python -m pyengine` ile doğrulandı ve `pyproject.toml` `[project.scripts]` standart kurulumlar için tanımlandı.

---

## 1.1.1 — Adım 1: Paketleme Düzeltmesi (Tamamlandı)
- **Yapılanlar:**
  - `projects/__init__.py` eklendi.
  - `pyproject.toml` içinde `[tool.setuptools.packages.find]` (`include = ["pyengine*", "projects*"]`) ve `[tool.setuptools.package-data]` (`glsl/*.glsl`, `*.json`, `fonts/*`, `*.glb`, `*.bvh`, `*.mp3`, `*.wav`) tanımlandı.
  - Temiz venv içinde `pip install --no-deps .` yapıp repo dışındaki bir dizinden `doctor`, `capabilities`, `schema`, `validate`, `preview`, `lint` komutlarının tamamını doğrulayan `scripts/install_check.py` ve `tests/test_packaging_v111.py` eklendi.
- **Değişen / Eklenen Dosyalar:** `PLAN_1_1_1.md`, `projects/__init__.py`, `pyproject.toml`, `scripts/install_check.py`, `tests/test_packaging_v111.py`.
- **Doğrulama:** `python scripts/install_check.py` -> tüm 6 komut repo dışından `exit_code: 0` ve `ok: true` döndü (33s).

## 1.1.1 — Adım 2: PyEngine -> PyReels Yeniden Adlandırma (Tamamlandı)
- **Yapılanlar:**
  - `git mv pyengine pyreels` ile paket geçmiş korunarak taşındı; `pyreels/__init__.py` içinde `__version__ = "1.1.1"` tanımlandı.
  - `pyproject.toml` (`name = "pyreels"`, `version = "1.1.1"`, `pyreels` + uyumluluk `pyengine` CLI script'leri) güncellendi.
  - Tüm import'lar, CLI çağrıları, JSON şema `$id`/`title`, JSON zarfı (`"tool": "pyreels"`), `preview.html`, `AGENTS.md`, `README_TR.md`, `.github/workflows/ci.yml`, `projects/town/studio.py` ve `projects/town/director.py` güncellendi.
  - Rozet `PYREELS / {pyreels.__version__}` dinamik hale getirildi ve proje düzeyinde `{"branding": false}` anahtarı eklendi.
  - İnce geriye uyumluluk katmanı (`pyengine/__init__.py`, `pyengine/__main__.py`) eklendi: `DeprecationWarning` yayıp `pyreels` modüllerine ve CLI'ına yönlendirir.
  - `tests/test_rename_lock.py` ile izinli dosyalar dışında `pyengine` geçişi kilitlendi.
- **Migration Notu:** Eski `import pyengine` / `pyengine ...` çağrıları `DeprecationWarning` ile `pyreels`'e yönlendirilir; eski 1.0/1.1 proje JSON'ları (`schema_version: "1.1"`) değişmeden çalışır.

## 1.1.1 — Adım 3: Lint False-Pass Düzeltmesi (Tamamlandı)
- **Yapılanlar:**
  - `pyreels/lint.py` her planı 3 zaman noktasında (`%15`, `%50`, `%85`) örnekleyecek şekilde güçlendirildi; tüm kurallara `code`, `threshold`, `value`, `suggestion` alanları eklendi.
  - Yeni görsel AOV + derinlik + parlaklık kuralları: `HEAD_CROPPED` (üst %2 bant aktör kırpması), `ACTOR_TOO_LARGE` (`> %65`), `ACTOR_TOO_SMALL` (`< %3`), `CAMERA_TOO_CLOSE` (`< 0.75m` aktör derinliği), `OVEREXPOSED` (`mean_luma > 205` veya yanmış piksel `> %18`), `UNDEREXPOSED`.
  - `pyreels/set_builder.py` içindeki `office` setinin aşırı pozlanan ışık/albedo değerleri dengelendi.
  - `pyreels/camera_moves.py` varsayılan kadraj mesafeleri ve `AGENTS.md` 20 sn örnek projesi, kendi lint'inden **0 hata, 0 uyarı** ile geçecek şekilde düzeltildi.
  - Her kural için kasıtlı bozuk fixture + `AGENTS.md` lint testi `tests/test_lint_v111.py` içine eklendi (6/6 geçti).
- **Değişen / Eklenen Dosyalar:** `pyreels/lint.py`, `pyreels/set_builder.py`, `pyreels/camera_moves.py`, `AGENTS.md`, `tests/test_lint_v111.py`.

## 1.1.1 — Adım 4: Lite Paket Test Düzeltmesi (Tamamlandı)
- **Yapılanlar:**
  - `projects/town/test_v9.py` (`test_contact_pins`, `test_shooting`) ve `tests/test_nle.py` (`test_export_and_proxy`) için `assets-demo/` medya dosyalarının varlığını denetleyen `@unittest.skipUnless` koruması eklendi.
  - Tam depoda tüm testler çalışır; `assets-demo/` olmayan lite pakette 3 test temizce atlanır (`0` hata / `0` fail).
- **Değişen Dosyalar:** `projects/town/test_v9.py`, `tests/test_nle.py`.

## 1.1.1 — Adım 5: Çekirdek Bağımlılığı / Backend Kayıt Sistemi (Tamamlandı)
- **Yapılanlar:**
  - `pyreels/backends/__init__.py` (`register_backend`, `get_backend`, `list_backends`) ve `pyreels/backends/town.py` (`TownBackend`) oluşturuldu.
  - `character.py`, `preview.py`, `lint.py`, `render_runner.py`, `set_builder.py` ve `capabilities.py` modüllerindeki tüm doğrudan `projects.town` import'ları kaldırılarak `get_backend("town")` arayüzü arkasına alındı.
  - `tests/test_backends_v111.py` ile `pyreels/*.py` çekirdek modüllerinde doğrudan `projects.town` bağımlılığı kalmadığı testle kilitlendi.
- **Değişen / Eklenen Dosyalar:** `pyreels/backends/__init__.py`, `pyreels/backends/town.py`, `pyreels/character.py`, `pyreels/preview.py`, `pyreels/lint.py`, `pyreels/render_runner.py`, `pyreels/set_builder.py`, `pyreels/capabilities.py`, `tests/test_backends_v111.py`.

## 1.1.1 — Adım 6: Lite Paket (`PyReels_v1_1_1_lite.zip`) ve Temiz Kabul Testi (Tamamlandı)
- **Üretilen Paket:** `PyReels_v1_1_1_lite.zip` — **3.24 MB** (`133` dosya, `< 5 MB` hedefi sağlandı).
- **Lite Paket `unittest` Sonucu (temiz geçici dizinde, `assets-demo/` yok):**
  - `Ran 76 tests in 28.526s — OK (skipped=4)` (3 demo-medya testi + 1 iç içe venv kurulum override'ı; **0 hata, 0 fail**).
- **Temiz Venv (`pip install --no-deps .`) + Repo Dışından `AGENTS.md` Akışı (`scripts/build_and_verify_lite.py`):**
  - `pyreels doctor --json`: `exit_code=0`, `0.589s`, GPU: `AMD Radeon RX 580 2048SP`
  - `pyreels capabilities --json`: `exit_code=0`, `1.067s`, `49` eylem
  - `pyreels validate --json`: `exit_code=0`, `1.078s` (`AGENTS.md` içindeki 20 sn örnek proje)
  - `pyreels preview --json`: `exit_code=0`, `5.617s`
  - `pyreels lint --json`: `exit_code=0`, `2.296s`, **`0` hata, `0` uyarı**
  - `pyreels render --json`: `exit_code=0`, `14.26s`, `240` kare (270x480 @ 12fps), `1.43 MB` MP4
- **Kalan `pyengine` Geçişleri Denetimi (`tests/test_rename_lock.py` ile kilitli):**
  - Yalnızca izinli 8 dosya: `pyengine/__init__.py`, `pyengine/__main__.py`, `pyproject.toml`, `CHANGELOG.md`, `docs/AGENT_LOG.md`, `PLAN.md`, `PLAN_1_1_1.md`, `tests/test_rename_lock.py`.
- **Doğrulanamayanlar:**
  - Yazılım Mesa (`LIBGL_ALWAYS_SOFTWARE=1 EGL_PLATFORM=surfaceless`) Linux ortamı bu Windows RX 580 makinesinde doğrudan çalıştırılamadı (`.github/workflows/ci.yml` güncel tutuldu).
  - Opsiyonel paketler (`mediapipe`, `faster_whisper`, `pybullet`, `numba`) bu makinede kurulu değildir.
