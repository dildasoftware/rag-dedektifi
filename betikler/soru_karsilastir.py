"""Bizim yazdığımız sorular aracı projenin kendi soruları gibi mi konuşturuyor? docs/soru-yazma.md

    uv run python betikler/soru_karsilastir.py <proje> <sorular.csv> <denetim.csv>

Sorular ve insan denetimi (soru, karar: olur / olmaz) git'e kaydedilmemişse ya da denetim geçmemişse
hiçbir bozuk soru aranmaz.
"""

import csv
import random
import sys
from pathlib import Path
from statistics import mean

from soru_olc import kayitli

from rag_dedektifi.fixes import QUERY_FIXES, with_query_fixes
from rag_dedektifi.lab import MIN_LOSS, VERIFY_SEEDS, Lab, Verdict
from rag_dedektifi.local import FOLDER, build_dataset, open_local
from rag_dedektifi.metrics import wilson_interval
from rag_dedektifi.variations import COMPONENTS

DENETLENEN, EN_COK_OLMAZ = 10, 1
KARISTIRMA, SINIR = 10_000, 0.05


def denetim_sorunu(sorular, denetim):
    """Dilara'nın denetimi geçtiyse None, geçmediyse nedeni."""
    kararlar = [satir["karar"].strip() for satir in denetim]
    if len(denetim) != DENETLENEN or not set(kararlar) <= {"olur", "olmaz"}:
        return f"denetimde {DENETLENEN} soru ve yalnızca olur / olmaz bulunmalı"
    if (sayi := kararlar.count("olmaz")) > EN_COK_OLMAZ:
        return f"{sayi} soru olmaz; bütün sorular yeniden yazılmalı"
    eldeki = {satir["soru"] for satir in sorular}
    for satir, karar in zip(denetim, kararlar, strict=True):
        if (satir["soru"] in eldeki) != (karar == "olur"):
            return f"'{satir['soru']}' için karar uygulanmamış"
    return None


def kayiplar(arama, sorular):
    """Düzgün yazımda bulunan her soru için, bozulma başına kaybolma oranı."""
    veri = build_dataset(arama.passages(), sorular)
    lab = Lab(
        veri,
        lambda duzeltmeler: with_query_fixes(veri.corpus, arama, duzeltmeler),
        "kesif",
        seed=0,
        fixes=QUERY_FIXES,
    )
    tablo = {soru.text: dict.fromkeys(COMPONENTS, 0.0) for soru in lab.found}
    for ad in COMPONENTS:
        for seed in VERIFY_SEEDS:
            for metin, _ in lab.lost_examples((ad,), seed):
                tablo[metin][ad] += 1 / len(VERIFY_SEEDS)
    return list(tablo.values())


def oranlar(tablo):
    return {ad: mean(satir[ad] for satir in tablo) for ad in COMPONENTS}


def fark(a, b):
    a, b = oranlar(a), oranlar(b)
    return mean(abs(a[ad] - b[ad]) for ad in COMPONENTS)


def karistirma_p(a, b, tekrar=KARISTIRMA, seed=704):
    """Soruların kaynağı önemsiz olsaydı en az bu kadar fark ne sıklıkta çıkardı?"""
    rng, hepsi, gercek = random.Random(seed), [*a, *b], fark(a, b)
    asan = 0
    for _ in range(tekrar):
        rng.shuffle(hepsi)
        asan += fark(hepsi[: len(a)], hepsi[len(a) :]) >= gercek - 1e-12
    return (asan + 1) / (tekrar + 1)


def net_aciklar(tablo):
    """Aracın DOĞRULANDI dediği ölçüt: kayıp en az %10 ve güven aralığının altı en az %5."""
    n = len(tablo)
    sonuc = {ad: Verdict(n, oran * n) for ad, oran in oranlar(tablo).items()}
    return [ad for ad, v in sonuc.items() if v.is_real and v.is_certain]


def gizlenen(aciklar, bizim):
    """Bizim sorularımızın "önemli bir kayıp yok" dedirteceği net açıklar."""
    n, oran = len(bizim), oranlar(bizim)
    return [ad for ad in aciklar if wilson_interval(oran[ad] * n, n)[1] < MIN_LOSS]


def karar(aciklar, saklanan, soru):
    if wilson_interval(0, soru)[1] >= MIN_LOSS:  # hiç kayıp olmasa bile "gizleniyor" denemezdi
        return f"SINANAMADI: bulunan {soru} soru, gizlenen açığı yakalamaya yetmez"
    if not aciklar:
        return "SINANAMADI: projenin kendi sorularında net açık yok"
    if saklanan:
        return f"GEÇMEDİ: sorularımız şu açıkları gizliyor: {', '.join(saklanan)}"
    return f"GEÇTİ: {len(aciklar)} net açığın hiçbiri gizlenmiyor"


def oku(yol):
    with yol.open(encoding="utf-8", newline="") as dosya:
        return list(csv.DictReader(dosya))


def main(proje, sorular, denetim):
    for yol in (sorular, denetim):
        if not yol.exists() or not kayitli(yol.resolve()):
            raise SystemExit(f"{yol} git'e kaydedilmemiş; bozuk soru aranmadı.")
    if sorun := denetim_sorunu(oku(sorular), oku(denetim)):
        raise SystemExit(f"İnsan denetimi geçmedi: {sorun}. Bozuk soru aranmadı.")
    with open_local(proje) as arama:
        kendi = kayiplar(arama, proje / FOLDER / "sorular.csv")
        bizim = kayiplar(arama, sorular)
    a, b, aciklar = oranlar(kendi), oranlar(bizim), net_aciklar(kendi)
    print(f"{'bozulma':22}projenin ({len(kendi)})  bizim ({len(bizim)})")
    for ad in sorted(COMPONENTS, key=lambda ad: -a[ad]):
        print(f"{ad:22}{a[ad]:12.1%}{b[ad]:12.1%}{'  net açık' if ad in aciklar else ''}")
    print(f"\nAna ölçü   {karar(aciklar, gizlenen(aciklar, bizim), len(bizim))}")
    p = karistirma_p(kendi, bizim)
    sonuc = "soru kaynağı kaybı değiştiriyor" if p < SINIR else "fark gösterilemedi"
    print(f"İkinci ölçü  ortalama fark {100 * fark(kendi, bizim):.1f} puan, p = {p:.4f}: {sonuc}")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:4]))
