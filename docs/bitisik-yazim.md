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

## Sonuç: üç koşul da sağlandı, araca eklendi

Kural `0b70d34` ile GitHub'a gönderildi, ardından bir kez ölçüldü. Sayılar beş denemenin ortalaması:

| Proje | Bulunan soru | Bitişik yazımda kayıp | `bitisik_ayirma` geri getirdi | `yazim_duzeltme` geri getirdi |
|---|---:|---:|---:|---:|
| bogazici-regulation-assistant | 25 | 2,0 | 1,4 | 0 |
| consultqa | 109 | 6,0 | 5,2 | 0 |
| ilk-yardim | 33 | 4,8 | 1,2 | 0 |
| telcoai-enterprise-agent | 54 | 1,0 | 0,8 | 0 |
| turkish-rag-eval | 36 | 2,2 | 1,8 | 0 |
| turkish-regulation-rag | 36 | 5,6 | 5,4 | 0 |
| yerel-rag-asistani | 81 | 25,4 | 21,4 | 0,2 |
| **Toplam** | **374** | **47,0** | **37,2** | **0,2** |

Net onarım ortalama 8,8 puan, p = 0,016. Düzgün yazılmış 374 sorunun hiçbiri bozulmadı.

- **Günlük dille yazılmış sorularda daha zayıf.** Hazırlık projesinde, araca eklendikten sonra denendi (karar
  dışı): 6 kaybın 4,4'ü geri geldi, ama bozuk yazımda 1,4 yeni kayıp ve düzgün yazımda 1 bozulan, 4 kazanılan
  soru var. Bu yüzden rapor her projede ayrıca ölçer.
- **Sınırlar:** yalnızca kelime araması ve `kesif` soruları. Bitişik yazım yapay olarak üretildi. "arabamı" gibi
  belgelerde geçmeyen doğru bir kelime "araba mı" diye ayrılabilir. Tersini, yani "her hangi" gibi yanlış
  ayrılmış kelimeyi araç denemiyor ve onarmıyor.
- **Araca etkisi:** yalnızca bitişik yazım açığı bulununca sınanır. Araştırma adımları değişmedi.
