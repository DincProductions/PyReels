<p align="center"><img src="docs/media/pyreels.png" width="294" alt="PyReels"></p>

<h1 align="center">PyReels</h1>
<p align="center"><strong>Python ve JSON ile kısa animasyon filmlerini yönet.</strong><br>
1.4 Lite &nbsp; · &nbsp; Python 3.11+ &nbsp; · &nbsp; Yerel render &nbsp; · &nbsp; MP4</p>

<p align="center"><a href="#kurulum">Kurulum</a> · <a href="#yapay-zekâ-ajanları">Yapay zekâ ajanları</a> · <a href="#seslendirme">Seslendirme</a> · <a href="README.md">English</a></p>

![PyReels ile üretilmiş dört hareketli portrede bakış, konuşma, sakal ve saç hareketi](docs/media/portraits.gif)

*[12 saniyelik karakter demosundaki](projects/town/portrait14.json) altı plandan dördü yan yana gösteriliyor.*

## Neden PyReels?

Yönetmen bir değişiklik istiyor. “Karakter önce yana baksın, sonra yarım saniye daha bekleyip gülümsesin.” PyReels’te bunun için bir JSON dosyasındaki gülümseme zamanını `1.44` saniyeden `1.94` saniyeye taşıyabilirsin. Karakter tasarımı, diyalog ve kamera ayarları korunur. Ekibin, son videoyu oluşturmadan önce değişikliği Git üzerinden inceleyebilir.

PyReels, stilize 3B karakterleri, 2B grafikleri ve sesi yerel bir Python uygulamasında birleştirir. Aynı projeyi Studio’da açabilir, JSON üzerinden düzenleyebilir veya komut satırını kullanabilen bir yapay zekâ ajanına verebilirsin.

| Üretim ihtiyacı | PyReels ne katıyor? | Sınırlar |
| --- | --- | --- |
| Bölümler boyunca tutarlı karakterler | Yaş, vücut tipi, kıyafet ve yüz ayarlarını tekrar kullanabilirsin. | Hazır karakterler stilizedir. Dışarıdan gelen modellerin kendi yüz kontrolleri gerekir. |
| Farklı dillerde seslendirme | Her ses kaydı için ağız hareketlerini yeniden oluşturabilirsin. | Ses analizi ağız biçimlerini tahmin eder. Müzik ve üst üste konuşmalar sonucu etkileyebilir. |
| Sık revizyon | Önce seçili kareleri inceleyebilir, düşük çözünürlükte deneme alabilir ve yarım kalan render’a devam edebilirsin. | 3B render için çalışan bir OpenGL ortamı gerekir. Yüksek çözünürlük işlem süresini artırır. |
| Otomasyon | Ajan, desteklenen hareketleri sorgulayabilir ve ürettiği JSON’u doğrulayabilir. | Doğrulama, kadraj ve hareket kalitesini ölçmez. Önizlemeyi incelemek gerekir. |

**Kimler için uygun?** Aynı oyuncularla dikey video serileri hazırlayan ekipler, eğitim içeriği üretenler ve çekim öncesi sahnelerini hareketli görmek isteyen yönetmenler için. Proje başına üst sınır **300 saniye**. Hızlı revizyon için **60 saniye veya daha kısa** projeler öneriyoruz. Gerçekçi kumaş çarpışmaları, ayrıntılı saç simülasyonu veya fotogerçekçi yüzler gereken yapımlarda ek 3B araçlar planla.

## Kurulum

Git ve Python 3.11 veya üzeri gerekir. Başlangıç için Python 3.12’yi öneriyoruz. Demoyu çalıştırmak için ücretli bir API anahtarına veya bulut hizmetine ihtiyaç yoktur.

```bash
git clone https://github.com/DincProductions/PyReels.git
cd PyReels
python -m venv .venv
```

