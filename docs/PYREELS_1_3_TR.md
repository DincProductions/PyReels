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
