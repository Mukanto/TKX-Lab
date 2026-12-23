# Kritik kanallar sonraki dönemde de etkili mi?

**23 Aralık 2026 • ECL • 321 kanal.** 10 ayrı 90 günlük sınama dönemi. Her liste önceki 90 günde seçildi ve dört günlük ara bırakıldı. İlk sınama 15 Temmuz 2012, sonuncusu 31 Aralık 2014'te bitti. Her gecikme senaryosunda aynı 6.933.600 hedef kullanıldı. Gecikmeler varsayımsal. K02'nin süre, eşik ve kıyasları [önce kaydedildi](K02-protokol.md). Daha önce bakılmış tarihler içerdiği için bağımsız doğrulama sayılmaz.

## Birincil sonuç

12 saatlik gecikmede geçmişte seçilen MT_313, sonraki on dönemin tamamında günlük yöntemin hatasını en fazla azaltan sayaçtı. Ortalama katkısı 9,813 filo MAE birimi. Aynı bütçede rastgele seçimin beklenen katkısı 0,098. Geçmişte ortalama mutlak tüketimi en yüksek kanalı almak da on kez aynı sayacı seçti. **Ek üstünlük gösterilmedi.** Bu sonuç MT_313'ün 2015 sonrasında da kritik kalacağını göstermez.

## İkincil sonuçlar

| Saat | Bütçe | Geleceğin en iyi listesi ile kesişim | Geçmiş katkıya göre kazanç | Hacme göre kazanç | Farkın %95 aralığı |
|---:|---:|---:|---:|---:|---:|
|12|1|10/10|9,813|9,813|[0, 0]|
|24|1|10/10|14,509|14,509|[0, 0]|
|48|1|10/10|21,997|21,997|[0, 0]|
|12|5|33/50|14,320|14,082|[−0,023, 0,487]|
|24|5|39/50|22,034|21,528|[0,263, 0,733]|
|48|5|38/50|31,490|30,994|[−0,056, 1,010]|

Yalnızca 24 saat ve beş kanalda ek avantaj işareti var. Aynı veri üzerinde birden fazla karşılaştırma yapıldı. Küçük örneklem, bağımlılık ve seçime duyarlılık nedeniyle bu bulguyu yeni veride sınamak gerekiyor.

### Tercihi geri getirmek başka bir soru

Geçmişte günlük ve haftalık tahmin arasındaki sıralamayı geri getiren en küçük listeyi aynen taşıdık. Aynı yönlü değişim 12 saatte iki, 24 saatte iki, 48 saatte üç gelecekteki pencerede tekrarlandı. Liste her gecikmede yalnızca bir pencerede tercihi geri getirdi. Bu sayılar az ve senaryolar aynı günleri içeriyor. Eski listelerle otomatik müdahale önerilmiyor.

### En büyük kanalın etkisi

[K03](K03-protokol.md) keşif kontrolünde geçmişin en büyük kanalını aday listesinden çıkardık. Payda ve tüm hedefler değişmedi. 12 saatte ikinci sıradaki kanalın önceliği geçmiş etkiyle 8/10 kez doğru belirlendi. Ortalama kazanç 2,021 iken basit hacim seçimi 2,235 sağladı. 24 ve 48 saat için de hacim seçimi ortalamada daha iyiydi. Farkların aralıkları sıfıra değdiğinden üstünlük iddiası yok.

## Yeniden üretim

Saatlik, UTC sıralı, 26.304 satırlık ECL.csv için SHA-256 `0a96854fc5c6dd6775147eca20668ba571dde1848fcb2df470a666d1623f6362`. Veri depoya eklenmedi. Aynı dosya varsa `python tkx.py --aktarim --veri ECL.csv --gun 90` komutu HTML ve JSON üretir. Sentetik örnek işleyişi sınar, yukarıdaki değerleri üretmez.

Karar kuralını ayrıca [Truth_Gate ile sınadık](truth-gate.md). Olumsuz ve olumlu kontrol sonuçlarının ikisi de raporlandı.
