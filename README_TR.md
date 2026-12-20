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

# PyReels 1.3 Lite · Karakter ve ses kılavuzu

Önce arşivi yeni bir klasöre çıkarın. İlk kurulumda KURULUM.bat dosyasını, ardından STUDIO.bat dosyasını açın. Kurulu bir Python 3.12 ortamında bağımlılıklar hazırsa doğrudan STUDIO.bat kullanılabilir. Önceki dosyaların üzerine yazmanız gerekmez.

## ElevenLabs dosyasıyla ilk sahne

1. ElevenLabs’ten konuşmayı müziksiz MP3 veya WAV olarak indirin.
2. Studio’da **ElevenLabs / Ses → Sesten yeni proje** seçeneğine girin.
3. Modeli seçin, ses dosyasını açın ve yeni JSON’a bir ad verin. PyReels sesi proje klasörüne kopyalar. Proje süresini bir sonraki 30 fps kare sınırına yuvarlar.
4. Oynat’a basın. Windows’ta önizleme için sistemin ses aygıtı kullanılır. **Planı tekrarla** seçeneği açıksa yalnızca geçerli plan döner. MP4 oluşturduğunuzda ses videoya eklenir.
5. Var olan bir JSON projesinde oyuncuyu seçip **ElevenLabs / Ses → Seçili oyuncuya ses bağla** komutunu kullanabilirsiniz. Bu işlem projedeki miks seçimini ve önceki konuşma aralıklarını değiştirir. Ses video başından çalar. Planların süreleri korunur. Değişikliği farklı adla kaydedin.

Tek bir konuşmacı için zaman damgası girmeniz gerekmez. Birden fazla kişinin aynı dosyada konuştuğu durumda konuşmacılar seslerinden otomatik ayırt edilmez. Planın speaker alanına oyuncu kimliği yazın veya her oyuncuya plan içindeki saniyelerle konuşma aralıkları verin.

~~~json
{
  "voice": "konusma.mp3",
  "shots": [{
    "set": "studio",
    "duration": 6,
    "camera": {"eye":[0,1.7,5.9],"target":[0,1.4,0],"fov":49},
    "actors": [
      {"id":"ada","character":{"preset":"woman","age":34,"fabric":"cable"},"pos":[-0.56,0,0],"speech":[[0,2.8]]},
      {"id":"efe","character":{"preset":"boy","age":9,"fabric":"stripe"},"pos":[0.56,0,0],"speech":[[2.9,6]]}
    ]
  }]
}
~~~

- **voice** dudak hareketi için temiz ses kaydıdır. **audio** verilirse bu dosya final miks olarak çalınır. Ayrı müzik ve konuşma otomatik olarak üst üste bindirilmez. İkisi zaman bakımından hizalı olmalıdır.
- **speaker** tek bir oyuncu kimliğidir. Önce oyuncunun speech veya speak seçimi, ardından plan ve proje speaker alanları kullanılır. Hiçbiri yoksa ilk oyuncu konuşur. **lip_sync** false olduğunda otomatik hareket kapanır. Elle verilmiş jaw anahtarları son sözü söyler.
- **speech_intensity** 0 ile 1,5 arasında ayarlanır. 1 varsayılandır. Konuşma kaydı bittiğinde ağız kapanır. Kalan video sessiz devam eder.
- Analiz sesin genliğini, frekans bantlarını ve ses değişimlerini işler. 13 ağız pozundan çene açıklığı, dudak yuvarlama ve gülümseme türetilir. Bu yerel yöntem yaklaşık senkron sağlar. Gürültü ve müzik hata payını artırır. İsteğe bağlı transcript metni konuşulan bölümlere yaklaşık dağıtılır. Sözcük zamanlarını tanıyan bir model kullanılmaz.
- MP3, WAV, OGG, FLAC, AAC ve M4A dosyaları FFmpeg ile yerel olarak çözümlenir. API anahtarı gerekmez.

## Süre

**Plan süresi** menüsü saniye cinsinden çalışır. 60 saniye kısa proje önerisidir. 60 saniyeyi aşan projeler uyarıyla devam eder. Tüm planların toplamı en fazla 300 saniye olabilir. 300 saniyede 30 fps için 9.000 kare hesaplanır. İlk denemeyi düşük çözünürlükte yapın. Önbellekli render uzun projelerde disk alanı kullanır. CLI’daki --max-seconds seçeneği tek çalıştırmanın işlem süresini sınırlar ve video süresini değiştirmez.

## Karakterler

Studio’da **Karakter → 8 modelin demosunu aç** komutuyla örnekleri karşılaştırın. **Karakter tasarla** penceresinde model, yaş ve kumaş seçin. Yeni başlangıç modeli seçimi mevcut görünümü yeniler. Ctrl+Z ile bu düzenlemeyi geri alabilirsiniz.

