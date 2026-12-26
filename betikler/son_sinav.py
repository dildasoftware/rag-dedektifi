"""Son sınavın kararı. Kurallar: docs/son-sinav.md. Kullanım: son_sinav.py klasör proje_sayısı

Gözlem birimi projedir: önce seed'lerin, sonra projenin aramalarının ortalaması alınır.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

from rag_dedektifi.compare import signed_rank_p

SEEDLER = set(range(601, 611))
SINIR = 0.05


def acik_farki(kayip, bildirilen):
    """Bildirilen bozulmaların ortalama kaybı eksi bildirilmeyenlerinki."""
    diger = [deger for ad, deger in kayip.items() if ad not in bildirilen]
    return mean(kayip[ad] for ad in bildirilen) - mean(diger)


def proje_degerleri(satirlar):
    """(açık farkları, düzeltme etkileri): proje → değer. Bulgusu olmayan proje listede yoktur."""
    acik, duzeltme = defaultdict(list), defaultdict(list)
    for (proje, _), kosular in satirlar.items():
        farklar = [acik_farki(k["kayip"], k["acik"]) for k in kosular if k["acik"]]
        etkiler = [mean(d["net"] for d in k["duzeltme"]) for k in kosular if k["duzeltme"]]
        if farklar:
            acik[proje].append(mean(farklar))
        if etkiler:
            duzeltme[proje].append(mean(etkiler))
    return tuple({p: mean(v) for p, v in d.items()} for d in (acik, duzeltme))


def holm(p_degerleri):
    """Her soru için: Holm düzeltmesiyle sınırın altında mı?"""
    gecti, sirali = {}, sorted(p_degerleri, key=p_degerleri.get)
    for i, ad in enumerate(sirali):
        onceki = all(gecti.values())
        gecti[ad] = onceki and p_degerleri[ad] < SINIR / (len(sirali) - i)
    return gecti


def oku(klasor):
    satirlar = defaultdict(list)
    for yol in sorted(Path(klasor).rglob("sinav-*.json")):
        d = json.loads(yol.read_text(encoding="utf-8"))
        for kosu in d["kosular"]:
            satirlar[d["veri_seti"], d["arama"]].append({**kosu, "kayip": d["kayip"], "d": d})
    return satirlar


def main(klasor, sistem_sayisi):
    satirlar = oku(klasor)
    eksik = [s for s, k in satirlar.items() if sorted(x["seed"] for x in k) != sorted(SEEDLER)]
    if eksik or len(satirlar) != sistem_sayisi:
        sys.exit(f"HATA eksik ölçüm; sonuç yazılmadı. Sistem: {len(satirlar)}, eksik: {eksik}")
    for (proje, arama), kosular in satirlar.items():
        d = kosular[0]["d"]
        print(f"{proje} / {arama} / {d['bolum']}: {d['bulunan']} / {d['soru']} soru bulundu")
        sayim = defaultdict(int)
        for kosu in kosular:
            for ad in kosu["acik"]:
                sayim[ad] += 1
        for ad, deger in sorted(d["kayip"].items(), key=lambda x: -x[1]):
            print(f"  {ad:20} kayıp %{100 * deger:5.1f}   {sayim[ad]:2} / {len(kosular)} koşuda")
        netler = [n["net"] for k in kosular for n in k["duzeltme"]]
        if netler:
            print(f"  {len(netler)} düzeltme önerisi, ortalama net %{100 * mean(netler):+.1f}")
    olculer = dict(zip(("1. açıklar", "2. düzeltmeler"), proje_degerleri(satirlar), strict=True))
    p = {ad: signed_rank_p([round(x, 6) for x in d.values()]) for ad, d in olculer.items()}
    gecti = holm(p)
    for ad, degerler in olculer.items():
        print(f"\n{ad}: {len(degerler)} proje")
        for proje, deger in degerler.items():
            print(f"  {proje:32} {100 * deger:+6.1f} puan")
        ortalama = mean(degerler.values()) if degerler else 0.0
        karar = gecti[ad] and ortalama > 0
        print(f"  ortalama {100 * ortalama:+.1f} puan; p = {p[ad]:.4f}")
        print(f"  KARAR: {'yeni sorularda da geçerli' if karar else 'kanıtlanmadı'}")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
