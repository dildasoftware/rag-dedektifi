# Yöntem

## Hata nedir?

Bir sorgu varyasyonu, üç koşul birlikte sağlanırsa hata sayılır:

1. Temiz soru, doğru parçalardan en az birini ilk 5 sonuçta buluyor.
2. Varyasyon, doğru parçaların hiçbirini ilk 5'te bulamıyor.
3. Varyasyon temiz soruyla aynı anlama geliyor.

Temiz soru zaten başarısızsa sorun yazım biçiminden kaynaklanmaz. Bu durum ayrı raporlanır.
İlk iki koşulu `failure.py` hesaplar. Üçüncüsü yazım bozulmalarında kurala, anlam düzeyindeki
değişikliklerde insan onayına dayanır.

## Aynı hatayı iki kez saymamak

Aynı sorunun aynı kategorideki bütün varyasyonları tek hata sayılır. Yoksa bir yöntem, tek bir
zayıflığı küçük harf oyunlarıyla çoğaltarak başarılı görünebilir.

## Sistemleri karşılaştırmak

Hata sayısı tek başına adil değildir: temizde daha çok soru bulan sistemin kaybedecek daha çok
sorusu vardır. Bu yüzden **bozuk yazımda bulma** da verilir: temizde bulunup bulunmadığına
bakmadan, bütün sorulardan üretilen aynı varyasyonların ne kadarında doğru parça ilk 5'te?

## Veri bölümleri

- `kesif`: Ajan burada deney yapar ve düzeltme arar.
- `test`: Yalnızca son ölçümde kullanılır. 26 Aralık 2026'daki [son sınavda](son-sinav.md)
  kullanıldı; artık "görülmemiş" sayılmaz.

Bir varyasyon her zaman kaynak sorusunun bölümünde kalır.

## Doğru parçalar

Her sorunun doğru cevabını içeren parçalar elle eşleştirilir; puanı dil modeli vermez.
Aynı cevabı veren her parça doğru kabul edilir. Soruların durumu:

- `taslak`: Yazıldı, kontrol edilmedi.
- `kontrol_edildi`: Dil modeli ikinci kez gözden geçirdi, insan onayı yok.
- `onayli`: Bir insan soruyu ve doğru parçaları okuyup onayladı.
- `reddedildi`: Hiçbir ölçüme girmez.

Hepsi `onayli` olmayan bir soru setiyle alınan sonuçlar geçicidir ve öyle etiketlenir.

## İkinci veri seti

Türkçe Vikipedi seti hazır soru ve etiketlerle gelir. Bölümler makaleye göre ayrılır: aynı
makalenin soruları hem `kesif` hem `test` bölümüne düşmez. İnsan sorularını hazırlayan kişi kendisi
etiketlediği için bunlar `onayli`, model taslakları `kontrol_edildi` sayılır. Her soruda tek doğru
parça işaretlidir; aynı bilgiyi veren başka parçalar yanlış sayılabilir.

## Dış projeler

`projeler/` altındaki her proje sabit bir commit ile indirilir ve kendi ortamında, ayrı bir
program olarak çalışır. Ona yalnızca soru gönderilir, sıralı parça kimlikleri alınır.

- **Yalnızca sorgu değiştirilebilir.** Dış sistemin dizinine dokunmadığımız için sınanabilen
  düzeltmeler ikidir: sorguyu küçük harfe çevirmek ve sorgudaki yazımı düzeltmek.
- **Sistem olduğu gibi ölçülür.** Bizim BM25'imiz eşleşmeyen parçaları döndürmez; dış sistem
  döndürüyorsa öyle ölçülür. Böyle bir parça şans eseri doğru çıkabilir.
- **Bağlantı doğrulanır.** `turkish-regulation-rag` projesinin kendi yayımladığı BM25 sonucu, 46
  sorunun hepsinde ilk 5 listesiyle birebir aynı çıktı. İlk yardım asistanında köprü ile
  doğrudan çağrı 42 sorunun hepsinde, `bogazici-regulation-assistant` ise yayımlanan sonuçla 26
  sorunun hepsinde aynı ilk doğru sırayı verdi. `yerel-rag-asistani` doğrudan çağrıyla 81 sorunun
  hepsinde aynı ilk 5 belgeyi verdi; bu projede etiketler belge düzeyindedir.