| JSON preset | Başlangıç modeli | Yaş |
|---|---|---:|
| woman | Kadın | 28 |
| man | Erkek | 31 |
| girl | Kız çocuk | 8 |
| boy | Erkek çocuk | 7 |
| teen | Genç | 15 |
| baby | Bebek | 1 |
| elder_woman | Yaşlı kadın | 73 |
| elder_man | Yaşlı erkek | 76 |

Yaş 0–110 arasında sayıdır. baby, toddler, child, teen, adult ve senior değerleri de kullanılabilir. Yaş oranları stilize çizim içindir. İki yaş altındaki karakterlerde oturarak kol ve bacak hareketi varsayılandır. Yetişkin hareketlerini denemek için oyuncuda infant_seated değerini false yapabilirsiniz. Her eylem küçük vücutlara göre elle uyarlanmadı. Karakteri değiştirince yakın plan kameranın hedefini kontrol edin.

Kumaş seçenekleri cable, plaid, herringbone, stripe, polka, knit ve twill. Saç seçenekleri swept, crop, curls, ponytail, buzz, bob, bun, silver, tuft ve pigtails. Renkler için character içinde skin_color, hair_color, eye_color, shirt, trim ve jeans alanlarını #RRGGBB olarak belirleyebilirsiniz.

## Komut satırı

Aşağıdaki örneklerde proje kökünde, bağımlılıkları kurulu Python kullanılır.

~~~powershell
python -m pyreels lipsync project konusma.mp3 --model elder_woman -o film/sahne.json --json
python -m pyreels validate film/sahne.json --json
python -m pyreels preview film/sahne.json --width 270 --fps 12 -o deneme --json
python -m pyreels render film/sahne.json --width 720 --height 1280 --fps 30 -o final.mp4 --json
python -m pyreels character create --preset woman --age 45 --fabric plaid -o kisi.json --json
python -m pyreels validate projects/town/people.json --json
~~~

Örnek people.json sekiz plan içerir. İlk ikisi paketteki konuşma sesini kullanır, kalan altı plan hareket ve yüzey örnekleridir. Büyük kurgu medyaları Lite dağıtımına dahil değildir.


---

## Önceki sürümlerin teknik başvuru notları

## Klasör düzeni

- `pyreels/` bağımsız Python paketidir. Yalnızca motoru başka bir ortamda kullanmak için arşiv kökünde `python -m pip install .` çalıştırın. GLSL kaynakları paket verilerine dahildir.
- `projects/town/` karakterleri, kostümleri, sesleri, animasyonları, 2050 ortamını, 005 bölümünü ve Studio’yu içerir. Projeye özgü yüzey kodları bu klasörün altındaki `glsl/` dizinindedir. Sürüm ekli eski proje dosyaları 005 uyumluluğu için tutuldu.
- `projects/town/rc.json` örnek GLB, BVH, ses, kamera eğrisi, toon ve durum geçişlerini gösterir. `showcase.json` hareket seçkisidir. `motion_lab.json` katalogdur. `demo.mp4` ve `proxy.mp4` kurgu denemeleri içindir.
- `tests/golden/` sabit referans karelerini, `.github/workflows/ci.yml` Linux Mesa iş akışını içerir.

Aşağıdaki komutlar arşiv kökünde PowerShell içindir. Sanal ortamı etkinleştirmeden şu satırla başlayabilirsiniz.

~~~powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m unittest discover -v
& $py -m projects.town.director --project projects/town/rc.json --frame 11.2 --passes aov --width 540 --clean --output beauty.png
& $py -m projects.town.director --project projects/town/rc.json --storyboard --width 270 --output board.jpg
& $py -m projects.town.director --project projects/town/rc.json --width 1080 --fps 30 --output rc.mp4
& $py -m projects.town.director --frame 11 --width 360 --output bigeye.png
~~~

## Animasyon ve varlıklar

Plan içindeki saniyeler yereldir. Ses ve altyazı zamanları tüm video boyunca ilerler. Dosya yolları JSON’un bulunduğu klasöre göre çözülür. Yeni bir test için aşağıdaki JSON’u `projects/town/test_scene.json` olarak kaydedebilirsiniz.

~~~json
{
  "voice": "elevenlabs_vo.mp3",
  "shots": [{
    "set": "studio", "duration": 3.6,
    "camera": {"eye": [0,1.5,5.1], "target": [0,1.35,0], "fov": 50},
    "actors": [{
      "id": "josh", "pos": [-0.45,0,0], "speech": [[2.45,3.3]],
      "controller": {"value": [[0,0],[1.6,1],[3.6,0]], "points": [[0,"idle"],[1,"wave"]]},
      "pose": {"head_yaw": {"mode":"bezier","keys":[[0,0,[0.2,0,0.65,1]],[2,0.33],[3.6,0]]}}
    }],
    "assets": [{"id":"pip","src":"pip.glb","pos":[0.65,1.65,0],"scale":0.55,"speak":true}],
    "post": {"toon":0.35}
  }]
}
~~~

