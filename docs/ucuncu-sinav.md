# Üçüncü sınav: hiç görülmemiş projeler

**Sonuç (28 Aralık 2026): geçti.** 8 projenin 8'i, p = 0,0078; [tablo ve sınırlar](#sonuç-ilk-bakış-28-aralık-2026).

**Durum:** kesinleşti. Kurallar 27 Aralık 2026'da, hiçbir aday proje aranmadan yazıldı (`77dc97e`); Dilara
aynı gün onayladı. Bundan sonra değişmez. Aynı gün benzer araçlara bakılırken bazı Türkçe RAG depolarının
tanıtımları görüldü; adaylar oradan değil, aşağıdaki sorgular ve kurayla gelir. Ölçü ve karar kodu:
`betikler/ucuncu_sinav.py`.

## Soru

Aracı bir projede çalıştırmak, o projeyi hiç ölçmeden "benzer projeler şöyledir" demekten daha iyi bir
tahmin veriyor mu? Vermiyorsa kimsenin aracı çalıştırmasına gerek yoktur.

## Projeler nasıl seçilir?

1. **Arama:** GitHub'da şu sorgular, bu sırayla: `Türkçe RAG`, `Turkish RAG`, `Türkçe doküman soru cevap`,
   `mevzuat RAG`, `yönetmelik chatbot RAG`, `Turkish retrieval augmented generation`. Her sorgunun ilk
   100 sonucu listeye girer, yinelenenler çıkar.
2. **Sıra kurayla:** liste `sha256("900:" + depo adı)` değerine göre dizilir. Projelere bu sırayla bakılır;
   uymayan atlanır ve nedeni yazılır. Kolay ya da kırılgan görünen proje öne alınamaz.
3. **Uyma koşulları:** hepsi gerekir.
   - Lisansı çalıştırmaya izin veren açık kaynak lisansı.
   - Türkçe belgeler üzerinde kendi araması var; anahtar ya da ücretli servis istemeden çalışıyor.
   - En az 200 tane, 20 kelime ve üstü parçası var.
   - Aracımızla daha önce hiç ölçülmemiş. Aynı sahibin tek projesi alınır.
   - Kodu çalıştırılmadan önce okundu, sürümü (commit) sabitlendi.
4. **Liste, ilk ölçümden önce kaydedilir** ve sonra değişmez.

**Kura çekildi (27 Aralık 2026).** Altı sorgu 134, 445, 2, 59, 0 ve 27 sonuç verdi; ilk 100'ler birleşince 270 farklı
depo kaldı. Sıralı liste bizde duruyor; `sha256` özeti:
`491bfc69d3f359422aa61a3cfcaed4a1fb380166fb7e5e33a48c0b8c2007cacf`. Henüz hiçbiri ölçülmedi.

**Koşulların uygulanışı** (hiçbir adayın koduna bakılmadan yazıldı):

- *Lisans:* depoda GitHub'ın tanıdığı açık kaynak lisans dosyası olmalı. Tanınmayan lisans dosyası okunur. Dosya
  yoksa, README'de lisans adı geçse de aday elenir.
- *Belgeler:* depoda bulunmalı ya da deponun kendi komutuyla, açık bir kaynaktan anahtarsız indirilebilmeli. Belgeyi
  bizim seçmemiz gereken "kendi dosyanızı yükleyin" projeleri elenir.
- *Çalışma:* büyük modeller GitHub'ın ücretsiz makinelerine (16 GB bellek, ekran kartı yok) sığmalı.
- *Uygun* denmesi kod okumaya dayanır; çalıştırılınca koşula uymadığı görülen proje nedeni yazılarak çıkar ve
  sıradaki aday gelir.

### İnceleme sonucu (27 Aralık 2026)

Kura sırasında ilk 113 depoya bakıldı; sekizinci uygun projede durulduk. Kodlar okundu, çalıştırılmadı. Yalnızca parça
saymak için belge bölen kod parçaları okunduktan sonra çalıştırıldı. Hiçbir arama yapılmadı.

| Sonuç | Depo |
|---|---:|
| Lisans dosyası yok | 74 |
| **Uygun** | **8** |
| 200 parçadan az | 6 |
| Belge, kullanıcının yükleyeceği dosya | 4 |
| Belgesi yok ya da depoda değil | 7 |
| Belgeleri Türkçe değil | 3 |
| Belge araması yok | 4 |
| Ücretli API istiyor | 2 |
| Öteki: daha önce ölçülmüş, boş, lisansı izin vermiyor, ekran kartı istiyor, Türkiye IP adresi istiyor | 5 |

Depo adları ve nedenleri bizde; dosyanın `sha256` özeti: `c7cb3bdda45eac07d224047e0ab8396b9a65e5df39713555c1f808262bc10430`. Sınav
sonuçları depo adı olmadan yazılacak.

