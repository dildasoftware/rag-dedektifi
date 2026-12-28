# Değişiklikler

## 0.1.0 (hazırlanıyor, henüz yayımlanmadı)

İlk sürüm. Türkçe arama yapan projelerin hangi yazımlarda doğru bilgiyi kaçırdığını araştırır.

- **`demo`:** hazır, kurgusal bir projeyi inceler.
- **`init`, `check`, `inspect`:** kendi projenizi iki dosyayla bağlar, dener ve inceler. Projenizin
  koduna dokunmaz; projeniz kendi Python ortamında çalışır.
- **`rapor.json`:** denenip belirgin kayıp çıkmayan yazımları da "BELİRGİN AÇIK YOK" diye yazar.
- **`questions`:** soru dosyası olmayan projeler için belgelerden rastgele parça seçer, yazılan
  soruları denetler. Soruyu siz ya da seçtiğiniz bir yapay zekâ yazar.
- **15 yazım bozulması ve yedi düzeltme:** küçük harfe çevirme, yazım düzeltme, bitişik kelimeyi ayırma, uzatılan harfi
  kısaltma, ayrı yazılan kelimeyi birleştirme, kısa kelimeyi ve iki harf hatasını düzeltme.
- **Kolay bağlanma:** `init`, aramayı yapan işlevi kodu çalıştırmadan bulmaya çalışır ve bir başlangıç yazar.
- **`diff`:** aramanız değişince kazanılan ve kaybedilen soruları gösterir; küçük farka "şans olabilir" der.
- **Hazır kod:** işe yaradığı ölçülen düzeltmeler `dedektif/duzeltme.py` olarak yazılır; ek paket istemez.
- **Bulunamayan düzgün sorular:** doğru parçanın 6-20. sırada mı kaldığını, komşusunun mu geldiğini, sorudaki
  kelimelerin onda geçip geçmediğini yazar.
- **Rapor:** bir düzeltme yazım hatasını onarmıyor, yalnızca düzgün yazımda kazandırıyorsa bunu
  ayrıca söyler. Her bulgu yeni denemelerle sınanır; az soruya dayanan bulgu "SINIRDA" diye işaretlenir.
  Açık çıkmazsa ne kadar büyük bir kaybın gözden kaçabileceği yazılır.
- **`--max-searches`:** ücretli ya da yavaş aramalar için aşılmayan sınır.
- Ek paket, hesap, API anahtarı ya da dil modeli gerekmez.

**Bilinen sınırlar:** Bulduğu açıklar, geliştirmede kullanılan sekiz projenin yeni sorularında
doğrulandı. Hiç görülmemiş sekiz projede de kaybı, projeyi ölçmeden yapılan tahminden iyi buldu
(p = 0,008; ilk 11 yazımla); bu projeler mevzuat ağırlıklıydı ve soruları yapay zekâ yazdı. Yalnızca doğru parçanın
bulunup bulunmadığını ölçer, üretilen cevabı ölçmez.
