# Proje durumu ve kararlar

Uzun geliştirme sürecinde nerede kaldığımızı ve neden öyle yaptığımızı gösterir. Her adım sonunda
güncellenir. Sayıların ayrıntısı [sonuclar.md](sonuclar.md), kurallar [yontem.md](yontem.md) içinde.

## Şu an (29 Aralık 2026)

- Yedi projenin kelime araması, altı projenin modelli araması bağlı ve ölçüldü.
- Sekizinci proje (`ilacasistani`) sahibinin izniyle bağlandı; 53 sorusu onaylı.
- `inspect` 16 bozulma ve 7 düzeltme deniyor; ajan ve yöntem yarışları ilk 11 bozulmayı kullanıyor.
- Kelime aramasında önerilen seçici `ucb-hafiza`, modelli aramada `ucb`. İkisi de dil modeli
  kullanmaz.
- Hiç görülmemiş sekiz proje kolay yolla bağlandı, yalnızca düzgün yazımla denendi
  ([sinav/](../sinav)). 2. sınavda kanıtlanmadı
  (p = 0,125). Kurayla seçilen başka sekiz projeyle yapılan 3. sınav geçti (8 / 8, p = 0,008).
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
| Kullanıcı iki dosya doldurur (`arama.py`, `sorular.csv`) | Üç dosya ve köprü anlaşması yeni kullanıcı için ağırdı | Kullanıcıların takıldığı yerlerin bildirilmesi |
| `inspect` dil modeli istemez | Önerilen seçici zaten dil modelsiz; kurulum kısalır | Dil modelinin üstünlüğünün kanıtlanması |
| Az soruya dayanan bulgu SINIRDA yazılır | 36 soruda 4 kayıp, yeni 18 soruda çıkmadı; araç ikisini ayırmıyordu | Yeni projelerde etiketin işe yaramadığının görülmesi |
| `--max-searches` aşılmaz bir sınırdır | Ücretli aramada sürpriz fatura olmasın; sınır arama gönderilmeden önce denetlenir | – |
| `demo` komutu ve geri bildirim formu | Aracı bizden başka kimse denemedi; ilk deneme tek komut olmalı | – |
| Python dışı projeler HTTP ile bağlanır | Gerçek bir Node.js projesinde 106 sorgunun 106'sında aynı sıralama; ayrı köprü gerekmedi | HTTP sunamayan bir proje |
| `parcalar()` aynı kimlikli çiftleri birleştirir | Sekiz adayın üçünde etiketler sayfa ya da madde düzeyindeydi | – |
| Yeni proje sınavı `inspect` komutunu sınar | Kullanıcı bu yolu izliyor; yarış düzeni 1. bölümde sınandı | – |
| Sınavda sekiz proje | Altı projede tek bir ters sonuç sınavı düşürürdü (p = 0,062) | – |
| `inspect` ayrıca `rapor.json` yazar | Sınav ve başka programlar sonucu metinden ayıklamasın | – |
| Ölçüm önceki deneyimle birleştirilmiyor | Kural önceden yazıldı, dört koşulun üçü sağlanmadı; en kötü durumda gerçek açığı %28 olasılıkla gizliyordu ([birlestirme.md](birlestirme.md)) | – |
| Üçüncü sınavda proje başına en az 100 bulunan soru hedeflendi | Ölçü doğru susmayı da sayıyor; az soruyla 24 proje gerekiyordu. Sınav 28 Aralık'ta 8 projeyle geçti | – |
| Rakip, ortalama değil ortanca tahmin | Ortalamaya karşı 12 proje yeter görünüyordu; güçlü rakiple 24 gerekti | – |
| Rapor "açık yok" demez, gözden kaçabilecek kaybı yazar | Yeni projelerin yarısında bulgu çıkmadı; 20 soruda hiç kayıp olmaması %17'lik bir kaybı bile dışlamaz | – |
| Soruları değiştirmeyen yazım "sınanmadı" sayılır | Eski rapor böyle bir yazım için de "0 kayıp" diyordu | – |
| Kurulum denetimi testlerden ayrı | GitHub'da boş Mac makinesi çıkmayınca testler de kırmızı görünüyordu | – |
| Kurulum yolu araç her değiştiğinde altı ortamda denenir | Testler kaynak koddan çalışıyordu; kurulmuş araç Windows ve macOS'ta hiç denenmemişti | – |
| İlk aramaya da 30 dakika tanınır | Süreyi parça listesi harcıyordu; dizinini ilk aramada kuran proje 120 saniyede kesiliyordu (3. sınav hazırlığında çıktı) | – |
| ÖSYM projesi sınavdan çıktı | Belgeler GitHub'ın sunucularına verilmiyor; engel dolanılmaz | Belgelerin açıkça sunulması |
| Rapor, düzeltme denenmeyen açığı adıyla yazar | Düzeltme en büyük üç açıkta deneniyor; dördüncüsü çaresiz sanılabiliyordu | Aramaların çok hızlandığı bir düzen: hepsi denenir |
| `check` yinelenen kimlikte uyarır | Dizine iki kez eklenmiş belge ölçümü sessizce düşürüyordu | – |
| Rapor "Özet: ne yapmalı?" ile başlar; ekranda iç adlar yerine Türkçe adlar | İlk gerçek kullanıcı denemesinde rapor okunduğu halde asıl sorun ve yapılacak iş anlaşılmadı | İkinci denemede de anlaşılmaması |
| Harf ikilenmesi ("yannık") 16. yazım olarak eklendi; yeni düzeltme yok | Dokuz projede ortalama %12,6 kayıp (p = 0,0039); bugünkü yazım düzeltme net +10 puan onarıyor (p = 0,0078) | – |
| Başka projelerin zayıflığı adıyla yazılmaz | Önce sahibine haber verilmeli | Sahibinin izni |