**Sahne grafiği.** Plan, kamera, aktör ve varlık düğümleri UUID taşır. İlk yüklemede eksik kimlikler plan sırası ve öğe adından türetilir. Sıralamayı değiştirmeden önce Studio’da kaydederek kimlikleri kalıcı hale getirin. Matrisler satır sıralı 4×4, vektörler sütun biçimindedir. Plan matrisi oyuncu, varlık ve kameraları etkiler. Set geometri tabanı dünya uzayında sabittir. `Graph.reparent` çalışma anındaki hiyerarşiyi değiştirir. JSON kaydı plan düzeyindeki yapıyı korur.

**Hareket.** Eklem açıları radyan, aktör ve GLB yaw alanları derecedir. Eğri kipleri step, linear, smooth, spline (PCHIP) ve bezier. Bézier satırındaki dört değer sonraki parçanın normalize kontrol noktalarıdır. Bir boyutlu blend ağacı yukarıdaki örnekte, olay tabanlı durum makinesi ise rc.json içindeki STATE BLEND planındadır. Aktörün `terrain` değeri [h,dx,dz] biçiminde olup y=h+dx·x+dz·z düzlemini tanımlar. Özel yükseklik fonksiyonlarını `pyreels.animation.ground` kabul eder. IK sahne mesh’ine ışın atmaz.

**GLB ve glTF 2.0.** Opak üçgenler, tek UV kümesi, temel renk dokusu, roughness ve metallic katsayıları, dört kemik etkisi, morph POSITION/NORMAL, STEP, LINEAR, CUBICSPLINE ve quaternion enterpolasyonu desteklenir. İskelet CPU’da hesaplanır. Varlıkta `clip` animasyon dizini, `loop` döngü, `speed` hız, `morph` ise hedef adı veya sayısal dizine göre ağırlık kanallarıdır. Örnek robotu `python -m projects.town.make_bot` üretir. FBX, Draco, gerekli glTF uzantıları, saydamlık ve tam PBR doku seti desteklenmiyor.

**Yüz.** İzole konuşma dosyasını voice alanında, miks dosyasını audio alanında belirtin. GLB’de speak açıkken mesh.extras.targetNames içindeki AA, OH, EE, SS ve desteklenen diğer şekillerini sesin enerji ve frekans dağılımı sürer. Josh’ta çene ve yüzün alt bölgesi deforme olur, ifade dokusu korunur. Bu yöntem yaklaşık dudak senkronu sağlar. Fonem hizalaması yapmaz.

**BVH ve video.** Aktöre `"bvh": "reach.bvh"` ekleyin. Mixamo adları veya `aliases` sözlüğünde kaynak isimden LeftArm gibi hedef isme eşleme kullanılır. Kol, bacak ve omurga yönleri aktarılır. Y yukarı ve karakter +Z yönüne bakar. Kök hareketi ve parmak dönüşlerini ayrıca girin. Video yolu tek kişi için yerel MediaPipe Tasks modeli gerektirir. Çıktı JSON’unu aktörün pose alanına koyun.

~~~powershell
& $py -m projects.town.automation mocap input.mp4 tracks.json --model pose_landmarker.task
~~~

## Render, performans ve fizik

`Renderer` tek çekirdektir. ShaderLibrary adlı modülleri birleştirir. Örneğin `Renderer(shaders=ShaderLibrary({"style": my_glsl}))` kullanın. Parçalar mevcut uniform arayüzünü korumalıdır. `Material.draw` bir çizim kaydı üretir. `projects/town/adapter.py` kendi materyal parçalarını yükler.

- İki iç içe yönlü gölge alanı uzaklık ve kenar ağırlığıyla karışır. Klasik frustum uyarlamalı tam CSM uygulanmadı. Nokta ışıkları 16×9×8 kümeye CPU’da dağıtılır. Planın lights alanı set ışıklarının yerini alır. En çok 128 adet pos, color, radius kaydı kullanılabilir.
- hdri alanına doğrusal lat-long .hdr görüntüsü ve ibl alanına güç girin. Ortam ışığı mip seviyeleriyle yaklaşık hesaplanır. post.toon sıfır ile bir arasındadır. ACES benzeri ton eğrisi ve gama düzeltmesi kullanılır. OCIO ve path tracer yoktur.
- AOV çıkışında passes.npz içindeki depth pozitif kamera uzaklığı, normal dünya normali, mask ise aktör veya varlığa ait 24 bit kimliktir. Sıfır, ayrı kimlik verilmeyen çevre ve arka planı gösterir. PNG dosyaları önizleme içindir. Saydam yüzeyler, ekran efektleri ve yazılar AOV’ye girmez.
- Çevrimdışı render her işlem için ayrı OpenGL bağlamı kurar. Tek örnek modunda çift PBO, birden fazla örnekte zaman içinde pozlama ve örnek ortalaması kullanılır. TAA optik akışla geçmiş kareyi taşır, komşuluk sınırına kırpar ve plan kesiminde sıfırlanır. Hızlı örtüşmelerde iz kalabilir. Önbellek sıkıştırılmış PNG kullanır ve disk alanı tüketir. Donanım veya sürücü değişiminde yeni bir cache dizini seçin. İki işçi her kartta hız kazandırmayabilir.

