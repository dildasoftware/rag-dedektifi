"""Yazılan soruları kurallara göre denetler: docs/soru-yazma.md

    uv run python betikler/soru_denetle.py <proje> <taslak.txt> [soru sayısı]
    uv run python betikler/soru_denetle.py <proje> <taslak.txt> iki-uslup

Taslağın her satırı: parça|soru|kanıt; atlanan parçada soru "-", kanıt yerine neden yazılır. Kurala
uyan ilk N soruyu `<taslak klasörü>/sorular.csv` dosyasına yazar.
"""

import csv
import sys
from pathlib import Path

from rag_dedektifi.local import open_local
from rag_dedektifi.questions import STYLES as USLUPLAR
from rag_dedektifi.questions import problems
from rag_dedektifi.questions import shared_ratio as ortak_oran
from rag_dedektifi.questions import style_of as uslup

# İlk denemede üslup yoktu: yalnızca "fazla kolay" sınırı vardı.
USLUPSUZ = (0, 0.60)

__all__ = ["ortak_oran", "sorunlar", "uslup"]


def sorunlar(soru, kanit, parca, secilen=None):
    return problems(soru, kanit, parca, USLUPLAR.get(secilen, USLUPSUZ))


def oku(yol):
    for satir in yol.read_text(encoding="utf-8").splitlines():
        if satir.strip():
            parca, soru, kanit = satir.split("|")
            yield parca, soru, kanit


def main(proje, taslak, sayi=None, iki_uslup=False):
    with open_local(proje) as arama:
        parcalar = arama.passages()
    kimlik = {k.rsplit("_", 1)[-1]: k for k in parcalar} | {k: k for k in parcalar}
    uyan, gorulen, atlanan = [], set(), 0
    for parca, soru, kanit in oku(taslak):
        if soru == "-":
            atlanan += 1
            continue
        secilen = uslup(kimlik[parca]) if iki_uslup else None
        hatalar = sorunlar(soru, kanit, parcalar[kimlik[parca]], secilen)
        if soru in gorulen:
            hatalar.append("aynı soru iki kez")
        gorulen.add(soru)
        if hatalar:
            print(f"[{parca}] {soru}\n    -> {'; '.join(hatalar)}")
        else:
            uyan.append((soru, kimlik[parca]))
    print(f"{len(uyan)} soru kurallara uyuyor, {atlanan} parça atlandı")
    with (taslak.parent / "sorular.csv").open("w", encoding="utf-8", newline="") as dosya:
        csv.writer(dosya).writerows([("soru", "dogru"), *uyan[:sayi]])


if __name__ == "__main__":
    ek = sys.argv[3] if len(sys.argv) > 3 else None
    iki = ek == "iki-uslup"
    main(Path(sys.argv[1]), Path(sys.argv[2]), int(ek) if ek and not iki else None, iki)
