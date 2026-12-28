# Sonuçlar (28 Aralık 2026)

Üç sınav dışındaki bütün ölçümler `kesif` bölümünde yapıldı.

## Üçüncü sınav: hiç görülmemiş projelerde aracı çalıştırmaya değer mi?

**Evet, ana ölçü geçti: 8 projenin 8'i, p = 0,0078 (sınır 0,01).** Tablo ve sınırlar:
[ucuncu-sinav.md](ucuncu-sinav.md#sonuç-ilk-bakış-28-aralık-2026).

## Düzgün yazılmış sorular neden kaçıyor?

Dokuz kelime araması (yedi eski proje, no 79 ve 95), düzgün yazılmış 987 soru, 365'i ilk 5'te bulunamadı
(28 Aralık 2026, sonradan bakıldı; önceden yazılmış bir kuralı yok):

| Doğru parça | Soru |
|---|---:|
| 6-20. sırada | 141 |
| İlk 20'de yok, komşusu ilk 5'te | 26 |
| İlk 20'de yok, sorudaki kelimelerin üçte birinden azı onda geçiyor | 105 |
| İlk 20'de yok, neden belirlenemedi | 93 |

- Kelimelerinin üçte birinden azı doğru parçada geçen 247 sorunun 170'i (%69), ötekilerin 740'ta 195'i (%26) kaçtı.
  Bu bir ilişki; nedeni kanıtlamaz.
- Kaçan soruların çoğu üç projeden geliyor (consultqa, no 79, no 95). Soruların bir bölümü bilerek belgeden uzak yazıldı.
- Önerilen çözümler (yeniden sıralama, bölmeyi değiştirme, anlamsal arama) bu projelerde denenmedi.

## İkinci sınav: hiç görülmemiş projelerde de çalışıyor mu?

**Kanıtlanmadı.** Kurallar koşudan önce yazıldı, sınav bir kez yapıldı
([son-sinav.md](son-sinav.md)). Sekiz yeni proje, beşer koşu; sınanan, kullanıcının çalıştırdığı
`inspect` komutunun kendisi.

| Ölçü | Bildirim çıkan proje | Ortalama | Projelere göre | p | Karar |
|---|---:|---:|---:|---:|---|
| 1. Bildirilen açıkların kaybı eksi bildirilmeyenlerinki | 4 / 8 | +11,1 puan | +5,7 ile +16,9 | 0,125 | Kanıtlanmadı |
| 2. Önerilen düzeltmelerin net etkisi | 3 / 8 | +12,1 puan | +6,0 ile +19,2 | 0,250 | Sınanmadı |

- **Neden geçmedi?** Araç dört projede hiç açık bildirmedi. Kural bu projeleri saymıyor; kalan
  dört projenin dördü de artı, ama dört projeyle p en az 0,125 olabilir.
- **Eksik tasarımdaydı:** yeni projelerin yarısının bu kadar sağlam çıkabileceğini hesaba katmadık.

Aşağıdakilere **sonuçtan sonra** bakıldı. Yol gösterir, kanıt sayılmaz:

| `test` sorularında | Bozulma | Kaybı en az %5 | Kaybı en az %10 |
|---|---:|---:|---:|
| Aracın bildirdikleri | 9 | 9 | 8 |
| Aracın bildirmedikleri | 79 | 9 | 1 |

- **Sustuğu dört projede büyük bir kayıp yoktu:** en yüksek kayıp %4,8. Kaçırdığı, %10'u aşan tek
  açık %12,9'du ve az soruya dayanıyor.
- **Etiketler:** DOĞRULANDI yazan 5 bulgunun 5'i, SINIRDA yazan 4 bulgunun 4'ü `test` sorularında en
  az %5 kaybettirdi. Bu sayıyla iki etiketin farkı gösterilemez.
- **Sınırlar:** bildirilen 9 açığın 6'sı tek projeden geliyor. Projeler, sonuçlarını yayımlayan özenli
  projelerdi; daha özensiz projelerde tablo değişebilir.

## Son sınav: açıklar yeni sorularda da var mı?

**Evet.** Araç `kesif` sorularında araştırdı; bildirdikleri, daha önce hiç bozuk yazımla sorulmamış
`test` sorularında ölçüldü. Kurallar koşudan önce yazıldı, sınav bir kez yapıldı
([son-sinav.md](son-sinav.md)). 13 sistem, sekiz proje, 26 işin 26'sı tamam.

| Ölçü | Ortalama | Projelere göre | Kaç projede artı? | p |
|---|---:|---:|---:|---:|
| 1. Bildirilen açıkların kaybı eksi bildirilmeyenlerinki | +17,2 puan | +2,4 ile +59,1 | 8 / 8 | 0,008 |
| 2. Önerilen düzeltmelerin net etkisi | +26,9 puan | +3,2 ile +61,1 | 8 / 8 | 0,008 |

- **Ortalamayı bir proje yükseltiyor.** En yüksek değer çıkarılınca ilk ölçü yaklaşık +11 puan.
- **Açık bulmadığı sistemde gerçekten açık yoktu:** bir modelli aramada araç hiçbir koşuda bulgu
  yazmadı; `test` sorularında da 11 bozulmanın hiçbiri kayıp vermedi.
- **Bir bulgu tutmadı:** bir hibrit aramada büyük harf 10 koşunun 10'unda bildirildi, `test`
  bölümünde bulunan 18 soruda hiç kayıp vermedi. Nedeni aşağıda.
- **Ne kanıtlanmadı:** sorular yeni, projeler yeni değil. Yeni projelerle yapılan sınav yukarıda;
  orada sonuç kanıtlanmadı. İlk ölçü bildirilenleri ötekilerin ortalamasıyla karşılaştırır;
  bildirilen her açığın tek tek doğru olduğunu göstermez.
- `test` soruları bundan sonra "görülmemiş" sayılmaz.

### Tutmayan bulgu neden çıktı?

- **Dayanağı çok azdı:** `kesif` bölümünde 36 sorudan 4'ü kayboluyordu (%11,1; %95 aralık yaklaşık
  %4-25). Bu kayıp gerçek olsa bile 18 yeni soruda hiç görülmeme olasılığı %12. Yani bulgunun yanlış
  olduğu da kanıtlanmadı; kanıtı yetersizdi.
