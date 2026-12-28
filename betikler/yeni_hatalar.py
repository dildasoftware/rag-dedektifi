"""Uzayan harf, ayrı yazılan kelime, kısa kelime ve iki harf hatası. Kural: docs/yeni-hatalar.md

uv run python betikler/yeni_hatalar.py
"""

from collections import Counter
from pathlib import Path
from statistics import mean

from soru_yakinligi import SISTEMLER

from rag_dedektifi.compare import signed_rank_p
from rag_dedektifi.dataset import load_dataset
from rag_dedektifi.fixes import TARGETED_FIX_FOR, with_query_fixes
from rag_dedektifi.local import build_dataset, open_local
from rag_dedektifi.projects import load_project, open_search
from rag_dedektifi.variations import EXTRA_COMPONENTS, combine, known_words

SEEDLER = range(3001, 3006)
YENI_PROJELER = ("79", "95")  # 3. sınavın kelime aramaları; sınav bitti
SINIR, EN_COK_ZARAR, ILK = 0.05 / 4, 0.02, 5
BIRLESIK = ("harf_eksik", "gundelik", "noktalamasiz", "kucuk_harf", "ascii")
DUZELTMELER = {ad: TARGETED_FIX_FOR[ad] for ad in EXTRA_COMPONENTS}


# --- Ölçüm --------------------------------------------------------------------------------------
def olc(veri, arama):
    bilinen, bellek = known_words(veri), {}
    sorular = [q for q in veri.queries.values() if q.split == "kesif" and q.status != "reddedildi"]
    # Karşılaştırılan yol aracın bugünkü yazım düzeltmesi; yeni yol ona eklenen adımla birlikte.
    yollar = {
        ad: with_query_fixes(veri.corpus, arama, fixes)
        for ad, fixes in {
            None: ("yazim_duzeltme",),
            **{a: (d,) for a, d in DUZELTMELER.items()},
        }.items()
    }

    def bulundu(soru, metin, yol=arama):
        if (id(yol), soru.id, metin) not in bellek:
            ilk = [i for i, _ in yol.search(metin, limit=10)][:ILK]
            bellek[id(yol), soru.id, metin] = not veri.qrels[soru.id].isdisjoint(ilk)
        return bellek[id(yol), soru.id, metin]

    bulunan = [q for q in sorular if bulundu(q, q.text)]
    n, sonuc = len(bulunan), {}
    for ad in EXTRA_COMPONENTS:
        say = Counter()
        for seed in SEEDLER:
            for q in bulunan:
                metin = combine(q, (ad,), bilinen, seed)
                say["degisen"] += metin != q.text
                say["kayip"] += not bulundu(q, metin)
                eski, yeni = bulundu(q, metin, yollar[None]), bulundu(q, metin, yollar[ad])
                say["eski_kayip"] += not eski
                say["duzelen"] += yeni and not eski
                say["yeni_kayip"] += eski and not yeni
        s = {k: say[k] / len(SEEDLER) for k in ("degisen", "kayip", "eski_kayip", "duzelen")}
        s["yeni_kayip"] = say["yeni_kayip"] / len(SEEDLER)
        # Düzgün yazımda bütün sorular: yeni adımın, eski düzeltmeye göre kazandırdığı ve bozduğu.
        duzgun = [
            (bulundu(q, q.text, yollar[None]), bulundu(q, q.text, yollar[ad])) for q in sorular
        ]
        s["kazanilan"] = sum(y and not e for e, y in duzgun)
        s["bozulan"] = sum(e and not y for e, y in duzgun)
        sonuc[ad] = s

    def kayip(bilesenler):
        return mean(
            sum(not bulundu(q, combine(q, bilesenler, bilinen, seed)) for q in bulunan)
            for seed in SEEDLER
        )

    en_kotu = max(kayip((b,)) for b in BIRLESIK)
    return n, len(sorular), sonuc, (en_kotu / n, kayip(BIRLESIK) / n)


def karar(onarim, zarar, kazanc, soru):
    """`onarim`: proje başına net onarılan oran. Ötekiler bütün projelerin toplam soru sayıları."""
    p, ortalama = signed_rank_p([round(o, 9) for o in onarim]), mean(onarim)
    uygun = p < SINIR and ortalama > 0 and zarar <= EN_COK_ZARAR * soru and kazanc >= zarar
    return (
        f"{'EKLENİR' if uygun else 'EKLENMEZ'}: ortalama net onarım {100 * ortalama:+.1f} puan, "
        f"p = {p:.4f}; düzgün yazımda {kazanc} kazanılan, {zarar} bozulan / {soru}"
    )


def birlesik_karar(ciftler):
    asan = sum(round(b - t, 9) >= 0.05 for t, b in ciftler)
    return (
        f"{'EKLENİR' if asan >= 7 else 'EKLENMEZ'}: {asan} / {len(ciftler)} projede birleşik "
        "kayıp, bileşenlerinin en kötüsünden en az 5 puan büyük"
    )


def projeler():
    for klasor, (ad, arama_adi) in SISTEMLER.items():
        veri = load_dataset(Path("data") / ad)
        with open_search(load_project(Path("projeler") / klasor), arama_adi, veri.corpus) as arama:
            yield ad, veri, arama
    for no in YENI_PROJELER:
        klasor = Path("dis/sinav3") / no
        with open_local(klasor) as arama:
            yield (
                f"no {no}",
                build_dataset(arama.passages(), klasor / "dedektif/sorular.csv"),
                arama,
            )


def main():
    hepsi = []
    for ad, veri, arama in projeler():
        n, soru, sonuc, birlesik = olc(veri, arama)
        hepsi.append((n, soru, sonuc, birlesik))
        print(f"{ad}: {n} bulunan / {soru} soru")
        for bozulma, s in sonuc.items():
            print(f"  {bozulma:12} " + "  ".join(f"{k} {v:g}" for k, v in s.items()))
        print(
            f"  birleşik     en kötü tekli %{100 * birlesik[0]:.1f}  "
            f"birlikte %{100 * birlesik[1]:.1f}",
            flush=True,
        )
    print()
    for bozulma in EXTRA_COMPONENTS:
        s = [(n, sonuc[bozulma]) for n, _, sonuc, _ in hepsi]
        print(
            f"{bozulma:12}",
            karar(
                [(x["duzelen"] - x["yeni_kayip"]) / n for n, x in s],
                sum(x["bozulan"] for _, x in s),
                sum(x["kazanilan"] for _, x in s),
                sum(soru for _, soru, _, _ in hepsi),
            ),
        )
    print(f"{'birleşik':12}", birlesik_karar([b for *_, b in hepsi]))


if __name__ == "__main__":
    main()
