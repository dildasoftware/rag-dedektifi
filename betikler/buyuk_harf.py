"""Büyük harf deneyinin sonucu. Kurallar: docs/yontem.md, "Büyük harf kaybının nedeni"."""

import json
import sys
from pathlib import Path
from statistics import mean

from rag_dedektifi.compare import signed_rank_p

SISTEMLER = ("anlamsal-minilm", "hibrit-ilk5-minilm", "anlamsal-bge-m3", "hibrit-ilk5-bge-m3")
EN_AZ_SORU = 20


def farklar(kayip, ciftler):
    """Her veri setinde (a - b) farklarının ortalaması; eksik ölçümü olan set dışarıda kalır."""
    sonuc = {}
    for veri, satir in kayip.items():
        if all(ad in satir for cift in ciftler for ad in cift):
            sonuc[veri] = mean(satir[a] - satir[b] for a, b in ciftler)
    return sonuc


def main(klasor):
    kayip = {}
    for yol in sorted(Path(klasor).glob("*.json")):
        d = json.loads(yol.read_text(encoding="utf-8"))
        yeterli = d["questions"] >= EN_AZ_SORU
        print(
            f"{d['dataset']:32} {d['search']:20} bulunan {d['questions']:4}"
            f"  büyük harf %{100 * d['losses']['buyuk_harf']:5.1f}"
            f"  ascii %{100 * d['losses']['ascii']:5.1f}{'' if yeterli else '  (az soru)'}"
        )
        if yeterli:
            kayip.setdefault(d["dataset"], {})[d["search"]] = d["losses"]["buyuk_harf"]
    minilm, minilm_h, bge, bge_h = SISTEMLER
    for ad, ciftler in {
        "1. anlamsal - hibrit": [(minilm, minilm_h), (bge, bge_h)],
        "2. MiniLM - bge-m3 (anlamsal)": [(minilm, bge)],
    }.items():
        fark = farklar(kayip, ciftler)
        print(f"\n{ad}: {len(fark)} veri seti")
        for veri, deger in fark.items():
            print(f"  {veri:32} {100 * deger:+6.1f} puan")
        if fark:
            print(
                f"  ortalama {100 * mean(fark.values()):+.1f} puan; p = "
                f"{signed_rank_p([round(v, 4) for v in fark.values()]):.4f}"
            )


if __name__ == "__main__":
    main(sys.argv[1])
