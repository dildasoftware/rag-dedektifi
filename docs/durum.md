# Proje durumu ve kararlar

Uzun geliştirme sürecinde nerede kaldığımızı ve neden öyle yaptığımızı gösterir. Her adım sonunda
güncellenir. Sayıların ayrıntısı [sonuclar.md](sonuclar.md), kurallar [yontem.md](yontem.md) içinde.

## Şu an (26 Aralık 2026)

- Yedi projenin kelime araması, altı projenin modelli araması bağlı ve ölçüldü.
- Sekizinci proje (`ilacasistani`) sahibinin izniyle bağlandı; 53 sorusu onaylı.
- 11 bozulma, dış projelerde 2 düzeltme sınanabiliyor.
- Kelime aramasında önerilen seçici `ucb-hafiza`, modelli aramada `ucb`. İkisi de dil modeli
  kullanmaz.
- Tek ajan var: kod kısa liste çıkarır, dil modeli seçer. UCB'nin kelime aramasında 7 projenin
  5'inde, modelli aramada 6 sistemin 5'inde önünde; ikisinde de fark kesin değil.

## Kararlar

| Karar | Gerekçe | Ne değiştirir? |
|---|---|---|
| Modelli aramada önerilen seçici `ucb` | Hafıza 5 deneyde +0,67 ama 4 / 1 / 1, p = 0,125; kural karşılanmadı | Daha çok modelli sistemle yeni sınav |
| Kelime aramasında önerilen seçici `ucb-hafiza` | 5 deneyde 7 projenin 7'sinde önde (p = 0,016), 15 deneyde düşürmüyor | Onu projeler genelinde geçen bir yöntem |
| Genel sonuçta gözlem birimi proje | Seed eklemek başka projeler hakkında bilgi vermez | – |
| Eski serbest ajan kaldırıldı | Aynı seed'lerde yeni ajan +1,06 bulgu, yaklaşık üçte bir süre | – |
| Yeni proje ancak yazılı ölçütleri sağlarsa bağlanır | Az sorulu ya da çok küçük setler gürültü ekler | – |
| Puanı kod hesaplar, dil modeli yalnızca karar verir | Modelin sayı uydurması sonuca giremez | – |
| Karar kuralı koşudan önce yazılır | Sonuca bakıp ölçüt seçmek kendimizi kandırmak olur | – |
| Dış projede harfler silinmez, geri getirilir | Belgelerin dizinine dokunamıyoruz | Projenin kendi dizinini yeniden kurması |
| Kendi kelime aramamızda harfler silinir | Dört projede geri getirmekten geride kalmadı | Gerçek bir kök bulucu eklenmesi |
| `okundugu_gibi` tek bir bozulma | Yabancı sözcük kuralı tek başına çok az soruya uyuyor | İlaç projesinde ayrı bir ilaç adı bozulmasının denenmesi |
| Model eğitimi ertelendi | Kayıpların çoğu eğitimsiz düzeltmeyle geri geliyor | Düzeltmelerin yetmediği bir hata türü |
| Boğaziçi hibritinde yeniden sıralayıcı kapalı | CPU'da çok yavaş; kapatmak projenin kendi seçeneği | GPU'lu ölçüm |
| İlaç projesi Ollama ile ölçülür | Projenin Foundry Local'ı yerine aynı adlı model; paketleme farklı, sonuç bire bir aynı olmayabilir | Foundry Local ile doğrulama |
| Modelli aramalar ortak hafıza kullanır | Tek örnekten öğrenen hafıza güvenilmezdi | Türler arasında ters etki görülmesi |
| Yinelenen aramalar bellekten cevaplanır | Doğrulama hep aynı metinleri sorar; bütçe hesabı değişmez | Aynı soruya farklı cevap veren bir proje |
| Tek yarış iş akışı (`yaris.yml`) | Eskisi her işte bütün projeleri yeniden öğreniyordu | – |
| Başka projelerin zayıflığı adıyla yazılmaz | Önce sahibine haber verilmeli | Sahibinin izni |

## Bilinen açıklar ve teknik borç

- Aracın başarısı bağlı projelerin yeni sorularında kanıtlı, hiç görmediği projelerde değil.
- `test` bölümü kullanıldı. Bundan sonraki iddialar için yeni soru ya da yeni proje gerekir.
- Modelli aramada ne hafızanın ne dil modelinin üstünlüğü kanıtlı.
- Ajan az bütçeyi düzeltmelere harcayabiliyor; 5 deneyde önerilmez.
- İki proje tavan etkisi yüzünden yöntemleri ayırt etmiyor.
- Adsızlık kısmi: bağlı projelerin adı ve kayıp oranları herkese açık GitHub Actions kayıtlarında
  birlikte görünüyor; tablolardaki soru sayılarından da tahmin edilebilir.
- `mypy` bağlı değil; denemede yalnızca tür açıklaması düzeyinde uyarılar verdi.
- Eş anlamlı ifade, kelime sırası ve Türkçe-İngilizce karışık sorgular henüz üretilmiyor; bunlar
  anlamı değiştirebileceği için insan onayı ister.

## Sıradaki görev: son sınavın 2. bölümü için yeni projeler bulmak

Araç, bağlı projelerin yeni sorularında sınandı ve geçti. Hiç görmediği projelerde ne yapacağı
bilinmiyor. İki aday ayrıldı; p < 0,05 için en az altı proje gerekiyor.

Kabul ölçütleri:

1. En az altı aday, [yontem.md](yontem.md) içindeki proje ölçütlerini karşılıyor.
2. En az dört farklı alan; bağlı projelerin belgelerini kullanan aday alınmaz.
3. Adaylarda yalnızca lisans, kod, soru sayısı ve düzgün yazım denetlenir. Hiçbir bozuk yazım
   denenmez.
4. Sınavın kuralları, bütün adaylar belli olduktan sonra ve koşudan önce yazılır.
5. Yeterli aday çıkmazsa bu yazılır; ölçüt gevşetilmez.

Önceki görev (son sınavın 1. bölümü) bitti: iki ölçü de geçti.

`turkish-rag-eval` hibritinin eksik karşılaştırması da yapıldı: köprü, projenin kendi arayüzüyle 58
sorunun 58'inde aynı ilk 10 parçayı veriyor. Projenin yayımladığı sonuçla 58 sorunun 56'sı aynı;
nDCG@10 0,614, yayımlanan 0,613. İki sorudaki farkın nedeni araştırılmadı.
