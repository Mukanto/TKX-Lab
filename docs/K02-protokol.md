# K02 • Geçmişte seçilen kanalların ileri dönem sınaması

23 Aralık 2026 · Deney öncesi protokol

**Soru.** Bir kanalın erişim gecikmesi geçmişte iki tahmin arasındaki farkı etkilediyse aynı kanalı yeni dönemde önceliklendirmek fayda sağlar mı?

Kaynak, ECL saatlik elektrik tüketimi (321 kanal, 2012–2014). Gecikme kayıtları mevcut olmadığı için 12, 24 ve 48 saat sabit gecikme varsayılacak. Yöntemler ve kesim saati sürüm 0.1 ile aynı. Günlük eksi haftalık ortalama mutlak hata farkı kullanılacak. Haftalık tahmin bu gecikmelerde değişmez. Kanal katkısı, gecikmeli günlük hatadan zamanında günlük hatanın çıkarılmasıdır. Pozitif değer gecikmeyi gidermenin günlük tahmini iyileştirdiği anlamına gelir. Kanal ağırlıkları eşit, değerler ham birimde.

### Sabit düzen
- Sondan hizalanmış, çakışmayan her tam 90 günlük sınama penceresinin önünde 4 tam gün boşluk ve 90 seçim günü var. Ek olarak seçim öncesinde 28 gün tarihçe gerekli. Boşluğun ilk 48 saati etiketlerin ulaşması, son 48 saati önceliğin devreye girmesi içindir. Öncelik listesi seçim değerleriyle belirlenir. Öncelik tüm sınama boyunca sabit kalır.
- Birincil deney 12 saat, tek kanal. Geçmişte günlük yönteme en çok hata azalması sağlayan kanalı seç. Aynı kanalı gelecekte zamanında almanın katkısını tüm filonun MAE biriminde bildir. Kıyaslar eşit bütçeli rastgele seçimin tam beklentisi ve seçimde en yüksek ortalama mutlak tüketime sahip kanal. Eşitlikte dosya sırası. Gelecekte en çok kazanç sağlayan kanal yalnızca geriye dönük üst sınır.
- Sınama pencerelerinde pozitif kazanım sayısı, geleceğin ilk sırasını bulma oranı, ortalama katkı ve iki kıyasa karşı fark bildirilecek. Pencereleri eşleştirerek 10.000 tekrar yüzdelik bootstrap aralığı (tohum 20261223) hesapla. Az sayıda, zamana bağlı pencere nedeniyle bu aralıklar betimsel. İki farkın da alt ucu sıfırın üzerinde ve en az %70 dönem pozitif olmadıkça ek seçim üstünlüğü iddia etme.
- İkincil deneyler her üç gecikmede en iyi 5 ve tek kanal. Ayrıca geçmişte tercihin değiştiği pencerelerde önceki en küçük geri getirme kümesini aynen dondur. Gelecekte de aynı yönde tercih değiştiyse eski liste tercihi geri getirdi mi? İlgili dönem yoksa belirsiz. Bu ölçüt tek başına hata azalması anlamına gelmez.
- Son 90 gün ve bazı önceki günler daha önce incelendi. Bu ileri zaman sıralı bir tarihsel tekrar. Bağımsız saha doğrulaması veya 2015 sonrası tahmin değildir. Son seçilen MT_313 için sadece geçmişteki sıklık gösterilebilir. Başarıya göre dönem veya bütçe ayarlama.