- **Sonradan bağlananlar da doğrulandı.** Doğrudan çağrıyla aynı: `turkish-rag-eval` (`bm25` 57,
  `hibrit` 58 soruda), `consultqa` `bm25`, `ilacasistani` (106 sorgu, sahte gömme sunucusuyla).
  Yayımlanan sıralamayla aynı: `telcoai-enterprise-agent` `kelime` (54 soru). Yayımlanan ya da
  projenin kendi hesapladığı ortalama puanla aynı: `telcoai-enterprise-agent` `anlamsal`,
  `consultqa` `hibrit`, `bogazici-regulation-assistant` `hibrit`.
- **Etiketler projenindir** (`ilk-yardim` ve `ilacasistani` dışında). Biz onaylamadığımız için
  `kontrol_edildi` sayılır ve sonuçlar geçicidir. Bölümler projenin kendi geliştirme / kilitli ayrımını izler;
  projede bölüm yoksa her üçüncü soru `test` olur.

### Bir proje ne zaman kabul edilir?

Ölçümden önce yazılan ölçütler. Hepsi sağlanmayan proje bağlanmaz:

1. **Lisans** ya da sahibinin izni kullanıma yetiyor; belgeler ve sorular bizim depomuza kopyalanmıyor.
2. **Kodu okundu**, sabit commit ile, anahtar veya ücretli servis istemeden çalışıyor.
3. **Kendi araması** var ve Türkçe belgelerde, etiketli Türkçe sorularla ölçülebiliyor.
4. **Yeterince soru:** `kesif` bölümünde düzgün yazımda bulunan en az 20 soru.
5. **Şans payı düşük:** ilk 5'e rastgele parça koymak soruların en çok %15'ini bulurdu. Bu da en
   az 34 parça demektir.
6. **Köprü doğru:** yayımlanan sıralamayla ya da doğrudan çağrıyla bütün sorularda aynı sonuç.

`ilacasistani` etiketli soru içermiyor; 53 soruyu biz yazdık. Her soru, cevabın geçtiği ifadeyi
taşır ve `veri.py` bu ifadenin o bölümde bulunduğunu denetler. Soruları 26 Aralık 2026'da
Dilara topluca onayladı; ilk ölçüm bu onaydan sonra yapıldı.

Bu proje, soruda ilaç adı görünce aramayı o ilacın 5 bölümüne daraltıp ilk 3'ünü veriyor. Düzgün
yazımdaki isabetin büyük kısmı bu yüzden şansla da gelebilir; projeler arasında düz isabet değil, bozulmanın yol açtığı kayıp karşılaştırılmalı.

### Kullanıcının kendi projesi

`init`, `check` ve `inspect` komutları (`local.py`, `plain_report.py`) aynı deney ortamını kullanır:

- **Yöntem `ucb`.** Dil modeli ve hafıza kullanılmaz; hafıza yalnızca bağlı projelerde ölçüldü.
- **Bulgu seçimi yarışlardakinden farklı:** en güçlü 6 deney yerine, kaybı %10'u geçen bütün tekil
  bozulmalar yazılır. İlk denemede 6 sınırını ikili bileşimler doldurmuş, %34 kaybettiren bir açık
  "görülmedi" listesine düşmüştü.
- **Düzeltmeler en büyük üç açıkta ayrıca sınanır.** Bütçe hepsine yetmeyebiliyor.
- **Bütün sorular keşifte kullanılır;** ayrı bir `test` bölümü yoktur. SINIRDA etiketi ve yeni
  seed'ler bir ölçüde korur, bağımsız soruyla sınamanın yerini tutmaz.
- **Açık çıkmayınca** rapor "açık yok" demez. Her yazım için, ölçümle bağdaşan en büyük kaybı yazar:
  %95 Wilson aralığının üst ucu. 20-300 soru için tam olasılıkla hesaplandı; gerçek kayıp bu sınırı en
  çok %3,4 olasılıkla aşıyor. Hiçbir soruyu değiştirmeyen yazım "sınanmadı" sayılır.
- **Arama sınırı:** `--max-searches` arama gönderilmeden önce denetlenir ve aşılmaz. Kalan aramaların
  en az üçte biri doğrulamaya ayrılır; sınır dolunca sınanamayan bulgular raporda adıyla yazılır.
- **Sayfa ya da belge düzeyinde etiketler:** `parcalar()` aynı kimliği birden çok kez verebilir;
  metinler birleştirilir. Aramada yinelenen kimliğin en üstteki sırası geçerlidir.
