# Proje durumu ve kararlar

Uzun geliştirme sürecinde nerede kaldığımızı ve neden öyle yaptığımızı gösterir. Her adım sonunda
güncellenir. Sayıların ayrıntısı [sonuclar.md](sonuclar.md), kurallar [yontem.md](yontem.md) içinde.

## Şu an (26 Aralık 2026)

- Yedi projenin kelime araması, altı projenin modelli araması bağlı ve ölçüldü.
- Sekizinci proje (`ilacasistani`) sahibinin izniyle bağlandı; 53 sorusu onaylı.
- 11 bozulma, dış projelerde 2 düzeltme sınanabiliyor.
- Önerilen deney seçici `ucb-hafiza`. Dil modeli kullanmaz.
- Tek ajan var: kod kısa liste çıkarır, dil modeli seçer. UCB'nin 7 projenin 5'inde önünde, fark
  kesin değil.

## Kararlar

| Karar | Gerekçe | Ne değiştirir? |
|---|---|---|
| Önerilen seçici `ucb-hafiza` | 5 deneyde 7 projenin 7'sinde önde (p = 0,016), 15 deneyde düşürmüyor | Onu projeler genelinde geçen bir yöntem |
| Genel sonuçta gözlem birimi proje | Seed eklemek başka projeler hakkında bilgi vermez | – |
| Eski serbest ajan kaldırıldı | Aynı seed'lerde yeni ajan +1,06 bulgu, yaklaşık üçte bir süre | – |
| Yeni proje ancak yazılı ölçütleri sağlarsa bağlanır | Az sorulu ya da çok küçük setler gürültü ekler | – |
| Puanı kod hesaplar, dil modeli yalnızca karar verir | Modelin sayı uydurması sonuca giremez | – |
| Karar kuralı koşudan önce yazılır | Sonuca bakıp ölçüt seçmek kendimizi kandırmak olur | – |
| Dış projede harfler silinmez, geri getirilir | Belgelerin dizinine dokunamıyoruz | Projenin kendi dizinini yeniden kurması |
| Kendi kelime aramamızda harfler silinir | Dört projede geri getirmekten geride kalmadı | Gerçek bir kök bulucu eklenmesi |
| `okundugu_gibi` tek bir bozulma | Yabancı sözcük kuralı tek başına çok az soruya uyuyor | Marka veya ilaç adı içeren bir proje |
| Model eğitimi ertelendi | Kayıpların çoğu eğitimsiz düzeltmeyle geri geliyor | Düzeltmelerin yetmediği bir hata türü |
| Boğaziçi hibritinde yeniden sıralayıcı kapalı | CPU'da çok yavaş; kapatmak projenin kendi seçeneği | GPU'lu ölçüm |
| İlaç projesi Ollama ile ölçülür | Projenin Foundry Local'ı yerine aynı adlı model; paketleme farklı, sonuç bire bir aynı olmayabilir | Foundry Local ile doğrulama |
| Modelli aramalar ortak hafıza kullanır | Tek örnekten öğrenen hafıza güvenilmezdi | Türler arasında ters etki görülmesi |
| Yinelenen aramalar bellekten cevaplanır | Doğrulama hep aynı metinleri sorar; bütçe hesabı değişmez | Aynı soruya farklı cevap veren bir proje |
| Tek yarış iş akışı (`yaris.yml`) | Eskisi her işte bütün projeleri yeniden öğreniyordu | – |
| Başka projelerin zayıflığı adıyla yazılmaz | Önce sahibine haber verilmeli | Sahibinin izni |

## Bilinen açıklar ve teknik borç

- Yöntemler yalnızca kelime aramasında karşılaştırıldı; modelli arama yarışı sürüyor.
- Ajan az bütçeyi düzeltmelere harcayabiliyor; 5 deneyde önerilmez.
- İki proje tavan etkisi yüzünden yöntemleri ayırt etmiyor.
- `mypy` bağlı değil; denemede yalnızca tür açıklaması düzeyinde uyarılar verdi.
- Eş anlamlı ifade, kelime sırası ve Türkçe-İngilizce karışık sorgular henüz üretilmiyor; bunlar
  anlamı değiştirebileceği için insan onayı ister.

## Sıradaki görev: hafıza ve ajan, modelli aramalarda

Kelime aramasında kanıtlanan hafıza, projelerin modelli aramasında da işe yarıyor mu? Dil modeli
burada UCB'yi geçiyor mu? Kurallar [yontem.md](yontem.md) içinde, "Aynı sınav, modelli aramalarda".

Kabul ölçütleri:

1. Kurallar ve seed'ler ilk koşudan önce depoda.
2. Altı sistemin altısında da bütün koşular tamam; eksik koşu varsa sonuç yazılmaz.
3. Hiçbir hedef kendi veri setinin deneyimini görmüyor (kodda ve testte).
4. Kullanılan sürümler sabit, ücretli servis yok, başka projelerin kodu değişmiyor.
5. Sonuç, olumsuz da olsa `sonuclar.md` içinde; karar tablosu ona göre güncel.

Önceki görev (altı modelli aramayı bağlayıp ölçmek) bitti.
`turkish-rag-eval` hibritinin eksik karşılaştırması da yapıldı: köprü, projenin kendi arayüzüyle 58
sorunun 58'inde aynı ilk 10 parçayı veriyor. Projenin yayımladığı sonuçla 58 sorunun 56'sı aynı;
nDCG@10 0,614, yayımlanan 0,613. İki sorudaki farkın nedeni araştırılmadı.

Sonra: finans alanından bir proje; `test` bölümü ve hiç dokunulmamış sınav projeleriyle tek seferlik
son ölçüm.
