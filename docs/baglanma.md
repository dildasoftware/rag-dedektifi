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
