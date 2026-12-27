"""Yazılan soruları düzgün yazımda bir kez arar: docs/soru-yazma.md

    uv run python betikler/soru_olc.py <proje> <sorular.csv>

Soru dosyası git'e kaydedilmemişse ya da kayıttan sonra değişmişse arama yapmaz: sonucu gören,
soruyu sessizce değiştiremez. Projenin kendi sorularını açmaz; yalnızca sayıları yazar.
"""

import csv
import subprocess
import sys
from pathlib import Path

from soru_denetle import uslup
from soru_kayit import gonderilmis, ozet

from rag_dedektifi.local import open_local

ILK = 5


def kayitli(yol):
    """Dosya git'te ve değişmemiş mi? Depoda değilse özeti GitHub'daki kayıtta mı?"""

    def git(*komut):
        return subprocess.run(["git", *komut, "--", yol.name], cwd=yol.parent, capture_output=True)

    if git("ls-files", "--error-unmatch").returncode == 0:
        return git("diff", "--quiet", "HEAD").returncode == 0
    return yol.exists() and ozet(yol) in gonderilmis()


def main(proje, sorular):
    if not kayitli(sorular.resolve()):
        raise SystemExit(f"{sorular} git'e kaydedilmemiş; önce soruları kaydedin, sonra ölçün.")
    with sorular.open(encoding="utf-8", newline="") as dosya:
        satirlar = list(csv.DictReader(dosya))
    sayim = {}
    with open_local(proje) as arama:
        arama.passages()  # arama sonuçları bu kimliklerle denetlenir
        for satir in satirlar:
            bulunan = {kimlik for kimlik, _ in arama.search(satir["soru"], ILK)}
            for ad in (uslup(satir["dogru"]), "toplam"):
                dogru, hepsi = sayim.get(ad, (0, 0))
                sayim[ad] = (dogru + (satir["dogru"] in bulunan), hepsi + 1)
    for ad, (dogru, hepsi) in sorted(sayim.items()):
        print(f"{ad:7} doğru parça ilk {ILK}'te: {dogru} / {hepsi} (%{100 * dogru / hepsi:.0f})")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