- **Sekiz projenin biri koşullu:** belgelerini resmi mevzuat sitesinden indiriyor. Başka bir aday, bu sitenin Türkiye
  dışına kapalı olduğunu not etmiş. İnmezse proje çıkar, sıradaki aday incelenir.
- **Alan çeşitliliği az:** sekizin beşi mevzuat ya da yönetmelik, biri kısmen; dördünde aynı kanun (KVKK) var. Sonuç, mevzuat dışındaki alanlara
  temkinle genellenmeli.

**Hangi arama ölçülür?** Projenin varsayılan ya da kendi ölçümünde önerdiği arama. O biçim ayrı bir sunucu, ücretli
servis ya da ekran kartı istiyorsa, aynı projenin bunlar olmadan çalışan araması kullanılır; birden çoksa varsayılana en yakın
olan. Seçim, soru yazılmadan önce her proje için kaydedilir.

## Sorular

1. Bütün projelerde sorular [soru-yazma.md](soru-yazma.md) yöntemiyle yazılır: iki üslup, kopya denetimi,
   uygun olmayan konular ve geçici hükümler atlanır.
2. **Hedef, düzgün yazımda bulunan 100 soru.** Sorular 100'lük gruplar hâlinde yazılır, kaydedilir, sonra
   sayılır. Hedefe ulaşılmadıysa yeni grup eklenir; yazılmış soru değişmez. Parçalar bitince 60'ın altında
   kalan proje çıkar, yerine kuradaki sıradaki gelir.
