"""Üçüncü sınavın ölçüsü, rakibi, kararı ve benzetimi. Kurallar: docs/ucuncu-sinav.md

    benzetim                uydurma projelerle geçme oranı
    olc <proje> <çıktı>     araçtan saklanan soruların her bozulma ve düzeltmedeki etkisi
    karar <klasör> <sayı>   bütün ölçümler tamamsa kararı yazar

Soruları `yeni_sinav.py ayir` böler; arada kullanıcının komutu bir kez çalışır:
rag-dedektifi inspect <proje> --seed 621

Soru: aracı bir projede çalıştırmak, o projeyi ölçmeden "benzer projeler şöyledir" demekten daha
iyi bir tahmin veriyor mu? Doğru yerde susmak da sayılır.
"""

import re
import sys
import tomllib
from pathlib import Path
from statistics import mean, median

import numpy as np
from tahmin_sinavi import HAVUZ, json, ornekle, tahmin_farki
from yeni_sinav import BILDIRILDI, SINIR, olc

from rag_dedektifi.compare import signed_rank_p
from rag_dedektifi.fixes import QUERY_FIXES, TARGETED_FIXES

EN_AZ_TUR = 4  # rakip, aynı arama türünden en az bu kadar başka projeyle kurulur
ILK_BAKIS, EN_AZ_SON, SON_BAKIS = 8, 12, 15
# `test` kaybı beş denemenin ortalaması. Rastgele bozulmalarda bunun varyansı tek denemeninkinden
# küçük; oranlar eldeki dokuz soru setinde ölçüldü. Yazılmayanlarda 1: tekrar bir şey değiştirmiyor.
TEKRAR_ETKISI = {
    "harf_eksik": 0.37,
    "harf_yer_degistirme": 0.41,
    "komsu_tus": 0.39,
    "bosluk_eksik": 0.37,
    "kismi_ascii": 0.58,
}
ILK_SINIR, SON_SINIR = 0.01, 0.04  # toplam yanılma payı en çok 0,05
SEED = 621
EN_AZ_ONARIM = 6  # ikinci ölçü, en az bu kadar projede onarım önerisi varsa bakılır


def rakip(ad, olcumler, turler):
    """Sınavdaki öteki projelerin ortanca ölçümü: soruları da bizimkiler gibi yazılmış projeler."""
    otekiler = [a for a in olcumler if a != ad]
    ayni = [a for a in otekiler if turler[a] == turler[ad]]
    if len(ayni) >= EN_AZ_TUR:
        otekiler = ayni
    degerler = {}
    for a in otekiler:
        for bozulma, kayip in olcumler[a].items():
            degerler.setdefault(bozulma, []).append(kayip)
    return {bozulma: median(kayiplar) for bozulma, kayiplar in degerler.items()}


def puanlar(olcumler, testler, turler):
    """Proje başına: rakibin karesel hatası eksi aracınki. Artı, aracı çalıştırmak bilgi kattı."""
    sonuc = {}
    for ad in olcumler:
        genel = rakip(ad, olcumler, turler)
        # Hiçbir projede denenmemiş bozulmanın rakibi de yoktur; ikisi için de sayılmaz.
        test = {bozulma: k for bozulma, k in testler[ad].items() if bozulma in genel}
        sonuc[ad] = tahmin_farki(genel, olcumler[ad], test)
    return sonuc


def gecti(degerler, sinir):
    return signed_rank_p([round(d, 9) for d in degerler]) < sinir and mean(degerler) > 0


def sinav(olcumler, testler, turler):
    """(kaç projede karar verildi, geçti mi). Sıra, projelerin önceden yazılmış sırasıdır.

    8'den az proje varsa sınav yapılmaz (None); 12'den azsa yalnızca ilk bakış yapılır.
    """
    adlar = list(olcumler)[:SON_BAKIS]
    if len(adlar) < ILK_BAKIS:
        return len(adlar), None
    bakislar = [(ILK_BAKIS, ILK_SINIR)]
    if len(adlar) >= EN_AZ_SON:
        bakislar.append((len(adlar), SON_SINIR))
    for sayi, sinir in bakislar:
        alt = {ad: olcumler[ad] for ad in adlar[:sayi]}
        if gecti(list(puanlar(alt, testler, turler).values()), sinir):
            return sayi, True
    return bakislar[-1][0], False


