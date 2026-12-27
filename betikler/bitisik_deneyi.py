"""Bitişik kelimeyi ayırmak aramayı onarıyor mu? Kural: docs/bitisik-yazim.md

uv run python betikler/bitisik_deneyi.py
"""

from pathlib import Path
from statistics import mean

from soru_yakinligi import SISTEMLER

from rag_dedektifi.compare import signed_rank_p
from rag_dedektifi.dataset import load_dataset
from rag_dedektifi.fixes import QUERY_FIXES, TARGETED_FIXES, with_query_fixes
from rag_dedektifi.lab import Finding, Lab
from rag_dedektifi.projects import load_project, open_search

SINIR, EN_COK_ZARAR = 0.05, 0.02
ADAY, ESKI = "bitisik_ayirma", "yazim_duzeltme"


def karar(onarim, zarar, kazanc, soru):
    """`onarim`: proje başına net onarılan oran. Ötekiler bütün projelerin toplam soru sayıları."""
    p, ortalama = signed_rank_p([round(o, 9) for o in onarim]), mean(onarim)
    uygun = p < SINIR and ortalama > 0 and zarar <= EN_COK_ZARAR * soru and kazanc >= zarar
    return (
        f"{'EKLENİR' if uygun else 'EKLENMEZ'}: ortalama net onarım {100 * ortalama:+.1f} puan, "
        f"p = {p:.4f}; düzgün yazımda {kazanc} kazanılan, {zarar} bozulan / {soru}"
    )


def main():
    onarim, zarar, kazanc, soru = [], 0, 0, 0
    for klasor, (ad, arama_adi) in SISTEMLER.items():
        veri = load_dataset(Path("data") / ad)
        with open_search(load_project(Path("projeler") / klasor), arama_adi, veri.corpus) as arama:
            lab = Lab(
                veri,
                lambda duzeltmeler, c=veri.corpus, a=arama: with_query_fixes(c, a, duzeltmeler),
                "kesif",
                seed=0,
                fixes=QUERY_FIXES | TARGETED_FIXES,
            )
            sonuc = {d: lab.verify(Finding(("bosluk_eksik",), (d,))) for d in (ADAY, ESKI)}
        n, yeni = len(lab.found), sonuc[ADAY].fix
        onarim.append((yeni.recovered - yeni.newly_lost) / n)
        zarar, kazanc = zarar + round(yeni.clean_lost), kazanc + round(yeni.clean_gained)
        soru += n
        print(
            f"{ad:32} {n:4} soru  kayıp {sonuc[ADAY].loss:5.1f}  "
            + "  ".join(
                f"{d}: {v.fix.recovered:.1f} düzelen {v.fix.newly_lost:.1f} yeni kayıp, düzgün "
                f"yazımda +{v.fix.clean_gained:.0f} -{v.fix.clean_lost:.0f}"
                for d, v in sonuc.items()
            ),
            flush=True,
        )
    print(karar(onarim, zarar, kazanc, soru))


if __name__ == "__main__":
    main()