## Bilinen açıklar ve teknik borç

- Hiç görülmemiş projelerdeki kanıt (3. sınav) ilk 11 yazım için geçerli; sonradan eklenen dört yazım yalnızca kelime
  aramasında ölçüldü.
- Bulunamayan düzgün sorular için yazılan öneriler (yeniden sıralama, bölme, anlamsal arama) hiçbir projede denenmedi.
- Aracı bizden başka kimse denemedi.
- `test` bölümü kullanıldı. Bundan sonraki iddialar için yeni soru ya da yeni proje gerekir.
- Modelli aramada ne hafızanın ne dil modelinin üstünlüğü kanıtlı.
- Ajan az bütçeyi düzeltmelere harcayabiliyor; 5 deneyde önerilmez.
- İki proje tavan etkisi yüzünden yöntemleri ayırt etmiyor.
- Adsızlık kısmi: bağlı projelerin adı ve kayıp oranları herkese açık GitHub Actions kayıtlarında
  birlikte görünüyor; tablolardaki soru sayılarından da tahmin edilebilir.
- `inspect` bütün soruları keşifte kullanır; kullanıcı sonucunu ayrı sorularla sınamıyor.
- Aracı henüz geliştirenler dışında kimse denemedi.
- Yeniden sıralayıcılı aramalar CPU'da soru başına 2-5 saniye sürüyor; inceleme saatler alabilir.
- `mypy` bağlı değil; denemede yalnızca tür açıklaması düzeyinde uyarılar verdi.
- Eş anlamlı ifade, kelime sırası ve Türkçe-İngilizce karışık sorgular henüz üretilmiyor; bunlar
  anlamı değiştirebileceği için insan onayı ister.

## Sıradaki görev: 0.1.0 sürümünü yayımlamak

Paket ve yayın akışı hazır ([yayin.md](yayin.md)). 28 Aralık 2026'da README baştan yazıldı: sonuç ve sınırlar öne,
geliştirici bölümleri [gelistirme.md](gelistirme.md) sayfasına alındı. Aynı gün dört yeni yazım hatası ve düzeltmesi eklendi
([yeni-hatalar.md](yeni-hatalar.md)); 3. sınavdan geçen inceleme aynen duruyor, yeniler ondan sonra çalışıyor.
Dilara yayını, araç geliştirilene kadar bekletiyor (28 Aralık 2026). PyPI'da yayımlamak herkese açık ve geri alınması
zor olduğu için Dilara'nın onayını ve kendi PyPI hesabını bekler.

Kabul ölçütleri:

1. PyPI hesabını Dilara açar; parola ya da anahtar depoya ve sohbete yazılmaz. GitHub'dan anahtarsız
   yayımlama (Trusted Publishing) kullanılır.
2. Önce deneme deposu TestPyPI'da yayımlanır ve oradan kurulup denenir.
3. Yayımlanan paketin içinde başka projelerin kodu, belgesi ya da sorusu bulunmaz.
4. Kurulum altı ortamda geçer; README'deki komutlar yayımlanan paketle aynen çalışır.
5. Sürüm notu, 3. sınavın sonucunu sınırlarıyla birlikte söyler.

## Yön: aranan bir araç olmak

