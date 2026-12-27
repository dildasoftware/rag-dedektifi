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
   ortaklığı gizlemesin. *(Hazırlıkta düzeltildi: "iade - iadesi" gibi kısa kökler de eşleşir; önce
   kaçıyordu.)*
5. **Yazan bakmaz:** sorular bitmeden arama çalıştırılmaz, projenin kendi soruları okunmaz.
6. **İnsan denetimi:** Dilara rastgele 10 soruya bakar. Birden fazlası hatalıysa hepsi yenilenir.
7. **Bozuk yazım en son:** 6. adım geçilmeden hiçbir bozuk soru denenmez.

## Hazırlık denemesi

Hazırlıkta 2. bölümde kullanılmış, kelime aramalı bir proje var; sınava girmez. Projenin kendi 90 sorusu
karşılaştırma için kullanılır: yazdığımız sorular düzgün yazımda belirgin biçimde daha kolaysa (ilk
5'te bulunma farkı 10 puandan çok) yöntem değiştirilir. 100 soru yazılır.

### Sonuç (27 Aralık 2026)

100 soru yazıldı; 111 parçanın 11'i atlandı (değişiklik tabloları, başka maddeye atıflar, yürürlükten
kalkmış madde). Denetimdeki kısa kök hatası düzelince 2 soru sınırı aştı ve çıkarıldı. Sonuç
görüldüğü için yerlerine yenisi yazılmadı; 98 soru kaldı. Yalnızca düzgün yazım denendi:

| | Projenin soruları | Bizim sorularımız |
|---|---:|---:|
| Doğru parça ilk 5'te | 77 / 90 (%86) | 35 / 98 (%36) |
| İçerik kelimelerinin parçada geçen kısmı (ortalama) | %82 | %26 |

Soruların zorluğu, belgeyle paylaşılan kelimeye bağlı:

| İçerik kelimelerinin parçada geçen kısmı | Projenin soruları | Bizim sorularımız |
|---|---:|---:|
| %0-20 | 1 / 1 | 5 / 34 |
| %20-40 | 1 / 1 | 17 / 42 |
| %40-60 | 5 / 9 | 13 / 22 |
| %60'tan çok | 70 / 79 | - |

- **Beklentimiz ters çıktı.** Korkumuz kolay sorulardı; sorular çok zor oldu. Kural %60'a izin
  veriyordu, yazan ise ortalama %26'da kaldı: neden sınırın kendisi değil, yazanın günlük dile fazla
  kaçması. Kural bunu denetlemiyordu.
- **Projenin kusuru sayılmaz.** Kullanıcı "ruhsat", belge "tescil belgesi" derse kelime araması bağı
  kuramaz. Projenin kendi soruları da belgeye çok yakın; gerçek kullanıcının hangisine benzediğini
  bilmiyoruz.
- **Kurala uymayan iki nokta:** arama, 99 soru hazırken çalıştırıldı; kopya denetimine takılan son
  soru ondan sonra yeniden yazıldı. Aynı çıktıda projenin kendi sorularından üçü göründü.
- Bozuk yazım denenmedi; önce insan denetimi yapılacak.

**Öneri, onay bekliyor:** her parçaya kod iki üsluptan birini atar: belgenin terimlerini bilen kullanıcı
(ortak oran %40-60) ya da günlük dille soran kullanıcı (%40'tan az). Sonuçlar iki üslup için ayrı
yazılır.
