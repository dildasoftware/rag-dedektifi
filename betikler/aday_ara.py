"""Üçüncü sınavın aday listesini çıkarır ve kurayla sıralar. Kurallar: docs/ucuncu-sinav.md

uv run python betikler/aday_ara.py <çıktı.csv>        `gh` komutuyla giriş yapılmış olmalı
"""

import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

SORGULAR = (
    "Türkçe RAG",
    "Turkish RAG",
    "Türkçe doküman soru cevap",
    "mevzuat RAG",
    "yönetmelik chatbot RAG",
    "Turkish retrieval augmented generation",
)
ILK = 100
ALANLAR = ("sira", "depo", "lisans", "dil", "son_guncelleme", "sorgular", "aciklama")


def ara(sorgu):
    komut = ["gh", "api", "-X", "GET", "search/repositories", "-f", f"q={sorgu}"]
    cevap = json.loads(subprocess.check_output([*komut, "-f", f"per_page={ILK}"]))
    if cevap["incomplete_results"]:
        sys.exit(f"HATA '{sorgu}' araması yarım kaldı; yeniden deneyin")
    return cevap["total_count"], cevap["items"]


def kura(depo):
    return hashlib.sha256(f"900:{depo}".encode()).hexdigest()


def birlestir(sonuclar):
    """{sorgu: depolar} -> kura sırasında, yinelenmeyen satırlar."""
    depolar = {}
    for no, (_, bulunan) in enumerate(sonuclar.items(), 1):
        for d in bulunan:
            depolar.setdefault(d["full_name"], (d, []))[1].append(str(no))
    return [
        {
            "sira": sira,
            "depo": ad,
            "lisans": (d["license"] or {}).get("spdx_id", ""),
            "dil": d["language"] or "",
            "son_guncelleme": d["pushed_at"][:10],
            "sorgular": "+".join(nolar),
            "aciklama": " ".join((d["description"] or "").split()),
        }
        for sira, (ad, (d, nolar)) in enumerate(
            sorted(depolar.items(), key=lambda satir: kura(satir[0])), 1
        )
    ]


def main(cikti):
    if cikti.exists():
        sys.exit(f"HATA {cikti} zaten var; liste bir kez çıkarılır")
    sonuclar = {}
    for sorgu in SORGULAR:
        toplam, sonuclar[sorgu] = ara(sorgu)
        print(f"{sorgu}: {toplam} sonuç, {len(sonuclar[sorgu])} tanesi alındı")
    satirlar = birlestir(sonuclar)
    with cikti.open("w", encoding="utf-8", newline="") as dosya:
        yazici = csv.DictWriter(dosya, ALANLAR, lineterminator="\n")
        yazici.writeheader()
        yazici.writerows(satirlar)
    print(f"{len(satirlar)} farklı depo: {cikti}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
