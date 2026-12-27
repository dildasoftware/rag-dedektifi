"""Ölçüm önceki deneyimle birleştirilsin mi? Kural docs/birlestirme.md içinde, hesaptan önce yazıldı.

uv run python betikler/birlestirme.py
"""

import json
from math import comb, sqrt
from pathlib import Path
from statistics import mean, median

from rag_dedektifi.compare import signed_rank_p

HAVUZ = Path(__file__).resolve().parent.parent / "sinav" / "genel_kayiplar.json"
ADAY_M = range(201)
SORULAR = (20, 35, 50, 100)
KARAR_SORUSU = 35


def ortanca(sistemler):
    return {ad: median(s[ad] for s in sistemler) for ad in sistemler[0]}


def beklenen_hata(gercek, onceki, soru, m):
    """Birleşik tahminin beklenen karesel hatası: sapmanın karesi + örnekleme gürültüsü.

    m = 0 ham ölçümdür; m = None yalnızca önceki tahmini kullanır.
    """
    if m is None:
        return mean((onceki[ad] - p) ** 2 for ad, p in gercek.items())
    return mean(
        ((m * (onceki[ad] - p)) ** 2 + soru * p * (1 - p)) / (soru + m) ** 2
        for ad, p in gercek.items()
    )


def gizleme_olasiligi(p, onceki, soru, m, esik=0.10):
    """Ham ölçüm açığı gösterirken birleşik tahminin onu eşiğin altına çekme olasılığı."""
    return sum(
        comb(soru, k) * p**k * (1 - p) ** (soru - k)
        for k in range(soru + 1)
        if k / soru >= esik and (k + m * onceki) / (soru + m) < esik
    )


def sistemler(havuz):
    return [(tur, no) for tur in havuz for no in range(len(havuz[tur]))]


def onceki_tahmin(havuz, sistem, disarida):
    """Aynı türden öteki sistemlerin ortancası; `disarida` hiçbir hesaba girmez."""
    tur = sistem[0]
    kalan = [s for no, s in enumerate(havuz[tur]) if (tur, no) not in (sistem, disarida)]
    return ortanca(kalan)


def m_sec(havuz, disarida, soru):
    """`m`, dışarıdaki sistem görülmeden, ötekilerin kendi aralarındaki sınamasıyla seçilir."""
    kalan = [s for s in sistemler(havuz) if s != disarida]
    ciftler = [(havuz[s[0]][s[1]], onceki_tahmin(havuz, s, disarida)) for s in kalan]
    return min(ADAY_M, key=lambda m: mean(beklenen_hata(g, o, soru, m) for g, o in ciftler))


def sina(havuz, soru):
    """Her sistem için: (m, ham hata, ortanca hatası, birleşik hata), hatalar puan olarak."""
    satirlar = []
    for sistem in sistemler(havuz):
        gercek, onceki = havuz[sistem[0]][sistem[1]], onceki_tahmin(havuz, sistem, sistem)
        m = m_sec(havuz, sistem, soru)
        hatalar = [100 * sqrt(beklenen_hata(gercek, onceki, soru, w)) for w in (0, None, m)]
        satirlar.append((m, *hatalar))
    return satirlar


def en_cok_gizleme(havuz, soru=20):
    return max(
        gizleme_olasiligi(p, onceki_tahmin(havuz, s, s)[ad], soru, m_sec(havuz, s, soru))
        for s in sistemler(havuz)
        for ad, p in havuz[s[0]][s[1]].items()
        if p >= 0.20
    )


def main():
    havuz = json.loads(HAVUZ.read_text(encoding="utf-8"))
    print("soru   m          ham  ortanca  birleşik   (ortalama hata, puan)")
    for soru in SORULAR:
        satirlar = sina(havuz, soru)
        m, ham, orta, birlesik = zip(*satirlar, strict=True)
        aralik = f"{min(m)}-{max(m)}"
        print(f"{soru:4}   {aralik:8} {mean(ham):5.2f} {mean(orta):8.2f} {mean(birlesik):9.2f}")
        if soru == KARAR_SORUSU:
            karar = (ham, orta, birlesik)
    ham, orta, birlesik = karar
    p_ham = signed_rank_p([round(h - b, 9) for h, b in zip(ham, birlesik, strict=True)])
    p_orta = signed_rank_p([round(o - b, 9) for o, b in zip(orta, birlesik, strict=True)])
    kazanc, gizleme = mean(ham) - mean(birlesik), en_cok_gizleme(havuz)
    iyi_ham = sum(h > b for h, b in zip(ham, birlesik, strict=True))
    iyi_orta = sum(o > b for o, b in zip(orta, birlesik, strict=True))
    kurallar = {
        f"1a. Ham ölçümden iyi: {iyi_ham} / {len(ham)} sistem, p = {p_ham:.4f}": p_ham < 0.05
        and kazanc > 0,
        f"1b. Ortancadan iyi: {iyi_orta} / {len(ham)} sistem, p = {p_orta:.4f}": p_orta < 0.05
        and mean(orta) > mean(birlesik),
        f"2. Ham ölçüme göre kazanç: {kazanc:.2f} puan": kazanc >= 1,
        f"3. Gerçek açığı gizleme olasılığı, en kötü: %{100 * gizleme:.1f}": gizleme <= 0.05,
    }
    print()
    for metin, tamam in kurallar.items():
        print(f"{'GEÇTİ ' if tamam else 'KALDI '} {metin}")
    print("\nKARAR:", "rapora eklenir" if all(kurallar.values()) else "eklenmez")


if __name__ == "__main__":
    main()
