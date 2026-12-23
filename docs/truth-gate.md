# Truth_Gate ile ölçüt kontrolü

[Truth_Gate 0.5.1](https://github.com/Mukanto/truth_gate/tree/41967f5e6c325dd505c291104ba103d01c32300e) isteğe bağlıdır. TKX-Lab'den bağımsızdır. Kaynak depoya yazılmaz. NumPy 2.4.1 ve Python 3.14.2 kullanıldı.

**Zamanlama.** Bu kontrol K02'nin ilk sonuçları görüldükten sonra ve K03 ölçülmeden önce yapıldı. [Üretimdeki karar kodu](../karar.py) iki sentetik çalışmaya aynı biçimde eklenir. Gerçek veri okunmaz. Birleşik dosya oluşturmak, yerel modül içe aktarımında Python'un otomatik önbellek erişiminin ayrı bir ihlal olarak değerlendirilmesini önler.

Aşağıdaki örneği izole bir Python ortamında proje kökünden çalıştırın. NumPy ve Git gereklidir.

```sh
python -m pip install --no-deps "git+https://github.com/Mukanto/truth_gate.git@41967f5e6c325dd505c291104ba103d01c32300e"
python -B kontrol_k02.py
python -B -m truth_gate check raporlar/k02_study.py --out raporlar/sabit.json
python -B -m truth_gate verify raporlar/sabit.json raporlar/k02_study.py
python -B -m truth_gate check raporlar/k02_variable.py --out raporlar/degisken.json
python -B -m truth_gate verify raporlar/degisken.json raporlar/k02_variable.py
```

- **Sabit kontrol** · NOT_FALSIFIABLE, K5_HOLDS_ON_NOISE. Üç gürültü örneğinden biri başarı sayıldı. İlk check bu nedenle sıfırdan farklı çıkış kodu verebilir.
- **Ek değişken kontrol** · FALSIFIABLE. 500 tekrarda olumlu örneklerin 500'ü, eşit hacim karşılaştırmalarının 0'ı, gürültü örneklerinin 7'si ve sıfır etki dünyasının 1'i başarı sayıldı. İki kontrolün üretim kodu ve eşikleri aynı. Girdi dağılımları ve tekrar düzeni farklı. Sonuçlar birbirinin yerini tutmuyor.
- İki sertifikanın gövde özeti de kendi doğrulama koşusunda yeniden üretildi. Bu test, bildirilen sentetik koşullarda karar kuralının yanlışlanabilirliğini inceliyor. Saha başarısı, veri kalitesi veya gelecek dönem doğruluğu üzerine sertifika vermez.
