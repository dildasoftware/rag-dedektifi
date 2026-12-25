# Proje durumu ve kararlar

Uzun geliştirme sürecinde nerede kaldığımızı ve neden öyle yaptığımızı gösterir. Her adım sonunda
güncellenir. Sayıların ayrıntısı [sonuclar.md](sonuclar.md), kurallar [yontem.md](yontem.md) içinde.

## Şu an (26 Aralık 2026)

- Dört projenin kelime araması bağlı ve ölçülebiliyor; birinin modelli araması da bağlı.
- 11 bozulma, dış projelerde 2 düzeltme sınanabiliyor.
- Dil modelsiz en iyi deney seçici `ucb`.
- Listeli ajan 15 deneyde UCB'nin biraz önünde (iki sınavda +0,44 ve +0,22), ama üstünlüğü
  kesinleşmedi. 5 deneyde geride.
- Deneyim hafızası son ölçümlerde kazanç vermedi, kapalı duruyor.

## Kararlar

| Karar | Gerekçe | Ne değiştirir? |
|---|---|---|
| Önerilen seçici `ucb` | Listeli ajan iki karar kuralını da karşılamadı | Onu yeni seed'lerde geçen bir yöntem |
| Dil modeli serbest deney yazmaz, listeden seçer (`--shortlist`) | 15 deneyde eski ajandan +1,06 bulgu ve yaklaşık üçte bir süre | – |
| Hafıza varsayılan değil | Ölçüt üç sistemle karşılanmadı; tek uç proje sırayı bozuyor | Daha çok ve çeşitli projeyle yeni ölçüm |
| `ucb-hafiza` önerisi geri çekildi | Kazancı yeni bozulma eklenince yinelenmedi | Aynısı |
| Puanı kod hesaplar, dil modeli yalnızca karar verir | Modelin sayı uydurması sonuca giremez | – |
| Karar kuralı koşudan önce yazılır | Sonuca bakıp ölçüt seçmek kendimizi kandırmak olur | – |
| Dış projede harfler silinmez, geri getirilir | Belgelerin dizinine dokunamıyoruz | Projenin kendi dizinini yeniden kurması |
| Kendi kelime aramamızda harfler silinir | Dört projede geri getirmekten geride kalmadı | Gerçek bir kök bulucu eklenmesi |
| `okundugu_gibi` tek bir bozulma | Yabancı sözcük kuralı tek başına çok az soruya uyuyor | Marka veya ilaç adı içeren bir proje |
| Model eğitimi ertelendi | Kayıpların çoğu eğitimsiz düzeltmeyle geri geliyor | Düzeltmelerin yetmediği bir hata türü |
| Başka projelerin zayıflığı adıyla yazılmaz | Önce sahibine haber verilmeli | Sahibinin izni |

## Bilinen açıklar ve teknik borç

- Yöntemler üç projede karşılaştırıldı; ikisi aynı alandan. En büyük eksik bu.
- Listeli ajan az bütçeyi düzeltmelere harcayabiliyor.
- Eski serbest ajan hâlâ `agent` komutunun varsayılanı.
- `mypy` bağlı değil; denemede yalnızca tür açıklaması düzeyinde uyarılar verdi.
- Eş anlamlı ifade, kelime sırası ve Türkçe-İngilizce karışık sorgular henüz üretilmiyor; bunlar
  anlamı değiştirebileceği için insan onayı ister.

## Sıradaki işler

1. Farklı alanlardan yeni projeler (hedef: en az sekiz). Hafıza ve listeli ajan sonra yeniden ölçülür.
2. Listeli ajanı varsayılan yapıp eski ajanı kaldırmak (mimari karar, onay bekliyor).
3. `test` bölümü ve hiç dokunulmamış sınav projeleriyle tek seferlik son ölçüm.
