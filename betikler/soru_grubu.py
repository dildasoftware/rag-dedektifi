"""Taslaktaki ilk N soruyu aranmadan önce dondurur. Kurallar: docs/ucuncu-sinav.md

    uv run python betikler/soru_grubu.py <proje> <kaç soru>

Yazım kuralına uymayan tek soru bile varsa dosya yazmaz. Parçalar birbirine biniyorsa kanıt,
yalnızca doğru parçada kalan bölümden seçilmelidir. Önceki grubun soruları aynen kalır;
yeni grup yalnızca sona eklenebilir.
"""

import csv
import sys
from pathlib import Path

from rag_dedektifi.local import open_local
from rag_dedektifi.questions import STYLES, problems, style_of


def grup(taslak, parcalar, sayi, onceki=()):
    """İlk `sayi` dolu satırı (soru, parça) olarak verir; kural dışı ya da değişmiş soruda durur."""
    sira = list(parcalar)
    secilen, hatalar = [], []
    for satir in taslak:
        soru, parca = satir["soru"], satir["parca"]
        if not soru or len(secilen) == sayi:
            continue
        sorunlar = problems(soru, satir["kanit"], parcalar[parca], STYLES[style_of(parca)])
        if soru in {onceki_soru for onceki_soru, _ in secilen}:
            sorunlar.append("aynı soru iki kez")
        kanit = " ".join(satir["kanit"].split())
        yer = sira.index(parca)
        komsular = sira[max(yer - 1, 0) : yer] + sira[yer + 1 : yer + 2]
        if any(kanit in " ".join(parcalar[komsu].split()) for komsu in komsular):
            sorunlar.append("kanıt komşu parçada da geçiyor, doğru parça belirsiz")
        hatalar += [f"{parca}: {sorun}" for sorun in sorunlar]
        secilen.append((soru, parca))
    if hatalar:
        raise SystemExit("Kurala uymayan soru var, dosya yazılmadı:\n" + "\n".join(hatalar))
    if len(secilen) < sayi:
        raise SystemExit(f"Taslakta {len(secilen)} soru var, {sayi} gerekiyor.")
    if secilen[: len(onceki)] != list(onceki):
        raise SystemExit("Önceki grubun soruları değişmiş; dosya yazılmadı.")
    return secilen


def main(proje, sayi):
    klasor = proje / "dedektif"
    with (klasor / "taslak.csv").open(encoding="utf-8-sig", newline="") as dosya:
        taslak = list(csv.DictReader(dosya))
    onceki = []
    if (klasor / "sorular.csv").exists():
        with (klasor / "sorular.csv").open(encoding="utf-8-sig", newline="") as dosya:
            onceki = [(satir["soru"], satir["dogru"]) for satir in csv.DictReader(dosya)]
    with open_local(proje) as arama:
        secilen = grup(taslak, arama.passages(), sayi, onceki)
    with (klasor / "sorular.csv").open("w", encoding="utf-8", newline="") as dosya:
        yazici = csv.writer(dosya, lineterminator="\n")
        yazici.writerow(("soru", "dogru"))
        yazici.writerows(secilen)
    print(f"{sayi} soru donduruldu; {len(onceki)} tanesi önceki gruptan.")


if __name__ == "__main__":
    main(Path(sys.argv[1]), int(sys.argv[2]))
