# Proje durumu ve kararlar

Uzun geliştirme sürecinde nerede kaldığımızı ve neden öyle yaptığımızı gösterir. Her adım sonunda
güncellenir. Sayıların ayrıntısı [sonuclar.md](sonuclar.md), kurallar [yontem.md](yontem.md) içinde.

## Şu an (26 Aralık 2026)

- Yedi projenin kelime araması, altı projenin modelli araması bağlı ve ölçüldü.
- Sekizinci proje (`ilacasistani`) sahibinin izniyle bağlandı; 53 sorusu onaylı.
- 11 bozulma, dış projelerde 2 düzeltme sınanabiliyor.
- Kelime aramasında önerilen seçici `ucb-hafiza`, modelli aramada `ucb`. İkisi de dil modeli
  kullanmaz.
- Tek ajan var: kod kısa liste çıkarır, dil modeli seçer. UCB'nin kelime aramasında 7 projenin
  5'inde, modelli aramada 6 sistemin 5'inde önünde; ikisinde de fark kesin değil.

## Kararlar

| Karar | Gerekçe | Ne değiştirir? |
|---|---|---|
| Modelli aramada önerilen seçici `ucb` | Hafıza 5 deneyde +0,67 ama 4 / 1 / 1, p = 0,125; kural karşılanmadı | Daha çok modelli sistemle yeni sınav |
| Kelime aramasında önerilen seçici `ucb-hafiza` | 5 deneyde 7 projenin 7'sinde önde (p = 0,016), 15 deneyde düşürmüyor | Onu projeler genelinde geçen bir yöntem |
| Genel sonuçta gözlem birimi proje | Seed eklemek başka projeler hakkında bilgi vermez | – |
| Eski serbest ajan kaldırıldı | Aynı seed'lerde yeni ajan +1,06 bulgu, yaklaşık üçte bir süre | – |
| Yeni proje ancak yazılı ölçütleri sağlarsa bağlanır | Az sorulu ya da çok küçük setler gürültü ekler | – |
| Puanı kod hesaplar, dil modeli yalnızca karar verir | Modelin sayı uydurması sonuca giremez | – |
| Karar kuralı koşudan önce yazılır | Sonuca bakıp ölçüt seçmek kendimizi kandırmak olur | – |
| Dış projede harfler silinmez, geri getirilir | Belgelerin dizinine dokunamıyoruz | Projenin kendi dizinini yeniden kurması |
| Kendi kelime aramamızda harfler silinir | Dört projede geri getirmekten geride kalmadı | Gerçek bir kök bulucu eklenmesi |
| `okundugu_gibi` tek bir bozulma | Yabancı sözcük kuralı tek başına çok az soruya uyuyor | İlaç projesinde ayrı bir ilaç adı bozulmasının denenmesi |
| Model eğitimi ertelendi | Kayıpların çoğu eğitimsiz düzeltmeyle geri geliyor | Düzeltmelerin yetmediği bir hata türü |
| Boğaziçi hibritinde yeniden sıralayıcı kapalı | CPU'da çok yavaş; kapatmak projenin kendi seçeneği | GPU'lu ölçüm |
| İlaç projesi Ollama ile ölçülür | Projenin Foundry Local'ı yerine aynı adlı model; paketleme farklı, sonuç bire bir aynı olmayabilir | Foundry Local ile doğrulama |
| Modelli aramalar ortak hafıza kullanır | Tek örnekten öğrenen hafıza güvenilmezdi | Türler arasında ters etki görülmesi |
| Yinelenen aramalar bellekten cevaplanır | Doğrulama hep aynı metinleri sorar; bütçe hesabı değişmez | Aynı soruya farklı cevap veren bir proje |
| Tek yarış iş akışı (`yaris.yml`) | Eskisi her işte bütün projeleri yeniden öğreniyordu | – |
| Az soruya dayanan bulgu SINIRDA yazılır | 36 soruda 4 kayıp, yeni 18 soruda çıkmadı; araç ikisini ayırmıyordu | Yeni projelerde etiketin işe yaramadığının görülmesi |
| Başka projelerin zayıflığı adıyla yazılmaz | Önce sahibine haber verilmeli | Sahibinin izni |

## Bilinen açıklar ve teknik borç

- Aracın başarısı bağlı projelerin yeni sorularında kanıtlı, hiç görmediği projelerde değil.
- `test` bölümü kullanıldı. Bundan sonraki iddialar için yeni soru ya da yeni proje gerekir.
- Modelli aramada ne hafızanın ne dil modelinin üstünlüğü kanıtlı.
- Ajan az bütçeyi düzeltmelere harcayabiliyor; 5 deneyde önerilmez.
- İki proje tavan etkisi yüzünden yöntemleri ayırt etmiyor.
- Adsızlık kısmi: bağlı projelerin adı ve kayıp oranları herkese açık GitHub Actions kayıtlarında
  birlikte görünüyor; tablolardaki soru sayılarından da tahmin edilebilir.
- `mypy` bağlı değil; denemede yalnızca tür açıklaması düzeyinde uyarılar verdi.
- Eş anlamlı ifade, kelime sırası ve Türkçe-İngilizce karışık sorgular henüz üretilmiyor; bunlar
  anlamı değiştirebileceği için insan onayı ister.

## Sıradaki görev: kendi projeni kolayca bağlamak

Hedef, herkesin kendi Türkçe RAG projesinde kullanabileceği açık kaynak bir araç. Bugün bir projeyi
bağlamak için üç dosya yazmak ve köprü anlaşmasını bilmek gerekiyor. Son sınavın 2. bölümündeki
altı aday da bu yeni yolla bağlanacak; böylece sınav, kullanıcının yaşayacağı akışı ölçecek.

Kabul ölçütleri:

1. Kullanıcı en çok iki şey verir: arama işlevi ve soru dosyası (soru, doğru parça).
2. Bilgisayardaki klasörle çalışır; GitHub'a yüklemek gerekmez. Belge ve sorular dışarı gitmez.
3. Eksik ya da hatalı girdide ne yapılacağını düz Türkçe söyler.
4. Soru sayısı yetersizse ölçümden önce uyarır.
5. Bağlı en az iki proje yeni yolla da bağlanır ve sıralamalar eski köprüyle birebir aynıdır.
6. README'deki adımlar temiz bir bilgisayar kopyasında baştan sona denenir.

Önceki görev (aday taraması) bitti: altı aday kâğıt üzerinde uygun, henüz çalıştırılmadı.

`turkish-rag-eval` hibritinin eksik karşılaştırması da yapıldı: köprü, projenin kendi arayüzüyle 58
sorunun 58'inde aynı ilk 10 parçayı veriyor. Projenin yayımladığı sonuçla 58 sorunun 56'sı aynı;
nDCG@10 0,614, yayımlanan 0,613. İki sorudaki farkın nedeni araştırılmadı.