~~~powershell
& $py -m projects.town.offline projects/town/rc.json demo_taa.mp4 --width 720 --fps 30 --workers 2 --taa --cache .frames
& $py -m projects.town.offline projects/town/rc.json blur.mp4 --width 540 --samples 3 --shutter 0.45
~~~

**Fizik API’si.** `XPBD.cloth()` ve `XPBD.strand()` sabit bağlantı, mesafe kısıtı, küre ve zemin teması sağlar. `rigid_boxes` isteğe bağlı PyBullet ile kutuların matrislerini hesaplar. Bu çözücüler Studio’da otomatik kıyafet veya saç bağlaması yapmaz. Yeniden sıralanabilir render için önce sabit zaman adımıyla simüle edip sonuçları saklayın.

~~~python
from pyreels.physics import XPBD
import numpy as np
cloth = XPBD.cloth(cols=8, rows=9)
frames = [cloth.step(1/60, accel=(2,-9.81,0), floor=-0.31) for _ in range(120)]
np.save("cloth.npy", frames)
~~~

## Kurgu ve otomasyon

Kurgu araçları JSON ve komut satırından çalışır. edit.json birden çok video ve ses kanalı, giriş zamanı, üst üste bindirme ve geçiş örneğidir. Yüksek track üste gelir. Kaynak sesi için audio true seçin. Video ve ses için fade_in ve fade_out saniye cinsindendir. Paylaşılabilen efekt zincirleri grade, flip, blur ve .cube LUT kabul eder. LUT düğümü için `{"op":"lut","path":"look.cube"}` kullanın. Varsayılan ses normalizasyonu tek geçişli -16 LUFS hedefler. lufs null devre dışı bırakır. Dalga formu JSON çıktısı her aralığın en küçük ve en büyük değerlerini içerir.

~~~powershell
& $py -m pyreels.nle proxy projects/town/demo.mp4 projects/town/proxy.mp4
& $py -m pyreels.nle preview projects/town/edit.json preview.mp4
& $py -m pyreels.nle export projects/town/edit.json final.mp4
& $py -m pyreels.nle waveform final.mp4 wave.json
& $py -m pyreels.nle whisper final.mp4 captions.json --model C:\models\whisper
& $py -m projects.town.automation plan projects/town/commands.txt plan.json
& $py -m projects.town.director --project plan.json --storyboard --width 240 --output plan.jpg
& $py -m projects.town.automation speak narration.txt voice.wav
~~~

Model olmadan her satır bir plan oluşturur. Yerel llama-cli ile plan komutuna `--model model.gguf` eklenebilir. Çıktı izinli alan ve hareketlere göre kontrol edilir. TTS Windows SAPI’de yüklü varsayılan sesi kullanır. ElevenLabs ses dosyaları yerel girdi olarak desteklenir. Yeni ses üretmek için bulut servisine veri gönderilmez.

## Test kapsamı ve isteğe bağlı kurulum

Windows ve RX 580 üzerinde temel akış, Studio, SAPI, kurgu, önbellek ve referans kareler denendi. CI yapılandırmasını arşivin kökünü depo kökü yaparak kullanın. GitHub üzerindeki Mesa çalışması henüz doğrulanmadı. Referans karşılaştırması piksel başına ortalama mutlak farkı 6 altında ve 38’den büyük kanal farkları oranını %4,5 altında tutar.

MediaPipe, faster-whisper, PyBullet, Numba ve llama-cli bu bilgisayarda çalıştırılmadı. Gerekenleri ayrı ayrı kurun. Paketlerin desteklediği Python sürümleri değişebilir. Numba yalnızca dört kemik ağırlığının matris karışımını hızlandırmayı hedefler. Bu sürümde hız ölçümü yoktur.

~~~powershell
& $py -m pip install ".[physics]"
& $py -m pip install ".[capture]"
& $py -m pip install ".[caption]"
& $py -m pip install ".[jit]"
$env:PYREELS_NUMBA = "1"
~~~