- **Denetim:** iki bağlı proje bu yolla da bağlandı. Sıralamalar eski köprüyle 243 / 243 ve 162 / 162
  sorguda aynı çıktı (düzgün, büyük harfli ve Türkçe harfsiz yazım). Node.js ile yazılmış bir proje
  de HTTP üzerinden 106 / 106 aynı sıralamayı verdi; bu denemede embedding sunucusu taklitti.

## Deneyim hafızası

`learn` komutu bir sistemi araştırma bütçesi dışında, baştan sona ölçer: her bozulmanın tek başına
yol açtığı kayıp ve kayıp varsa her düzeltmenin net etkisi. Saklananlar yalnızca oranlardır.

- **Soru, belge ve dil modeli yorumu saklanmaz.** Belgelerin lisansı ve gizliliği korunur; ajan da
  soruları ezberleyemez.
- **Kayıp çıkmayan bozulmalar da saklanır.** Yoksa hafıza yalnızca kötü haberleri hatırlardı.
- **Hedefin kendi veri setinden gelen deneyim yüklenmez.** Kontrol kodda ve testlerdedir.
- **Seed'ler ayrıdır:** öğrenme 2001-2005, doğrulama 1001-1005.
- **Not, seçenek denenince kaybolur.** İlk sürümde deneyim ajanın sabit yönergesindeydi ve ajan
  listenin başındaki bozulmaya takılıp aynı deneyi yineliyordu. Artık yalnızca henüz denenmemiş
  seçeneklerin yanında görünür.
- **Karar ölçütü yarıştan önce yazıldı:** hafıza, ancak 5 ve 15 deneylik bütçelerin ikisinde de
  doğrulanan bulgu ortalamasını düşürmez ve en az birinde yükseltirse varsayılan olur. Ölçüt
  hafızada iki sistem varken karşılandı, üç sistemle ve yeni bozulmayla karşılanmadı
  ([sonuclar.md](sonuclar.md)). Hafıza bu yüzden yalnızca `--memory` ile açılır.
- **Hafıza kanıt değildir.** Ajan ipucunu kendi deneyiyle sınamak zorundadır; bulgular yine
  bağımsız doğrulanır.
- **Aynı hafıza basit yönteme de verilir** (`adimli` ve `adimli-hafiza`). Aralarındaki tek fark
  deneme sırasıdır; böylece hafızanın katkısı ajanınkinden ayrılır.

## Metrikler

- **Bulma@5:** Doğru parçalardan en az biri ilk 5'te olan soruların oranı. Hata tanımı buna dayanır.
- **Recall@5:** Doğru parçaların ne kadarının ilk 5'e girdiği.
- **MRR@10:** İlk doğru parça ne kadar üstte? 1. sıra 1, 2. sıra 1/2 puan; ilk 10'da yoksa 0.
- **nDCG@10:** Bütün doğru parçaların sıralamadaki yeri; üst sıralar daha çok puan getirir.

BM25 sıfır puanlı parçaları döndürmez. Yoksa hiçbir kelimesi eşleşmeyen bir parça şans eseri
ilk 5'e girip başarı sayılabilirdi. Eşit puanlarda sıra parça kimliğine göredir.

## Metin işleme

