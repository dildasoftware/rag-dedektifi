# Projeye bağlanmayı kolaylaştırma

`init`, projenin kodunu çalıştırmadan okuyup aramayı yapan işlevi tahmin eder (`detect.py`). Kullanıcı ilk beş adayı görür.

## Kural, ölçümden önce (28 Aralık 2026)

Tarama kuralları, daha önce elle bağladığımız sekiz projeye bakılarak yazıldı; onlar ölçüye girmez.

- **Projeler:** Python dosyası olan, daha önce bağlanmamış adaylardan `random.Random("tarama")` ile 20 proje.
- **Doğru cevap:** kullanıcının sorusunu alıp belge parçalarını döndüren işlev. Yapay zekâ (Claude), taramanın sonucunu
  görmeden kodu okuyarak yazar. Birden çok uygun işlev varsa hepsi doğru sayılır. Böyle bir işlevi olmayan proje "yok" yazılır.
- **Ölçü:** işlevi olan projelerde doğru işlev ilk beş adayda mı? En az %80 ise `init` adayları gösterir; değilse yalnızca
  boş şablon verilir.
- "Yok" yazılan projelerde kaç kez aday önerdiği ayrıca yazılır.

## İlk ölçüm: geçmedi (13 / 17, %76)

20 projenin 3'ünde uygun işlev yoktu; 17'sinin 13'ünde doğru işlev ilk beşteydi. Kaçan dördünün adları `query`, `sorgula`,
`get_top_chunks` ve `benzer_ornekler`. "Yok" yazılan 3 projede hiç aday önerilmedi.

Tarama bu dört ada bakılarak genişletildi. **İkinci ölçüm:** aynı kural, aynı %80 sınırı, kalan projelerden
`random.Random("tarama-2")` ile hiç bakılmamış 20 proje. Bir daha geçmezse adaylar gösterilmez.
