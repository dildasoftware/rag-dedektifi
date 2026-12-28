# Yeni hatalar ve düzeltmeler

**Neden?** Araç 11 yazım bozulmasını deniyor, ama kullanıcılar başka hatalar da yapıyor. Var olan düzeltmeler şunları
onaramıyor: "yanııık", "her kes", "kza" ve iki harfi birden yanlış kelimeler.

| Hata | Nasıl üretilir? | Denenen düzeltme |
|---|---|---|
| `uzayan_harf` | Bir kelimede bir ünlü 3-5 kez yazılır | Üç ve daha çok yinelenen ünlü kısaltılır; Roma rakamına ve belgelerdeki kelimeye dokunulmaz |
| `ayri_yazma` | Bir kelimenin ortasına boşluk girer | Birleşiği belgelerde geçiyor ve parçalardan en az biri geçmiyorsa birleştirilir |
| `kisa_kelime` | 3-4 harfli bir kelimede bir harf silinir ya da iki harf yer değiştirir | Üç harfli kelime, yalnızca tek aday varsa düzeltilir |
| `iki_harf` | En az 6 harfli bir kelimede bu harf hatasından iki tane yapılır | İki adım uzakta tek aday varsa ona çevrilir |

Kod: `betikler/yeni_hatalar.py`. Araç (`src/`) bu çalışmada değişmez.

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