3. **Kayıt, dosyanın özetiyle:** sorular başkalarının belgelerinden alıntı içerdiği için yayımlanmaz.
   Dosyanın `sha256` özeti depoya yazılır; ölçüm özeti tutmayan dosyada çalışmaz.
   *Uygulama notu (27 Aralık 2026, Dilara'nın onayıyla, ilk aramadan önce):* belge alıntısı yalnızca
   taslaktaki `kanit` ve `metin` sütunlarında var. Onlar yine yayımlanmaz; `soru,dogru` dosyası depoya
   konur. Neden: bazı projelerin arama modeli yalnızca GitHub'ın makinelerinde iniyor. Kazanç: soruları
   herkes denetleyebilir.
4. **Dilara her projeden rastgele 10 soruya bakar.** Birden fazlası hatalıysa o projenin soruları yenilenir.
5. **Projenin kendi soruları varsa ayrı bir tabloda** verilir. Karara karışmaz: hazırlıkta iki kaynağın
   kayıpları belirgin biçimde farklı çıktı.

## Ölçüm

1. Soruların üçte biri, metinlerinin özetine göre, araçtan saklanır (`test`).
2. Kullanıcının komutu projede **bir kez** çalışır: `inspect --seed 621`. Aracın tahmini, `rapor.json`
   dosyasında kullanıcıya yazdığı kayıptır.
3. Gerçek değer, saklanan sorularda beş denemenin ortalama kaybıdır.
4. Araç sınavdan önce dondurulur; commit bu belgeye yazılır.

## Puan ve karar

- **Rakip:** sınavdaki öteki projelerin ortanca ölçümü. Aynı arama türünden (kelime ya da modelli) en az dört
  başka proje varsa yalnızca onlar kullanılır.
- **Proje puanı:** rakibin karesel hatası eksi aracınki, 11 bozulmanın ortalaması. Doğru yerde susmak da puan
  getirir. Aracın denemediği bozulma puan getirmez.
- **İki bakış:** kesin Wilcoxon, iki yönlü.

  | Bakış | Proje | Geçme sınırı |
  |---|---:|---:|
  | İlk | 8 | p < 0,01 |
  | Son | 15 | p < 0,04 |

  İlk bakışta geçerse sınav biter. Geçmezse "başarısız" denmez, 15'e devam edilir. Toplam yanılma payı en çok
  0,05.
- **15 proje bulunmazsa:** 12-14 projeyle son bakış yapılır. 8-11 projeyle yalnızca ilk bakış yapılır. 8'den
  azsa sınav yapılmaz ve "kanıtlanmadı" yazısı kalır. Koşullar proje bulmak için gevşetilmez.
- **İkinci ölçü, yalnızca ana ölçü geçerse:** raporda yazım hatasını onardığı yazılan düzeltmelerin saklanan
  sorulardaki net etkisi. En az altı projede, p < 0,05.
- **Yalnızca bilgi için:** "DOĞRULANDI" ve "SINIRDA" bulguların kaçı saklanan sorularda da en az %5 kaybettirdi.
- **Sonuç ne çıkarsa çıksın yayımlanır.** Başkalarının projeleri açıklarıyla birlikte adıyla yazılmaz.

## Plan neye dayanıyor?

1.000 uydurma sınav, önceki 15 sistemin kayıplarıyla. Kırılganlık, soruların eskilere göre ne kadar çok
kaybettiği; hazırlıkta tek projede yaklaşık 3 kat ölçüldü.

| Bulunan soru | Kırılganlık 1 | 1,5 | 2 | Ölçmeyen araç geçer |
|---:|---:|---:|---:|---:|
| 60 | %57 | %80 | %92 | en çok %0,7 |
| **100** | **%80** | **%94** | **%99** | en çok %0,6 |
| 120 | %86 | %97 | %99 | en çok %0,9 |

100 soruyla proje sayısı azalırsa: 14 projede %81-98, 12 projede %77-98, 8 projede %35-60.

**Taslaktan farkı:**

- **Rakip değişti.** Taslaktaki rakip eski projelerdi. Yeni sorular daha kırılgan olduğu için, projeyi hiç
  bilmeyen ve yalnızca "bu sorular daha çok kaybeder" diyen bir tahminci onu, 2-3 kat kırılganlıkta, 500 uydurma
  sınavın %75-92'sinde yeniyordu.
- **Soru sayısı azaldı** (120 yerine 100). Beş denemenin ortalaması, beş rastgele bozulmada varyansı %42-63
  azaltıyor; taslak bunu saymıyordu.
- **Erken bakış eklendi:** sınav ortalama 11-13 projede bitiyor.

**Sınırlar:** benzetim, yeni projelerin eskilere benzediğini ve bozulmaların birbirinden bağımsız olduğunu
varsayar. Rakip öteki projelerden kurulduğu için puanlar tam bağımsız değildir; ölçmeyen aracın en çok %0,9
geçmesi, bunun yanlış başarı üretmediğini gösterir. Bütün soruları aynı yazar (Claude) yazar.

## Uygulama günlüğü

Sayılar projenin kura sırasıyla verilir. Hepsi düzgün yazımladır; bozuk yazım yalnızca sınavda denenir.

### No 28 (27 Aralık 2026)

- 1. grup: 100 soru yazıldı, özeti gönderildi, sonra arandı: 47'si bulundu.
- 2. grup: 200 soruda 103 bulundu.
- **Hata ve düzeltme:** 2. gruba, yazım denetiminin aramadan önce geri çevirdiği 7 soru da girmişti
  (ortak kelime oranı üslubun sınırları dışında). Dosyayı bir geçici betik, denetimi atlayarak yazmıştı.
  Yedisi çıkarıldı, yerlerine taslakta sıradaki kurala uyan 7 soru kondu. Seçim arama sonucuna göre
  yapılmadı. Artık dosyayı `betikler/soru_grubu.py` yazıyor; kural dışı tek soruda duruyor.
- Düzeltilmiş dosya: 200 sorunun 104'ü bulundu (terim 66/96, günlük 38/104). Hedef olan 100'e ulaşıldı.
- 257 parça okundu, 57'si atlandı: geçici maddeler, kadro cetvelleri, yalnızca değişiklik dipnotu ya da
  yarım cümle içeren parçalar, iki kanunda aynen geçen tanımlar, bahis konusu ve kurala uygun soru
  yazılamayan 7 parça.
- Dilara'nın baktığı rastgele 10 sorunun 10'u uygun bulundu. Bu 10 soru çıkarılanların arasında değil.

### No 45 (27 Aralık 2026)

Hazırlama sırası değişti: no 44'ün belgeleri beklenirken bu projeye geçildi. Sekiz proje önceden seçildiği
için bunun sonuca etkisi yok.

- **Ölçülecek arama:** projenin varsayılanı (vektör + BM25). Soru yazılmadan önce kaydedildi. Dizin depoda hazır
  geliyor ve başka bir bilgisayarda üretilmiş. Sınav makinesindeki model aynı metinlere neredeyse aynı vektörü veriyor
  (16 parçada kosinüs en az 0,97); her çalıştırmada denetleniyor.
- **Eklenen denetim, ilk aramadan önce:** bu projede komşu parçalar birbirine 150 karakter biniyor. Kanıt komşu
  parçada da geçiyorsa soru kabul edilmiyor. No 28 bu denetimden önce donduruldu; orada 4 sorunun kanıtı komşu
  parçada da var. O dosya değiştirilmedi.
- 1. grup: 100 soruda 61 bulundu. 2. grupla 200 soruda 119 (terim 79/96, günlük 40/104).
- 300 parça okundu, 100'ü atlandı: site menüleri, İngilizce ders tanımları, komşusuyla örtüşen kısa parçalar,
  yürürlük maddeleri, uygunsuz konular ve kurala uygun soru yazılamayanlar.
- **İnsan denetimi:** Dilara 10 sorunun 10'unu uygun buldu (4'ü ilk bakışta, kalan 6'sı aynı gün ikinci bakışta). Soruları
  yazan yapay zekâ birini zayıf buluyor: belge, yatay geçişle gelenin burs süresini yıl olarak söylemiyor, kararı
  komisyona bırakıyor. Bu görüş ikinci bakışta sorunun yanında yazılıydı.

### No 44 (27 Aralık 2026)

- Beş kanun resmî siteden GitHub'ın makinesine indi: 314 parça. Ölçülecek arama (bge-m3 + Chroma) kaydedildi.
- Sorular, GitHub'ın çıkardığı metinlerle yazıldı. Her ölçüm önce metinlerin özetini karşılaştırıyor; kanun metni
  değişmişse duruyor.
- 1. grup: 100 soruda 80 bulundu. 2. grupla 200 soruda 156 (terim 75/90, günlük 81/110). İki grup da aramadan
  önce donduruldu.
- 299 parça okundu, 96'sı atlandı: geçici maddeler, yürürlük maddeleri, kadro cetvelleri, yalnızca değişiklik bildiren
  parçalar, uygunsuz konular ve kurala uygun soru yazılamayanlar.
- Dilara'nın baktığı rastgele 10 sorunun 10'u uygun bulundu.

### No 67 (27 Aralık 2026)

- **Ölçülecek arama:** projenin tek araması (çok dilli MiniLM + Chroma, 500 karakterlik parçalar). Soru yazılmadan önce
  kaydedildi. Kod not defterinde olduğu için ayarları aynen aktarıldı. Her ölçüm, parçaların soruların yazıldığı
  parçalarla aynı olduğunu denetliyor.
- **Tekrar eden metin:** 685 parçalık belgede birkaç sigortanın şartları yan yana duruyor ve aynı maddeler yineleniyor.
  Dörtlü kelime dizilerinin en az %30'u komşu olmayan tek bir parçada da geçen 222 parça atlandı. Kanıtın belgenin başka
  hiçbir parçasında geçmemesi istendi. İkisi de ilk aramadan önce uygulandı; yoksa doğru cevabı başka yerde bulan arama
  haksız yere "bulamadı" sayılırdı.
- Gruplar: 100 soruda 34, 200'de 63, 300'de 96, belge bitince 330'da 107 (terim 76/174, günlük 31/156). Her grup
  aramadan önce donduruldu. Son grup 30 soru, çünkü belgede kurala uyan başka soru kalmadı.
- Taslaktaki 665 parçanın 222'si tekrar yüzünden, 113'ü içindekiler, araç listeleri, uygunsuz konular ya da kurala uygun
  soru yazılamaması yüzünden atlandı.
- Dilara'nın baktığı rastgele 10 sorunun 10'u uygun bulundu.

### No 78 (27 Aralık 2026)

- **Ölçülecek arama:** projenin anlattığı arama (bge-m3 + BM25, RRF ile birleşik), 2.523 kanun maddesinde. Soru
  yazılmadan önce kaydedildi. Kod not defterlerinde olduğu için aynen aktarıldı; ekran kartı yerine işlemci
  kullanılıyor. Metinler projenin deposunda, sabitlenmiş sürümden okunuyor; değişemez.
- **Kurulum iki kez durdu, ikisinde de arama yapılmadan:** önce bir paket eksikti. Sonra vektör hesabı araçtaki bekleme
  süresine sığmadı. Vektörler artık projedeki gibi önceden hesaplanıyor. Bu sırada araçta bir hata bulundu ve
  düzeltildi: ilk aramaya tanınan 30 dakikayı parça listesi harcıyordu. Araç henüz dondurulmadı.
- 1. grup: 100 soruda 70 bulundu. 2. grupla 200 soruda 141 (terim 99/114, günlük 42/86). İki grup da aramadan önce
  donduruldu; ikincisi, birincinin sonucu görülmeden.
- 274 madde okundu, 74'ü atlandı: 20'si başka maddelerde büyük ölçüde tekrar ettiği için (no 67'deki ölçü), 54'ü
  geçici madde, şiddet ve cinsellik gibi uygunsuz konu, yarım cümle ya da kurala uygun soru yazılamaması yüzünden.
- Dilara'nın baktığı rastgele 10 sorunun 10'u uygun bulundu. Yazan yapay zekâ birini zayıf buluyor (nafaka davasında
  kanun, çocuklar arasında seçim yapmıyor); bu görüş sorunun yanında yazılıydı.

### No 79 (27 Aralık 2026)

- **Ölçülecek arama:** BM25 (Türkçe kök bulma, 1.024 parçacıklık bölme), 235 akademik makaleden 3.808 parçada. Proje
  birçok aramayı karşılaştırıyor ama birini varsayılan ilan etmiyor. Kendi ölçümünde bütün vektör aramalarını geçtiği ve
  ekran kartı istemediği için BM25 seçildi; soru yazılmadan önce kaydedildi. Projenin kodu doğrudan çağrılıyor.
  Projenin yapay zekâya yazdırdığı kendi sorularına bakılmadı.
- **Kurulum bir kez durdu, arama yapılmadan:** yeni nltk sürümü, uv'nin ortak dosya bağlantılarını güvenlik gerekçesiyle
  açmıyordu. Paketler artık kopyalanarak kuruluyor. Metinler depoda ama telifli; hiçbiri bizim depoya girmedi.
- Gruplar: 100 soruda 41, 200'de 85, 300'de 132 bulundu (terim 100/147, günlük 32/153). Her grup aramadan önce
  donduruldu.
- 392 parça okundu, 92'si atlandı: 6'sı başka makalede büyük ölçüde tekrar ettiği için; 86'sı çoğu formül, tablo ya da
  kaynakça olduğu, harfleri taramada bozulduğu, uygunsuz konu (suç, terör, ruhsal hastalık vakası) içerdiği ya da ayırt
  edici bilgi taşımadığı için.
- Yazılan her soru, donmadan önce kanıtının çevresindeki metinle karşılaştırıldı; altı soruda kanıt soruyu tam
  karşılamıyordu, donmadan önce düzeltildi.
- **İnsan denetimi:** Dilara 10 sorunun 6'sını uygun buldu, 4'ünde (6, 7, 8 ve 9. soru) kaynak cümlesini gördükten sonra
  da emin olamadı, hiçbirine hatalı demedi. Yazılı kural "birden fazlası hatalıysa yenilenir" dediği için proje kaldı;
  karar Dilara'nın (28 Aralık). Bu projede insan onayı 10/10 değil 6/10; sonuç yazısında da böyle verilecek.

### No 113 (27 Aralık 2026)

- **Ölçülecek arama:** projenin kendi eğittiği anlamsal model, kosinüs benzerliği; 15 bankacılık ve veri koruma
  mevzuatından 1.145 parçada. Projenin tek araması bu; soru yazılmadan önce kaydedildi. Projenin kodu içe aktarılınca
  model indirip belge işlediği için bölme ve arama işlevleri aynen aktarıldı, ayarlar değişmedi. Parçaların bizim
  makinede ve GitHub'da birebir aynı çıktığı özetle doğrulandı.
- Gruplar: 100 soruda 40, 200'de 71, 300'de 105 bulundu (terim 71/148, günlük 34/152). Her grup aramadan önce
  donduruldu.
- 491 parça okundu, 191'i atlandı: 70'i başka mevzuatta ya da aynı metnin başka yerinde büyük ölçüde tekrar ettiği
  için; 121'i yarım cümle, tanım listesi, geçici hüküm ya da tek başına anlaşılmayan hesap ayrıntısı olduğu için.
- **Kodun yakaladığı hata:** önce boş geçilen üç parçaya sonradan soru yazılınca dondurulmuş soruların sırası kaydı.
  `soru_grubu.py` dosyayı yazmadı. Üç yeni soru, hiç aranmadan taslaktan çıkarıldı; dondurulmuş 200 soru aynı kaldı.
- **İnsan denetimi:** Dilara 9 soruyu uygun buldu (8, 9 ve 10'u 28 Aralık'ta), 1. soruda emin olamadı; no 79'daki kural
  burada da geçerli. Hatalı dediği yok.

### No 95 (27-28 Aralık 2026)

- **Ölçülecek arama:** BM25 (Türkçe kök bulma, başlık ve cümle sınırına göre 256 parçacıklık bölme), 2.790 Vikipedi
  makalesinde. Projenin önerdiği düzen buna bir vektör araması ile yeniden sıralayıcı ekliyor. README'ye göre ikisi de
  ekran kartında çalışıyor; bu yüzden aynı düzenin kartsız çalışan yarısı seçildi. Proje bu yarıyı düz BM25'e karşı
  ayrıca öneriyor. Yapay zekâyla yazılmış bağlam ekleyen sürümün verisi depoda yok ve üretmek kart istiyor. Seçim, soru
  yazılmadan ve arama yapılmadan önce kaydedildi.
- Kurulum GitHub'da çalıştı: indirilen her dosyanın özeti projenin kaydıyla aynı. 33.341 parça çıktı; projenin
  raporundaki sayı da bu. 24.041 tanesi 20 kelime ve üstünde.
- Kök bulma 181.503 kelimede 4 dakika sürdüğü için sonuçları bir kez hesaplanıp saklanıyor; kök bulucu aynı.
- **Belgeler:** Hugging Face çalışma ortamına kapalı ve GitHub'ın makinesi üzerinden dolaştırılmadı. Dilara 28 Aralık'ta
  dosyaları kendi bilgisayarına indirdi. 2.791 dosyanın hepsinin özeti projenin kaydıyla, çıkan 33.341 parça da
  GitHub'dakiyle birebir aynı.
- Gruplar: iki yüzlük grup, aramadan önce ayrı ayrı donduruldu ve GitHub'a gönderildi. İkisi birlikte sayıldı, çünkü
  100 bulunan soruya tek grupla ulaşmak ancak hepsi bulunursa mümkündü. 200 soruda 116 bulundu (terim 80/99,
  günlük 36/101).
- 300 parça okundu, 100'ü atlandı: 9'u büyük ölçüde tekrar ettiği için; 91'i kaynakça, film ya da kişi listesi, yarım
  cümle ya da uygun olmayan konu olduğu için.
- Dondurmadan önce 200 soru kanıtıyla tek tek karşılaştırıldı; kanıtı soruyu cevaplamayan ya da ifadesi yanlış veya
  belirsiz kalan on soru düzeltildi.
- **İnsan denetimi:** Dilara 10 soruyu tek tek değil topluca, "bilgiler doğruysa uygundur" koşuluyla onayladı. Bunun
  üzerine soruları yazan yapay zekâ 10 cevabı belge metniyle karşılaştırdı; hepsi belgede aynen geçiyor. Bilgilerin belge
  dışındaki doğruluğu ayrıca araştırılmadı. Bu onay, öteki projelerdeki tek tek denetimden daha zayıf sayılmalı.

### Yedekler: 15 projeye kadar (27 Aralık 2026)

İlk bakış 8 projeyle yapılacak ve geçme olasılığı %35-60. Geçmezse 15'e devam edilecek. Kalan yedi proje **sınav
çalışmadan, hiçbir projede bozuk yazım denenmeden** belirlendi; böylece "sonuca göre proje seçildi" kuşkusu kalmıyor.
Kura sırası 114'ten sürdü, yedinci uygun projede (215) durdu. Kodlar okundu, çalıştırılmadı; arama yapılmadı.

| Sonuç (114-215 arası 102 depo) | Depo |
|---|---:|
| Lisans dosyası yok | 57 |
| **Uygun:** 116, 121, 146, 208, 212, 214, 215 | **7** |
| 200 parçadan az | 8 |
| Belge, kullanıcının yükleyeceği dosya | 6 |
| Belge araması yok | 6 |
| Belgesi yok ya da depoda değil | 6 |
| Daha önce ölçülmüş | 4 |
| Ücretli API istiyor | 2 |
| Araması yalnızca veritabanı sunucusunda çalışıyor | 2 |
| Öteki: boş, lisansı izin vermiyor, belgeleri hesap ya da özel izin istiyor | 4 |

Depo adları ve nedenleri bizde; dosyanın `sha256` özeti: `8d3f8367eb2d73b320e6517085402935271611ef7b9ea5ad84f9f0c7b8c30255`.

- **Üçü koşullu:** 116 ile 212'nin belgeleri Hugging Face'ten, 146'nınkiler bir üniversitenin sitesinden iniyor. İnmezse
  proje çıkar, kura 216'dan sürer.
- **212, no 95 ile aynı Vikipedi makalelerini de kullanıyor;** araması ve parçaları farklı. İki proje tam bağımsız
  sayılmaz. Kurallar bunu yasaklamadığı için çıkarılmadı, sonuç yazılırken belirtilecek.
- **214'ün önerdiği eğitilmiş modeller gizli depoda** ve ekran kartıyla kullanılıyor; ölçülecek arama, projenin açık
  modelle çalışan temel sürümü olur.
- **215'in 20 kelimeyi geçen yalnızca 203 parçası var.** 60 bulunan soruya ulaşamazsa kural gereği çıkar.
- Alan yine mevzuat ağırlıklı: yedinin dördü kanun, biri üniversite yönetmeliği.

### No 121 (28 Aralık 2026, yedek)

İlk bakışın sekiz projesinden biri değil; yalnızca ilk bakış geçmezse sınava girer. No 116'nın belgeleri Hugging Face'te
olduğu için ona sonra dönülecek. Yedeklerin hepsi önceden seçildiğinden hazırlama sırası sonucu etkilemez.

- **Ölçülecek arama:** projenin varsayılanı. Anlamsal model 1.281 kanun satırından en yakın 40'ını buluyor, ikinci bir
  model yeniden sıralıyor, kullanıcıya ilk 5 madde gösteriliyor. Soru yazılmadan önce kaydedildi. Kod TypeScript;
  yeniden yazılmadı, aynen çağrılıyor. Paketler projenin kilit dosyasından, kurulum betikleri çalıştırılmadan kuruluyor.
- **Parça, bütün maddedir,** çünkü proje kullanıcıya maddenin tamamını gösteriyor: 250 madde, üç kanun.
- Gruplar: 100 soruda 79, 178'de 140 bulundu (terim 81/90, günlük 59/88). İkinci grup 78 soru, çünkü parçalar bitti. İki
  grup da aramadan önce donduruldu.
- 240 parça okundu, 62'si atlandı: 19'u başka maddede büyük ölçüde tekrar ettiği için; 43'ü geçici madde, yalnızca başka
  maddeye ya da yönetmeliğe gönderme, tek başına anlaşılmayan ya da uygunsuz konulu (suç, alkol) olduğu için.
- Donmadan önce her soru kanıtıyla karşılaştırıldı. 35 kadar soruda kanıt ya da soru düzeltildi: uzun maddelerde ilk
  seçilen cümle, sorunun cevabı olan cümle değildi.
- Bu arama öteki projelerden belirgin biçimde iyi buluyor (%79). Parçalar uzun ve az olduğu için beklenen bir sonuç.
- Dilara'nın rastgele 10 soruya bakması **bekliyor**; yalnızca bu proje sınava girecekse istenecek.

### No 208 (28 Aralık 2026, yedek, sürüyor)

Bu da yalnızca ilk bakış geçmezse sınava girer.

- **Ölçülecek arama:** projenin kendi sınıfı aynen çağrılıyor. Anayasa'nın 1.127 fıkrasında kelime araması ile anlamsal
  model birleşiyor, küçük bir model yeniden sıralıyor. Soru yazılmadan ve arama yapılmadan önce kaydedildi.
- **Uygulamadan farkı:** uygulama soruyu aramadan önce yerel bir dil modeline genişlettiriyor. Ölçümde bu adım yok.
- **Yalnızca 3 sonuç dönüyor;** yeniden sıralayıcının varsayılan ayarı bu ve değiştirilmedi. "İlk 5'te" ölçüsü burada
  "dönen 3 sonuçta" demek.
- Projede paket sürümleri yazmıyor. Bugünkü sürümler sabitlendi; yalnızca `langchain-community` bir önceki sürümde (0.4.1),
  çünkü en yenisi projenin kullandığı bir sınıfı kaldırmış ve proje onunla açılmıyor.
- Kurulum GitHub'da çalıştı: projenin dizini 1.127 parçayı aynen içeriyor (612'si 20 kelime ve üstünde). Dizin kurmak
  yaklaşık 5 dakika sürüyor. Henüz soru yazılmadı ve arama yapılmadı.

### Sınavın kodu ve dondurulan araç (27 Aralık 2026)

- **Araç donduruldu:** `af885a18ca4e5b587ea33b3fcc60a6a103b88208`. Sınav bitene kadar `src/`, `pyproject.toml` ve
  `uv.lock` değişmez. İş akışı bunu her çalıştırmada denetliyor; fark varsa hiçbir proje ölçülmüyor.
- **Karar kodu, sonuçlar görülmeden yazıldı:** `betikler/ucuncu_sinav.py karar`. Projeler kura sırasıyla dizilir.
  Anlamsal ve hibrit aramalar "modelli" sayılır. Tek ölçüm bile eksikse sonuç yazılmaz.
- **Bulunan ve düzeltilen eksik:** 2. sınavın ölçüm kodu, sonradan eklenen `bitisik_ayirma` düzeltmesini saklanan
  sorularda ölçmüyordu. Araç onu önerseydi karar adımı hata verirdi. Artık aracın önerebildiği her düzeltme ölçülüyor.
- Prova, aracın kendi kurgusal projesiyle GitHub'da baştan sona çalıştı. Dondurulan commit verilmeden başlatılınca
  ölçüm yapmadan durduğu da denendi.
- Sınav 28 Aralık'ta, sekiz projenin insan denetimleri bittikten sonra çalıştırıldı; sonuç aşağıda.

### Sonuç: ilk bakış (28 Aralık 2026)

- Sınav 8 projeyle başlatıldı (çalıştırma 52248613021). **No 44 kurulumda durdu:** modeli Ollama ile çalışıyor ve sınavın iş
  akışına Ollama kurulumu eklenmemişti. Hata bizim. Prova yalnızca aracın kendi kurgusal projesiyle yapıldığı için
  görülmedi.
- No 44'te hiçbir arama yapılmadı ve araç çalışmadı. Bu yüzden yalnızca no 44 yeniden başlatılır; ölçümü biten projeler
  yinelenmez. Karar kodu değişmedi, iki çalıştırmanın ölçümlerini birlikte okur.
- Bu not, hiçbir projenin sonucuna bakılmadan yazıldı.
- Yeniden başlatılan no 44'te resmî mevzuat sitesi iki kez zaman aşımına uğradı; araç yine başlamadan durdu. Yalnızca o
  iş yinelendi ve üçüncü denemede tamamlandı. Her projede araç bir kez çalıştı (çalıştırma 52253172182).

**KARAR: görülmemiş projelerde de geçerli.** Sekiz projenin sekizinde araç rakibinden iyi tahmin etti: p = 0,0078, sınır
0,01. Sekiz projeyle ulaşılabilecek en küçük p değeri bu; tek bir ters sonuç sınavı düşürürdü. Kural gereği sınav burada
bitti, yedi yedek proje ölçülmedi.

**İkinci ölçü de geçti:** aracın "yazımı onarıyor" dediği düzeltmeler sekiz projenin sekizinde de saklanan sorularda
kazandırdı (p = 0,0078, sınır 0,05).

Projeler adsız ve puan sırasıyla. Yanılma, 11 bozulmada tahmin edilen kayıpla gerçek kaybın ortalama farkı:

| Proje | Arama | Aracın yanılması | Rakibin yanılması | Ana ölçü puanı | Düzeltmelerin neti |
|---|---|---:|---:|---:|---:|
| A | modelli | 3,6 | 16,8 | +0,0680 | +66,7 puan |
| B | modelli | 3,6 | 16,1 | +0,0640 | +35,5 puan |
| C | modelli | 3,1 | 10,4 | +0,0212 | +3,1 puan |
| D | modelli | 1,4 | 10,5 | +0,0175 | +13,5 puan |
| E | modelli | 4,4 | 9,7 | +0,0146 | +17,6 puan |
| F | modelli | 4,8 | 6,9 | +0,0053 | +18,2 puan |
| G | kelime | 4,0 | 5,7 | +0,0033 | +23,2 puan |
| H | kelime | 4,5 | 5,3 | +0,0015 | +14,0 puan |
| **Ortalama** | | **3,7** | **10,2** | **+0,0244** | |

Karar ana ölçüyle verildi; yanılma sütunları sonradan, okumayı kolaylaştırmak için hesaplandı. Yalnızca bilgi için: araç
44 kayba "DOĞRULANDI" dedi, 43'ü saklanan sorularda da en az %5 kaybettirdi.

**Sınırlar**

- **Kelime aramasında fark küçük** (G ve H). O iki projede aracı çalıştırmak, genel ortalamayı bilmekten az üstün.
- **En büyük kazanç, büyük harfe çok duyarlı iki projeden geliyor** (A ve B): soruların %90'ından fazlası kayboluyor.
- Araç tek tek bozulmalarda yanılabiliyor: bir projede küçük harf kaybını %13 dedi, saklanan sorularda %3 çıktı.
- Projeler mevzuat ağırlıklı ve açık kaynak. Başka alanlarda ve kapalı sistemlerde sonuç değişebilir.
- Soruları yapay zekâ yazdı. Dilara her projeden 10'una baktı; no 79'da 4, no 113'te 1 soruda emin olamadı, no 95'i
  topluca onayladı.
- Bazı projelerde uygulamanın dil modeli ya da ekran kartı isteyen adımı ölçülmedi; hangisi olduğu yukarıda yazılı.

## Kime ne iş düşüyor?

Düzgün yazımda bulunma oranı hazırlıktaki gibi %43 ise proje başına yaklaşık 235 soru yazılır: 8 projede 1.900,
15 projede 3.500. Dilara 80-150 soruya bakar. Bu yüzden iş proje proje yapılır; her proje kendi başına biter.

## Varsayım tutmazsa ne olur?

Yeni projelerin eskilere benzemesi, sonucun **doğruluğu** için gerekmez; Wilcoxon böyle bir varsayım yapmaz. Yalnızca
geçme olasılığı değişir. 600'er uydurma sınav, 100 bulunan soru, 15 proje:

| Yeni projeler nasılsa | Bizim kural geçer | Önerilen e-değer kuralı geçer |
|---|---:|---:|
| Eskilere benziyor (kırılganlık 1 / 1,5 / 2) | %83 / %96 / %99 | %57 / %78 / %86 |
| Çok çeşitli (kayıplar %0-50) | %100 | %100 |
| Hepsi sağlam (%2-10) | %2 | %2 |
| Hepsi birbirinin aynısı | %0 | %0 |
| Araç hiç ölçmüyor | %0 | %0 |

- Projeler birbirine çok benzerse ya da hepsi sağlamsa sınav, araç iyi olsa da "kanıtlanmadı" der. Bu doğru cevaptır:
  o durumda tek tek ölçmek, ortalamayı bilmekten az şey katar.
- Kaynak taramasında önerilen işaret tabanlı e-değer kuralı (her projede bahis 0,5; 20'ye ulaşınca durur) aynı
  koşullarda daha az geçti. Kural bu yüzden değişmedi.
