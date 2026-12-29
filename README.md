# RAG Dedektifi

**Türkçe RAG ve arama sisteminiz, soru "yanik" ya da "YANIK" diye yazılınca da doğru bilgiyi buluyor mu?**
RAG Dedektifi bunu sizin aramanızda dener: hangi yazımın kaç soru kaybettirdiğini ölçer, düzeltmeyi
dener ve gerçekten işe yarayıp yaramadığını yazar.

- **Yapay zekâ modeli, hesap ya da API anahtarı istemez.** Belge ve sorularınız bilgisayarınızda kalır.
- **Projenizin koduna dokunmaz.** İki küçük dosya doldurursunuz.
- **Hiç görmediği projelerde sınandı.** Kurayla seçilen sekiz projenin sekizinde de kaybı, "benzer
  projeler şöyledir" demekten iyi tahmin etti (p = 0,008). [Sonuç ve sınırlar](#nasıl-sınandı)

*In English: RAG Dedektifi is a local, dependency-free tool that stress-tests Turkish RAG and search
systems. It measures which spellings (missing diacritics, typos, uppercase) make your own retriever miss
the right passage, then tests whether a fix really helps. Reports are in Turkish.*

## Bir dakikada görün

[uv](https://docs.astral.sh/uv/) ve git yeter. Örnek, kurgusal bir kütüphanenin aramasını birkaç saniyede inceler:

```bash
uv tool install git+https://github.com/dildasoftware/rag-dedektifi
rag-dedektifi demo        # rag-dedektifi-ornek/dedektif/rapor.md dosyasını açın
```

Raporun özü:

| | Sonuç |
|---|---|
| Bulunan açık | Türkçe harfsiz yazım ("Uyelik ucretli mi?") 27 sorunun 4'ünü kaybettiriyor |
| Denenen düzeltme | Yazım düzeltme 4 kaybın 4'ünü geri getiriyor, hiçbir soruyu bozmuyor |

## Kendi projenizde deneyin

Türkçe belgelerde arama yapan projelerle çalışır.

```bash
cd projem
rag-dedektifi init .      # doldurulacak iki dosyayı açar: dedektif/arama.py ve dedektif/sorular.csv
rag-dedektifi check .     # bağlantıyı düzgün yazılmış sorularla dener
rag-dedektifi inspect .   # inceler, dedektif/rapor.md dosyasını yazar
```

**1. `dedektif/arama.py`** projenizin aramasını çağırır. `init`, Python kodunuzu çalıştırmadan okur; aramaya benzeyen
işlevleri gösterir ve bu dosyanın sonuna bir başlangıç yazar. Chroma, FAISS, Qdrant, LangChain ya da BM25 kullanıyorsanız
onlara uygun örneği de ekler. Dosyanın son hali şöyle görünür:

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
  kullanıcınızınkini yansıtmayabilir. [Yöntem](https://github.com/dildasoftware/rag-dedektifi/blob/main/docs/soru-yazma.md) bir hazırlık
  projesinde sınandı, sonra üçüncü sınavın sekiz projesinde kullanıldı.
- `taslak.csv` belgelerinizden metin içerir. Belgeleriniz gizliyse dışarıdaki bir servise vermeyin.

Rapor; hangi yazımların soru kaybettirdiğini gerçek örneklerle, hangi düzeltmenin kaç soruyu geri
getirdiğini ve sonucun ne kadar kesin olduğunu yazar.

- **Sorularınız sayfa ya da belge düzeyinde işaretliyse** kimlik olarak onu verin; `parcalar()` o
  zaman `[(kimlik, metin), ...]` döndürebilir: `[(f"{p.dosya}#{p.sayfa}", p.metin) for p in ...]`.
  Aynı kimliğin metinleri birleştirilir, aramada yinelenen kimliğin yalnızca ilki sayılır.
- **Belge ve sorularınız bilgisayarınızda kalır.** Araç hiçbir yere veri göndermez; kendi aramanız bir
  API çağırıyorsa o çağrılar sürer.
- **Aramanız ücretli ya da yavaşsa sınır koyun:** `rag-dedektifi inspect . --max-searches 500`. Bu sayı aşılmaz;
  sınır dolunca o ana kadarki sonuçlar rapora yazılır. Sınırsızken inceleme genelde soru başına 15-70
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

## Düzgün soruları neden kaçırıyor?

Rapor yalnızca yazım hatalarına bakmaz. Düzgün yazıldığı halde bulunamayan sorularda doğru parçanın nerede kaldığını da
yazar: 6-20. sırada mı, yalnızca komşu parça mı gelmiş, sorudaki kelimeler o parçada geçiyor mu? Hiçbiri uymuyorsa
"neden belirlenemedi" der. Denediğimiz dokuz projede kaçan 365 sorunun 141'inde doğru parça 6-20. sıradaydı.

## Onardığı yazım hataları

Rapor, işe yarayan düzeltmeyi sizin sorularınızda deneyerek önerir ve **hazır kodunu** verir:
`dedektif/duzeltme.py`. Ek paket istemez, projenize kopyalayıp aramadan önce çağırırsınız:

```python
from duzeltme import Duzeltici

duzelt = Duzeltici(metinler)  # aranan bütün parçaların metni; bir kez kurulur
sonuclar = arama(duzelt(soru))
```

Bu dosya, ölçümde çalışan kodun aynısıdır; birden çok düzeltme varsa birlikte de ölçülür.

| Hata | Düzeltme | Sınanması |
|---|---|---|
| "yanik" (Türkçe harfsiz) | `yazim_duzeltme`: belgelerinizdeki yazıma çevirir | Sekiz projenin yeni sorularında |
| "hangişehirde" (bitişik) | `bitisik_ayirma`: iki yarısı da belgelerinizdeyse ayırır | [Yedi projede](https://github.com/dildasoftware/rag-dedektifi/blob/main/docs/bitisik-yazim.md) 47 kaybın 37'si geri geldi, 374 düzgün soru bozulmadı |
| "çoook" (uzatılan harf) | `uzayan_kisaltma`: üç ve daha çok yinelenen ünlüyü kısaltır | [Dokuz projede](https://github.com/dildasoftware/rag-dedektifi/blob/main/docs/yeni-hatalar.md) 92 kaybın 83'ü geri geldi |
| "her kes" (ayrı yazılan) | `ayrik_birlestirme`: birleşiği belgelerinizdeyse birleştirir | Aynı projelerde 94 kaybın 64'ü geri geldi |
| "yannık" (harf ikilenmesi) | `yazim_duzeltme`: tek harf hatası gibi onarır | [Dokuz projede](docs/yeni-hatalar.md#harf-ikilenmesi-kural-ölçümden-önce-30-aralık-2026) ortalama %12,6 kayıp; net %10 geri geldi |
| "bşavruu" (iki harf hatası) | `iki_harf_duzeltme`: yalnızca tek aday varsa düzeltir | 92 kaybın 38'i geri geldi, 2 yeni kayıp; etkisi projeye göre değişiyor |
| "kza" (kısa kelime) | `kisa_duzeltme`: yalnızca tek aday varsa düzeltir | 51 kaybın 13'ü geri geldi; en zayıf düzeltme |
| "YANIK" (büyük harf) | `kucuk_harfe_cevir`: Türkçe kurala göre küçültür | Modelli aramalarda |

**Yakın bir çalışma:** [turkish-rag-eval](https://github.com/RizgarOzan/turkish-rag-eval) da Türkçe harfsiz ve büyük harfli
yazımı ölçüyor ve kendi 58 sorusunda kaybın çoğunu geri getiren bir düzeltici sunuyor. RAG Dedektifi ise sizin
aramanızda çalışır, 16 yazım bozulmasını dener ve bulguyu yeni denemelerle doğrular.

## Aramanızı değiştirince ne oldu?

Yeniden sıralama eklediniz, belgeleri farklı böldünüz ya da hazır kodu taktınız. İşe yaradı mı?

```bash
rag-dedektifi diff .      # değişiklikten önce: bugünkü hali saklar
rag-dedektifi diff .      # değişiklikten sonra: kazanılan ve kaybedilen soruları gösterir
```

```text
Düzgün yazım: kesin değil, fark şans olabilir. 6 soru daha iyi, 4 soru daha kötü.
Bozuk yazımlar: İYİLEŞTİ. 66 soru daha iyi, 18 soru daha kötü.
```

Fark küçükse bunu açıkça söyler. Sorular ya da belgeler değiştiyse uyarır. Soru başına yaklaşık 7 arama yapar.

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

## Nasıl sınandı?

Kuralları önceden yazılan, bir kez yapılan sınavda, kurayla seçilen ve araca hiç gösterilmemiş sekiz açık
kaynak Türkçe arama projesi kullanıldı. Araç, soruların bir bölümüyle kaybı tahmin etti; tahmin, ondan
saklanan sorularla karşılaştırıldı.

| | RAG Dedektifi | "Benzer projeler şöyledir" demek |
|---|---:|---:|
| Kayıp tahmininde ortalama yanılma | **3,7 puan** | 10,2 puan |

- Sınav ilk 11 yazım bozulmasıyla yapıldı. Sonradan eklenen dördü ayrı ölçüldü ve o sonuçları değiştirmiyor.
- Sekiz projenin sekizinde araç önde (p = 0,008). Yazımı onardığını söylediği düzeltmeler de sekizinde kazandırdı.
- "DOĞRULANDI" dediği 44 kaybın 43'ü, saklanan sorularda da en az %5 çıktı.

**Sınırlar:** kelime araması kullanan iki projede fark küçüktü. Projeler mevzuat ağırlıklıydı ve soruları
yapay zekâ yazdı. Araç yalnızca doğru parçanın bulunup bulunmadığını ölçer, üretilen cevabı ölçmez. Daha
önceki bir sınavda sonuç kanıtlanmamıştı (p = 0,125).

[Kurallar ve tam tablo](https://github.com/dildasoftware/rag-dedektifi/blob/main/docs/ucuncu-sinav.md) · [Bütün ölçümler](https://github.com/dildasoftware/rag-dedektifi/blob/main/docs/sonuclar.md)

## Daha fazlası

- [Geliştirme](https://github.com/dildasoftware/rag-dedektifi/blob/main/docs/gelistirme.md): depoyu çalıştırma, dil modelli araştırma ajanı, bağlanan projeler, veri setleri
- [Yöntem](https://github.com/dildasoftware/rag-dedektifi/blob/main/docs/yontem.md): hata tanımı ve ölçüm kuralları
- [Benzer çalışmalar](https://github.com/dildasoftware/rag-dedektifi/blob/main/docs/literatur.md) · [Durum ve kararlar](https://github.com/dildasoftware/rag-dedektifi/blob/main/docs/durum.md)

## Lisans

Kod ve sorular [MIT](https://github.com/dildasoftware/rag-dedektifi/blob/main/LICENSE). Kaynak belgeler bu lisansın kapsamında değildir.
