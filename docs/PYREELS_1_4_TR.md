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
