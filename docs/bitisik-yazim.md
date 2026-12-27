# Bitişik yazılan kelimeyi ayırma

**Neden?** Araç, "hangişehirde" gibi bitişik yazımın soru kaybettirdiğini buluyor ama onaran bir düzeltme
önermiyordu; yazım düzeltme bu hatayı hazırlık projesinde hiç onarmadı. Hata gerçek: sözlük dışı kelime içeren
2.000 Türkçe tweet cümlesinde, sözlük dışı kelimelerin %7,68'i ayrı yazılması gerekirken bitişik yazılmış
([Köksal ve ark. 2020](https://aclanthology.org/2020.findings-emnlp.374.pdf)). Bu oran tweetler içindir;
arama sorgularındaki sıklığı bilmiyoruz.

**Yöntem** (`WordSplitter`, `fixes.py`): belgelerde geçmeyen kelimeyi, iki yarısı da belgelerde geçiyorsa ayırır.
"mi", "hangi" gibi kısa soru kelimeleri belgelerde geçmese de tanınır. Belgelerde geçen kelimeye dokunmaz.
Ek paket ya da sözlük istemez.

## Kural, ölçümden önce (27 Aralık 2026)

Yöntem hiçbir projede denenmeden yazıldı. Yedi eski projenin kelime aramasında, `kesif` sorularıyla, beş yeni
seed ile bir kez ölçülür (`betikler/bitisik_deneyi.py`). Araca ancak üçü de sağlanırsa eklenir:

1. **Onarıyor:** proje başına net onarım (düzelen eksi yeni kaybedilen) sıfırdan büyük; kesin Wilcoxon, iki yönlü,
   p < 0,05.
2. **Bozmuyor:** düzgün yazılmış soruların en çok %2'si kaybediliyor (bütün projeler toplamı).
3. **Düzgün yazımda ekside değil:** kazanılan soru, kaybedilenden az değil.

Sonuç ne çıkarsa çıksın yazılır.
