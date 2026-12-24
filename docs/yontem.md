# Yöntem

## Hata nedir?

Bir sorgu varyasyonu, üç koşul birlikte sağlanırsa hata sayılır:

1. Temiz soru, doğru parçalardan en az birini ilk 5 sonuçta buluyor.
2. Varyasyon, doğru parçaların hiçbirini ilk 5'te bulamıyor.
3. Varyasyon temiz soruyla aynı anlama geliyor.

Temiz soru zaten başarısızsa sorun yazım biçiminden kaynaklanmaz. Bu durum ayrı raporlanır.
İlk iki koşulu `failure.py` hesaplar. Üçüncüsü yazım bozulmalarında kurala, anlam düzeyindeki
değişikliklerde insan onayına dayanır.

## Aynı hatayı iki kez saymamak

Aynı sorunun aynı kategorideki bütün varyasyonları tek hata sayılır. Yoksa bir yöntem, tek bir
zayıflığı küçük harf oyunlarıyla çoğaltarak başarılı görünebilir.

## Veri bölümleri

- `kesif`: Ajan burada deney yapar ve düzeltme arar.
- `test`: Yalnızca son ölçümde kullanılır.

Bir varyasyon her zaman kaynak sorusunun bölümünde kalır.

## Doğru parçalar

Her sorunun doğru cevabını içeren parçalar elle eşleştirilir; puanı dil modeli vermez.
Aynı cevabı veren her parça doğru kabul edilir. Soruların durumu:

- `taslak`: Yazıldı, kontrol edilmedi.
- `kontrol_edildi`: Dil modeli ikinci kez gözden geçirdi, insan onayı yok.
- `onayli`: Bir insan soruyu ve doğru parçaları okuyup onayladı.
- `reddedildi`: Hiçbir ölçüme girmez.

Hepsi `onayli` olmayan bir soru setiyle alınan sonuçlar geçicidir ve öyle etiketlenir.

## Metrikler

- **Bulma@5:** Doğru parçalardan en az biri ilk 5'te olan soruların oranı. Hata tanımı buna dayanır.
- **Recall@5:** Doğru parçaların ne kadarının ilk 5'e girdiği.
- **MRR@10:** İlk doğru parça ne kadar üstte? 1. sıra 1, 2. sıra 1/2 puan; ilk 10'da yoksa 0.
- **nDCG@10:** Bütün doğru parçaların sıralamadaki yeri; üst sıralar daha çok puan getirir.

BM25 sıfır puanlı parçaları döndürmez. Yoksa hiçbir kelimesi eşleşmeyen bir parça şans eseri
ilk 5'e girip başarı sayılabilirdi. Eşit puanlarda sıra parça kimliğine göredir.

## Sınırlar

- Set küçük: 62 soru. Küçük farklar rastlantı olabilir.
- Sorular bir dil modeliyle taslak olarak yazıldı, gerçek kullanıcı kayıtlarından gelmiyor.
- Eşleştirmeler henüz bir insan tarafından onaylanmadı.
- `test` bölümündeki sorular, hazırlık sırasında ilk yardım asistanında bir kez denendi.
  Ayrı test verisi bu yüzden tam olarak "hiç görülmemiş" değildir.
- Tek bir alanı, ilk yardım ve afeti kapsıyor.
