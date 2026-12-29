# Yeni hatalar ve düzeltmeler

**Neden?** Araç 11 yazım bozulmasını deniyor, ama kullanıcılar başka hatalar da yapıyor. Var olan düzeltmeler şunları
onaramıyor: "yanııık", "her kes", "kza" ve iki harfi birden yanlış kelimeler.

| Hata | Nasıl üretilir? | Denenen düzeltme |
|---|---|---|
| `uzayan_harf` | Bir kelimede bir ünlü 3-5 kez yazılır | Üç ve daha çok yinelenen ünlü kısaltılır; Roma rakamına ve belgelerdeki kelimeye dokunulmaz |
| `ayri_yazma` | Bir kelimenin ortasına boşluk girer | Birleşiği belgelerde geçiyor ve parçalardan en az biri geçmiyorsa birleştirilir |
| `kisa_kelime` | 3-4 harfli bir kelimede bir harf silinir ya da iki harf yer değiştirir | Üç harfli kelime, yalnızca tek aday varsa düzeltilir |
| `iki_harf` | En az 6 harfli bir kelimede bu harf hatasından iki tane yapılır | İki adım uzakta tek aday varsa ona çevrilir |

Ölçüm: `betikler/yeni_hatalar.py`. Araç (`src/`), ölçüm bitene kadar değişmedi.

## Kural, ölçümden önce (28 Aralık 2026)

Yöntemler yalnızca uydurma cümlelerde denendi. Dokuz projenin kelime aramasında, seed 3001-3005 ile bir kez ölçülür: yedi
eski proje (`kesif` soruları) ve 3. sınavın bitmiş iki kelime araması (no 79 ve 95). Yedek projelere dokunulmaz.

Her düzeltme, aracın bugünkü `yazim_duzeltme` adımıyla **karşılaştırılır**: ona eklenince ne kazandırıyor? Araca ancak üçü de
sağlanırsa eklenir:

1. **Onarıyor:** proje başına net onarım (düzelen eksi yeni kaybedilen) sıfırdan büyük; kesin Wilcoxon, iki yönlü,
   p < 0,0125. Dört düzeltme birden sınandığı için 0,05 dörde bölündü.
2. **Bozmuyor:** düzgün yazılmış soruların en çok %2'si kaybediliyor (bütün projeler toplamı).
3. **Düzgün yazımda ekside değil:** kazanılan soru, kaybedilenden az değil.

**Birkaç hata bir arada:** aynı soruda harf eksikliği, gündelik yazım, noktalamasızlık, küçük harf ve Türkçe harfsiz yazım.
Yeni bir düzeltmesi yok. Dokuz projenin en az yedisinde kaybı, bu beşinin tek başına en kötüsünden en az 5 puan büyükse
araca ayrı bir deneme olarak eklenir; değilse tekli denemeler yeterlidir.

Sonuç ne çıkarsa çıksın yazılır.

## Sonuç: dört düzeltme de eklendi, birleşik deneme eklenmedi

Kural `c0c20a1` ile GitHub'a gönderildi, ardından bir kez ölçüldü. Kayıplar, yazım düzeltme zaten uygulanmışken kalanlar;
beş denemenin ortalaması, dokuz projenin toplamı (düzgün yazımda bulunan 622 soru):

| Hata | Kalan kayıp | Geri gelen | Yeni kayıp | Net onarım, proje ortalaması | p |
|---|---:|---:|---:|---:|---:|
| `uzayan_harf` | 92,4 | 83,0 | 1,0 | +11,7 puan | 0,0039 |
| `ayri_yazma` | 94,0 | 64,2 | 0 | +9,0 puan | 0,0039 |
| `iki_harf` | 92,0 | 37,8 | 2,0 | +5,2 puan | 0,0039 |
| `kisa_kelime` | 50,8 | 13,2 | 0 | +2,4 puan | 0,0039 |

Dördünde de dokuz projenin dokuzunda net onarım artı. Düzgün yazılmış 987 soruda, bugünkü yazım düzeltmeye göre toplam 2
kazanılan ve 1 bozulan soru var; ikisi de `iki_harf` düzeltmesinden.

**Birkaç hata bir arada:** 9 projenin 6'sında kayıp en az 5 puan daha büyüktü; kural 7 istiyordu. Eklenmedi.

**Sınırlar**

- **Uzatılan harfin başarısı şişkin sayılmalı:** hatayı üreten kural ile onaran kural birbirinin tersi.
- **Ortalamayı bir proje yükseltiyor:** `yerel-rag-asistani`. `kisa_kelime` düzeltmesi öteki projelerin çoğunda çok az
  soru kurtarıyor.
- **`iki_harf` her projede yetmiyor:** no 79 ve 95'in raporunda araç bu düzeltmeye "işe yaramayanlar" altında yer verdi,
  çünkü net etkisi %5'in altında kaldı.
