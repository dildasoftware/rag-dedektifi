"""Kurgusal bir kütüphanenin kuralları ve basit bir kelime araması.

Arama bilerek sık yapılan iki hatayı taşır: Python'un lower() işlevi Türkçe büyük harfleri doğru
çevirmez (I → i, İ → iki karakter) ve Türkçe harfsiz yazım ("odunc") hiç düşünülmemiştir.
"""

import re

KURALLAR = {
    "uyelik-1": "Kütüphaneye üye olmak için kimlik kartı ve doldurulmuş başvuru formu yeterlidir.",
    "uyelik-2": "Üyelik ücretsizdir ve her yıl ocak ayında yenilenir.",
    "uyelik-3": "On iki yaşından küçük çocukların üyeliğini velisi yapar.",
    "odunc-1": "Üyeler aynı anda en çok beş kitap ödünç alabilir.",
    "odunc-2": "Ödünç süresi on beş gündür ve bir kez uzatılabilir.",
    "odunc-3": "Sözlükler ve ansiklopediler ödünç verilmez, yalnızca salonda okunur.",
    "gecikme-1": "Geç getirilen her kitap için günlük bir lira gecikme bedeli alınır.",
    "gecikme-2": "Gecikme bedeli ödenmeden yeni kitap verilmez.",
    "gecikme-3": "Hastalık raporu olan üyelerden gecikme bedeli istenmez.",
    "kayip-1": "Kaybolan kitabın aynısı alınır ya da güncel fiyatı ödenir.",
    "kayip-2": "Yırtılan veya ıslanan kitaplar onarım bölümüne bildirilir.",
    "kayip-3": "Kaybolan üye kartı yerine yenisi iki gün içinde hazırlanır.",
    "saat-1": "Kütüphane hafta içi sabah dokuzda açılır, akşam sekizde kapanır.",
    "saat-2": "Cumartesi günleri öğleden sonra dörtte kapanır, pazar günleri kapalıdır.",
    "saat-3": "Sınav haftalarında okuma salonu gece yarısına kadar açık kalır.",
    "salon-1": "Okuma salonunda yüksek sesle konuşulmaz ve telefonlar sessize alınır.",
    "salon-2": "Salona kapaklı su şişesi dışında yiyecek ve içecek sokulmaz.",
    "salon-3": "Yarım saatten uzun boş bırakılan masa başka okuyucuya verilir.",
    "oda-1": "Grup çalışma odaları en az üç kişi için ayrılır.",
    "oda-2": "Oda ayırma işlemi bir gün önceden danışmadan yapılır.",
    "oda-3": "Çalışma odasına on dakika geç kalan grubun hakkı düşer.",
    "bilgisayar-1": "Bilgisayarlar kişi başı bir saat kullanılabilir.",
    "bilgisayar-2": "Yazıcıdan alınan her sayfa çıktı için elli kuruş ödenir.",
    "bilgisayar-3": "Kablosuz ağ şifresi üye kartının arkasında yazar.",
    "bagis-1": "Bağışlanan kitaplar önce seçici kurul tarafından incelenir.",
    "bagis-2": "Ders kitapları ve eski dergiler bağış olarak kabul edilmez.",
    "bagis-3": "Bağış yapanlara isteğe bağlı teşekkür belgesi gönderilir.",
    "cocuk-1": "Çocuk bölümünde her çarşamba masal saati düzenlenir.",
    "cocuk-2": "Oyuncaklar çocuk bölümünden dışarı çıkarılmaz.",
    "cocuk-3": "Yedi yaşından küçükler bölüme bir yetişkinle girer.",
    "engelli-1": "Görme engelli okuyucular için sesli kitap ve kabartma yazılı eser bulunur.",
    "engelli-2": "Tekerlekli sandalye için giriş yan kapıdaki rampadandır.",
    "engelli-3": "Evden çıkamayan üyelere kitaplar ayda bir kapıya götürülür.",
    "etkinlik-1": "Yazar söyleşileri ayın son cuma günü konferans salonunda yapılır.",
    "etkinlik-2": "Etkinliklere katılım için internetten kayıt olmak gerekir.",
    "etkinlik-3": "Kitap kulübü iki haftada bir perşembe akşamı toplanır.",
}


def kelimeler(metin):
    # İlk beş harf: ekler yüzünden "kitaplar" ile "kitabı" ayrı kalmasın.
    return {kelime[:5] for kelime in re.findall(r"\w+", metin.lower())}


def ara(soru, kac):
    sorulan = kelimeler(soru)
    puan = {kimlik: len(sorulan & kelimeler(metin)) for kimlik, metin in KURALLAR.items()}
    bulunan = [kimlik for kimlik in KURALLAR if puan[kimlik]]
    return sorted(bulunan, key=lambda kimlik: -puan[kimlik])[:kac]
