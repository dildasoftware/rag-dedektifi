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

## İkinci deneme: iki üslup

Dilara 27 Aralık 2026'da onayladı. Bu bölüm, sorular yazılmadan önce kaydedildi.

1. **Üslubu kod seçer:** parçanın kimliğinden hesaplanır (`uslup`), yazan değiştiremez.

   | Üslup | Soran | İçerik kelimelerinin parçada geçen kısmı |
   |---|---|---:|
   | `terim` | belgenin terimlerini bilen biri | %40-60 |
   | `gunluk` | günlük dille soran biri | %40'tan az, ama en az bir ortak kelime |

2. **İki yön de denetlenir:** kod "fazla kolay" ve "fazla zor" soruyu geri çevirir. Art arda en çok 3
   ortak kelime ve kanıt kuralı sürer.
3. **Önce kayıt, sonra arama:** `soru_olc.py`, git'e kaydedilmemiş ya da kayıttan sonra değişmiş soru
   dosyasında arama yapmaz ve projenin kendi sorularını açmaz. İlk denemedeki kural ihlali böylece
   yinelenemez.
4. **Parçalar:** ilk denemede kullanılmayan 94 parçanın hepsi, aynı sırayla.
5. **Yöntem kabul edilir:** (a) `terim` sorularının bulunma oranı `gunluk` sorularınkinden en az 20 puan
   yüksekse (üsluplar gerçekten farklıysa) ve (b) toplam bulunma en az %40 ise. Yoksa yöntem yeniden
   düşünülür.
6. Bozuk yazım, Dilara'nın denetimi bitmeden denenmez.