def rapordan(bulgular):
    """rapor.json -> aracın kullanıcıya yazdığı, bozulma başına kayıp. Denenmeyen bozulma yoktur."""
    return {
        b["bozulma"][0]: b["kayip"]
        for b in bulgular
        if len(b["bozulma"]) == 1 and not b["duzeltme"]
    }


def onarim_etkisi(test, bulgular):
    """Raporda "yazım hatasını onarıyor" denen düzeltmelerin saklanan sorulardaki ortalama neti."""
    etkiler = [
        test["net"][b["bozulma"][0]][b["duzeltme"][0]]
        for b in bulgular
        if len(b["bozulma"]) == 1 and b["duzeltme_ise_yariyor"] and b["duzeltme_yazimi_onariyor"]
    ]
    return mean(etkiler) if etkiler else None


def arama_turu(ad):
    """`kelime` ya da `modelli`; anlamsal ve hibrit aramaların ikisi de model kullanır."""
    if ad == "ornek":
        return "kelime"
    yol = Path(__file__).resolve().parent.parent / "sinav" / ad / "aday.toml"
    tur = tomllib.loads(yol.read_text(encoding="utf-8"))["tur"]
    return "kelime" if tur == "kelime" else "modelli"


def oku(klasor, sayi):
    """<aday>-test/test.json ve <aday>-621/rapor.json; projeler kura sırasıyla. Eksikse durur."""
    testler = {y.parent.name.removesuffix("-test"): y for y in klasor.rglob("test.json")}
    raporlar = {y.parent.name.removesuffix(f"-{SEED}"): y for y in klasor.rglob("rapor.json")}
    if set(testler) != set(raporlar) or len(testler) != sayi:
        eksik = sorted(set(testler) ^ set(raporlar))
        sys.exit(f"HATA eksik ölçüm; sonuç yazılmadı. Proje: {len(testler)}, eksik: {eksik}")
    adlar = sorted(testler, key=lambda ad: int((re.findall(r"\d+$", ad) or [0])[0]))
    return tuple(
        {ad: json.loads(yollar[ad].read_text("utf-8")) for ad in adlar}
        for yollar in (testler, raporlar)
    )


def karar(klasor, sayi):
    testler, raporlar = oku(klasor, sayi)
    turler = {ad: arama_turu(ad) for ad in testler}
    olcumler = {ad: rapordan(rapor) for ad, rapor in raporlar.items()}
    kayiplar = {ad: test["kayip"] for ad, test in testler.items()}
    puan = puanlar(olcumler, kayiplar, turler) if len(testler) > 1 else {}
    for ad, test in testler.items():
        print(f"\n{ad} ({turler[ad]}): saklanan {test['soru']} sorunun {test['bulunan']} tanesi")
        print("  düzgün yazımda bulundu. Kayıp: araç / saklanan sorular")
        for bozulma, kayip in sorted(test["kayip"].items(), key=lambda s: -s[1]):
            arac = olcumler[ad].get(bozulma)
            yazi = "denenmedi" if arac is None else f"%{100 * arac:.1f}"
            print(f"  {bozulma:20} {yazi:>9} / %{100 * kayip:.1f}")
        if ad in puan:
            print(f"  puan {puan[ad]:+.5f}")
    bakilan, sonuc = sinav(olcumler, kayiplar, turler)
    print(f"\nAna ölçü, {bakilan} projede karar verildi")
    if sonuc is None:
        print("  KARAR: sınav yapılmadı, proje sayısı yetersiz; kanıtlanmadı")
        return
    alt = list(testler)[:bakilan]
    degerler = list(puanlar({a: olcumler[a] for a in alt}, kayiplar, turler).values())
    p = signed_rank_p([round(d, 9) for d in degerler])
    print(f"  ortalama puan {mean(degerler):+.5f}; p = {p:.4f}")
    if sonuc:
        print("  KARAR: görülmemiş projelerde de geçerli")
    elif len(testler) < EN_AZ_SON:
        print(f"  KARAR: henüz kanıtlanmadı; {SON_BAKIS} projeye kadar devam edilebilir")
    else:
        print("  KARAR: kanıtlanmadı")
    print("\nİkinci ölçü, onardığı yazılan düzeltmeler")
    etkiler = {ad: onarim_etkisi(testler[ad], raporlar[ad]) for ad in alt}
    etkiler = {ad: etki for ad, etki in etkiler.items() if etki is not None}
    for ad, etki in etkiler.items():
        print(f"  {ad:10} {100 * etki:+.1f} puan")
    if not sonuc:
        print("  KARAR: sınanmadı, çünkü ana ölçü geçmedi")
    elif len(etkiler) < EN_AZ_ONARIM:
        print(f"  KARAR: sınanmadı; {len(etkiler)} projede öneri var, {EN_AZ_ONARIM} gerekiyor")
    else:
        p = signed_rank_p([round(e, 9) for e in etkiler.values()])
        iyi = p < SINIR and mean(etkiler.values()) > 0
        print(f"  p = {p:.4f}. KARAR: {'geçerli' if iyi else 'kanıtlanmadı'}")
    print("\nBilgi için: saklanan sorularda da en az %5 kaybettiren bulgular")
    for etiket in BILDIRILDI:
        bulgu = [
            kayiplar[ad][b["bozulma"][0]] >= SINIR
            for ad in alt
            for b in raporlar[ad]
            if b["karar"] == etiket and len(b["bozulma"]) == 1 and not b["duzeltme"]
        ]
        print(f"  {etiket}: {sum(bulgu)} / {len(bulgu)}")


