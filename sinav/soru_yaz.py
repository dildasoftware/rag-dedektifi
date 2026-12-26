"""Projenin kendi Python'unda çalışır: adayın `sorular()` işlevini soru dosyasına çevirir."""

import csv
import runpy
import sys

sys.path.insert(0, ".")
satirlar = list(runpy.run_path(sys.argv[1])["sorular"]())
with open(sys.argv[2], "w", encoding="utf-8", newline="") as dosya:
    yazici = csv.writer(dosya)
    yazici.writerow(["soru", "dogru"])
    yazici.writerows([soru, "|".join(dogrular)] for soru, dogrular in satirlar)
print(len(satirlar), "soru yazıldı")