`ilk5`, varsayılan yöntemdir: Türkçe küçük harf, ASCII katlama ve her kelimenin ilk 5 harfi.
Türkçede ekler sona geldiği için "yanık" ve "yanıklar" aynı terime düşer; "yanığa" ise ünsüz
yumuşaması yüzünden düşmez (`yanig` / `yanik`). Büyük bir Türkçe derlemde ilk 5 harfin etkili
bir arama sağladığı gösterilmiştir:
[Can ve ark., 2006](https://repository.bilkent.edu.tr/items/4ed9cb10-6abb-4530-8b35-cbec3bd72cc3).

## Arama yöntemleri

- `bm25`: Ortak kelimelere bakar.
- `anlamsal`: Metni bir yapay zekâ modeliyle vektöre çevirir, yönü en yakın parçayı bulur.
  Metin modele olduğu gibi verilir; küçük harfe çevrilmez, katlanmaz.
- `hibrit`: İkisinin ilk 50 sonucunu Reciprocal Rank Fusion (k=60) ile birleştirir.

Modeller sabit sürümle yüklenir. Varsayılan `e5-small`; `minilm` ve `bge-m3` karşılaştırma için duruyor.
`e5-small` ölçümü iki ayrı makinede çalıştırıldı ve aynı değerleri verdi.

## Yazım varyasyonları

| Kategori | Örnek |
|---|---|
| `ascii`, `kismi_ascii` | yanığa → yaniga, yanığa → yanıga |
| `buyuk_harf` | ilk → İLK |
| `harf_eksik`, `harf_yer_degistirme`, `komsu_tus` | yanık → ynık, turnike → turnkie, rehber → rehbsr |
| `noktalamasiz`, `bosluk_eksik` | 112'yi → 112yi, kırık kol → kırıkkol |
| `gundelik` | ne yapılır → napılır, yapıyorum → yapıyom |
| `okundugu_gibi` | değer → deer, dikkat → dikat, program → purogram |
| `mobil` | gündelik, tek harf hatası, ASCII, noktalamasız ve küçük harf birlikte |

Harf hataları bir kelimenin ilk harfini bozmaz. Komut, adres, dosya yolu, sürüm numarası ve
rakam içeren kelimeler korunur. Bir harf hatası veri setinde geçen başka bir kelime oluşturursa
("kırık" → "kırk") anlam değişmiş olabilir; varyasyon `inceleme` durumuna alınır ve sayılmaz.
`okundugu_gibi` yalnızca ajanın deneylerinde ve basit yöntemlerde kullanılır; `stress` ölçümüne
eklenmedi, çünkü yayımlanmış tablolar onsuz hesaplandı. Rastgele kategorilerin sonucu seed'e bağlıdır, bu yüzden sonuçlar birden çok seed ile verilmelidir.

## Ajanın deneyleri

- **Payda sabittir:** Her deney, temiz yazımda bulunan soruların hepsiyle yapılır.
- **Kontrollü karşılaştırma:** Aynı seed'de bir harf hatası, tek başına da başka bozulmalarla
  birlikte de aynı harfi bozar. İki deney arasındaki fark yalnızca eklenen bozulmadan gelir.
- **Bütçe:** Her yeni arama bütçeden düşer. Varsayılan bütçe 15 tam deneye yeter (41 soruda 615
  arama). Aynı arama ikinci kez ücretsizdir.
  Temiz ölçüm ortaktır ve bütçeye yazılmaz. Bütün ikili bileşimleri denemek bütçeyi aşar; neyin
  deneneceğini seçmek ajanın işidir.
- **Düzeltmeler:** Düzelttiği sorular kadar bozduğu sorular da sayılır. Yazım düzeltmenin sözlüğü
  yalnızca dokümanlardan kurulur, sorulara bakmaz.

## Karşılaştırılan basit yöntemler

Aynı ortam, bütçe ve doğrulama kullanılır; dil modeli yoktur (`baseline` komutu):

- `rastgele`: Rastgele bozulma birleşimleri ve düzeltmeler dener.
- `sabit`: Bütün bozulmaları tek tek, sonra en kayıplı olanda düzeltmeleri sırayla dener.
- `ucb`: İyi sonuç veren seçeneğe ağırlık verir, az denenene de şans tanır.

- `adimli`: Bozulmaları rastgele sırayla dener; kayıp görünce hemen düzeltme arar.

- `ucb-hafiza`: UCB'nin ilk turunu, önceki sistemlerde en çok kayıp veren bozulmadan başlatır.
  Sonraki kararları yine yalnızca bu sistemin sonuçları verir.

`ucb-hafiza` geliştirme seed'lerinde (101-130) birkaç birleşim arasından seçildi. Onay koşusundan
önce yazılan ölçüt: yeni seed'lerde (201-230, üç proje) UCB'ye göre farkın %95 aralığı 5 deneyde
0'ın, 15 deneyde -0,25'in üstünde kalmalı. Onaylandı; ama `okundugu_gibi` eklenince aynı ölçütle
yinelenen sınavda (301-330) karşılanmadı. Yedi projeyle yapılan son
sınavda karşılandı ("Projeler genelinde karşılaştırma"); önerilen dil modelsiz yöntem budur.

Bunlar bulguyu sabit bir kuralla yazar: eşiği geçen en güçlü 6 deney. Aynı eşik ajan için de
geçerlidir: kendi ölçtüğü kaybı önemsiz olan bir deneyi bulgu diye yazamaz. **Doğrulanan bulgu**, kaybı
gerçek olan, gereksiz bozulma içermeyen ve düzeltme öneriyorsa düzeltmesi işe yarayan bulgudur.
Bir bozulmanın kendisi ve düzeltmesi iki ayrı bulgu sayılır.

## Ajan

Deney seçimini kod ile dil modeli paylaşır (`agent` komutu). 26 Aralık 2026'ya kadar buna
"listeli ajan" deniyordu; deneyleri serbestçe yazan eski ajan kaldırıldı (son sürümü `e8d0d94`):

1. Planlayıcı (`ucb-hafiza` ile aynı kural) kısa bir liste çıkarır: en yüksek puanlı 3 bozulma ve
   denenebilen bütün düzeltmeler. Yapılmış, bütçeye sığmayan ya da birlikte kullanılamayan deney
   listeye giremez.
2. Dil modeli listeden birini seçer, hipotezini ve gerekçesini yazar. Sıra karıştırılır,
   planlayıcının hangisini tercih ettiği söylenmez.
3. Kod deneyi yapar. Hiçbir seçenek bütçeye sığmayınca biter ve bulguları kural yazar.

Geçersiz cevapta bir kez daha sorulur, sonra planlayıcının ilk önerisi yapılır.

**Koşudan önce yazılan karar kuralı.** Seed 61-72, üç proje, her bütçede 36 koşu; kurallı puan,
aynı seed'deki basit yöntemle eşli fark, proje içinde yeniden örneklemeyle %95 aralık. Seed
eklenmez.

- **Seçimi dil modeli yapar:** `ucb-hafiza` ile farkın aralığı bütçelerin (5 ve 15 deney) en az
  birinde 0'ın, diğerinde -0,25'in üstündeyse.
- **Değilse seçimi kod yapar.** Dil modeli daha yavaş olduğu için kanıt ondan beklenir.
- **Ek kontrol, `liste-rastgele`:** Aynı listeden rastgele seçer. Ajan onu geçemezse, başarının
  kaynağı modelin seçimi değil listedir.

**Sonuç ve ikinci sınav.** Kural karşılanmadı: listeli ajan 15 deneyde `ucb-hafiza`'yı geçti,
5 deneyde geride kaldı. "Yalnızca bol bütçede dil modeli seçsin" fikri bu sonuca bakılarak doğdu,
bu yüzden aynı koşularla kanıtlanamaz. Yeni seed'lerle (81-92, üç proje, 36 koşu, yalnızca 15
deney) ayrıca sınandı. Koşudan önce yazılan ölçüt: en güçlü dil modelsiz yöntem olan **UCB** ile
farkın %95 aralığı 0'ın üstündeyse 15 deneyde seçimi dil modeli yapar, değilse kod yapar. Aralık -0,06'dan başladı:
ölçüt karşılanmadı, önerilen seçici UCB olarak kaldı.