- **Araç bunu söylemiyordu:** eşik yalnızca ortalamaya bakıyor. Büyük harf rastgele olmadığı için
  "yeni denemeyle doğrulama" da aynı metni yeniden ölçüyordu. Sonuç: 4/36 ile 42/44 aynı
  "DOĞRULANDI" etiketini alıyordu.
- **Düzeltme:** güven aralığının altı %5'in altındaysa bulgu artık **SINIRDA** diye yazılıyor.
  Eşikler, puanlar ve deney seçimi değişmedi.

Sınavda en az bir koşuda bildirilen 51 açık bu gözle ayrılınca (`kesif` ölçümüne göre):

| Kanıt | Açık | `test` kaybı en az %5 | Ortalama `test` kaybı |
|---|---:|---:|---:|
| Yeterli (DOĞRULANDI) | 22 | 22 | %26,8 |
| Sınırda | 10 | 7 | %9,9 |
| Aracın zaten doğrulamadığı (%10'un altı) | 19 | 8 | %5,0 |

Etiket bu sınavın sonucuna bakılarak eklendi; bu tablo onu kanıtlamaz. Yeni
projelerdeki 9 bulgu da farkı göstermeye yetmedi.

## Arama yöntemleri

"Temiz", düzgün yazılmış soruların; "bozuk", aynı soruların yazımı bozulmuş hallerinin ne
kadarında doğru parçanın ilk 5'te olduğunu gösterir.

| Arama | İlk yardım, temiz | İlk yardım, bozuk | Vikipedi, temiz | Vikipedi, bozuk |
|---|---:|---:|---:|---:|
| BM25 + ilk 5 harf | %83 | %79 | %68 | %65 |
| Anlamsal (`e5-small`) | %98 | %87 | %66 | %55 |
| Hibrit | %93 | %87 | %74 | %69 |

İlk yardım: 42 soru, 10 tekrar. Vikipedi: 211 soru, 1 tekrar; soruların 171'i insan tarafından
doğrulanmamış model taslağı.

- **Küçük set yanıltıcıydı.** İlk yardımda açık ara önde olan `e5-small`, Vikipedi'de değil.
  Orada en iyi sonucu hibrit arama verdi.
- **Büyük harf `e5-small`'u iki sette de bozuyor:** 41 sorudan 10, 139 sorudan 70 kayıp.
- **Basit bir düzeltme işe yarıyor:** Sorguyu ve belgeleri küçük harfe çevirmek bu kayıpların
  9'unu (41 soruda) ve 63'ünü (139 soruda) geri getirdi. Bedeli, düzgün yazımda bozulan 1 ve 10
  soru; Vikipedi'de ayrıca düzgün yazılmış 14 soru kazanıldı.
- **ASCII katlama tuzağı:** Türkçe harfleri her yerde ASCII yapmak, ilk yardımda düzgün yazılmış
  8, Vikipedi'de 46 soruyu bozuyor.

## Ajan basit yöntemleri geçebildi mi?

**Hayır.** Aynı bütçeyle, ajan geliştirilirken kullanılmayan seed'lerde (11-15):

| Yöntem | İlk yardım: doğrulanan bulgu | İşe yarayan düzeltme bulan | Vikipedi: doğrulanan bulgu | İşe yarayan düzeltme bulan |
|---|---:|---:|---:|---:|
| Sabit sıra | 2,0 | 5 / 5 | 4,0 | 3 / 3 |
| UCB | 2,2 | 2 / 5 | 3,0 | 2 / 3 |
| Rastgele | 1,0 | 1 / 5 | 4,0 | 1 / 3 |
| Ajan | 1,0 | 0 / 5 | 2,7 | 0 / 3 |
| Ajan, düşünme açık | 1,2 | 1 / 5 | 2,3 | 2 / 3 |

Sayılar koşu başına ortalama. İlk yardımda 5, Vikipedi'de 3 seed. Ajanın modeli `gemma4:e4b`.

- Ajan 16 koşunun 15'inde büyük harf kaybını buldu.
- Düşünme modu düzeltme aramasını iyileştirdi (0/8'den 3/8'e), ama 3-4 kat yavaş.
- Ajanın zayıflıkları: yaptığı deneyi yeniden seçmek, eşiğin altındaki küçük kayıpları bulgu diye
  yazmak ve en büyük kaybın düzeltmesini denemeden bitirmek.
- `gemma3:4b` ve `qwen3:4b-instruct` ilk denemelerde yetersiz kaldı, karşılaştırmaya alınmadı.

## Dış projelerin gerçek araması

Üç projenin **kelime araması** (BM25) ölçüldü. Başkalarına ait projelerin adı, sahiplerine haber
verilmeden sonuçlarla birlikte yazılmaz. Proje A için bu, projenin
karşılaştırma amaçlı temel aramasıdır; asıl önerdiği modelli arama değildir. İlk yardım
asistanında da anlamsal kısım henüz bağlanmadı. Sonuçlar bu yüzden projelerin bütününü anlatmaz.

| Bozulma | Proje A (mevzuat) | Proje B (mevzuat) | İlk yardım asistanı |
|---|---:|---:|---:|
| Düzgün yazımda bulunan | 36 / 46 | 25 / 26 | 33 / 42 |
| Türkçe harfsiz yazım (`ascii`): kayıp | **11** | **4** | 3 |
| Büyük harf: kayıp | 0 | 0 | **6** |
| Mobil yazım (birkaç hata birlikte): kayıp | 16,4 | 7,8 | 11,4 |

- **Aynı açık her sistemde yok.** Asistan büyük harfe, iki mevzuat projesi Türkçe harflerin
  eksikliğine dayanıksız.
- **İki açığın da sorgu tarafında çalışan düzeltmesi var:** Mevzuat aramasında yazım düzeltme 11
  kaybın hepsini geri getirdi (1 başka soruyu bozdu; düzgün yazımda 2 kazandırdı, 1 bozdu).
  Proje B'de de aynı düzeltme 4 kaybın 4'ünü, hiçbir soruyu bozmadan geri getirdi. İlk
  yardım asistanında sorguyu küçük harfe çevirmek 6 kaybın hepsini geri getirdi, hiçbir soruyu
  bozmadı.
- **Büyük harf kaybının nedeni `İ` harfi:** Python'un `lower()` işlevi `İ`yi iki karaktere çeviriyor
  ve asistan kelimeyi ortadan bölüyor ("İLK" → "i lk"). Sorguda yalnızca `İ` → `i` yapılınca 6
  kaybın hepsi bitti; yalnızca `I` → `ı` yapılınca hiçbiri bitmedi.

Bozulma sayıları 10 tekrarın ortalaması; düzeltmeler 5 yeni seed ile doğrulandı.

### Güvenlik kuralı yazım hatasını cezalandırabiliyor

Proje C (yazılım notları, 81 soru, belge düzeyinde) düzgün yazımda bütün soruları buluyor; Türkçe
harfsiz ve büyük harfli yazımda hiç kayıp vermiyor. Ama tek bir harf hatası, soruların yaklaşık
%56-64'ünü kaybettiriyor (5 seed ortalaması).

Nedeni araştırıldı: proje, kısa bir soruda bilmediği bir kelime görünce konuyu yabancı sayıp hiç
sonuç döndürmüyor. Kural kapatılınca aynı bozuk sorulardaki kayıp (tek seed):

| Bozulma | Kural açık | Kural kapalı |
|---|---:|---:|
| Harf eksik | 42 | 14 |
| Harf yer değiştirme | 59 | 17 |
| Komşu tuş | 41 | 15 |
| Boşluk eksik | 25 | 14 |

Kural uydurma cevapları önlemek için var; kapatmak çözüm değildir. Sorguyu önce yazım düzeltmeden
geçirmek harf hatalarında net %48-59 kazandırdı. Projenin hazır cevap (SSS) katmanı ölçülmedi;
uygulamanın tamamında kayıp daha düşük olabilir.

### Modelli arama daha dayanıklı

Proje A'nın asıl araması (`bge-m3` + yeniden sıralama) da GitHub Actions'ta
ölçüldü. Düzgün yazımda projenin yayımladığı sonucu aynen verdi (Bulma@5 0,913; MRR@10 0,783).

| Aynı 46 soru | Kelime araması | Modelli arama |
|---|---:|---:|
| Düzgün yazımda bulunan | 36 | 42 |
| Türkçe harfsiz yazım: kayıp | 11 | 3 |
| Büyük harf: kayıp | 0 | 4 |
| Mobil yazım: kayıp | 16,4 | 5 |
| Bütün bozuk yazımlarda bulma | %69 | %88 |

Modelli arama 1, kelime araması 10 tekrar ile ölçüldü. Modelli aramada tek başına hiçbir bozulma
%10 eşiğini geçmedi; UCB yöntemi yalnızca birleşik bir bozulmada doğrulanmış kayıp buldu.

## Ajan gerçek projelerde

Üç projede, proje başına üç koşu (seed 11-13), hafıza yokken ve "önemsiz deney bulgu olamaz" kuralı
eklenmeden önce:

| Yöntem | Doğrulanan bulgu | İşe yarayan düzeltme bulan |
|---|---:|---:|
| UCB | 4,0 | 8 / 9 |
| Sabit sıra | 3,0 | 5 / 9 |
| Ajan (`gemma4:e4b`, düşünme kapalı) | 1,4 | 2 / 9 |
| Rastgele | 1,0 | 1 / 9 |

Ajan burada da basit yöntemleri geçemiyor.

## Deneyim hafızası işe yarıyor mu? İlk sınav

Yapay zekâ kullanmadan, yalnızca deneme sırasını değiştirerek ölçüldü. Her projede hafıza diğer iki
projeden kuruldu. Hücreler: doğrulanan bulgu ortalaması, 20 tekrar.

| Bütçe | Hafıza | Proje A | Proje B | İlk yardım asistanı | Ortalama |
|---|---|---:|---:|---:|---:|
| 5 deney | yok | 1,35 | 0,95 | 0,90 | 1,07 |
| 5 deney | var | 2,05 | 2,00 | 1,25 | 1,77 |
| 15 deney | yok | 4,25 | 3,65 | 2,45 | 3,45 |
| 15 deney | var | 4,50 | 3,90 | 1,70 | 3,37 |

- **Bütçe azken hafıza yardımcı oluyor.** Birbirine benzeyen iki mevzuat projesinde kazanç büyük.
- **Hafıza yanıltabiliyor.** İlk yardım asistanının asıl sorunu büyük harf; diğer iki projede bu
  sorun hiç görülmediği için hafıza onu en sona atıyor. Bol bütçede sonuç kötüleşiyor.
- Yalnızca üç proje var ve ikisi aynı alandan. Bu bir ön sonuçtur.

## Hafızalı ajan yarışı

Aynı üç proje, yeni denemeler (seed 21-23), bu kez "önemsiz deney bulgu olamaz" kuralıyla.
Hücreler: koşu başına doğrulanan bulgu; parantezde işe yarayan düzeltme bulan koşular.

| Yöntem | 5 deneylik bütçe | 15 deneylik bütçe |
|---|---:|---:|
| Ajan, hafızasız | 1,11 (0/9) | 4,00 (5/8) |
| Ajan, hafızalı | 1,56 (0/9) | 2,22 (3/9) |
| UCB | 1,44 (0/9) | 4,22 (6/9) |
| Adımlı, hafızasız | 1,00 (0/9) | 3,78 (8/9) |
| Adımlı, hafızalı | 1,78 (3/9) | 3,78 (7/9) |
| Sabit sıra | 1,22 (0/9) | 3,11 (5/9) |
| Rastgele | 1,22 (1/9) | 2,56 (3/9) |

- **Hafızasız ajan ilk kez sabit sırayı geçti ve UCB'ye yaklaştı.** Önceki 1,4'ten farkın en olası
  nedeni yeni bulgu kuralı: ajan sonuç turlarını artık kayıpsız deneylere harcamıyor. Seed'ler de
  farklı olduğu için bu, kontrollü bir karşılaştırma değildir.
- **Hafıza bu haliyle ajana zarar veriyor.** Bol bütçede 4 civarından 2 civarına düşürdü. Ajan
  hafızadaki ilk bozulmaya takılıp aynı deneyi yeniden seçiyor. En kötüsü, diğerlerine benzemeyen
  ilk yardım asistanında oldu.
- Hafıza aynı bilgiyle basit yönteme zarar vermedi; sorun bilginin kendisinden çok ajana sunuluş
  biçiminde görünüyor.

### Notlar denenince kaybolunca

İlk hafıza sunumu ajanı aynı deneye takıyordu. Notlar yalnızca denenmemiş seçeneklerin yanına
taşındı ve yarış yeni denemelerle (seed 31-33) yinelendi; her hücre 9 koşu:

| Yöntem | 5 deneylik bütçe | 15 deneylik bütçe |
|---|---:|---:|
| Ajan, hafızasız | 1,33 (0/9) | 3,33 (2/9) |
| Ajan, hafızalı | **2,11** (0/9) | 3,33 (2/9) |
| UCB | 1,44 (0/9) | **3,89** (7/9) |
| Adımlı, hafızasız | 1,22 (2/9) | 3,56 (8/9) |
| Adımlı, hafızalı | 1,67 (3/9) | 3,78 (8/9) |
| Sabit sıra | 1,00 (0/9) | 3,00 (6/9) |

- **Hafıza artık zarar vermiyor, az denemede yardım ediyor.** Yarıştan önce yazılan ölçüt karşılandı.
- **Az denemede hafızalı ajan bütün yöntemlerin önünde.** Fark küçük bir örneğe dayanıyor.
- **Bol denemede UCB hâlâ önde** ve ajan işe yarayan düzeltmeyi bulmakta belirgin biçimde zayıf.
- Önceki yarışta 4,0 olan hafızasız ajan bu denemelerde 3,33'e indi: seed'in etkisi büyüktür.
- Bu yarışta hafızada yalnızca iki sistem vardı; Proje C sonradan eklendi. Yeni hafızayla ajan
  henüz ölçülmedi.

## Ajan sonuçlara bakıyor mu?

**Evet, ama verimli kullanamıyor.** Karışık sonuç sınavı ([yontem.md](yontem.md)): hafızasız ajan,
15 deney, üç proje, seed 41-52, 36 eşli koşu. Puanlar koşu başına ortalama.

| | Gerçek sonuç | Karışık sonuç |
|---|---:|---:|
| Kurallı puan (seçtiği deneylerin değeri) | 3,58 | 2,75 |
| İşe yarayan düzeltmeyi deneyen koşu | 17 / 36 | 1 / 36 |

- **Fark 0,83, %95 aralığı 0,36-1,28.** Aralığın altı 0'ın üstünde: ajan sonuçları kullanıyor. Üstü
  0,7'yi geçtiği için "zayıf" kararı verilemiyor.
- **İki turda karar verildi.** İlk 18 koşuda aralık 0,00-1,17 idi; önceden yazılan kural gereği seed
  eklendi. Sonuca bakıp eklemek aralığı biraz iyimser yapar, ama ikinci tur tek başına da aynı
  sonucu veriyor (1,06; 0,33-1,72).
- **UCB'nin farkı daha büyük:** aynı sınavda 1,53 (seed 101-130).
- Düzeltme satırı önceden ölçüt olarak yazılmamıştı; ek gözlemdir.

Aynı seed'lerde basit yöntemlerin puanı: UCB 4,08, `ucb-hafiza` 4,06, adımlı 3,67. Ajanın kendi
yazdığı bulgularla puanı 3,08.

**Ajan neden geride?** İlk turdaki 18 koşunun kayıtları okundu: düzeltme denemesini sona bırakıp
bütçesiz kalıyor, yapılmış deneyi yeniden seçiyor, birlikte kullanılamayan bozulmaları istiyor. Bir
koşu bu yüzden hiç deney yapamadan bitti.

## Hafıza ile UCB'yi birleştirmek

`ucb-hafiza`, UCB'nin yalnızca ilk turunu hafızaya göre sıralar. Yapay zekâ kullanmaz. Yöntem 101-130
seed'lerinde seçildi, ölçüt yazıldıktan sonra 201-230 ile sınandı (üç proje, hücre başına 90 koşu,
hafızada üç başka sistem). Fark, aynı koşudaki UCB'ye göredir; aralık %95.

