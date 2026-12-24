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
Aynı cevabı veren her parça doğru kabul edilir. Durumu `onayli` olmayan sorular sonuçlara girmez.

## Sınırlar

- Set küçük: 62 soru. Küçük farklar rastlantı olabilir.
- Sorular bir dil modeliyle taslak olarak yazıldı, gerçek kullanıcı kayıtlarından gelmiyor.
- Eşleştirmeleri tek kişi onaylıyor.
- Tek bir alanı, ilk yardım ve afeti kapsıyor.