def tekrarli_ornekle(rng, oranlar, soru):
    etkin = {ad: round(soru / TEKRAR_ETKISI.get(ad, 1)) for ad in oranlar}
    return {ad: rng.binomial(etkin[ad], oran) / etkin[ad] for ad, oran in oranlar.items()}


def uydur(rng, havuz, sayi, kesif, test, kat=1.0, bilgisiz=False):
    """Eski projelere benzeyen `sayi` proje. `kat`, soruların ne kadar daha kırılgan olduğu."""
    olcumler, testler, turler = {}, {}, {}

    def gercek(tur):
        proje = havuz[tur][rng.integers(len(havuz[tur]))]
        return {ad: min(0.95, k * kat * rng.uniform(0.7, 1.3)) for ad, k in proje.items()}

    for ad in range(sayi):
        turler[ad] = tur = str(rng.choice(list(havuz)))
        kayip = gercek(tur)
        # Bilgisiz araç bu projeyi değil, aynı türden rastgele başka birini ölçmüş gibi davranır.
        olcumler[ad] = ornekle(rng, gercek(tur) if bilgisiz else kayip, kesif)
        testler[ad] = tekrarli_ornekle(rng, kayip, test)
    return olcumler, testler, turler


def benzetim(kesif, test, kat, bilgisiz=False, tekrar=1000, seed=0, sayi=SON_BAKIS):
    """(geçme oranı, ortalama proje sayısı)"""
    rng, havuz = np.random.default_rng(seed), json.loads(HAVUZ.read_text(encoding="utf-8"))
    sonuc = [sinav(*uydur(rng, havuz, sayi, kesif, test, kat, bilgisiz)) for _ in range(tekrar)]
    return mean(bool(g) for _, g in sonuc), mean(n for n, _ in sonuc)


def benzetim_tablosu():
    print("bulunan soru (keşif/test)  kırılganlık  geçme  ortalama proje  bilgisiz araç geçer")
    for kesif, test in ((40, 20), (67, 33), (80, 40)):
        for kat in (1.0, 1.5, 2.0):
            oran, proje = benzetim(kesif, test, kat)
            yanlis, _ = benzetim(kesif, test, kat, bilgisiz=True)
            print(
                f"{kesif + test:4} ({kesif}/{test}) {kat:14} {oran:12.0%} {proje:10.1f}"
                f" {yanlis:14.1%}",
                flush=True,
            )
    print("\n100 soruyla (67/33), daha az proje bulunursa; kırılganlık 1 / 1,5 / 2")
    for sayi in (8, 12, 13, 14):
        oranlar = [benzetim(67, 33, kat, sayi=sayi)[0] for kat in (1.0, 1.5, 2.0)]
        print(f"{sayi:3} proje " + " ".join(f"{o:6.0%}" for o in oranlar), flush=True)


if __name__ == "__main__":
    komut, *kalan = sys.argv[1:] or [""]
    if komut == "benzetim":
        benzetim_tablosu()
    elif komut == "olc" and len(kalan) == 2:
        olc(Path(kalan[0]), Path(kalan[1]), QUERY_FIXES | TARGETED_FIXES)
    elif komut == "karar" and len(kalan) == 2:
        karar(Path(kalan[0]), int(kalan[1]))
    else:
        sys.exit(__doc__)