| Yöntem | 5 deney | 15 deney | 15 deneyde düzeltme bulan |
|---|---:|---:|---:|
| **`ucb-hafiza`** | **1,61** (+0,59 ±0,16) | **3,87** (+0,11 ±0,11) | %66 |
| UCB | 1,02 | 3,76 | %79 |
| Adımlı | 0,91 (-0,11 ±0,23) | 3,26 (-0,50 ±0,19) | %90 |
| Adımlı, hafızalı | 0,89 (-0,13 ±0,22) | 3,31 (-0,44 ±0,22) | %78 |

- **Ölçüt karşılandı:** Az denemede belirgin kazanç var, bol denemede kayıp yok.
- **Her şeyi iyileştirmiyor:** İşe yarayan düzeltme bulan koşular UCB'den az. En çok düzeltmeyi
  adımlı yöntem buluyor.
- **Hafızanın adımlı yöntemdeki kazancı kayboldu.** Diğerlerine benzemeyen Proje C hafızaya
  girince sıra bozuldu. UCB yalnızca ilk turda hafızaya baktığı için bundan daha az etkileniyor.
- Denenen iki daha karmaşık birleşim (hafızayı sahte gözlem saymak, kayıp görünce hemen düzeltme
  aramak) bunu geçemedi ve koda alınmadı.

