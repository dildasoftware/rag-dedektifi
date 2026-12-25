# Ara sonuçlar (25 Aralık 2026)

Bütün ölçümler `kesif` bölümünde yapıldı. `test` bölümüyle son ölçüm henüz yapılmadı.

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

## Bu sonuçların sınırları

- Koşu sayısı az; yöntemler arasındaki küçük farklar kesin değildir.
- Aday uzayı küçük (10 bozulma, 4 düzeltme). Sırayla denemek bu yüzden güçlü; ajanın üstünlüğü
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
