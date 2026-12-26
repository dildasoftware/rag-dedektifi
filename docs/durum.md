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
| Kullanıcı iki dosya doldurur (`arama.py`, `sorular.csv`) | Üç dosya ve köprü anlaşması yeni kullanıcı için ağırdı | Python dışı projelerden talep gelmesi |
| `inspect` dil modeli istemez | Önerilen seçici zaten dil modelsiz; kurulum kısalır | Dil modelinin üstünlüğünün kanıtlanması |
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
- `inspect` bütün soruları keşifte kullanır; kullanıcı sonucunu ayrı sorularla sınamıyor.
- `init` yolu yalnızca Python köprüsü ister; Node.js gibi projeler HTTP üzerinden bağlanmalı.
- `mypy` bağlı değil; denemede yalnızca tür açıklaması düzeyinde uyarılar verdi.
- Eş anlamlı ifade, kelime sırası ve Türkçe-İngilizce karışık sorgular henüz üretilmiyor; bunlar
  anlamı değiştirebileceği için insan onayı ister.

## Sıradaki görev: altı adayı kolay yolla bağlamak

Son sınavın 2. bölümü için. Adaylar [son-sinav.md](son-sinav.md) içinde; hiçbiri henüz çalıştırılmadı.

Kabul ölçütleri:

1. Altı adayın her biri `init` / `check` yoluyla bağlanır; kodu okunur, değiştirilmez, sürümü
   sabitlenir.
2. Her birinde düzgün yazımda bulunan en az 20 soru, en az 34 parça var. Karşılamayan elenir, yerine
   aynı ölçütlerle yenisi aranır.
3. Yalnızca düzgün yazım denenir; `inspect` ya da bozuk yazım hiçbir adayda çalıştırılmaz.
4. Bağlanırken yaşanan her zorluk aracı düzeltmek için not edilir.
5. Sınavın kuralları (ölçüler, seed'ler, soru bölümü, SINIRDA etiketinin sınanması) koşudan önce
   yazılır ve onaya sunulur.

Önceki görev (kendi projesini kolay bağlama) bitti. README'deki adımlar, GitHub'dan kurulan araçla
boş bir ortamda baştan sona denendi.

`turkish-rag-eval` hibritinin eksik karşılaştırması da yapıldı: köprü, projenin kendi arayüzüyle 58
sorunun 58'inde aynı ilk 10 parçayı veriyor. Projenin yayımladığı sonuçla 58 sorunun 56'sı aynı;
nDCG@10 0,614, yayımlanan 0,613. İki sorudaki farkın nedeni araştırılmadı.
