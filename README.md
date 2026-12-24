# RAG Dedektifi

Türkçe arama sistemlerinin hangi sorularda başarısız olduğunu araştıran bir ajan (geliştiriliyor).

Kullanıcılar "Kanama nasıl durdurulur?" yerine "kanamayı durduramıyom" yazabilir. RAG Dedektifi,
aynı anlama gelen böyle yazımlarda doğru bilgiyi kaçıran sistemi bulmayı, nedenini deneylerle
araştırmayı ve önerilen düzeltmenin gerçekten işe yarayıp yaramadığını ölçmeyi hedefler.

## Durum

| Adım | İçerik | Durum |
|---|---|---|
| 0 | Veri seti ve hata tanımı | Model kontrol etti, insan onayı bekleniyor |
| 1 | BM25, metrikler, testler | Tamam |
| 2 | Türkçe varyasyon üretici | Tamam |
| 3 | Anlamsal ve hibrit arama | Bir modelle ölçüldü, ikincisi (`e5-small`) bekliyor |
| 4 | Ajan | Sırada |
| 5 | Rastgele, sabit sıralı ve UCB yöntemleriyle karşılaştırma | |
| 6 | Panel ve sonuçlar | |

Henüz bir ajan ya da yayımlanmış ölçüm sonucu yok.

## Çalıştırma

[uv](https://docs.astral.sh/uv/) ve git gerekir.

```bash
uv sync
uv run rag-dedektifi corpus     # belgeleri indirir, 277 parçaya böler
uv run rag-dedektifi validate   # veri setini doğrular
uv run rag-dedektifi review     # results/onay-listesi.md dosyasını yazar
uv run rag-dedektifi evaluate   # BM25 sonuçlarını ölçer ve results/ içine yazar
uv run rag-dedektifi stress     # aynı aramayı bozuk yazımlarla dener
uv run pytest
```

Anlamsal ve hibrit arama ek paket ister; model ilk çalıştırmada indirilir (yaklaşık 0,5 GB):

```bash
uv sync --extra anlamsal
uv run rag-dedektifi evaluate --engine anlamsal
uv run rag-dedektifi stress --engine hibrit --model minilm
```

## Veri

Sorular bu proje için yazıldı. Belgeler
[Afet Anı Çevrimdışı İlk Yardım Asistanı](https://github.com/dildasoftware/afet-ani-cevrimdisi-ilk-yardim)
deposundan sabit bir commit ile indirilir ve burada yeniden dağıtılmaz. Metinler Sağlık Bakanlığı,
AFAD, İçişleri Bakanlığı ve İPKB/İSMEP kaynaklarına dayanır.

**Bu proje aramayı ölçer, tıbbi doğruluğu değil. İlk yardım rehberi olarak kullanmayın.
Acil durumda 112'yi arayın.**

Hata tanımı ve ölçüm kuralları: [docs/yontem.md](docs/yontem.md)

## Lisans

Kod ve sorular [MIT](LICENSE). Kaynak belgeler bu lisansın kapsamında değildir.