- "bir çok" gibi iki yarısı da kelime olan yazım birleştirilmez; "ynk" gibi birden çok adayı olan kelimeye dokunulmaz.
- Hatalar yapay üretildi. Gerçek sorgulardaki sıklıklarını bilmiyoruz. Yalnızca kelime araması ölçüldü.

**Araca etkisi:** `inspect` bu dört yazımı, asıl inceleme bittikten sonra ayrı bir aşamada dener. 3. sınavdan geçen sürümle
(`af885a1`) yeni sürüm üç projede yan yana çalıştırıldı; eski bulguların hepsi aynı değerle duruyor. Arama sayısı bu
projelerde %26-46 arttı.

## Harf ikilenmesi: kural, ölçümden önce (30 Aralık 2026)

**Neden?** Hızlı yazarken bir harf iki kez basılır: "yannık", "kittap". Araçta yalnızca üç ve daha çok yinelenen ünlü
(`uzayan_harf`) var. Fikir, Ebruli projesinin yazım hatası listesinden geldi; kodundan bir şey alınmadı (kodu lisanssız).

| Hata | Nasıl üretilir? | Denenen düzeltme |
|---|---|---|
| `harf_ikilenme` | En az 4 harfli bir kelimede, ilk harf dışında bir harf bir kez daha yazılır. Yanındaki harf zaten aynıysa o yer seçilmez, böylece üçlü ünlü (`uzayan_harf`) çıkmaz. Başka bir bilinen kelime oluşursa öteki harf hataları gibi yeniden çekilir. | **Yeni düzeltme yok.** Varsayım: bugünkü `yazim_duzeltme` bunu tek harf hatası olarak zaten onarır. |

Ölçüm: `betikler/harf_ikilenme.py`, yukarıdaki dokuz proje, aynı seed'ler (3001-3005), `kesif` soruları. Yedek projelere
dokunulmaz. Araç (`src/`) ölçüm bitene kadar değişmez; bozulma betikte tanımlanır.

Araca **ancak şu sağlanırsa eklenir:**

1. **Kaybettiriyor:** düzeltmesiz aramada, düzgün yazımda bulunan soruların proje başına kaybı ortalama en az %5 (aracın
   raporlama eşiği) ve kesin Wilcoxon, iki yönlü, p < 0,05.

Eklenirse README'de ne yazacağımızı ikinci ölçüm belirler:

2. **Bugünkü düzeltme onarıyor mu:** `yazim_duzeltme`nin proje başına net onarımı (düzelen eksi yeni kaybedilen) sıfırdan
   büyük ve p < 0,05 ise "yazım düzeltme onarıyor" yazılır; değilse "düzeltmesi yok" yazılır ve yeni bir düzeltme ayrıca
   kurallanır.

Sonuç ne çıkarsa çıksın yazılır.

## Sonuç: harf ikilenmesi eklendi, yeni düzeltme gerekmedi

Kural `b6c0cbe` ile GitHub'a gönderildi, ardından bir kez ölçüldü. Beş denemenin ortalaması:

| Proje | Bulunan soru | Kayıp, düzeltmesiz | Yazım düzeltmeyle geri gelen | Yeni kayıp |
|---|---:|---:|---:|---:|
| bogazici-regulation-assistant | 25 | 3,2 | 3,2 | 0 |
| consultqa | 109 | 4,4 | 4,2 | 0,4 |
| ilk-yardim | 33 | 3,0 | 1,4 | 1,4 |
| telcoai-enterprise-agent | 54 | 2,0 | 1,8 | 0 |
| turkish-rag-eval | 36 | 2,2 | 2,2 | 0 |
| turkish-regulation-rag | 36 | 3,2 | 2,6 | 0,6 |
| yerel-rag-asistani | 81 | 33,6 | 31,0 | 1,0 |
| no 79 | 132 | 14,8 | 13,8 | 1,6 |
| no 95 | 116 | 18,4 | 16,2 | 2,0 |

1. **Kaybettiriyor:** proje başına ortalama kayıp %12,6, p = 0,0039. **Eklendi.**
2. **Yazım düzeltme onarıyor:** ortalama net onarım +10,0 puan, p = 0,0078.

**Sınırlar**

- **Ortalamayı bir proje yükseltiyor:** `yerel-rag-asistani` (%41 kayıp). Öteki projelerin çoğunda kayıp %4-16.
- **İlk yardımda net onarım sıfır:** 1,4 soru geri geldi, 1,4 soru yeni kayboldu. Araç o projede bu açığı "doğrulanmadı"
  olarak yazıyor.
- Hata yapay üretildi; gerçek sorgulardaki sıklığını bilmiyoruz. Yalnızca kelime araması ölçüldü.

**Araca etkisi:** bozulma betikteki tanımla aynı (3.300 denemede aynı metin). İlk yardım projesinde eski 24 bulgunun hepsi
aynı değerle duruyor; arama sayısı %12 arttı (2.881 → 3.222).
