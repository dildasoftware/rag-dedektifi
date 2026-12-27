# Son sınav

Bu sınav bir kez yapılır. Kuralları Dilara 26 Aralık 2026'da, koşudan önce onayladı.
Sınavın çalıştığı sürüm: `08f26c1`.

- **1. bölüm, yeni sorular: geçti** (8 projenin 8'inde artı, p = 0,008).
- **2. bölüm, yeni projeler: kanıtlanmadı.** Araç sekiz projenin yalnızca dördünde açık bildirdi;
  kural en az altı istiyordu (p = 0,125).

Ayrıntı ve sınırlar: [sonuclar.md](sonuclar.md).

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

Birinci bölüm yeni **soruları** sınar, yeni **projeleri** değil. 26 Aralık 2026'da lisanslı ve soru
dosyası olan projeler tarandı; sekiz aday, kullanıcıların izleyeceği yolla (`dedektif/` klasörü ve
`check`) bağlandı. Dosyaları [sinav/](../sinav) içinde. **Yalnızca düzgün yazım denendi**, projelerin
koduna dokunulmadı, sürümleri sabit:

| Aday | Alan | Arama | Parça | Düzgün yazımda bulunan |
|---|---|---|---:|---:|
| [hybrid-legal-retriever](https://github.com/aliosmankaya/hybrid-legal-retriever) | Trafik hukuku | kelime | 262 | 77 / 90 |
| [rag-from-scratch](https://github.com/theoktay/rag-from-scratch) | Vergi hukuku | hibrit | 429 | 38 / 46 |
| [mevzuat-rag](https://github.com/kavunHasan/mevzuat-rag) | Borçlar, iş, tüketici hukuku | hibrit, yeniden sıralamalı | 978 | 64 / 64 |
| [kap-analyst](https://github.com/emrtunali/kap-analyst) | Şirket mali raporları | hibrit, yeniden sıralamalı | 286 | 73 / 76 |
| [kayu-rag](https://github.com/erimlers/kayu-rag) | Üniversite yönetmelikleri | hibrit, yeniden sıralamalı | 139 | 118 / 120 |
| [turkish-notes-rag](https://github.com/furkancol10/turkish-notes-rag) | Kişisel notlar | anlamsal | 38 | 49 / 50 |
| [rag-tr](https://github.com/hekimcan206/rag-tr) | Kurgusal belediye, şirket, ev aleti | hibrit | 191 | 185 / 186 |
| [dodi](https://github.com/sude398/dodi) | Ansiklopedi, ders kitabı, gezi, haber | hibrit | 1052 | 265 / 286 |

- **Bağlantılar doğru mu?** Aynı ölçüyü yayımlayan iki projede sonuç bire bir tuttu: `kap-analyst`
  0,961 (73 / 76) ve `rag-tr` 0,995 (185 / 186). `dodi`'de parça sayısı aynı (1052); proje ilk 5'i
  yayımlamıyor, bizim %93'ümüz onun ilk 3 (%88) ve ilk 6 (%94) sonuçlarının arasında.
- **Küçük `test` bölümleri:** `rag-from-scratch` ve `turkish-notes-rag`'da yalnızca 15-16 soru
  ayrılacak; tek soru %6-7 eder. Kurgusal örnekle yapılan provada 9 `test` sorusu, keşifte
  doğrulanan bir açığı göstermedi. Karar bu yüzden tek projeye değil, sekizine birden bakar.
- **Soru çıkarılan projeler:** `mevzuat-rag`'dan cevabı KVKK'da olan 25 soru, `dodi`'den üç Vikipedi
  konusu (Ankara Muharebesi, Fotosentez, Van Gölü); bu belgeler bağlı projelerde de var. `rag-tr`
  her bilgiyi üç biçimde soruyor; yalnızca günlük dille yazılanlar alındı.
- **Düşen aday, ÖSYM kılavuzları (turkish-rag-docqa):** ÖSYM'nin sitesi, GitHub'ın sunucularına PDF
  yerine bir web sayfası gönderiyor. Engeli dolanmadık.
- **Elenenler:** iki şirket politikası projesi (32 parça; en az 34 gerekiyor), belgeleri bağlı bir
  projeyle örtüşen bir bankacılık projesi, yalnızca 20 cevaplı sorusu olan (ikiye bölününce
  yetmeyen) bir sağlık projesi, verisi ve etiketleri depoda olmayan bir ürün arama projesi. Ölçüt
  gevşetilmedi.
- **Sınır:** üç aday hukuk metni, soruların bir kısmını yapay zekâ yazmış ve hepsi GitHub'da ölçüm
  yayımlayan özenli projeler. Sonuç bütün Türkçe projeleri temsil etmez.

### Kurallar

Dilara 27 Aralık 2026'da, koşudan önce onayladı. Sınavın çalıştığı araç sürümü: `bf6850d`.

- **Soru bölümü:** her projede sorular, metinlerinin özetine (md5) göre sıralanır; ilk üçte biri
  `test`. Bu sorular aracın okuduğu dosyadan çıkarılır; araç onları göremez.
- **Yöntem: kullanıcının çalıştırdığı `inspect` komutunun kendisi,** varsayılan ayarlarla (`ucb`, 15
  deney, hafıza yok). 1. bölüm yarış düzenini sınamıştı; insanların kullanacağı yol bu.
- **Beş koşu:** seed 611-615. Karar projeler üzerinden verildiği için daha çok seed yeni bilgi
  katmaz, yalnızca saatler ekler.
- **Bildirilen açık:** raporda DOĞRULANDI ya da SINIRDA yazan tek bozulma. DOĞRULANMADI yazanlar
  bildirilmemiş sayılır, çünkü kullanıcı onları öyle okur.
- **Ana ölçü, açıklar:** bildirilen bozulmaların `test` kaybı eksi bildirilmeyenlerinki; kaybın
  hesabı 1. bölümle aynı. Projeler üzerinde kesin Wilcoxon, iki yönlü, sınır 0,05.
- **İkinci ölçü, düzeltmeler:** raporda "işe yarıyor" yazan düzeltmelerin `test` sorularındaki net
  etkisi. Yalnızca ana ölçü geçerse sınanır; bu sabit sıra yanlış alarm oranını %5'te tutar.
- **SINIRDA etiketi:** iki etiketin `test` sorularında en az %5 kayıp verme oranı yan yana yazılır.
  Karar değil, betimleme: bulgu sayısı az olacak.
- **Bulgu çıkmayan proje** ölçüye girmez, sayısı yazılır. Altıdan az proje kalırsa sınav geçilemez.
- **Ne kadar sağlam?** Sekiz projenin sekizi artıysa p = 0,008; en küçük fark ters çıkarsa 0,016,
  ikinci en küçük ters çıkarsa 0,023. Altı projede tek bir ters sonuç bile sınavı düşürürdü (0,062);
  aday sayısı bu yüzden sekize çıkarıldı.
- **Kod sınandı:** uydurma verilerle ve aracın kendi kurgusal örneğiyle. Araç rastgele açık
  bildirseydi sınavı geçme oranı 400 denemede %5'in altında kaldı.
- Yarıda kalan ya da eksik ölçümde karar yazılmaz.

### Sonuç (27 Aralık 2026)

48 ölçüm işinin 48'i ilk denemede tamamlandı
([koşu](https://github.com/dildasoftware/rag-dedektifi/actions/runs/52010317588)). Ana ölçü geçmedi:
4 / 8 projede bildirim, ortalama +11,1 puan, p = 0,125. İkinci ölçü kural gereği sınanmadı.

**Tasarımdaki eksik:** kural, bulgu çıkmayan projeyi saymıyordu. Bir projenin gerçekten sağlam
olabileceğini, aracın orada susmasının doğru davranış olacağını hesaba katmadık. Kural sonuçtan
sonra değiştirilmedi; ders bir sonraki sınavın tasarımına kalır.

## 3. bölüm: ölçmek, tahmin etmekten iyi mi? (TASLAK, koşulmadı)

2. bölümün ölçüsü, araç bir projede hiçbir şey bildirmeyince o projeyi saymıyordu. Yeni soru her
projede sorulabiliyor: **aracı çalıştırmak, projeyi hiç ölçmeden "tipik bir proje şöyledir" demekten
daha iyi bir tahmin veriyor mu?** Vermiyorsa kimsenin aracı çalıştırmasına gerek yoktur.

- **Ölçü:** her bozulma için genel tahminin karesel hatası eksi aracın ölçümünün karesel hatası;
  gerçek değer, araçtan saklanan `test` sorularındaki kayıp. Proje puanı 11 bozulmanın ortalaması.
  Sağlam bir projede "kayıp yok" demek de puan getirir.
- **Rakip:** aynı türdeki (kelime ya da modelli) önceki projelerin ortanca kaybı. Ortalama daha zayıf
  bir rakip olurdu: çok kırılgan tek bir proje onu şişiriyor.
- **Karar:** projeler üzerinde kesin Wilcoxon, iki yönlü, sınır 0,05.

Geçme oranı, gerçek kayıpları önceki 15 sisteminkine benzeyen uydurma projelerle hesaplandı:

| Yeni proje sayısı | 8 | 12 | 16 | 20 | 24 |
|---|---:|---:|---:|---:|---:|
| Araç bugünkü gibi ölçüyorsa | %28 | %47 | %62 | %75 | %80 |
| Araç o projeyi değil başka birini ölçmüş olsaydı | %0 | %0,2 | %0 | %0 | %0 |

- **Bu soru sayılarıyla koşulmuyor.** 8-12 projeyle sınav, araç iyi olsa bile çoğu zaman
  "kanıtlanmadı" derdi; %80 için 24 yeni proje gerekiyor.
- **Daha kolay yol, proje başına daha çok soru.** Yukarıdaki tablo 2. bölümdeki sayılarla (keşifte
  24-175, `test`te 14-90 soru) hesaplandı. Her projede eşit sayıda soru olsaydı:

  | Keşif / `test` sorusu | 6 proje | 8 proje | 10 proje | 12 proje |
  |---|---:|---:|---:|---:|
  | 60 / 60 | %23 | %44 | %59 | %66 |
  | 100 / 100 | %39 | %74 | %86 | %92 |
  | 150 / 150 | %56 | %89 | %97 | %99 |
  | 200 / 200 | %65 | %95 | %99 | %100 |

- **Neden zor?** Araç az soruyla ölçtüğü için kendi ölçümü de gürültülü; tipik projelerde ortanca
  tahmin zaten iyi. Araç asıl farkı alışılmadık projelerde yaratıyor.
- **Sınır:** benzetim, yeni projelerin eskilere benzediğini ve bozulmaların birbirinden bağımsız
  olduğunu varsayar. Yeni projelerin seçimi bu ölçü değişmeden yapılmalı.

Yeniden hesaplamak için: `uv run python betikler/tahmin_sinavi.py benzetim`. Kayıplar
[genel_kayiplar.json](../sinav/genel_kayiplar.json) içinde, proje adı olmadan.

## Ortak kurallar

1. Araç dondurulur: sınavın çalıştığı commit bu dosyaya yazılır, sonrasında eşik, yöntem ya da
   bozulma değişmez.
2. Bütün işler tamamlanmadan sonuç okunmaz. Teknik nedenle düşen iş aynı seed ile yinelenir.
3. Sonuç olumsuz da olsa yayımlanır. `test` soruları bundan sonra "görülmemiş" sayılmaz.
