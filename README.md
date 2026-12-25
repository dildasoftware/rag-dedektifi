# RAG Dedektifi

Türkçe arama sistemlerinin hangi sorularda başarısız olduğunu araştıran bir ajan (geliştiriliyor).

Kullanıcılar "Kanama nasıl durdurulur?" yerine "kanamayı durduramıyom" yazabilir. RAG Dedektifi,
aynı anlama gelen böyle yazımlarda doğru bilgiyi kaçıran sistemi bulmayı, nedenini deneylerle
araştırmayı ve önerilen düzeltmenin gerçekten işe yarayıp yaramadığını ölçmeyi hedefler.

## Durum

| Adım | İçerik | Durum |
|---|---|---|
| 0 | Veri seti ve hata tanımı | Tamam |
| 1 | BM25, metrikler, testler | Tamam |
| 2 | Türkçe varyasyon üretici | Tamam |
| 3 | Anlamsal ve hibrit arama | Tamam |
| 4 | Ajan | Tamam |
| 5a | Başka projelerin gerçek aramasına bağlanma | Dört proje bağlandı |
| 5b | Deneyim hafızası | Yazıldı; son ölçümde güvenilir bir kazanç vermedi, isteğe bağlı |
| 5c | Rastgele, sabit sıralı ve UCB yöntemleriyle karşılaştırma | İlk tur yapıldı; `test` bölümüyle son ölçüm bekliyor |
| 5d | Listeli ajan: kod liste çıkarır, dil modeli seçer | 15 deneyde eski ajandan belirgin iyi, UCB ile başa baş |
| 6 | Panel ve sonuçlar | |

## İlk sonuçlar

- `e5-small` anlamsal araması BÜYÜK HARFLE yazılmış soruları kaçırıyor: ilk yardımda 41 sorunun
  10'unu, Vikipedi'de 139 sorunun 70'ini. Küçük harfe çevirmek bu kaybın çoğunu geri getiriyor.
- Yerel dil modeliyle çalışan ajan bu sorunu buluyor, ama **bütün seçenekleri sırayla deneyen basit
  yöntemi henüz geçemiyor**.
- Ajan deney sonuçlarını gerçekten kullanıyor: ona yanlış sonuç gösterilince seçimleri kötüleşiyor.
- **Listeli ajan** (`--shortlist`) 15 deneyde koşu başına 4,2 ve 4,0 bulgu doğruladı; eski ajan 3,0,
  dil modeli kullanmayan UCB 3,8. UCB'ye üstünlüğü ikinci sınavda kesinleşmedi. 5 deneyde ise UCB'nin
  gerisinde kaldı.

Tablolar, sınırlar ve yeniden üretme adımları: [docs/sonuclar.md](docs/sonuclar.md)

## Ajan nasıl çalışır?

Ajan her turda bir hipotez kurar ve onu sınayacak tek bir işlem seçer: bozulmaları birleştirip
dener, kaybedilen soruları inceler, bir düzeltmeyi sınar ya da bulgu yazar. Sınırlı bir arama
bütçesi vardır.

- **Kararı dil modeli verir, sayıları kod hesaplar.** Deneyi yapılmamış bulgu kabul edilmez.
- **Her bulgu bağımsız sınanır.** Kod, bulguyu ajanın görmediği yeni bozulmalarla yeniden ölçer.
- **Test soruları ajana hiç gösterilmez.**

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
uv run rag-dedektifi stress --engine hibrit
```

Ajan için [Ollama](https://ollama.com) ve yüklü bir model gerekir. Raporu `results/` içine yazar:

```bash
uv run rag-dedektifi agent --llm gemma4:e4b --think
uv run rag-dedektifi baseline    # karşılaştırılan basit yöntemler; Ollama gerekmez
```

## Başka bir RAG projesini test etmek

Ajan yalnızca buradaki aramaları değil, hazır bir projenin **gerçek aramasını** da sınayabilir.
Proje kendi ortamında ayrı bir program olarak çalışır; koduna dokunulmaz.

```bash
uv run rag-dedektifi connect projeler/turkish-regulation-rag             # indirir
uv run rag-dedektifi stress --project projeler/turkish-regulation-rag    # sınar
uv run rag-dedektifi agent --llm gemma4:e4b --project projeler/turkish-regulation-rag
```

| Proje | Konu | Bağlanan arama |
|---|---|---|
| [turkish-regulation-rag](https://github.com/SETOsfk/turkish-regulation-rag) (MIT) | KVKK ve bankacılık mevzuatı | `bm25`, `anlamsal`, `son` |
| [bogazici-regulation-assistant](https://github.com/fzorbozan/bogazici-regulation-assistant) (MIT) | Boğaziçi Üniversitesi yönetmelikleri | `bm25` |
| [yerel-rag-asistani](https://github.com/HuseyincanErgin/yerel-rag-asistani) (MIT) | Yazılım ve yapay zekâ notları | `bm25` |
| [İlk Yardım Asistanı](https://github.com/dildasoftware/afet-ani-cevrimdisi-ilk-yardim) | İlk yardım ve afet | `bm25` (kelime araması kısmı) |

**Deneyim hafızası:** `learn` bir projeyi baştan sona ölçer ve yalnızca oranları saklar; soru veya
belge saklamaz. `--memory` verilirse ajan yeni bir projede bu deneyimi ipucu olarak görür:

```bash
uv run rag-dedektifi learn --project projeler/turkish-regulation-rag
uv run rag-dedektifi agent --llm gemma4:e4b --project projeler/ilk-yardim-asistani \
  --memory deneyim --shortlist
```

Yeni proje eklemek için `projeler/` altında üç küçük dosya yeter: `proje.toml`, `veri.py`,
`arama.py`. **Bağlanan projenin kodu bilgisayarınızda çalışır; yalnızca okuyup güvendiğiniz
projeleri bağlayın.** Projelerin kodu ve belgeleri bu depoya kopyalanmaz.

## Veri

**1. İlk yardım (varsayılan):** 277 parça, 62 soru. Sorular bu proje için yazıldı. Belgeler
[Afet Anı Çevrimdışı İlk Yardım Asistanı](https://github.com/dildasoftware/afet-ani-cevrimdisi-ilk-yardim)
deposundan sabit bir commit ile indirilir ve burada yeniden dağıtılmaz. Metinler Sağlık Bakanlığı,
AFAD, İçişleri Bakanlığı ve İPKB/İSMEP kaynaklarına dayanır.

**2. Türkçe Vikipedi:** 296 soru, altı alan. Bulguların başka konularda da geçerli olup olmadığını
sınamak için kullanılır. [mteb/turkish-rag-eval](https://huggingface.co/datasets/mteb/turkish-rag-eval)
setinden sabit bir sürümle indirilir (CC BY-SA 4.0):

```bash
uv run rag-dedektifi wiki
uv run rag-dedektifi evaluate --engine anlamsal --dataset data/turkce-rag-eval
```

**Bu proje aramayı ölçer, tıbbi doğruluğu değil. İlk yardım rehberi olarak kullanmayın.
Acil durumda 112'yi arayın.**

Hata tanımı ve ölçüm kuralları: [docs/yontem.md](docs/yontem.md) ·
Benzer çalışmalar: [docs/literatur.md](docs/literatur.md) ·
Durum ve kararlar: [docs/durum.md](docs/durum.md)

## Lisans

Kod ve sorular [MIT](LICENSE). Kaynak belgeler bu lisansın kapsamında değildir.
