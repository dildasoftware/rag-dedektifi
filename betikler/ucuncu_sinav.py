"""Üçüncü sınavın ölçüsü, rakibi, kararı ve benzetimi. Kurallar: docs/ucuncu-sinav.md

    uv run python betikler/ucuncu_sinav.py benzetim

Soru: aracı bir projede çalıştırmak, o projeyi ölçmeden "benzer projeler şöyledir" demekten daha
iyi bir tahmin veriyor mu? Doğru yerde susmak da sayılır.
"""

import sys
from statistics import mean, median

import numpy as np
from tahmin_sinavi import HAVUZ, json, ornekle, tahmin_farki

from rag_dedektifi.compare import signed_rank_p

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


if __name__ == "__main__":
    if sys.argv[1:] != ["benzetim"]:
        sys.exit(__doc__)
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
