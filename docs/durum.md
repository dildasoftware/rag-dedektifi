# Proje durumu ve kararlar

Uzun geliştirme sürecinde nerede kaldığımızı ve neden öyle yaptığımızı gösterir. Her adım sonunda
güncellenir. Sayıların ayrıntısı [sonuclar.md](sonuclar.md), kurallar [yontem.md](yontem.md) içinde.

## Şu an (26 Aralık 2026)

- Yedi projenin kelime araması, altı projenin modelli araması bağlı ve ölçüldü.
- Sekizinci proje (`ilacasistani`) sahibinin izniyle bağlandı; 53 sorusu onaylı.
- 11 bozulma, dış projelerde 2 düzeltme sınanabiliyor.
- Kelime aramasında önerilen seçici `ucb-hafiza`, modelli aramada `ucb`. İkisi de dil modeli
  kullanmaz.
- Hiç görülmemiş sekiz proje kolay yolla bağlandı, yalnızca düzgün yazımla denendi
  ([sinav/](../sinav)). Sınav yapıldı: yeni projelerde başarı kanıtlanmadı (4 / 8 projede bildirim, p = 0,125).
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
| Üçüncü sınav tasarlandı ama koşulmadı | Ölçü artık doğru susmayı da sayıyor; bugünkü soru sayılarıyla 24, proje başına 200 soruyla 10 yeni proje gerekiyor | 10 proje ve proje başına 200 soru |
| Rakip, ortalama değil ortanca tahmin | Ortalamaya karşı 12 proje yeter görünüyordu; güçlü rakiple 24 gerekti | – |
| Rapor "açık yok" demez, gözden kaçabilecek kaybı yazar | Yeni projelerin yarısında bulgu çıkmadı; 20 soruda hiç kayıp olmaması %17'lik bir kaybı bile dışlamaz | – |
| Soruları değiştirmeyen yazım "sınanmadı" sayılır | Eski rapor böyle bir yazım için de "0 kayıp" diyordu | – |
| Kurulum denetimi testlerden ayrı | GitHub'da boş Mac makinesi çıkmayınca testler de kırmızı görünüyordu | – |
| Kurulum yolu araç her değiştiğinde altı ortamda denenir | Testler kaynak koddan çalışıyordu; kurulmuş araç Windows ve macOS'ta hiç denenmemişti | – |
| ÖSYM projesi sınavdan çıktı | Belgeler GitHub'ın sunucularına verilmiyor; engel dolanılmaz | Belgelerin açıkça sunulması |
| Başka projelerin zayıflığı adıyla yazılmaz | Önce sahibine haber verilmeli | Sahibinin izni |

## Bilinen açıklar ve teknik borç

- Aracın başarısı bağlı projelerin yeni sorularında kanıtlı, hiç görmediği projelerde değil.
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

Paket ve yayın akışı hazır ([yayin.md](yayin.md)). PyPI'da yayımlamak herkese açık ve geri alınması
zor olduğu için Dilara'nın onayını ve kendi PyPI hesabını bekler.

Kabul ölçütleri:

1. PyPI hesabını Dilara açar; parola ya da anahtar depoya ve sohbete yazılmaz. GitHub'dan anahtarsız
   yayımlama (Trusted Publishing) kullanılır.
2. Önce deneme deposu TestPyPI'da yayımlanır ve oradan kurulup denenir.
3. Yayımlanan paketin içinde başka projelerin kodu, belgesi ya da sorusu bulunmaz.
4. Kurulum altı ortamda geçer; README'deki komutlar yayımlanan paketle aynen çalışır.
5. Sürüm notu, hiç görülmemiş projelerde başarının kanıtlanmadığını açıkça söyler.

## Yön: aranan bir araç olmak

27 Aralık 2026'da benzer araçlara bakıldı. Türkçe RAG için açık karşılaştırma setleri ve arama kitaplıkları
var; genel RAG değerlendirme araçları da çok. Kullanıcının kendi Türkçe aramasında yazım hatalarını deneyen,
bulguyu yeni denemelerle doğrulayan ve düzeltmeyi zararıyla birlikte ölçen bir araç bu taramada görülmedi.
Tarama kısaydı; "ilk" ya da "tek" denmez.

| Karar | Neden |
|---|---|
| `questions` komutu eklendi | Ölçüm en az 35 bulunan soru ister; hazır soru listesi olmayan proje aracı kullanamıyordu |
| Rapor, yazım hatasını onarmayan düzeltmeyi ayrı yazar | Gerçek denemede sıfır onarıma "işe yarıyor" deniyordu |
| Belgeye benzeyen soru uyarısı eklenmedi | Yedi projede kanıtlanmadı (p = 0,11) |

## Sürüyor: görülmemiş projelerde kanıt

Dilara yolu 27 Aralık 2026'da onayladı. Hazırlık bitti: iki üsluplu sorular insan
denetimini ve bozuk yazım denemesinin ana ölçüsünü geçti. Sorularımız projenin kendi sorularından çok
daha kırılgan çıktı; ikisi sınavda ayrı raporlanacak ([soru-yazma.md](soru-yazma.md)). Sıradaki adım:
3. bölümün kuralları, projeler seçilmeden önce.

On yeni proje. Soru dosyası olmayan projeler de aday olabilir; eksik sorular belgelerden yazılır.

**Düzeltme:** benzetim, yazılan değil **düzgün yazımda bulunan** soruları sayar. Plan ise "proje başına
200 soru yaz" diyordu. Yalnızca bulunan sorular ölçüme girdiği için 200 yazılan soruyla geçme olasılığı:

| Düzgün yazımda bulunma | Keşif / `test`te kalan | 10 projeyle geçme olasılığı | 200 bulunan için yazılacak |
|---:|---:|---:|---:|
| %36 (hazırlıktaki sorularımız) | 36 / 36 | %28 | 556 |
| %60 (iki üslup karışımı için varsayım) | 60 / 60 | %59 | 333 |
| %86 (projenin kendi soruları) | 86 / 86 | %81 | 233 |

Araç soruların üçte ikisini keşfe, üçte birini `test`e ayırır. İkinci denemedeki %43 bulunma oranıyla
üç plan (sınav kuralları yazılırken Dilara'nın onayına sunulacak):

| Plan | Proje başına bulunan / yazılacak | Gereken parça | Toplam yazılacak | Geçme olasılığı |
|---|---:|---:|---:|---:|
| 10 proje | 200 / 463 | 538 | 4.630 | %90 |
| **15 proje (öneri)** | 120 / 278 | 323 | 4.170 | %86 |
| 20 proje | 90 / 209 | 242 | 4.180 | %81 |

Parça başına bir soru yazıldığı için küçük belgeli projeler bu sınava giremez: hazırlık projesinde 205
uygun parça vardı. Olasılıklar benzetimden gelir; yeni projelerin eskilere benzediğini varsayar.

Kabul ölçütleri:

1. Kurallar projeler seçilmeden yazılır ve Dilara onaylar; sonradan değişmez.
2. Yazılan her sorunun cevabı doğru parçada geçer; soru, parçanın cümlesini kopyalamaz.
3. Soruları yapay zekâ taslak olarak yazar, Dilara her projeden rastgele 10'unu denetler. Onda birden
   çoğu hatalıysa o projenin soruları yenilenir.
4. Önce tek projeyle hazırlık yapılır; o proje sınava girmez.
5. Sonuç ne çıkarsa çıksın yayımlanır.
