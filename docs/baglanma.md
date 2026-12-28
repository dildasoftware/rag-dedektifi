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

## İkinci ölçüm: geçti (10 / 10)

Genişletilen tarama `5508cdd` ile donduruldu, 20 yeni projede bir kez çalıştırıldı. 10 projede uygun işlev vardı; doğru
işlev 9'unda ilk, birinde ikinci sıradaydı. `init` artık adayları gösteriyor.

**Sınırlar**

- İki ölçüm birlikte 27 projenin 23'ü (%85). İkinci örneklemdeki iki proje aynı arama kodunu paylaşıyor; bağımsız proje
  sayısı 9.
- "Yok" yazılan 10 projenin 2'sinde aday önerildi. Doğru cevapları Claude kod okuyarak yazdı; ikinci bir kişi denetlemedi.
- Tarama aramayı bulur, ama bağlantıyı tamamlamaz: nesnenin nasıl kurulduğunu ve sonuçtan kimliğin nasıl alındığını
  kullanıcı doldurur.
- Yalnızca Python dosyaları okunur. Elimizdeki 91 Python projesinin 62'sinde aday, 45'inde tanınan bir kütüphane bulundu;
  19'unda hiçbiri yok (bir bölümü zaten belge araması yapmıyor).

Kütüphanelere özel altı örnek (Chroma, LangChain ile Chroma ve FAISS, Qdrant, FAISS, BM25) 28 Aralık 2026'da gerçek
kütüphanelerle çalıştırıldı: chromadb 1.5.9, langchain-chroma 1.2.0, langchain-community 0.4.2, qdrant-client 1.21.0,
faiss-cpu 1.16.1, rank-bm25 0.2.2.
