# RAG Dedektifi

Türkçe arama sistemlerinin hangi sorularda başarısız olduğunu araştıran bir ajan (geliştiriliyor).

Kullanıcılar "Kanama nasıl durdurulur?" yerine "kanamayı durduramıyom" yazabilir. RAG Dedektifi,
aynı anlama gelen böyle yazımlarda doğru bilgiyi kaçıran sistemi bulmayı, nedenini deneylerle
araştırmayı ve önerilen düzeltmenin gerçekten işe yarayıp yaramadığını ölçmeyi hedefler.

## Kendi projenizde deneyin

Türkçe belgelerde arama yapan projelerle çalışır. Yapay zekâ modeli, hesap ya da API anahtarı
istemez; [uv](https://docs.astral.sh/uv/) ve git yeter.

**Önce hazır örneği görün.** Kurgusal bir kütüphanenin aramasını inceler, birkaç saniye sürer:

```bash
uv tool install git+https://github.com/dildasoftware/rag-dedektifi
rag-dedektifi demo        # rag-dedektifi-ornek/dedektif/rapor.md dosyasını açın
```

Çıktının özü: Türkçe harfsiz yazım ("yanik" gibi) 27 sorunun 4'ünü kaybettiriyor, yazım düzeltme
dördünü de geri getiriyor:

```text
- ascii: DOĞRULANDI: 27 sorudan ortalama 4.0 kayıp (%14.8, güven aralığı %6–%32)
- ascii (düzeltme: yazim_duzeltme): ... düzeltme işe yarıyor (bozuk yazımda 4.0 düzelen, 0.0 yeni kayıp; ...)
```

Kurulum, araç her değiştiğinde Windows, macOS ve Linux'ta, Python 3.11 ve 3.14 ile baştan sona
denenir.

**Sonra kendi projeniz:**

```bash
cd projem
rag-dedektifi init .      # doldurulacak iki dosyayı açar: dedektif/arama.py ve dedektif/sorular.csv
rag-dedektifi check .     # bağlantıyı düzgün yazılmış sorularla dener
rag-dedektifi inspect .   # inceler, dedektif/rapor.md dosyasını yazar
```

**1. `dedektif/arama.py`** projenizin aramasını çağırır:

```python
from benim_projem import retriever  # kendi modülünüz


def parcalar():
    return {p.id: p.text for p in retriever.chunks}  # aranan bütün parçalar


def ara(soru, limit):
    return [p.id for p in retriever.search(soru, top_k=limit)]  # en iyiden başlayarak
```

**2. `dedektif/sorular.csv`** düzgün yazılmış sorular ve cevabın bulunduğu parçalar. Excel'de de
açılır; en az 20-30 soru önerilir:

```csv
soru,dogru
Yanığa ne yapılır?,yanik-1
"Burkulan bileğe buz mu, sıcak mı konur?",burkulma-2|burkulma-3
```

**Hazır sorunuz yoksa** araç yazmanıza yardım eder; önce yalnızca `arama.py` dosyasını doldurun:

```bash
rag-dedektifi questions .   # belgelerinizden rastgele 100 parça seçer: dedektif/taslak.csv
                            # soruları siz ya da seçtiğiniz bir yapay zekâ yazar
rag-dedektifi questions .   # yazılanları denetler, uygun olanları sorular.csv dosyasına ekler
```

- **Neyi denetler?** Cevap gerçekten o parçada mı, soru belgenin cümlesini kopyalıyor mu, belgeden
  çok mu uzak? Rastgele 10 soruyu sizin okumanız için ayırır.
- **Neden gerekli?** Belgenin cümlesini kopyalayan soruyu arama kolayca bulur; sonuç gerçek
  kullanıcınızınkini yansıtmayabilir. Yöntem [bir hazırlık projesinde](https://github.com/dildasoftware/rag-dedektifi/blob/main/docs/soru-yazma.md)
  sınandı; başka projelerde henüz sınanmadı.
- `taslak.csv` belgelerinizden metin içerir. Belgeleriniz gizliyse dışarıdaki bir servise vermeyin.

Rapor; hangi yazımların soru kaybettirdiğini gerçek örneklerle, hangi düzeltmenin kaç soruyu geri
getirdiğini ve sonucun ne kadar kesin olduğunu yazar.

- **Sorularınız sayfa ya da belge düzeyinde işaretliyse** kimlik olarak onu verin; `parcalar()` o
  zaman `[(kimlik, metin), ...]` döndürebilir: `[(f"{p.dosya}#{p.sayfa}", p.metin) for p in ...]`.
  Aynı kimliğin metinleri birleştirilir, aramada yinelenen kimliğin yalnızca ilki sayılır.
- **Belge ve sorularınız bilgisayarınızda kalır.** Araç hiçbir yere veri göndermez; kendi aramanız bir
  API çağırıyorsa o çağrılar sürer.
- **Aramanız ücretli ya da yavaşsa sınır koyun:** `rag-dedektifi inspect . --max-searches 500`. Bu sayı aşılmaz;
  sınır dolunca o ana kadarki sonuçlar rapora yazılır. Sınırsızken inceleme genelde soru başına 15-45
  arama yapar.
- **Projeniz Python değilse** (Node.js, C#...) aramanızı HTTP ile çağırın:

  ```python
  import json
  from urllib.parse import urlencode
  from urllib.request import urlopen


  def al(yol, **degerler):
      with urlopen(f"http://127.0.0.1:3000/{yol}?{urlencode(degerler)}") as cevap:
          return json.load(cevap)


  def parcalar():
      return {p["id"]: p["text"] for p in al("parcalar")}


  def ara(soru, limit):
      return [p["id"] for p in al("ara", q=soru, limit=limit)]
  ```

- Projenizin paketleri kendi ortamından (`.venv`) kullanılır; bulunamazsa `--python` ile gösterin.
- **Açık çıkmadıysa** rapor, soru sayınızla ne kadar büyük bir kaybın gözden kaçabileceğini yazar.
  %10'luk bir kaybı dışlamak için düzgün yazımda bulunan en az 35 soru gerekir.
- Projenizin koduna dokunulmaz; yalnızca `dedektif/` klasörüne yazılır.
- Denediniz mi? [Nasıl gittiğini yazın](https://github.com/dildasoftware/rag-dedektifi/issues/new?template=geri-bildirim.yml);
  takıldığınız her yer aracı düzeltmemizi sağlar.

## Onardığı yazım hataları

Rapor, işe yarayan düzeltmeyi sizin sorularınızda deneyerek önerir:

| Hata | Düzeltme | Sınanması |
|---|---|---|
| "yanik" (Türkçe harfsiz) | `yazim_duzeltme`: belgelerinizdeki yazıma çevirir | Sekiz projenin yeni sorularında |
| "hangişehirde" (bitişik) | `bitisik_ayirma`: iki yarısı da belgelerinizdeyse ayırır | [Yedi projede](https://github.com/dildasoftware/rag-dedektifi/blob/main/docs/bitisik-yazim.md) 47 kaybın 37'si geri geldi, 374 düzgün soru bozulmadı |
| "YANIK" (büyük harf) | `kucuk_harfe_cevir`: Türkçe kurala göre küçültür | Modelli aramalarda |

**Yakın bir çalışma:** [turkish-rag-eval](https://github.com/RizgarOzan/turkish-rag-eval) da Türkçe harfsiz ve büyük harfli
yazımı ölçüyor ve kendi 58 sorusunda kaybın çoğunu geri getiren bir düzeltici sunuyor. RAG Dedektifi ise sizin
aramanızda çalışır, 11 yazım bozulmasını dener ve bulguyu yeni denemelerle doğrular.

## Genel bir yapay zekâdan farkı ne?

Bir sohbet yapay zekâsı size "yazım düzeltme ekleyin" diye öneri verebilir. RAG Dedektifi öneriyi
**sizin aramanızda dener:**

| | Genel yapay zekâ | RAG Dedektifi |
|---|---|---|
| Sizin aramanızı çalıştırır | Kendi başına hayır | Evet, yüzlerce kez |
| Sayılar nereden gelir? | Tahmin olabilir | Ölçümden; kod hesaplar |
| Öneri işe yarıyor mu? | Söyler | Dener; bozduğu soruları da sayar |
| Emin değilse | Belli olmayabilir | "SINIRDA" ya da "DOĞRULANMADI" yazar |
| Belgeleriniz | Servise gidebilir | Bilgisayarınızda kalır |

## Durum

| Adım | İçerik | Durum |
|---|---|---|
| 0 | Veri seti ve hata tanımı | Tamam |
| 1 | BM25, metrikler, testler | Tamam |
| 2 | Türkçe varyasyon üretici | Tamam |
| 3 | Anlamsal ve hibrit arama | Tamam |
| 4 | Ajan | Tamam |
| 5a | Başka projelerin gerçek aramasına bağlanma | Sekiz proje bağlandı (yedi alan) |
| 5a+ | Kendi projesini kolay bağlama: `init`, `questions`, `check`, `inspect` | Tamam; üç işletim sisteminde deneniyor |
| 5b | Deneyim hafızası | Kelime aramasında az denemede faydalı (7 / 7 proje); modelli aramada kanıtlanmadı |
| 5c | Rastgele, sabit sıralı ve UCB yöntemleriyle karşılaştırma | Tamam |
| 5d | Listeli ajan: kod liste çıkarır, dil modeli seçer | Tek ajan oldu; UCB'nin biraz önünde, fark kesinleşmedi |
| 5e | Son sınav: hiç kullanılmamış sorular | Yeni sorularda geçti; hiç görülmemiş projelerde kanıtlanmadı |
| 5f | Üçüncü sınav: kurayla seçilen, hiç görülmemiş sekiz proje | Geçti (8 / 8 proje, p = 0,008) |
| 6 | Panel ve sonuçlar | |

## İlk sonuçlar

- **Bulduğu açıklar yeni sorularda da çıkıyor.** Kuralları önceden yazılmış, bir kez yapılan sınavda
  sekiz projenin sekizinde bildirilen açıklar ötekilerden çok kaybettirdi, önerilen düzeltmeler de
  işe yaradı (ikisi de p = 0,008). Projeler yeni değildi. Az soruya
  dayanan bir bulgu tutmadı; araç artık böyle bulguları "SINIRDA" diye işaretliyor.
- **Hiç görülmemiş projelerde de işe yarıyor.** Kurayla seçilen sekiz yeni projenin sekizinde, saklanan
  sorulardaki kaybı "benzer projeler şöyledir" demekten iyi tahmin etti: ortalama yanılma 10,2 yerine
  3,7 puan (p = 0,008). Yazımı onardığını söylediği düzeltmeler de sekizinde kazandırdı. Kurallar önceden
  yazıldı, sınav bir kez yapıldı. İki projede fark küçüktü; projeler mevzuat ağırlıklı, soruları yapay
  zekâ yazdı. Önceki sınavda sonuç kanıtlanmamıştı (p = 0,125).
  [Ayrıntılar](https://github.com/dildasoftware/rag-dedektifi/blob/main/docs/ucuncu-sinav.md)
- `e5-small` anlamsal araması BÜYÜK HARFLE yazılmış soruları kaçırıyor: ilk yardımda 41 sorunun
  10'unu, Vikipedi'de 139 sorunun 70'ini. Küçük harfe çevirmek bu kaybın çoğunu geri getiriyor.
- **Büyük harf kaybını en çok model belirliyor:** sekiz veri setinde MiniLM soruların ortalama
  %72'sini, bge-m3 %7'sini kaybetti. Kelime araması eklemek kaybı azaltıyor (ikisi de p = 0,008).
- **Türkçe harfsiz yazım** ("yanik") kelime aramasında yedi projenin beşinde, modelli aramada altı
  sistemin dördünde soruların %10'undan fazlasını kaybettiriyor.
- **Deneyim hafızası kelime aramasında işe yarıyor:** az deneme hakkı varken yedi projenin
  yedisinde daha çok hata buldurdu (p = 0,016). Modelli aramada (altı sistem) kanıtlanmadı
  (p = 0,125).
- Dil modelli ajan, dil modeli kullanmayan en iyi yöntemi kesin olarak geçmedi: kelime
  aramasında da modelli aramada da çoğu projede önde, ama ikisinde de p = 0,125.

Tablolar, sınırlar ve yeniden üretme adımları: [docs/sonuclar.md](https://github.com/dildasoftware/rag-dedektifi/blob/main/docs/sonuclar.md)

## Ajan nasıl çalışır?

Her turda kod, yapılabilecek deneylerden kısa bir liste çıkarır. Dil modeli birini seçer, hipotezini
ve gerekçesini yazar; kod deneyi yapar. Sınırlı bir arama bütçesi vardır, bütçe hiçbir seçeneğe
yetmeyince araştırma biter.

- **Kararı dil modeli verir, sayıları kod hesaplar.** Deneyi yapılmamış bulgu kabul edilmez.
- **Az soruya dayanan bulgu ayrı işaretlenir.** "SINIRDA" yazıyorsa daha çok soruyla sınayın.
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
uv run rag-dedektifi agent --llm gemma4:e4b
uv run rag-dedektifi baseline    # karşılaştırılan basit yöntemler; Ollama gerekmez
uv run rag-dedektifi compare ajan ucb   # kaydedilen koşuları karşılaştırır
```

## Bağladığımız projeler

Aracı geliştirirken ve sınarken kullandığımız, sabit sürümle indirilen açık kaynak projeler:

```bash
uv run rag-dedektifi connect projeler/turkish-regulation-rag             # indirir
uv run rag-dedektifi stress --project projeler/turkish-regulation-rag    # sınar
uv run rag-dedektifi agent --llm gemma4:e4b --project projeler/turkish-regulation-rag
```

| Proje | Konu | Bağlanan arama |
|---|---|---|
| [turkish-regulation-rag](https://github.com/SETOsfk/turkish-regulation-rag) (MIT) | KVKK ve bankacılık mevzuatı | `bm25`, `anlamsal`, `son` |
| [bogazici-regulation-assistant](https://github.com/fzorbozan/bogazici-regulation-assistant) (MIT) | Boğaziçi Üniversitesi yönetmelikleri | `bm25`, `hibrit` |
| [yerel-rag-asistani](https://github.com/HuseyincanErgin/yerel-rag-asistani) (MIT) | Yazılım ve yapay zekâ notları | `bm25` |
| [turkish-rag-eval](https://github.com/RizgarOzan/turkish-rag-eval) (MIT, metin CC BY-SA 4.0) | Türkçe Vikipedi | `bm25`, `hibrit` |
| [consultqa](https://github.com/ozlemhakdagli/consultqa) (Apache-2.0) | Yazılım sürüm notları | `bm25`, `hibrit` |
| [telcoai-enterprise-agent](https://github.com/GokceKahraman/telcoai-enterprise-agent) (MIT) | Telekom müşteri desteği (kurgusal) | `kelime`, `anlamsal` |
| [İlk Yardım Asistanı](https://github.com/dildasoftware/afet-ani-cevrimdisi-ilk-yardim) | İlk yardım ve afet | `bm25` (kelime araması kısmı) |
| [ilacasistani](https://github.com/sudenurozturkk/ilacasistani) (lisans dosyası yok; sahibinin izniyle) | İlaç prospektüsleri | `hibrit`; Node.js ve Ollama ister |

**Deneyim hafızası** (kelime aramasında önerilir): `learn` bir projeyi baştan sona ölçer ve
yalnızca oranları saklar; soru veya belge saklamaz. `--memory` verilirse ajan yeni bir projede bu deneyimi ipucu olarak görür:

```bash
uv run rag-dedektifi learn --project projeler/turkish-regulation-rag
uv run rag-dedektifi agent --llm gemma4:e4b --project projeler/ilk-yardim-asistani \
  --memory deneyim
```

Bu listeye yeni proje eklemek için `projeler/` altında üç küçük dosya yeter: `proje.toml`, `veri.py` ve
`arama.py` (Node.js projesinde `arama.mjs`). Kabul ölçütleri: [docs/yontem.md](https://github.com/dildasoftware/rag-dedektifi/blob/main/docs/yontem.md).
**Bağlanan projenin kodu bilgisayarınızda çalışır; yalnızca okuyup güvendiğiniz projeleri
bağlayın.** Projelerin kodu ve belgeleri bu depoya kopyalanmaz.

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

Hata tanımı ve ölçüm kuralları: [docs/yontem.md](https://github.com/dildasoftware/rag-dedektifi/blob/main/docs/yontem.md) ·
Benzer çalışmalar: [docs/literatur.md](https://github.com/dildasoftware/rag-dedektifi/blob/main/docs/literatur.md) ·
Durum ve kararlar: [docs/durum.md](https://github.com/dildasoftware/rag-dedektifi/blob/main/docs/durum.md)

## Lisans

Kod ve sorular [MIT](https://github.com/dildasoftware/rag-dedektifi/blob/main/LICENSE). Kaynak belgeler bu lisansın kapsamında değildir.
