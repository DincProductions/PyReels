# PyEngine 1.1 -> PyReels 1.1.1 Uygulama Planı (`PLAN_1_1_1.md`)

Bu plan, yeni özellik eklemeden yalnızca paketleme, `PyEngine -> PyReels` (`pyreels`) yeniden adlandırma, lint false-pass düzeltmeleri, lite paket test dayanıklılığı, backend arayüzü ayrıştırması ve `PyReels_v1_1_1_lite.zip` paket doğrulamasını kapsar.

## Sıkı Sıralama ve Kurallar
- Her adım sonunda `python -m unittest discover -v` yeşil kalır.
- Her adım sonunda `docs/AGENT_LOG.md` güncellenir (yapılanlar, değişen dosyalar, test sonucu, doğrulanamayanlar).
- Yeni özellik eklenmez; yalnızca belirtilen 6 adım küçük, geri alınabilir değişikliklerle uygulanır.

---

## Adım 1: Paketleme (Yeniden Adlandırmadan ÖNCE)
- **Sorun:** `pyproject.toml` yalnızca `packages = ["pyengine"]` içerdiğinden temiz venv'de `pip install .` sonrası `projects.town.*` bulunamıyor (`ModuleNotFoundError: No module named 'projects'`).
- **Çözüm:**
  - `projects/__init__.py` ekle (düzgün paket keşfi için).
  - `pyproject.toml` içinde `[tool.setuptools.packages.find]` (`include = ["pyengine*", "projects*"]`) ve `[tool.setuptools.package-data]` (`glsl/*.glsl`, `*.json`, `fonts/*`, `*.glb`, `*.bvh`, `*.mp3`, `*.wav`) tanımla.
  - `scripts/install_check.py` yaz: temiz geçici venv oluşturup `pip install .` (veya mevcut sistem site-packages + `--no-build-isolation --no-deps` fallback'ı) kurar ve repo DIŞINDAKİ bir geçici dizinden `doctor`, `capabilities`, `schema`, `validate`, `preview`, `lint` komutlarının hepsinin `exit 0` verdiğini doğrular.
  - `tests/test_packaging_v111.py` ile paketleme yapılandırmasını ve dış dizinden çalışmayı test suite'e bağla.

## Adım 2: Yeniden Adlandırma (`PyEngine -> PyReels`)
- **Paket ve Sürüm:**
  - `pyengine/` -> `pyreels/` (`git mv` ile geçmiş korunarak; repo git değilse `git init` sonrası `git mv` veya doğrudan taşıma).
  - `pyreels/__init__.py`: `__version__ = "1.1.1"`.
  - `pyproject.toml`: `name = "pyreels"`, `version = "1.1.1"`, `[project.scripts]` altında `pyreels = "pyreels.cli:main"` ve geriye dönük uyumluluk için `pyengine = "pyengine:cli_main"`.
- **Import ve CLI:**
  - Tüm `from pyengine`, `import pyengine`, `python -m pyengine` geçişleri -> `pyreels` (tüm `pyreels/`, `projects/`, `tests/`, `scripts/`, `legacy/`).
- **Metinler, Rozet ve Branding:**
  - `AGENTS.md`, `README_TR.md`, `CHANGELOG.md`, `PLAN.md`, `docs/AGENT_LOG.md`, `KURULUM.bat`, `STUDIO.bat`, `.github/workflows/ci.yml`, JSON şema `$id`/`title`, hata mesajları, CLI help, `preview.html` başlığı -> `PyReels` / `pyreels`.
  - Ekrana basılan rozet `"PYENGINE / 1.0 RC"` -> `f"PYREELS / {pyreels.__version__}"` (sabit yazılmaz).
  - Proje düzeyinde `{"branding": false}` ile kapatılabilir; varsayılan açık (`true`) ve `preview` + `render` tutarlı davranır. (Golden PNG testi `rc.json` uyumu kontrol edilir.)
- **Geriye Uyumluluk Shim:**
  - `pyengine/__init__.py` (küçük shim paketi): `DeprecationWarning` yayıp `pyreels` modüllerini ve alt modüllerini (`pyengine.cli`, `pyengine.schema`, vb.) yönlendirir.
  - `pyengine` CLI komutu da uyarı yazıp `pyreels.cli:main` çağırır.
  - Eski 1.0 ve 1.1 proje JSON'ları (`schema_version: "1.1"`) değişmeden çalışır.
- **Kilit Testi:**
  - `tests/test_rename_lock.py`: kod tabanında kalan `pyengine` geçişlerini tarar; yalnızca izinli dosyalar (`pyengine/`, `CHANGELOG.md`, `docs/AGENT_LOG.md`, `PLAN.md`, `PLAN_1_1_1.md`, `tests/test_rename_lock.py`, `pyproject.toml` shim satırı, migration notu) dışında tek bir geçişe bile izin vermez.

## Adım 3: Lint False-Pass Düzeltmesi
- **Yeni AOV + Derinlik + Parlaklık Kontrolleri (`pyreels/lint.py`):**
  1. `HEAD_CROPPED`: aktör maskesinin üst kenara (`y == 0` / üst %2 bant) taşma/kırpılma oranı eşiği aşarsa hata/uyarı + öneri (`"camera.eye uzaklaştır veya yukarı kaldır, fov arttır"`).
  2. `ACTOR_TOO_LARGE` / `ACTOR_TOO_SMALL`: aktörün kadraj kaplama yüzdesi (`> 0.65` çok büyük, `< 0.03` çok küçük) + eşik + düzeltme önerisi.
  3. `CAMERA_TOO_CLOSE`: AOV derinlik tamponunda aktör piksellerinin minimum mesafesi `< 0.75m` ise kamera yüzün/gövdenin içine girmiştir + öneri (`"camera.eye uzaklaştır veya push-in end_distance arttır"`).
  4. `OVEREXPOSED` / `UNDEREXPOSED`: ortalama parlaklık (`mean_luma > 215` veya `< 20`) ve yanmış piksel yüzdesi (`luma >= 250` oranı `> 0.18`) + öneri (`"ışığı azalt veya post.exposure düşür"`).
- **Her kuralın JSON çıktısı:** `code`, `severity`, `rule`, `threshold`, `value`, `suggestion`, `message`.
- **Fixture & Testler (`tests/test_lint_v111.py`):**
  - `HEAD_CROPPED`, `ACTOR_TOO_LARGE`, `ACTOR_TOO_SMALL`, `CAMERA_TOO_CLOSE`, `OVEREXPOSED` için kasıtlı bozuk projelerle doğrulama.
  - `office` seti aşırı pozlama düzeltmesi (`pyreels/set_builder.py` ışık dengesi) + `AGENTS.md` örnek projesinin kendi `lint`'inden **0 hata, 0 uyarı** ile temiz geçmesi ve testle kilitlenmesi.

## Adım 4: Lite Test Düzeltmesi
- `projects/town/test_v9.py` (`test_contact_pins`, `test_shooting`) ve `tests/test_nle.py` (`test_export_and_proxy`): `assets-demo/` dosyaları yoksa `@unittest.skipUnless(..., "assets-demo media not present in lite package")` ile temizce atlanır.
- Lite pakette `python -m unittest discover -v` 0 hata / 0 fail ile biter ve skip sayısı raporlanır.

## Adım 5: Çekirdek Bağımlılığı (`pyreels/backends/`)
- `pyreels/backends/__init__.py`: `register_backend(name, backend)`, `get_backend(name="town")`, `list_backends()` kayıt arayüzü.
- `pyreels/backends/town.py`: `projects.town.*` entegrasyonunu tek noktada sarmalayan varsayılan `"town"` backend'i.
- Çekirdek modüller (`character.py`, `preview.py`, `lint.py`, `render_runner.py`, `set_builder.py`, `capabilities.py`) doğrudan `projects.town` yerine `pyreels.backends.get_backend("town")` üzerinden çağrı yapar.

## Adım 6: Lite Paket (`PyReels_v1_1_1_lite.zip`) ve Temiz Kabul Testi
- `PyReels_v1_1_1_lite.zip` üretilir (`< 5 MB`).
- Temiz bir geçici dizinde zip açılır, venv kurulur, `pip install .` yapılır, repo dışındaki bir çalışma dizininden `AGENTS.md` akışı (`doctor -> capabilities -> validate -> preview -> lint -> render [GPU varsa]`) ve lite `unittest` çalıştırılıp gerçek sonuçlar `docs/AGENT_LOG.md`'ye kaydedilir.
