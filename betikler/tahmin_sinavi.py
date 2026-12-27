"""Üçüncü sınavın ölçüsü ve ilk benzetimi; geçerli rakip ve karar ucuncu_sinav.py içinde.

    uv run python betikler/tahmin_sinavi.py benzetim

Soru: aracı bir projede çalıştırmak, o projeyi hiç ölçmeden "tipik bir proje şöyledir" demekten
daha iyi bir tahmin veriyor mu? Her projede hesaplanır; aracın doğru yerde susması da sayılır.
"""

import json
import sys
from pathlib import Path
from statistics import mean, median

import numpy as np

from rag_dedektifi.compare import signed_rank_p

HAVUZ = Path(__file__).resolve().parent.parent / "sinav" / "genel_kayiplar.json"
# 2. bölümdeki projelerin keşif ve test soru sayıları (düzgün yazımda bulunanlar).
SORU_SAYILARI = [(175, 90), (123, 62), (50, 23), (79, 39), (33, 16), (43, 21), (51, 26), (24, 14)]
SINIR = 0.05


def genel_tahmin(projeler):
    """Projeyi ölçmeden yapılan tahmin: önceki projelerde bozulma başına ortanca kayıp.

    Ortalama daha zayıf bir rakip olurdu: çok kırılgan tek bir proje onu şişiriyor.
    """
    return {ad: median(p[ad] for p in projeler) for ad in projeler[0]}


def tahmin_farki(genel, arac, test):
    """Genel tahminin karesel hatası eksi aracınki; artıysa aracı çalıştırmak bilgi katmış.

    Karesel hata seçildi: `test` bölümünün örnekleme gürültüsü iki tahmine de beklentide aynı
    kadar eklenir, farkta birbirini götürür. Araç bir bozulmayı ölçemediyse fark 0 sayılır.
    """
    return mean((genel[ad] - k) ** 2 - (arac.get(ad, genel[ad]) - k) ** 2 for ad, k in test.items())


def gecti(farklar):
    return signed_rank_p([round(f, 9) for f in farklar]) < SINIR and mean(farklar) > 0


def ornekle(rng, oranlar, soru):
    return {ad: rng.binomial(soru, oran) / soru for ad, oran in oranlar.items()}


def uydurma_proje(rng, havuz, bilgisiz, soru_sayilari):
    """Gerçek kayıpları önceki bir projeninki gibi olan proje. Genel tahmin o projeyi görmez."""
    tur = str(rng.choice(list(havuz)))
    no = int(rng.integers(len(havuz[tur])))
    otekiler = [p for i, p in enumerate(havuz[tur]) if i != no]
    kesif, test = soru_sayilari[rng.integers(len(soru_sayilari))]
    # Bilgisiz araç, inceldiği projeyi değil rastgele başka birini ölçmüş gibi davranır.
    olculen = otekiler[rng.integers(len(otekiler))] if bilgisiz else havuz[tur][no]
    return tahmin_farki(
        genel_tahmin(otekiler),
        ornekle(rng, olculen, kesif),
        ornekle(rng, havuz[tur][no], test),
    )


def gecme_orani(proje_sayisi, bilgisiz=False, tekrar=1000, seed=0, sorular=SORU_SAYILARI):
    rng, havuz = np.random.default_rng(seed), json.loads(HAVUZ.read_text(encoding="utf-8"))
    sinavlar = (
        [uydurma_proje(rng, havuz, bilgisiz, sorular) for _ in range(proje_sayisi)]
        for _ in range(tekrar)
    )
    return sum(gecti(farklar) for farklar in sinavlar) / tekrar


if __name__ == "__main__":
    if sys.argv[1:] != ["benzetim"]:
        sys.exit(__doc__)
    print("proje   geçme oranı   bilgisiz araçta")
    for n in (8, 12, 16, 20, 24):
        print(f"{n:5} {gecme_orani(n):12.1%} {gecme_orani(n, bilgisiz=True):16.1%}", flush=True)
    print("\nProje başına keşif / test sorusu artarsa geçme oranı")
    print("soru     " + "".join(f"{n:>4} proje" for n in (6, 8, 10, 12)))
    for soru in (60, 100, 150, 200):
        oranlar = [gecme_orani(n, sorular=[(soru, soru)]) for n in (6, 8, 10, 12)]
        print(f"{soru:3}/{soru:<3}  " + "".join(f"{o:10.0%}" for o in oranlar), flush=True)
