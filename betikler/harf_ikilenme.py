"""Harf ikilenmesi: kaybettiriyor mu, yazım düzeltme onarıyor mu? Kural: docs/yeni-hatalar.md

uv run python betikler/harf_ikilenme.py
"""

import random
from collections import Counter
from statistics import mean

from yeni_hatalar import SEEDLER, projeler

from rag_dedektifi import variations
from rag_dedektifi.compare import signed_rank_p
from rag_dedektifi.fixes import with_query_fixes
from rag_dedektifi.variations import combine, known_words

AD, ILK, EN_AZ_KAYIP, SINIR = "harf_ikilenme", 5, 0.05, 0.05


def ikile(metin: str, rng: random.Random) -> str:
    """Bir harfi bir kez daha yazar: yanık → yannık. Yanındaki harf aynıysa o yer seçilmez."""

    def degistir(kelime: str) -> str:
        yerler = [
            i
            for i in range(1, len(kelime))
            if kelime[i] != kelime[i - 1] and (i + 1 == len(kelime) or kelime[i] != kelime[i + 1])
        ]
        if not yerler:
            return kelime
        i = rng.choice(yerler)
        return kelime[: i + 1] + kelime[i] + kelime[i + 1 :]

    return variations._edit_one_word(metin, rng, degistir)


# Araca dokunmadan, yalnızca bu betikte tanıtılır.
variations.ALL_COMPONENTS = variations.ALL_COMPONENTS | {AD: (ikile, "bir harf iki kez yazılır")}
variations._MAY_CHANGE_WORD.add(AD)


def olc(veri, arama):
    bilinen, bellek = known_words(veri), {}
    sorular = [q for q in veri.queries.values() if q.split == "kesif" and q.status != "reddedildi"]
    duzeltilmis = with_query_fixes(veri.corpus, arama, ("yazim_duzeltme",))

    def bulundu(soru, metin, yol):
        if (id(yol), soru.id, metin) not in bellek:
            ilk = [i for i, _ in yol.search(metin, limit=10)][:ILK]
            bellek[id(yol), soru.id, metin] = not veri.qrels[soru.id].isdisjoint(ilk)
        return bellek[id(yol), soru.id, metin]

    bulunan = [q for q in sorular if bulundu(q, q.text, arama)]
    say, ornek = Counter(), []
    for seed in SEEDLER:
        for q in bulunan:
            metin = combine(q, (AD,), bilinen, seed)
            say["degisen"] += metin != q.text
            ham, duz = bulundu(q, metin, arama), bulundu(q, metin, duzeltilmis)
            say["kayip"] += not ham
            say["duzelen"] += duz and not ham
            say["yeni_kayip"] += ham and not duz
            if len(ornek) < 2 and metin != q.text:
                ornek.append(metin)
    return len(bulunan), {k: v / len(SEEDLER) for k, v in say.items()}, ornek


def main():
    kayip, onarim = [], []
    for ad, veri, arama in projeler():
        n, s, ornek = olc(veri, arama)
        kayip.append(s["kayip"] / n)
        onarim.append((s["duzelen"] - s["yeni_kayip"]) / n)
        print(f"{ad}: {n} bulunan  " + "  ".join(f"{k} {v:g}" for k, v in s.items()), flush=True)
        print("   örnek: " + " | ".join(ornek))
    p_kayip = signed_rank_p([round(x, 9) for x in kayip])
    p_onarim = signed_rank_p([round(x, 9) for x in onarim])
    eklenir = mean(kayip) >= EN_AZ_KAYIP and p_kayip < SINIR
    print()
    print(
        f"1. {'EKLENİR' if eklenir else 'EKLENMEZ'}: ortalama kayıp %{100 * mean(kayip):.1f}, "
        f"p = {p_kayip:.4f}"
    )
    onariyor = mean(onarim) > 0 and p_onarim < SINIR
    print(
        f"2. yazım düzeltme {'ONARIYOR' if onariyor else 'ONARMIYOR'}: ortalama net onarım "
        f"{100 * mean(onarim):+.1f} puan, p = {p_onarim:.4f}"
    )


if __name__ == "__main__":
    main()