27 Aralık 2026'da benzer araçlara bakıldı. Türkçe RAG için açık karşılaştırma setleri ve arama kitaplıkları
var; genel RAG değerlendirme araçları da çok. Kullanıcının kendi Türkçe aramasında yazım hatalarını deneyen,
bulguyu yeni denemelerle doğrulayan ve düzeltmeyi zararıyla birlikte ölçen bir araç bu taramada görülmedi.
Tarama kısaydı; "ilk" ya da "tek" denmez.

| Karar | Neden |
|---|---|
| `questions` komutu eklendi | Ölçüm en az 35 bulunan soru ister; hazır soru listesi olmayan proje aracı kullanamıyordu |
| Rapor, yazım hatasını onarmayan düzeltmeyi ayrı yazar | Gerçek denemede sıfır onarıma "işe yarıyor" deniyordu |
| `bitisik_ayirma` düzeltmesi eklendi | Önceden yazılmış kuralın üç koşulu da sağlandı ([bitisik-yazim.md](bitisik-yazim.md)) |
| Tweet oranlarıyla ağırlıklı tek "gerçekçi kayıp" puanı eklenmedi | Oranlar hatalı kelimelerin dağılımı, sorguların değil; büyük harf hiç ölçülmemiş. Tek sayı yanıltır |
| Dört yeni yazım hatası ayrı aşamada denenir | Asıl listeye eklemek 3. sınavın ve yöntem yarışlarının sonucunu geçersiz kılardı |
| "Birkaç hata bir arada" denemesi eklenmedi | Önceden yazılan kural 9 projenin 7'sini istiyordu, 6'sında sağlandı |
| Hazır kod, ölçen kodun kaynağından üretilir | Elle yazılmış kopya zamanla ölçülenden ayrılırdı; test ikisinin aynı sonucu verdiğini gösterir |
| Hazır koddaki düzeltmeler birlikte de ölçülür | Tek tek işe yarayanlar birbirini bozabilir; bozarsa yalnızca en çok açığı onaran verilir |
| Bulunamayan düzgün sorular incelenir | 3. sınavın sekiz projesinde düzgün yazılmış 1.930 sorunun 980'i ilk 5'te bulundu; kaybın büyüğü yazımda değil |
| Komşu parça ve ortak kelime "neden" diye yazılmaz | Yalnızca sıra ölçülüyor; ötekiler gözlem |
| `diff` bozuk yazımları ilk ölçümden alır | Yeniden üretilseydi fark yeni bir rastgele hatadan gelebilirdi |
| `diff` kararı işaret testiyle verir, sınır 0,025 | Düzgün ve bozuk yazım için iki karar var; 0,05 ikiye bölündü |
| `diff` başlangıcı yalnızca `--save` ile değişir | Kendiliğinden değişseydi küçük kayıplar birikip görünmez olurdu |
| `init` aramayı kod okuyarak tahmin eder | Bağlantıyı elle yazmak en zor adımdı; ikinci ölçümde 10 projenin 10'unda doğru işlev ilk beşteydi ([baglanma.md](baglanma.md)) |
| Taslak kendiliğinden çalıştırılmaz | Tahmin yanlış olabilir; kullanıcının kodunu izinsiz çalıştırmak da doğru olmaz |
| Belgeye benzeyen soru uyarısı eklenmedi | Yedi projede kanıtlanmadı (p = 0,11) |

## Bitti: görülmemiş projelerde kanıt

3\. sınav 28 Aralık 2026'da çalıştı ve ilk bakışta geçti: sekiz projenin sekizinde, p = 0,0078
([ucuncu-sinav.md](ucuncu-sinav.md)). `af885a1` sürümündeki dondurma kalktı; kanıt o sürüme aittir. Davranışı değiştiren
bir düzeltme bu sonuçtan otomatik olarak yararlanmaz. Yedek projeler hiç bozuk yazımla ölçülmedi, sonraki sınava saklanıyor.

Kabul ölçütleri:

1. Kurallar projeler seçilmeden yazılır ve Dilara onaylar; sonradan değişmez.
2. Yazılan her sorunun cevabı doğru parçada geçer; soru, parçanın cümlesini kopyalamaz.
3. Soruları yapay zekâ taslak olarak yazar, Dilara her projeden rastgele 10'unu denetler. Onda birden
   çoğu hatalıysa o projenin soruları yenilenir.
4. Önce tek projeyle hazırlık yapılır; o proje sınava girmez.
5. Sonuç ne çıkarsa çıksın yayımlanır.
