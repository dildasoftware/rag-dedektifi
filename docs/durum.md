# Proje durumu ve kararlar

Uzun geliştirme sürecinde nerede kaldığımızı ve neden öyle yaptığımızı gösterir. Her adım sonunda
güncellenir. Sayıların ayrıntısı [sonuclar.md](sonuclar.md), kurallar [yontem.md](yontem.md) içinde.

## Şu an (26 Aralık 2026)

- Yedi projenin kelime araması bağlı (altı alan); dördünün modelli araması da bağlı.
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
| Başka projelerin zayıflığı adıyla yazılmaz | Önce sahibine haber verilmeli | Sahibinin izni |

## Bilinen açıklar ve teknik borç

- Yöntemler yalnızca kelime aramasında karşılaştırıldı. En büyük eksik bu.
- Ajan az bütçeyi düzeltmelere harcayabiliyor; 5 deneyde önerilmez.
- İki proje tavan etkisi yüzünden yöntemleri ayırt etmiyor.
- `mypy` bağlı değil; denemede yalnızca tür açıklaması düzeyinde uyarılar verdi.
- Eş anlamlı ifade, kelime sırası ve Türkçe-İngilizce karışık sorgular henüz üretilmiyor; bunlar
  anlamı değiştirebileceği için insan onayı ister.

## Sıradaki görev: anlamsal aramalar

Bağlı projelerin kendi modelli aramalarını da ölçmek. Çoğu gerçek RAG bunu kullanıyor ve açıkları
farklı: `e5-small` büyük harfte, kelime aramaları Türkçe harflerin eksikliğinde zorlanıyor.

Durum: 4 / 6 sistem bağlı. Üçü yayımlanan ya da projeyle aynı sonucu verdi; `turkish-rag-eval`
hibritinin parça düzeyindeki yayımlanmış sonucuyla karşılaştırması eksik. Sırada
`bogazici-regulation-assistant` hibriti ve yeni bir proje var.

Kabul ölçütleri:

1. En az altı projenin **kendi** anlamsal ya da hibrit araması bağlı; projenin seçtiği model, sabit
   sürümle.
2. Her köprü, projenin yayımladığı sonuçla ya da doğrudan çağrıyla aynı sıralamayı veriyor.
3. Her sistemde düzgün yazımda bulunan en az 20 soru.
4. Kelime ve anlamsal aramanın açıkları aynı sorularda yan yana raporlanıyor.
5. Hafıza ve ajan için aynı iki kural, yeni seed'lerle, koşudan önce yazılıp uygulanıyor.
6. Testler geçiyor, ücretli servis kullanılmıyor.

Sonra: finans alanından bir proje; etiketi olmayan projelere insan onaylı soru taslağı; `test` bölümü
ve hiç dokunulmamış sınav projeleriyle tek seferlik son ölçüm.