Aynı seed'lerin ilk altısında (61-66) eski ajan da hafızalı ve hafızasız koşulur. Hafıza artık üç
başka sistemden geldiği için "Deneyim hafızası" bölümündeki ölçüt yeniden uygulanır; karşılanmazsa
hafıza eski ajanda varsayılan olmaktan çıkar.

## Projeler genelinde karşılaştırma

Buraya kadarki aralıklar yalnızca ölçülen projeler için geçerlidir. Seed eklemek bir projeyi daha
iyi ölçer, ama başka bir projede ne olacağını söylemez. Bu yüzden genel sonuçlarda **gözlem birimi
projedir** (`compare` komutu): her projede iki yöntemin ortalama farkı alınır ve farklar kesin
Wilcoxon işaretli sıra testiyle sınanır (Demšar 2006).

Testin verebileceği en küçük p değeri proje sayısına bağlıdır:

| Proje | 3 | 5 | 6 | 7 | 8 | 10 |
|---|---:|---:|---:|---:|---:|---:|
| En küçük p (iki yönlü) | 0,250 | 0,063 | 0,031 | 0,016 | 0,008 | 0,002 |

Üç projeyle, sonuç ne olursa olsun, 0,05'in altına inilemez. En az altı proje gerekir.

**Koşudan önce yazılan kurallar** (yedi proje; bu projelerde daha önce kullanılmamış seed'ler):

- **Hafıza:** `ucb-hafiza` ile `ucb`, seed 401-430. Bütçelerin (5 ve 15 deney) birinde ortalama
  fark artı ve p < 0,05, diğerinde ortalama fark en az -0,1 ise hafıza önerilir.
- **Dil modeli:** `ajan-hafiza` ile `ucb`, seed 401-408, 15 deney. Ortalama fark artı ve p < 0,05
  ise bol bütçede seçimi dil modeli yapar.
- **Sonuç:** hafıza kuralı karşılandı, dil modeli kuralı karşılanmadı ([sonuclar.md](sonuclar.md)).
- Projelerin ikisi aynı alandan ve hepsinde kelime araması ölçülüyor; sonuç anlamsal aramaya
  genellenemez.

### Aynı sınav, modelli aramalarda

Altı projenin kendi modelli araması. **Kurallar koşudan önce, 26 Aralık 2026'da yazıldı**; seed'ler
daha önce hiç kullanılmadı:

- **Hafıza:** `ucb-hafiza` ile `ucb`, seed 501-530. 5 deneyde ortalama fark artı ve p < 0,05, 15
  deneyde ortalama fark en az -0,1 ise hafıza modelli aramada da önerilir. Altı projeyle p < 0,05
  ancak hafıza altısında da öndeyse çıkar. Tek bütçeye bakılır; iki bütçeden iyi olanı seçmek şans
  eseri başarıyı kolaylaştırırdı.
- **Dil modeli:** `ajan-hafiza` ile `ucb`, seed 501-508, 15 deney. Ortalama fark artı ve p < 0,05 ise
  modelli aramada bol bütçede seçimi dil modeli yapar.
- **Hafızanın kaynağı:** modelli aramalar (anlamsal ve hibrit) birbirinden öğrenir; her hedef diğer
  beş projeyi görür. Ayrı tutulsalardı iki anlamsal sistemin her biri tek bir örnekten öğrenirdi.
- **Sonuç ne olursa olsun yayımlanır,** seed eklenmez.
- **Bilinen sınır:** projelerin beşi kelime araması sınavında da vardı; bu sınav yeni projelere
  değil, aynı tür projelerin başka aramalarına bakıyor. Sistemlerin tek tek kayıpları da bu kurallar
  yazılırken biliniyordu; yöntemlerin puanları bilinmiyordu.

## Büyük harf kaybının nedeni

Bağlı projelerde bge-m3'lü hibritler büyük harfte az, MiniLM'li anlamsal arama çok kaybetti. Ama o
sistemler hem model hem veri bakımından farklı. Bu deney aynı verilerde tek parçayı değiştirir:
iki model (MiniLM, bge-m3), kelime araması ekli ya da değil. Arama bizim kodumuzdur; projelerin
yalnızca belge ve soruları kullanılır. **Kurallar koşudan önce, 26 Aralık 2026'da yazıldı:**

- **Ölçü:** düzgün yazımda bulunan soruların büyük harfle kaybolan oranı (bozulma seed'e bağlı
  değil). Gözlem birimi veri setidir (sekiz tane); düzgün bulunan 20 sorusu olmayan set, o
  karşılaştırmaya girmez.
- **1. soru, kelime araması koruyor mu:** anlamsal kayıp eksi hibrit kayıp, iki modelin ortalaması.
- **2. soru, model fark ediyor mu:** tek başına anlamsal aramada MiniLM kaybı eksi bge-m3 kaybı.
- **Karar:** kesin Wilcoxon işaretli sıra testi, iki soru için Holm düzeltmesi (küçük p < 0,025,
  sonra büyük p < 0,05). Koşul sağlanmazsa "kanıt yok" yazılır.
- **Beklenti:** ikisi de katkı veriyor. BM25'imiz Türkçe küçültme yaptığı için büyük harften
  etkilenmiyor; hibritte listelerden biri sağlam kalıyor.
- **Sınır:** MiniLM uzun metnin yalnızca başını okur. Bu, düzgün yazımdaki isabeti düşürür; kayıp
  oranı aynı sistemin kendi düzgün sonucuna göre hesaplanır.
- **Sonuç:** iki kural da karşılandı; ikisi de katkı veriyor, modelin payı çok daha büyük
  ([sonuclar.md](sonuclar.md)).

## Karışık sonuç sınavı

Ajan deney sonuçlarına bakarak mı ilerliyor, yoksa sonuç ne olursa olsun aynı şeyi mi yapıyor?
Bir çalışmada ([2509.21403](https://www.arxiv.org/pdf/2509.21403)) sonuçlar karıştırılınca dil
modeli ajanlarının başarısı değişmemişti. Aynı sınavı uyguluyoruz (`--shuffled`):

- **Karışık kol:** Her bozulmanın ve düzeltmenin adı, koşu boyunca sabit bir başkasıyla eşlenir.
  Ajanın seçtiği deney gerçekten yapılır ve saklanır; ona eşinin sonucu gösterilir.
- **Kurallı puan:** Bulguları iki kolda da ajan değil, basit yöntemlerin kuralı, gerçek
  sonuçlardan yazar. Yanlış sonuç gören ajan zaten yanlış bulgu yazar; bizim ölçtüğümüz, *hangi
  deneyleri seçtiği*.
- **Sınavın kontrolü:** 15 deneylik bütçede UCB'nin puanı karışık sonuçla yaklaşık 1,4 düşüyor,
  sonuca bakmayan rastgele yöntemin puanı hiç değişmiyor. 5 deneylik bütçede UCB de değişmiyor
  (daha ilk turunu bitiremiyor), bu yüzden sınav 15 deneyle yapılır.

**Koşudan önce yazılan karar kuralı.** Hafızasız ajan, üç proje, altı yeni seed (41-46), 18 eşli
koşu. Fark = gerçek kol eksi karışık kol; aralık, proje içinde yeniden örneklemeyle %95.

- Aralığın altı 0'ın üstündeyse: ajan sonuçları kullanıyor.
- Aralığın üstü 0,7'nin (UCB etkisinin yarısı) altındaysa: yeterince kullanmıyor.
- İkisi de doğruysa: kullanıyor ama zayıf. Hiçbiri değilse: karar verilemez, seed eklenir.

İlk tur kararsız kaldı, seed 47-52 eklendi. Sonuç: ajan sonuçları kullanıyor
([sonuclar.md](sonuclar.md)).

## Bulguların doğrulanması

Kod her bulguyu ajanın görmediği 5 seed ile, bütçe dışında yeniden ölçer:

- **Gerçek mi?** Ortalama kayıp, soruların en az %10'u olmalı.
- **Soru sayısı yetiyor mu?** Kaybın %95 güven aralığı %5'in altından başlıyorsa bulgu "SINIRDA"
  yazılır. %11'lik bir kayıp için yaklaşık 50, %15 için 20 soru gerekir.
- **Hangi bozulma gerekli?** Her bozulma sırayla çıkarılır. Kayıp soruların %5'inden az
  azalıyorsa o bozulmanın etkisi görülmemiştir.
- **Düzeltme işe yarıyor mu?** Net etki, soruların en az %5'i olmalı. Net etki: bozuk yazımda
  düzelen eksi yeni kaybedilen, artı düzgün yazımda kazanılan eksi bozulan. Bozuk ve düzgün yazım
  eşit ağırlıktadır; gerçek kullanıcılardaki oran bilinmediği için bu bir varsayımdır.
- **Ne kadar kesin?** Kayıp oranı %95 güven aralığıyla verilir (Wilson). Sorular aynı alandan
  geldiği için aralık yalnızca örneklem belirsizliğini gösterir.

Eşikler bu küçük set için seçilmiş proje kararlarıdır. Büyük harf ve tam ASCII gibi rastgele
olmayan bozulmalarda yeni seed aynı metni üretir; bu bulguların bağımsız sınavı `test`
bölümüyle son karşılaştırmada yapılır.

## Sınırlar

- Gündelik kuralları dar: yalnızca bilinen kalıpları değiştirir, eş anlamlı kelime üretmez.
- Başka kelimeye dönüşme kontrolü yalnızca veri setindeki kelimeleri tanır.
- Set küçük: 62 soru. Küçük farklar rastlantı olabilir.
- Sorular bir dil modeliyle taslak olarak yazıldı, gerçek kullanıcı kayıtlarından gelmiyor.
- Eşleştirmeleri tek kişi onayladı; ikinci bir insanla uyum ölçülmedi.
- `test` bölümündeki sorular, hazırlık sırasında ilk yardım asistanında bir kez denendi.
  Ayrı test verisi bu yüzden tam olarak "hiç görülmemiş" değildir.
- Bazı köprüler doğrulanırken projenin bütün soruları, `test` bölümü dahil, düzgün yazımıyla arandı.