### Yinelenince kazanç kayboldu

`okundugu_gibi` bozulması eklendikten sonra aynı ölçüt yeni seed'lerle (301-330, 90 koşu)
yinelendi:

| | 5 deney | 15 deney |
|---|---:|---:|
| UCB | 1,40 | 3,76 |
| `ucb-hafiza` | 1,30 (-0,10 ±0,21) | 3,61 (-0,14 ±0,11) |

Neden: hafıza ortalama kayba göre sıralıyor ve kaybı %60'ı bulan Proje C ortalamaya hâkim. Proje
A'nın en büyük açığı `ascii`, yeni bozulma araya girince 5. sıradan 6. sıraya düştü; 5 deneylik
bütçe ona yetişmiyor (Proje A'nın puanı 1,87'den 0,73'e indi). Yani önceki kazanç sağlam değildi.
Dört projeye bakarak sıralama kuralını ayarlamak ezberlemek olurdu; önce daha çok ve daha çeşitli
proje gerekiyor.

## Listeli ajan

Kod kısa listeyi çıkarır, dil modeli seçer ([yontem.md](yontem.md)). `gemma4:e4b`, üç proje, her
hücre 36 koşu. Farklar aynı seed'deki yönteme göre; köşeli ayraç %95 aralık.

| | 5 deney (61-72) | 15 deney (61-72) | 15 deney, ikinci sınav (81-92) |
|---|---:|---:|---:|
| **Listeli ajan** | 0,83 | **4,22** | **4,00** |
| UCB | 1,17 | 3,78 | 3,78 |
| `ucb-hafiza` | 1,31 | 3,72 | 3,72 |
| Listeden rastgele | 0,81 | 3,25 | 3,14 |
| Fark: UCB | -0,33 [-0,64; 0,00] | +0,44 [0,14; 0,75] | +0,22 [-0,06; 0,50] |
| Fark: `ucb-hafiza` | -0,47 [-0,72; -0,22] | +0,50 [0,25; 0,75] | +0,28 [0,03; 0,53] |
| Fark: listeden rastgele | +0,03 [-0,31; 0,36] | +0,97 [0,58; 1,36] | +0,86 [0,56; 1,17] |
| İşe yarayan düzeltme bulan | 5 / 36 | 23 / 36 | 20 / 36 |

- **İki karar kuralı da karşılanmadı:** İlki 5 deneydeki kayıp, ikincisi UCB farkının 0'ı içermesi
  yüzünden. Önerilen seçici UCB olarak kalıyor.
- **Dil modeli listeye değer katıyor:** 15 deneyde rastgele seçimi iki sınavda da açıkça geçti.
- **5 deneyde değer katmıyor.** Bir düzeltme denemesi yaklaşık üç deneylik arama harcıyor; ajan az
  bütçeyi buna ayırabiliyor.
- Aynı seed'lerde (61-66) eski ajanı 15 deneyde +1,06 [0,39; 1,78] geçti ve modelin süresi 1046
  saniyeden 368 saniyeye indi (eski ajan 18, listeli ajan 36 koşu ortalaması). Geçersiz cevap olmadı.

## Eski ajan üç sistemli hafızayla

Seed 61-66, hücre başına 18 koşu, ajanın kendi yazdığı bulgular:

| | 5 deney | 15 deney |
|---|---:|---:|
| Hafızasız | 1,39 | 3,00 |
| Hafızalı | 1,17 | 2,94 |
| Fark | -0,22 [-0,72; 0,33] | -0,06 [-0,44; 0,28] |

Ölçüt karşılanmadı: iki bütçede de ortalama yükselmedi. Hafıza varsayılan olmaktan çıkarıldı.
Aralıklar geniş; bu, hafızanın zararlı olduğunu da göstermez.

## Yedi projeyle yeniden

Üç yeni proje bağlandı (toplam yedi, altı farklı alan). Gözlem birimi projedir; kurallar koşudan
önce [yontem.md](yontem.md) içinde yazıldı. Sayılar, projelerin ortalamasının ortalaması.

| | 5 deney | 15 deney |
|---|---:|---:|
| UCB (30 seed) | 1,32 | 3,44 |
| **`ucb-hafiza`** (30 seed) | **1,90** | 3,50 |
| Ajan, hafızalı (8 seed) | – | 3,64 |

| Karşılaştırma | Bütçe | Ortalama fark | Önde / geride / eşit | p |
|---|---:|---:|---:|---:|
| `ucb-hafiza` - UCB | 5 | **+0,58** | 7 / 0 / 0 | **0,016** |
| `ucb-hafiza` - UCB | 15 | +0,05 | 2 / 2 / 3 | 0,875 |
| Ajan - UCB (aynı seed'ler) | 15 | +0,27 | 5 / 1 / 1 | 0,125 |

- **Hafıza kuralı karşılandı.** Üç projeyle ve bir uç örnekle güvenilmez olan hafıza, altı başka
  projeden beslenince her projede yardım etti. Eksik olan çeşitlilikti.
- **Neden:** `ascii` yazım yedi projenin beşinde %10'dan çok kayıp veriyor. Hafıza bunu artık öne
  alıyor; tek bir uç proje sırayı bozamıyor.
- **Dil modeli kuralı karşılanmadı.** Yön yine artı, ama yedi projeyle p 0,05'in altına inmedi.
- **Tavan etkisi:** Bir projede bütün yöntemler 15 deneyde aynı puanı alıyor, bir başkasında puan
  üst sınır olan 6'ya dayanıyor. Bu projeler yöntemleri ayırt etmeye az yardım ediyor.
- Hepsinde kelime araması ölçüldü. Anlamsal aramada başka bir açık öne çıkabilir (büyük harf gibi).

### Aynı sorular, iki arama: açıklar farklı

Altı projenin kendi modelli araması, kelime aramasıyla aynı sorularda ölçüldü (5 seed; düzeltme
sütunu net etki, düzgün yazımda kazanılan ve bozulan sorular dahil):

| | Kelime: `ascii` | Modelli: `ascii` | Modelli: büyük harf | Küçük harfe çevirmenin net etkisi |
|---|---:|---:|---:|---:|
| A: yalnızca anlamsal (MiniLM) | %16,7 | %40,9 | **%95,5** | %+105 |
| B: hibrit (MiniLM + BM25) | %22,2 | %11,1 | %11,1 | %+11 |
| C: hibrit (bge-m3 + BM25) | %19,3 | **%12,1** | %2,6 | ölçülmedi (kayıp eşiğin altında) |
| D: hibrit (bge-m3 + BM25) | %16,0 | **%11,5** | %3,9 | ölçülmedi (kayıp eşiğin altında) |
| E: hibrit (qwen3-embedding 0.6b + sözcük örtüşmesi) | %15,2 (bizim BM25) | **%0** | %0 | ölçülmedi (kayıp yok) |
| F: anlamsal (bge-m3) + yeniden sıralayıcı | %30,6 | %7,1 | %9,5 | %+5 |

- **Bu tablo tek başına büyük harfin nedenini göstermez:** sistemler hem model hem veri bakımından
  farklı. Neden ayrı bir deneyle arandı ("Büyük harf kaybı nereden geliyor?").
- **Türkçe harflerin eksikliği altı sistemin dördünde %10'un üstünde kayıp veriyor.** Yazım
  düzeltme bu dördünde artı net etki verdi (%+18, %+6, %+10, %+12).
- **Altı sistemin beşinde** modelli aramanın `ascii` kaybı aynı sorulardaki kelime aramasından küçük;
  yalnızca anlamsal olan A'da büyük.
- **E sisteminde açık başka yerde:** Türkçe harf eksikliği ve büyük harf hiç kayıp vermedi; en büyük
  kayıp komşu tuş hatasında (%11,5), ardından eksik harf ve yer değiştiren harfte (ikisi de %9,1).
  Yazım düzeltmenin net etkisi sırayla %+12, %+9 ve %+9. Projenin kodu soruyu ve adları Türkçe
  harfsiz hale getirip karşılaştırıyor; dayanıklılığın olası nedeni bu, ayrıca sınanmadı.
- Küçük harfe çevirmek, ilk projede düzgün yazılmış soruları da iyileştiriyor; net etki bu yüzden
  %100'ü aşıyor.
- E'nin ayrı bir kelime araması yok; aynı sorularda bizim sade BM25 ölçüldü.

### Aynı sınav, modelli aramalarda: iki kural da karşılanmadı

Altı sistemin 120 yarış işinin hepsi tamamlandı (seçiciler 30, ajan 8 seed). Kurallar koşudan önce
[yontem.md](yontem.md) içinde yazıldı.

| | 5 deney | 15 deney |
|---|---:|---:|
| UCB | 0,82 | 2,11 |
| `ucb-hafiza` | 1,48 | 2,24 |
| Ajan, hafızalı (8 seed) | – | 2,35 |

| Karşılaştırma | Bütçe | Ortalama fark | Önde / geride / eşit | p |
|---|---:|---:|---:|---:|
| `ucb-hafiza` - UCB | 5 | +0,67 | 4 / 1 / 1 | 0,125 |
| `ucb-hafiza` - UCB | 15 | +0,13 | 3 / 0 / 3 | 0,250 |
| Ajan - UCB (aynı seed'ler) | 15 | +0,23 | 5 / 1 / 0 | 0,125 |

- **Modelli aramada hafızanın faydası kanıtlanmadı.** Ortalama fark kelime aramasındakine yakın, ama
  altı sistemin altısında önde değil. Bu, hafızanın yararsız olduğunu da göstermez.
- **Taban etkisi:** İki sistemde 5 deneyde doğrulanacak hata neredeyse çıkmıyor (UCB 0,00 ve 0,07).
  Yöntemler orada ayrışamıyor. Kural sonuca bakılıp değiştirilmedi, bu sistemler çıkarılmadı.
- **Dil modelinin üstünlüğü yine kanıtlanmadı.** İki sınavda da yön artı, p 0,125.

## Büyük harf kaybı nereden geliyor?

Aynı sekiz veri setinde, kendi arama kodumuzla, her seferinde tek parça değiştirildi. Kurallar
koşudan önce [yontem.md](yontem.md) içinde yazıldı. Hücreler: düzgün yazımda bulunan soruların
büyük harfle kaybolan oranı, sekiz setin ortalaması.

| Model | Yalnızca anlamsal | Kelime araması eklenince (hibrit) |
|---|---:|---:|
| MiniLM | **%71,6** | %39,0 |
| bge-m3 | %7,3 | %2,3 |

| Soru | Ortalama fark | Sekiz setin kaçında artı? | p |
|---|---:|---:|---:|
| 1. Kelime araması koruyor mu? | +18,8 puan | 8 | 0,008 |
| 2. Model fark ediyor mu? | +64,4 puan | 8 | 0,008 |

- **İki etken de geçerli (Holm düzeltmesiyle), ama asıl belirleyici model.** MiniLM kullanan bir
  sistemde kelime araması eklemek kaybı azaltıyor, bitirmiyor.
- **Kelime aramasının payı ortalamadır.** bge-m3'te üç sette kayıp zaten sıfırdı; orada
  eklenecek bir koruma yok.
- **Sınır:** iki model sınandı; sonuç "bütün küçük modeller" için genellenemez. Kelime aramamız
  Türkçe küçültme yapıyor; yapmayan bir kelime araması aynı korumayı vermeyebilir.
- İlk koşudaki son iş süre sınırına takıldı, sonuca bakılmadan bütün deney yinelendi.

## Türkçe harfleri silmek mi, geri getirmek mi?

Kendi BM25'imiz, dört projenin `kesif` soruları (195 soru; projeler eşit ağırlıkta). Hücreler:
doğru parçanın ilk 5'te olma oranı. "Silmek" sorguyu ve belgeleri ASCII yapar; "geri getirmek"
yalnızca sorgudaki kelimeyi belgelerdeki yazımına çevirir.

| Kelimeler | Yöntem | Düzgün | Yarısı ASCII | Tamamı ASCII |
|---|---|---:|---:|---:|
| Tam kelime | hiçbiri | %74,9 | %67,8 | %62,3 |
| Tam kelime | silmek | %74,9 | %74,9 | %74,9 |
| Tam kelime | geri getirmek | %74,9 | %74,9 | %74,9 |
| İlk 5 harf | hiçbiri | %86,3 | %80,1 | %75,8 |
| İlk 5 harf | silmek | **%86,8** | **%86,8** | **%86,8** |
| İlk 5 harf | geri getirmek | %86,3 | %83,9 | %82,3 |

- **Kelime aramasında silmek hiçbir projede geride kalmadı.** Arslan (2016) kök bulan aramada geri
  getirmeyi daha iyi bulmuştu. Bizde gerçek bir kök bulucu yok, ilk 5 harf ona yalnızca benziyor;
  iki sonuç çelişmiyor ama onunki burada tekrarlanmadı.
- **Anlamsal aramada silmek zararlı:** Yukarıdaki `e5-small` ölçümünde düzgün sorular bozuldu.
- **Dış projede silmek seçenek değil:** Belgelerin dizinine dokunamadığımız için orada geri
  getirmek (`yazim_duzeltme`) kullanılır.

## Okunduğu gibi yazma

Yeni bozulma `okundugu_gibi` (değer → deer, dikkat → dikat, program → purogram), 5 seed ortalaması:

| Sistem | Kayıp | `yazim_duzeltme` net etkisi |
|---|---:|---:|
| Proje C | %22,2 | %+20 |
| İlk yardım asistanı | %10,9 | %-2 |
| Proje B | %6,4 | %+6 |
| Proje A | %2,8 | ölçülmedi |

Soruların %37-50'sinde uyan bir kelime var; kayıplar bütün sorulara oranlandı. Yukarıdaki yarışlar
bu bozulma eklenmeden önce yapıldı, yeni koşularla doğrudan karşılaştırılamaz.

## Bu sonuçların sınırları

- Koşu sayısı az; yöntemler arasındaki küçük farklar kesin değildir.
- Aday uzayı küçük (yarışlarda 10 bozulma, 4 düzeltme). Sırayla denemek bu yüzden güçlü; ajanın üstünlüğü
  varsa daha büyük bir uzayda ortaya çıkabilir. Bu henüz sınanmadı.
- Puan, "bu düzeltme zarar veriyor" gibi doğru ama olumsuz bulguları ödüllendirmiyor.
- Vikipedi'de seed 14 ve 15 yalnızca basit yöntemlerde çalıştırıldı ve tabloya alınmadı.

## Yeniden üretmek

```bash
uv sync --extra anlamsal
uv run rag-dedektifi corpus
uv run rag-dedektifi wiki
uv run rag-dedektifi baseline --seed 11 --repeats 5
uv run rag-dedektifi agent --llm gemma4:e4b --think --seed 11
```

Vikipedi için komutlara `--dataset data/turkce-rag-eval` eklenir. Ajan koşuları GitHub Actions'ta,
ekran kartı olmadan yapıldı; dil modeli başka donanımda farklı kararlar verebilir.
