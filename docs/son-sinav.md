# Son sınav

Bu sınav bir kez yapılır. Kuralları Dilara 26 Aralık 2026'da, koşudan önce onayladı.
Sınavın çalıştığı sürüm: `08f26c1`.

**Sonuç: iki ölçü de geçti** (8 projenin 8'inde artı, p = 0,008). Ayrıntı ve sınırlar:
[sonuclar.md](sonuclar.md). 2. bölüm, yani yeni projeler, henüz yapılmadı.

## Neden gerekli?

Bütün bulgular `kesif` sorularında bulundu ve aynı sorularda doğrulandı. Büyük harf ve tam ASCII
rastgele olmadığı için yeni seed onlarda yeni bir sınav da değil. Soru şu: **aracın bildirdiği
açıklar, hiç kullanılmamış sorularda da görülüyor mu?**

## 1. bölüm: bağlı sekiz projenin ayrılmış soruları

| Proje | `kesif` | `test` |
|---|---:|---:|
| ilk-yardim-asistani | 42 | 20 |
| bogazici-regulation-assistant | 26 | 13 |
| consultqa | 200 | 400 |
| ilacasistani | 35 | 18 |
| telcoai-enterprise-agent | 54 | 40 |
| turkish-rag-eval | 38 | 20 |
| turkish-regulation-rag | 46 | 23 |
| yerel-rag-asistani | 81 | 41 |

**"%10 eşiğini test'te de geçti mi?" diye sormuyoruz.** Gerçek kaybı %15 olan bir açık, 12 soruluk
bir sette eşiği yalnızca %56 olasılıkla geçer. Doğru bulgular da kalırdı. Onun yerine:

- **Yöntem:** önerilen seçiciler (kelime aramasında `ucb-hafiza`, modelli aramada `ucb`), 15 deney,
  seed 601-610, yalnızca `kesif` sorularında. Sonra bildirdikleri `test` sorularında ölçülür.
- **1. ölçü, açıklar:** tek bozulmalı bulgularda, bildirilen bozulmaların `test` kaybı eksi
  bildirilmeyen bozulmaların `test` kaybı. Araç gürültü bildiriyorsa fark sıfır civarında olur.
- **2. ölçü, düzeltmeler:** önerilen düzeltmelerin `test` sorularındaki net etkisi.
- **Gözlem birimi projedir:** önce seed'lerin, sonra projenin aramalarının ortalaması alınır.
  Hiç bulgu çıkmayan proje o ölçüye girmez ve sayısı yazılır.
- **Karar:** iki ölçü için kesin Wilcoxon işaretli sıra testi ve Holm düzeltmesi. Ortalama artı ve
  p sınırın altındaysa "yeni sorularda da geçerli" yazılır; değilse "kanıtlanmadı".
- Dil modelli ajan bu kararın dışındadır: önerilen yöntem değil.

Koşudan önce netleştirilen ayrıntılar (onaylanan kuralları değiştirmez):

- **Sistemler (13):** yedi projenin kelime araması ve altı projenin modelli araması.
- **Bildirilen açık:** aracın yazdığı tek bozulmalı, düzeltmesiz bulgu. Kendi doğrulamasını geçmemiş
  bulgular da sayılır; onları elemek sonucu olduğundan iyi gösterirdi.
- **Bildirilmeyenler:** 11 bozulmanın kalanı. Kayıp, `test` bölümünde düzgün yazımda bulunan soruların
  oranıdır; rastgele bozulmalar 5 seed'in (1001-1005) ortalamasıdır.
- **Düzeltmenin net etkisi:** bozuk yazımda düzelen eksi bozulan, artı düzgün yazımda kazanılan eksi
  kaybedilen; aynı paydaya oranla.
- **Hafıza** yalnızca diğer projelerin `kesif` sorularından gelir.
- **Kod sınandı:** uydurma verilerle. Benzetimde, yalnızca gürültü varken ilk ölçü %0,7, gerçek
  açıklar varken %97 oranında geçti (1000'er deneme; gerçek veriden daha düzenli olabilir).
- **Prova** `kesif` sorularında, iki sistemle ve başka seed ile yapılır.

## 2. bölüm: hiç görülmemiş projeler

Birinci bölüm yeni **soruları** sınar, yeni **projeleri** değil. Bunun için ayrılmış iki aday var;
kabul ölçütlerini karşılayıp karşılamadıkları henüz denetlenmedi.

İki projeyle p en iyi durumda 0,5 olur; sonuç ne çıkarsa çıksın kanıt sayılmaz. Öneri: en az altı
yeni proje toplanana kadar bu bölümü yapmamak ve iki adaya dokunmamak.

## Ortak kurallar

1. Araç dondurulur: sınavın çalıştığı commit bu dosyaya yazılır, sonrasında eşik, yöntem ya da
   bozulma değişmez.
2. Bütün işler tamamlanmadan sonuç okunmaz. Teknik nedenle düşen iş aynı seed ile yinelenir.
3. Sonuç olumsuz da olsa yayımlanır. `test` soruları bundan sonra "görülmemiş" sayılmaz.
