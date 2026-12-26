# Benzer çalışmalar (25 Aralık 2026 taraması)

Tarama web, arXiv ve GitHub aramalarıyla yapıldı; sistematik derleme değildir. "Rastlamadık",
"yoktur" anlamına gelmez.

| Çalışma | Ne yapıyor? | Bizden farkı |
|---|---|---|
| [Agentic AutoRAG](https://arxiv.org/abs/2610.08452) (2026) | LLM ajanı RAG ayarlarını deneyerek seçer; hatayı arama ya da üretim diye ayırır | Kendi bileşenlerinden sistem kurar; hazır sistemi ve yazım hatasını sınamaz |
| [autoretrieval](https://github.com/daly2211/autoretrieval) | Ajan arama kodunu değiştirir, puanı artıran değişikliği tutar | Hata türü aramaz; ayrı test bölümünden söz etmez |
| [RAGProbe](https://arxiv.org/abs/2409.19019) (2024) | Belgelerden soru üretip açık kaynak RAG'leri kırar | Sabit senaryolar; ajan ve düzeltme yok |
| [RARE](https://arxiv.org/abs/2506.00789) (2025) | Soru ve belge bozulmalarına dayanıklılık ölçütü | Ölçüm seti; neden araştırmaz |
| [Sorgu düzeyinde dayanıklılık](https://arxiv.org/abs/2507.06956) (2025) | Yazım hatasının arama ve üretime etkisi | Sabit deney düzeni |
| [Giskard](https://github.com/Giskard-AI/giskard-oss) | Ajan ve RAG uygulamalarını tarayan açık kaynak araç | Genel amaçlı |
| [turkish-rag-benchmark](https://github.com/meryemsakin/turkish-rag-benchmark) | Türkçe bozulma türleri olan ölçüm seti | Gerçek sonuç yayımlanmamış; ajan yok |

**Konumumuz:** hazır bir Türkçe RAG'in gerçek aramasına dışarıdan bağlanan, yazım bozulmalarını
kontrollü deneylerle ayıran, sorgu tarafında düzeltme sınayan ve bulgusunu bağımsız doğrulayan
ajan. Bu birleşimin tamamına rastlamadık.

## Kaç proje, nasıl projeler?

- **Karşılaştırmanın birimi veri setidir.** Demšar (2006), örneklem büyüklüğünün kullanılan veri
  seti sayısı olduğunu, aynı sette yinelenen koşuların bağımsız kanıt eklemediğini anlatır
  ([makale](https://www.jmlr.org/papers/volume7/demsar06a/demsar06a.pdf)). `compare` komutu buna
  dayanır.
- **Tek alandaki başarı genellenmez.** BEIR on aramayı 18 veri setinde ölçtü; bir alandaki başarının
  başka alanlar için iyi bir gösterge olmadığını buldu ([makale](https://arxiv.org/abs/2104.08663)).
- **Üretilmiş sorular mutlak puanı şişirebilir,** ama sistemleri birbiriyle karşılaştırmayı daha az
  bozar; yine de insan denetimi önerilir ([makale](https://arxiv.org/abs/2506.10301)). Etiketi olmayan
  projelere soru taslağı yazarken bunu uygulayacağız.
- **Yayımlanan sonuçla karşılaştırırken belgelerin sürümüne bakılmalı.** Bir projede fark sandığımız
  şey, raporun eski belgelerle alınmış olmasıydı; aynı sürümde sonuç birebir çıktı.
- **Çeviri veri setleri yedek seçenek.** Türkçe BEIR setleri makine çevirisidir ve hazır bir RAG
  projesinin aramasını içermez; ancak kendi aramalarımızı sınamaya yarar.

## Tasarımımıza etkileri

- **Basit yöntemi mutlaka karşılaştır.** Sabit seçenek uzayında klasik yöntemlerin LLM ajanlarını
  geçtiği birden çok çalışmada görüldü
  ([1](https://www.arxiv.org/pdf/2509.21403), [2](https://arxiv.org/abs/2603.24647),
  [3](https://arxiv.org/abs/2607.20468)). Bizim UCB sonucumuz bununla uyumlu.
- **Ajan sonuçlara gerçekten bakıyor mu?** İlk çalışmada geri bildirim karıştırılınca ajanın
  başarısı değişmedi. Aynı fikirle kendi ajanımızı sınadık: onunki değişti, sonuçları kullanıyor.
- **Hafıza zarar verebilir.** Yanlış yönlendiren hafıza literatürde tanımlı bir sorun
  ([1](https://arxiv.org/abs/2604.27003), [2](https://arxiv.org/abs/2608.12522)); hedefin kendi
  kaydını dışarıda bırakma yöntemi orada da kullanılıyor.
- **Türkçe harfleri geri getirmek silmekten iyi olabilir.** Arslan (2016) bunu klasik Türkçe
  aramada, kök bulucuyla gösterdi
  ([makale](https://www.sciencedirect.com/science/article/abs/pii/S0306457315001053)). Sınadık:
  bizim kök bulucusuz kelime aramamızda silmek en az onun kadar iyi, anlamsal aramada ise zararlı.
- **Gerçek kullanıcı hataları.** Hepsiburada'nın çalışmasındaki
  ([2024](https://aclanthology.org/2024.ecnlp-1.7.pdf)) hata türlerinden okunduğu gibi yazma ve
  çift ünsüzle başlayan yabancı sözcükler eklendi (`okundugu_gibi`). Araya ünlü ekleme kuralı
  Ekiyor'un (2009) örneklerine dayanır
  ([makale](https://tdkbelleten.gov.tr/tam-metin-pdf/838/tur)). Marka yazımı eksik. İlaç adları
  içeren bir proje bağlandığı için artık sınanabilir.
