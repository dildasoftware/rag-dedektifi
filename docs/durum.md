# Proje durumu ve kararlar

Uzun geliştirme sürecinde nerede kaldığımızı ve neden öyle yaptığımızı gösterir. Her adım sonunda
güncellenir. Sayıların ayrıntısı [sonuclar.md](sonuclar.md), kurallar [yontem.md](yontem.md) içinde.

## Şu an (25 Aralık 2026)

- Dört projenin kelime araması bağlı ve ölçülebiliyor; birinin modelli araması da bağlı.
- 11 bozulma, dış projelerde 2 düzeltme sınanabiliyor.
- Ölçülen en iyi deney seçici `ucb-hafiza`. Dil modeli kullanmaz.
- Dil modelli ajan deney sonuçlarını kullanıyor (karışık sonuç sınavı), ama UCB'nin gerisinde.

## Kararlar

| Karar | Gerekçe | Ne değiştirir? |
|---|---|---|
| Deney seçiminde ölçüt `ucb-hafiza` | Yeni 90 koşuda 5 deneyde UCB'yi geçti, 15 deneyde düşürmedi | Onu yeni seed'lerde geçen bir yöntem |
| Puanı kod hesaplar, dil modeli yalnızca karar verir | Modelin sayı uydurması sonuca giremez | – |
| Karar kuralı koşudan önce yazılır | Sonuca bakıp ölçüt seçmek kendimizi kandırmak olur | – |
| Dış projede harfler silinmez, geri getirilir | Belgelerin dizinine dokunamıyoruz | Projenin kendi dizinini yeniden kurması |
| Kendi kelime aramamızda harfler silinir | Dört projede geri getirmekten geride kalmadı | Gerçek bir kök bulucu eklenmesi |
| `okundugu_gibi` tek bir bozulma | Yabancı sözcük kuralı tek başına çok az soruya uyuyor | Marka veya ilaç adı içeren bir proje |
| Model eğitimi ertelendi | Kayıpların çoğu eğitimsiz düzeltmeyle geri geliyor | Düzeltmelerin yetmediği bir hata türü |
| Başka projelerin zayıflığı adıyla yazılmaz | Önce sahibine haber verilmeli | Sahibinin izni |

## Bilinen açıklar

- Ajan düzeltme denemesini sona bırakıyor ve çoğu zaman bütçesi yetmiyor.
- Ajan yapılmış deneyleri ve birlikte kullanılamayan bozulmaları yeniden seçiyor; çakışmalar ona
  önceden söylenmiyor.
- Hafızalı ajan, Proje C hafızaya girdikten sonra ölçülmedi.
- Yöntemler üç projede karşılaştırıldı; ikisi aynı alandan.

## Sıradaki işler

1. Ajan ile `ucb-hafiza` birleşimi: kod yapılabilir ve denenmemiş deneylerden kısa bir liste
   çıkarır, dil modeli listeden seçer. Yeni seed'lerde `ucb-hafiza` ile yarışır.
2. Farklı alanlardan yeni projeler.
3. `test` bölümü ve hiç dokunulmamış sınav projeleriyle tek seferlik son ölçüm.