İşletim sistemine uygun komutlarla sanal ortamı etkinleştir ve repodaki sürümü kur.

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install .
```

**macOS / Linux**

```bash
source .venv/bin/activate
python -m pip install .
```

### İlk altı planı oluştur

Repo kökünde çalış. İlk komutun çıktısında `ready.render_3d` değerinin `true` olduğunu kontrol et.

```bash
python -m pyreels doctor --json
python -m pyreels validate projects/town/portrait14.json --json
python -m pyreels preview projects/town/portrait14.json -o preview_out --width 270 --fps 12 --no-clip --json
```

`preview_out/preview.html` dosyasını tarayıcıda aç. `--no-clip` seçeneği videoyu kodlamadan seçili kareleri gösterir. Hareketleri izlemek için düşük çözünürlüklü bir MP4 oluştur.

```bash
python -m pyreels render projects/town/portrait14.json --width 270 --height 480 --fps 12 -o demo.mp4 --json
```

Beklenen çıktı 12 saniye süren, saniyede 12 karelik **demo.mp4** dosyasıdır. Toplam 144 kare vardır. Daha yüksek çözünürlük için `--width 1080 --height 1920 --fps 30` ayarlarını ve farklı bir çıktı adı kullan.

Masaüstü arayüzü için `python -m projects.town.studio` komutunu çalıştır. **Karakter → Yüz ve saç demosu** menüsünü aç.

## Bir bakışın zamanlaması

![Karakter yana bakıyor, bakışını değiştiriyor, gözlerini kapatıyor ve gülümsüyor](docs/media/gaze.jpg)

*İlk planın 0,00, 0,47, 0,83 ve 1,73. saniyelerinden kareler.*

[İlk karakterin](projects/town/portrait14.json) bakış ve mimik ayarlarından bir kesit aşağıda yer alıyor. Süreler planın başlangıcından itibaren saniye cinsinden ölçülür.

```json
{
  "id": "lead",
  "character": { "preset": "woman", "build": "slim", "age": 29 },
  "action": "idle",
  "blinks": [0.83],
  "look": [[0, [-0.75, 0.25]], [0.45, [0.55, -0.31]], [1.2, [0, 0]]],
  "mood": [[0, "neutral"], [0.6, "focus"], [1.44, "happy"]]
}
```

Ses dosyalarına giden göreli yolları korumak için `portrait14.json` dosyasını **aynı klasörde** çoğalt. İlk plandaki karakterin son mimik anahtarını `[1.94, "happy"]` olarak değiştir. Kopyayı doğrulayıp farklı bir dosya adına render al. İki videoda ilk planın son yarım saniyesini karşılaştır.

## Yapay zekâ ajanları

Git, terminal ve Python erişimi olan bir kodlama ajanı herkese açık repoyu indirip PyReels’i çalıştırabilir. Yalnızca metin üretebilen bir asistan ise bilgisayarında çalıştıracağın JSON dosyasını hazırlayabilir. Render aşaması için uyumlu grafik ortamı gerekir.

**Ajana verebileceğin örnek görev**

```text
https://github.com/DincProductions/PyReels.git reposunu yeni bir çalışma alanına klonla.
README.md ve AGENTS.md dosyalarını oku. Projeyi sanal ortama kur.
python -m pyreels doctor --json çalıştır. 3B render çalışmıyorsa sebebini bildir.
Hareket seçmeden önce capabilities ve schema komutlarını --json ile incele.
projects/town/portrait14.json dosyasını projects/town/my_take.json olarak kopyala.
Yalnızca ilk plandaki happy anahtarını 1.44 saniyeden 1.94 saniyeye taşı.
Kopyayı doğrula. Hata varsa kopyada düzelt.
Kopyadan 270x480 çözünürlükte, 12 fps hızında my_take.mp4 oluştur.
Değişen JSON ve MP4 dosyalarının yollarını ve son render durumunu bildir.
Orijinali koru. Dosyaları dışarı yükleme veya yayımlama.
```

Kurulu sürümün desteklediği özellikleri ve proje şemasını sorgulamak için bu komutları kullan.

```bash
python -m pyreels capabilities --json
python -m pyreels schema --json
```

Doğrulama sonucunda `valid` alanını kontrol et. Render sırasında `ok: true` ile birlikte `in_progress` dönebilir. İşlem durakladıysa aynı komutu aynı önbellekle tekrar çalıştır. Başarılı saymadan önce `status: "complete"` değerini ve MP4 dosyasının oluştuğunu kontrol et. Ayrıntılar için [AGENTS.md](AGENTS.md) dosyasına bak.

## Seslendirme

ElevenLabs veya başka bir ses aracından temiz bir MP3 ya da WAV kaydı al. Aşağıdaki örnekte repo kökünde `speech.mp3` bulunuyor. Kendi dosyanın yolunu da kullanabilirsin. PyReels kaydı yerel olarak analiz edip konuşan karakterin projesini oluşturur.

```bash
python -m pyreels lipsync project speech.mp3 --model woman -o film/project.json --json
python -m pyreels validate film/project.json --json
python -m pyreels render film/project.json --width 720 --height 1280 --fps 30 -o film.mp4 --json
```

`--model` için `woman`, `man`, `girl`, `boy`, `teen`, `baby`, `elder_woman` veya `elder_man` seçebilirsin. Daha iyi dudak senkronu için konuşmayı müzikten ayrı bir ses kanalında kullan.

---

[DincProductions](https://github.com/DincProductions) · [GitHub](https://github.com/DincProductions/PyReels) · [Issues](https://github.com/DincProductions/PyReels/issues)

