# Ölçümü önceki deneyimle birleştirmek

Araç az soruyla ölçtüğünde kendi ölçümü gürültülüdür: 20 soruda 2 kayıp %10 demektir, ama şans
eseri de olabilir. İstatistikteki olağan çözüm, ölçümü önceki projelerden gelen tahmine doğru, soru
sayısına göre çekmektir (shrinkage):

`birleşik = (kaybolan soru + m × önceki tahmin) / (soru sayısı + m)`

`m`, önceki deneyimin kaç soruya denk sayılacağıdır. Soru arttıkça ölçümün sözü ağır basar.

## Karar kuralı (27 Aralık 2026, hesaptan önce yazıldı)

- **Veri:** önceki 15 sistemin bozulma başına kaybı ([genel_kayiplar.json](../sinav/genel_kayiplar.json)).
- **Sınama:** her sistem sırayla dışarıda bırakılır. Önceki tahmin, aynı türdeki öteki sistemlerin
  ortancasıdır. `m` de yalnızca öteki sistemlerle, 0-200 arasından beklenen karesel hatayı en aza
  indirecek biçimde seçilir. Dışarıdaki sistemin beklenen hatası formülle, benzetimsiz hesaplanır.
- **Soru sayısı:** 20, 35, 50 ve 100. Karar 35 soruya göre verilir.

Birleşik tahmin rapora ancak **dördü birden** sağlanırsa eklenir:

1. Sistem başına hatası (karekök, puan) hem ham ölçümden hem ortancadan düşük: 15 sistemde iki ayrı
   Wilcoxon sınaması, ikisi de p < 0,05.
2. Ham ölçüme göre ortalama kazanç en az 1 puan. Daha azı kullanıcının kararını değiştirmez.
3. Gerçek kaybı en az %20 olan her açıkta, 20 soruyla bile, ham ölçüm açığı gösterirken (en az %10)
   birleşik tahminin onu %10'un altına çekme olasılığı en çok %5.
4. DOĞRULANDI ve SINIRDA kuralları değişmez; ham sayılar raporda kalır.

**Baştan bilinenler:** aynı verilerle kabaca bir ön deneme yapılmıştı ve birleştirme umut verici
görünüyordu. Bu yüzden olumlu bir sonuç bile yeni projeler için kanıt sayılmaz.

## Sonuç: eklenmedi

Hesap: `uv run python betikler/birlestirme.py`. Hatalar puan olarak, 15 sistemin ortalaması:

| Soru | Ham ölçüm | Ortanca | Birleşik |
|---:|---:|---:|---:|
| 20 | 4,17 | 6,11 | 4,08 |
| 35 | 3,15 | 6,11 | 3,21 |
| 50 | 2,63 | 6,11 | 2,71 |
| 100 | 1,86 | 6,11 | 1,92 |

| Kural | Sonuç |
|---|---|
| 1. Ham ölçümden iyi | **Kaldı:** 15 sistemin 12'sinde iyi, ama ortalamada değil (p = 0,18) |
| 1. Ortancadan iyi | Geçti: 11 / 15, p = 0,018 |
| 2. En az 1 puan kazanç | **Kaldı:** -0,06 puan |
| 3. Gerçek açığı gizleme en çok %5 | **Kaldı:** en kötü durumda %27,6 |

**Neden?** Birleştirme tipik projelerde biraz kazandırıyor, çok kırılgan projelerde çok kaybettiriyor
ve tam da en önemli açığı küçük gösteriyor. Aracın işi alışılmadık açığı bulmak olduğu için ham ölçüm
kalıyor. Gürültünün doğru çaresi daha çok soru.