**Gerçek kullanıcı hangisine benziyor?** Bilmiyoruz. Bu yüzden sonuçlar iki üslup için ayrı verilir, tek
bir "gerçekçi" sayı iddia edilmez. Yayınlar da yapay soruların mutlak başarı ölçümünü saptırabildiğini,
sistemleri birbiriyle karşılaştırmada etkisinin daha küçük olabildiğini yazıyor
([Rahmani ve ark. 2025](https://arxiv.org/abs/2506.10301); 51 gerçek, 31 yapay İngilizce soru).

### Sonuç: yöntem iki koşulu da geçti (27 Aralık 2026)

94 parçanın 13'ü atlandı (11 değişiklik tablosu ya da dipnot, 1 yürürlükten kalkmış madde, 1 yarım madde);
81 soru yazıldı. Denetim ilk yazımda 16 soruyu geri çevirdi (15 fazla kolay, 1 fazla zor); hepsi
aramadan önce yeniden yazıldı. Sorular kaydedildikten sonra bir kez arandı:

| Üslup | Doğru parça ilk 5'te | %95 güven aralığı |
|---|---:|---:|
| `terim` | 24 / 42 (%57) | %42-71 |
| `gunluk` | 11 / 39 (%28) | %17-44 |
| Toplam | 35 / 81 (%43) | %33-54 |

- **Koşullar:** fark 29 puan (en az 20), toplam %43 (en az %40). İkinci koşul az farkla geçti; soru sayısı
  küçük olduğu için gerçek oran %40'ın altında da olabilir.
- **Betik hatası:** ölçüm ilk çalıştırmada sonuç vermeden durdu (parçalar yüklenmiyordu). Betik
  düzeltildi, sorular değişmedi; şimdi gerçek arama yapan bir test var.
- **İlk 98 soru emekliye ayrıldı:** üslup denetimi olmadan yazıldılar. Dilara'nın denetimi yeni 81
  sorunun rastgele 10'u üzerinden yapılır.
- **Sınır:** tek belge, tek kelime araması, tek yazan. Modelli aramada oranlar farklı çıkabilir.

## Bozuk yazım denemesi: kurallar

Deneme yapılmadan önce yazıldı (27 Aralık 2026). Soru: bizim yazdığımız sorular, projenin kendi
sorularının gösterdiği açıkları da gösteriyor mu? Kod: `betikler/soru_karsilastir.py`.

1. **Ön koşul kodda:** sorular ve Dilara'nın 10 kararı git'e kaydedilmeden hiçbir bozuk soru aranmaz. İki
   ya da daha çok "olmaz" varsa bütün sorular yeniden yazılır; tek "olmaz" varsa o soru düzeltilir.
2. **Ölçüm:** 11 bozulma, 5 yeni seed (1001-1005), yalnızca düzgün yazımda bulunan sorular. Beklenen
   sayı: projenin 77, bizim 35 sorumuz. Bir kez çalıştırılır.
3. **Ana ölçü, gizlenen açık:** projenin kendi sorularında net olan her açık için (kayıp en az %10,
   güven aralığının altı en az %5) bizim sorularımızda kaybın üst sınırına bakılır. Üst sınır
   %10'un altındaysa sorularımız o açığı gizliyor demektir.
   - Hiçbiri gizlenmiyorsa **geçti**, biri bile gizleniyorsa **geçmedi** ve yöntem yeniden düşünülür.
   - Projede net açık yoksa **sınanamadı** yazılır; bu, geçti sayılmaz.
4. **İkinci ölçü, kaynak farkı:** 11 kaybın ortalama mutlak farkı, soruların kaynağı 10.000 kez
   karıştırılarak sınanır. p < 0,05 ise sınavda projelerin kendi soruları ile bizim sorularımız
   karıştırılmaz, ayrı raporlanır. Değilse "aynı" değil, "fark gösterilemedi" yazılır.
5. Sonuç ne çıkarsa çıksın yazılır.

**Kurallar ne kadar güvenilir?** Uydurma verilerle, 77 ve 35 soruyla ölçüldü:

| Bizim sorularımızda gerçek kayıp | %0 | %2 | %5 | %10 | %15 | %20 |
|---|---:|---:|---:|---:|---:|---:|
| Açık "gizleniyor" sayılır | %100 | %50 | %16 | %2,7 | %0,4 | %0 |

İkinci ölçü, dört açıkta 10 puanlık farkı %47, 15 puanlık farkı %84 olasılıkla yakalar; fark yokken
%5 yanılır. Yani küçük farkları göremeyebilir.

**Sınır:** projenin kendi sorularının sonucu 2. bölümde görülmüştü; bizim sorularımızın bozuk hali hiç
denenmedi. Tek proje olduğu için sonuç bütün projelere genellenmez.

### İnsan denetimi ve denemeden önceki son düzeltme

Dilara 10 sorudan 2'sine "olmaz" dedi (5 ve 6). Nedenleri sorulunca biri değişti:

- **5. soru olur sayıldı.** "Olmaz" ile sorunun cevabını vermişti; soruyu iyi ve anlaşılır buluyor. Karar,
  bozuk yazım denenmeden önce düzeltildi; ilk hali git geçmişinde duruyor.
- **6. soru olmaz:** konusu uygun değil (alkol). Parça yalnızca bu konuda olduğu için soru çıkarıldı.

Geriye 80 soru kaldı, 35'i düzgün yazımda bulunuyor. Bu, ana ölçünün çalışabildiği en küçük sayıdır: 34
soruda hiç kayıp olmasa bile üst sınır %10'u aşar ve kural her zaman "geçti" derdi. Daha az soruda
betik artık "sınanamadı" yazar.

**Sınav için iki yeni yazım kuralı:** alkol gibi uygun olmayan konular atlanır. Geçici maddeler de
atlanır: bu denemede 80 sorunun 16'sı bugün geçerli olmayabilecek geçiş hükümlerine dayanıyor. Arama
ölçümünü bozmaz (doğru parça yine bellidir), ama gerçek bir kullanıcının sorusuna benzemez.

### Sonuç: ana ölçü geçti, ama sorularımız belirgin biçimde daha kırılgan

27 Aralık 2026'da, kurallar kaydedildikten sonra bir kez çalıştırıldı. Düzgün yazımda bulunan soruların
bozuk yazımda kaybolan kısmı:

| Bozulma | Projenin soruları (77) | Bizim sorularımız (35) |
|---|---:|---:|
| `ascii` (Türkçe harfsiz) | %19,5 (net açık) | %37,1 |
| `kismi_ascii` | %6,0 | %21,1 |
| `bosluk_eksik` | %5,5 | %26,3 |
| `harf_yer_degistirme` | %3,6 | %16,6 |
| `harf_eksik` | %2,9 | %12,6 |
| `komsu_tus` | %2,9 | %9,7 |
| `okundugu_gibi` | %1,3 | %6,3 |
| `gundelik` | %0 | %2,9 |
| `noktalamasiz`, `buyuk_harf`, `kucuk_harf` | %0 | %0 |

- **Ana ölçü: geçti.** Sorularımız projenin açığını gizlemiyor. Kanıt zayıf: sınanacak net açık yalnızca
  bir taneydi.
- **İkinci ölçü: soru kaynağı kaybı değiştiriyor** (ortalama fark 8,3 puan, p = 0,0001). Kural gereği
  sınavda projelerin kendi soruları ile bizimkiler karıştırılmaz, ayrı raporlanır.
- **Olası neden (sınanmadı):** belgeyle az ortak kelime taşıyan soruda tek bir kelimenin bozulması aramayı
  düşürmeye yeter.
- **Hangisi gerçeğe yakın, bilmiyoruz.** Belgeye çok benzeyen sorular kırılganlığı küçük, bizimkiler büyük
  gösteriyor olabilir. Bunu yalnızca gerçek kullanıcı soruları ayırır.
- **Genellenmez:** tek proje, tek kelime araması.

## Belgeye benzeyen sorular açığı gizler mi?

Bu bölüm kayıplar ölçülmeden önce yazıldı (27 Aralık 2026; aşağıdaki usul hatasına bakın). Trafik projesinde iki soru kaynağı çok farklı
kayıplar verdi; nedenin belgeyle ortak kelime sayısı olduğunu tahmin etmiştik. Tahmin, o projeden
bağımsız yedi eski projede sınanıyor. Kod: `betikler/soru_yakinligi.py`.

1. **Sistemler:** bağlı projelerin yedi kelime araması, yalnızca `kesif` soruları. Düzgün yazımda en az 20
   sorusu bulunmayan ya da bütün soruları aynı oranda ortak olan proje sayılmaz.
2. **Ölçü:** her projede, sorunun belgeyle ortak kelime oranı ile 11 bozulmadaki ortalama kaybı
   arasındaki sıra ilişkisi (Spearman). Gözlem birimi proje.
3. **Karar:** en az altı projede kesin Wilcoxon, iki yönlü. p < 0,05 ve ortalama ilişki eksiyse tahmin
   geçer ve `check` komutu, belgeye çok benzeyen sorularda kullanıcıyı uyarır. Yoksa uyarı eklenmez.
4. **Uyarı sınırı da şimdiden sabit:** soruların ortanca ortak oranı en az %70 ise.
5. Bir kez çalıştırılır, sonuç ne çıkarsa çıksın yazılır. İlişki tek başına neden kanıtlamaz: soru ve
   parça uzunluğu da etkili olabilir.

**Neden gerekli?** SQuAD'de sorular parça görülerek yazıldı ve parçayla çok ortak kelime taşıyor; bu
kelime aramasına belirgin üstünlük veriyor ([DPR, 2020](https://arxiv.org/abs/2004.04906)). Soruların
parçadan bağımsız geldiği Lehçe PolQA'da ise köklerin yalnızca %36-52'si ortak
([PolQA, 2022](https://arxiv.org/abs/2212.08897)). Bağlı projelerimizde ortanca %50-100, bizim
yazdığımız sorularda ortalama %26 (ilk deneme). Sayma yöntemleri farklı; yalnızca kabaca karşılaştırılır.

### Sonuç: kanıtlanmadı, uyarı eklenmedi

| Proje | Bulunan soru | Kayıp, ortak oran < %60 | Kayıp, ≥ %60 | İlişki |
|---|---:|---:|---:|---:|
| bogazici-regulation-assistant | 25 | %10,3 (6 soru) | %4,5 (19) | -0,24 |
| consultqa | 109 | %20,0 (4) | %3,5 (105) | -0,30 |
| ilk-yardim | 33 | %11,1 (16) | %5,1 (17) | -0,58 |
| telcoai-enterprise-agent | 54 | %7,9 (20) | %1,8 (34) | -0,34 |
| turkish-rag-eval | 36 | - | %5,2 (36) | +0,07 |
| turkish-regulation-rag | 36 | %4,8 (11) | %9,2 (25) | +0,21 |
| yerel-rag-asistani | 81 | %31,5 (6) | %21,3 (75) | -0,07 |

Ortalama ilişki -0,18, p = 0,11. Beş projede yön tahmin ettiğimiz gibi, ikisinde ters. Kural gereği `check`
komutuna uyarı eklenmedi. Trafik projesindeki farkın nedeni de açık kalıyor.

**Usul hatası:** kurallar ölçümden önce yazıldı, ama bir biçim hatası kaydı durdurduğu için git'e ölçümden
sonra girdi. Sıra bu yüzden git geçmişinden doğrulanamaz.

## Araca eklendi: `questions` komutu

Yöntem artık herkese açık (`src/rag_dedektifi/questions.py`). Dil modeli çağırmaz; parçaları ve üslubu seçer,
yazılan soruları yukarıdaki kurallarla denetler. Hazırlık projesinde soru dosyası boşken baştan sona
denendi: yazdığımız 80 sorudan 79'u eklendi, bilerek bozulan 1'i nedeniyle geri çevrildi; 34'ü düzgün
yazımda bulundu ve inceleme, yazım düzeltmenin Türkçe harfsiz yazımda 12 kaybın 10'unu geri getirdiğini
ölçtü. Sınır: yöntem tek projede sınandı; başka alanlarda sorular ne kadar zor olur, bilmiyoruz.
Uzun parça yetmezse 6-19 kelimelik parçalar da kullanılır; üslup sınırları kısa parçalarda denenmedi.
