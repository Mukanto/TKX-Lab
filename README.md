# TKX-Lab 0.2.0

Bir tahminin üretildiği anda hangi ölçümlere erişilebildiğini sınar. İki yöntemin tercih sırası değişirse, ilk tercihi geri getirmek için en az kaç kanalı zamanında almak gerektiğini hesaplar.

[Deney sonuçları](docs/sonuclar.md) · [Sınama protokolü](docs/K02-protokol.md) · [Truth_Gate kontrolleri](docs/truth-gate.md)

## Kurulum ve ilk deneme

Python 3.11 veya üstüyle, tercihen bir sanal ortamda çalıştır.

```sh
git clone https://github.com/Mukanto/TKX-Lab.git
cd TKX-Lab
python -m pip install -r gereksinimler.txt
python tkx.py --sentetik
python tkx.py --sentetik --aktarim
```

Tarayıcıda `raporlar/Denetim.html` ve `raporlar/Aktarim.html` dosyalarını aç. İlkinde bir gecikme seçip zamanında ulaşan kanalları değiştir. İkincisinde geçmiş veriden seçilen kanalların sonraki dönemlerdeki etkisine bak. Girdi verisini paylaşmadan çevrimdışı çalışabilirsin.

Windows'ta **Baslat.cmd** ile de çalıştırabilirsin. Pencereden yapılan her analiz ayrı tarihli klasöre kaydedilir.

## Geçmişteki seçim gelecek dönemde işe yarıyor mu?

`python tkx.py --aktarim --veri olcum.csv --gun 90` geçmiş 90 günden kanal seçer. Dört gün bekledikten sonra izleyen 90 günde aynı listeyi sınar. Sondan başlayarak uygun tüm tam dönemler kullanılır. Bir dönem için en az 212 günlük veri gerekir. Bu kip 12, 24 ve 48 saat sabit gecikmelerde günlük ve haftalık yöntemleri karşılaştırır.

ECL deneyinde aynı sayaç 10 dönemin tamamında en fazla katkıyı sağladı. Geçmişte en yüksek tüketime sahip kanalı seçmek de aynı sonucu verdi. Bu nedenle rapor basit tüketim kuralını, beklenen rastgele seçimi ve en büyük kanal çıkarıldığında sonucu ayrıca gösterir. ECL dağıtıma dahil değildir.

## Kendi verin

**Ölçüm deneyi.** UTF-8, virgülle ayrılmış CSV. Başlıkta date ve farklı kanal adları. Satırlar saat başında, düzenli, eksiksiz, sayısal olmalı. Saat dilimi belirtilmezse UTC kabul edilir. Testin ilk gününden önce 28 günlük geçmiş gerekir. Son eksik gün dışarıda kalır. Ölçüm saatinin o değerin oluştuğu anı temsil etmesi gerekir. Saat başı etiketiyle bir sonraki saatin toplamını veren dosyalarda önce etiketi dönem sonuna taşı.

```csv
date,S1,S2
2026-01-01T00:00:00Z,8.1,21
2026-01-01T01:00:00Z,8.4,19
```

İsteğe bağlı gecikme dosyası aynı tarihler ve aynı sütunları içerir. Hücreye ölçümün kaç saat sonra ulaştığını yaz. Örneğin 0,5 saat için CSV içinde `0.5` kullan. Ulaşılamayan ölçümler ileriye bakılarak doldurulmaz. Boş veya negatif gecikme kabul edilmez. Bu kip yerleşik dört yöntemi yeniden hesaplar.

**Dış model denetimi.** [Tahmin](ornek/tahmin.csv) ve [gerçekleşme](ornek/gercek.csv) örneklerini kullan. Zamanlarda Z veya UTC farkı zorunludur. Her seri, hedef ve tahmin anı için iki yöntem de bulunmalıdır. inputs_available_at, kullanılan son girdinin erişim anıdır. Girdinin tahminden sonra ulaşması veya tahminin hedef saatine yetişmemesi ihlal sayılır. Bu zaman bilinmiyorsa karar doğrulanamaz. Eğitim geçmişinin doğruluğu dosyalardan çıkarsanamaz.

Her ölçüm ve düzeltmeyi ayrı gerçekleşme satırında, gerçek geliş saatiyle tut. Eski satırı silme. Gerçekleşmeyen hedefler bekler. Tam kapsam sağlanınca düşük MAE'li yöntem gösterilir. Aynı anda gelen düzeltmeler birlikte işlenir. Her çalıştırma iki girdi dosyasından geçmişi yeniden oluşturur. Harici modelin başka bir veri gecikmesi altında ne tahmin edeceği bu iki dosyadan bilinemez.

## Komut satırı

TKX-Lab klasöründe çalıştır. Bu makinede Python 3.14.2, NumPy 2.4.1, pandas 2.3.3 ve Tk 8.6 mevcut. Temiz ortam için Python 3.11+ ve [bağımlılıklar](gereksinimler.txt) gerekli. Tk yalnızca pencere, Node.js yalnızca arayüz mantığı testi için kullanılıyor.

```powershell
python -B tkx.py
python -B tkx.py --veri olcum.csv --gun 30 --cikti raporlar/ay1
python -B tkx.py --veri olcum.csv --gecikme gecikme.csv --gun 30 --cikti raporlar/ay2
python -B tkx.py --tahmin ornek/tahmin.csv --gercek ornek/gercek.csv --cikti raporlar/ornek
python -B -m unittest -v
node test_rapor.cjs
```

Parametresiz çalıştırma yan dizindeki psc/data altında ECL.csv ve ETTh2.csv varsa bunları, yoksa sentetik veriyi kullanır. Komut satırında aynı çıktı dizini ve kip seçilirse üretilen raporlar yenilenir. Ayrı koşular için --cikti ile farklı klasör seç. Raporların içinde kanal adları, ölçüm hataları ve dış denetimde gerçek değerler bulunabilir. Paylaşmadan önce içeriğini incele.

## Sınırlar

Gecikme deneyi ham birimde ortalama mutlak hata kullanır. Kanal ölçekleri ve farklı birimler sonucu etkileyebilir. Bu maliyet ve risk modeli değildir. En düşük hata ile operasyonel olarak en uygun model her zaman aynı olmayabilir. Eşit maliyetli, bağımsız kanallar için en az kanal hesabı geçerlidir. Ortak parametreli veya kanallar arası tahmin yapan bir modele doğrudan uygulanamaz. Sonuçlar pilot inceleme amaçlıdır.

## Contributors

- [Mukanto](https://github.com/Mukanto) — proje sahibi, araştırma yönü ve önceki çalışmalar.
- OpenAI Codex — yapay zekâ destekli geliştirme, deney tasarımı, uygulama, yazılım testleri ve belgeleme.
