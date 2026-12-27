# Soru yazma kuralları

Görülmemiş projelerin çoğunda yeterli soru yok; eksikleri biz yazıyoruz. Soruyu yazan (Claude, bir
yapay zekâ) belgenin kelimelerini kopyalarsa arama olduğundan kolay görünür. Bu kurallar, tek soru
yazılmadan önce yazıldı (27 Aralık 2026).

1. **Parçaları kod seçer.** Rastgele sıra (seed 700); en az 20 kelimelik parçalar sırayla alınır.
   Yazan, kolay parça seçemez. Yürürlükten kalkmış ya da cevabı olmayan parça atlanır, nedeni yazılır.
2. **Parça başına bir soru.** Sıradan bir kullanıcının ağzından; madde numarası ya da "bu metne göre"
   gibi ifadeler geçmez. Yazım düzgündür: bozmak aracın işidir.
3. **Kanıt zorunlu:** cevabı veren sözler parçadan harfi harfine alınır, kod parçada arar.
4. **Kopya denetimi (kod):** soru, parçayla art arda en çok 3 ortak kelime taşır ve içerik
   kelimelerinin en çok %60'ı parçada geçer. Kelimeler ilk 5 harfleriyle karşılaştırılır; ekler
   ortaklığı gizlemesin.
5. **Yazan bakmaz:** sorular bitmeden arama çalıştırılmaz, projenin kendi soruları okunmaz.
6. **İnsan denetimi:** Dilara rastgele 10 soruya bakar. Birden fazlası hatalıysa hepsi yenilenir.
7. **Bozuk yazım en son:** 6. adım geçilmeden hiçbir bozuk soru denenmez.

## Hazırlık denemesi

Hazırlıkta 2. bölümde kullanılmış trafik hukuku projesi var; sınava girmez. Projenin kendi 90 sorusu
karşılaştırma için kullanılır: yazdığımız sorular düzgün yazımda belirgin biçimde daha kolaysa (ilk
5'te bulunma farkı 10 puandan çok) yöntem değiştirilir. 100 soru yazılır.
