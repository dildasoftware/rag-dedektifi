"""Belgeye çok benzeyen sorular yazım açığını gizliyor mu? Kurallar: docs/soru-yazma.md

uv run python betikler/soru_yakinligi.py
"""

from pathlib import Path
from statistics import mean

from soru_denetle import ortak_oran

from rag_dedektifi.compare import signed_rank_p
from rag_dedektifi.dataset import load_dataset
from rag_dedektifi.lab import VERIFY_SEEDS, Lab
from rag_dedektifi.projects import load_project, open_search
from rag_dedektifi.variations import COMPONENTS

# proje klasörü -> veri seti ve kelime aramasının adı
SISTEMLER = {
    "bogazici-regulation-assistant": ("bogazici-regulation-assistant", "bm25"),
    "consultqa": ("consultqa", "bm25"),
    "ilk-yardim-asistani": ("ilk-yardim", "bm25"),
    "telcoai-enterprise-agent": ("telcoai-enterprise-agent", "kelime"),
    "turkish-rag-eval": ("turkish-rag-eval", "bm25"),
    "turkish-regulation-rag": ("turkish-regulation-rag", "bm25"),
    "yerel-rag-asistani": ("yerel-rag-asistani", "bm25"),
}
EN_AZ_SORU, EN_AZ_PROJE, SINIR, AYRIM = 20, 6, 0.05, 0.60


def siralar(degerler):
    """Eşit değerlere ortalama sıra verir."""
    sirali = sorted(degerler)
    return [sirali.index(d) + (sirali.count(d) - 1) / 2 for d in degerler]


def sira_korelasyonu(x, y):
    """Spearman; değerlerden biri hiç değişmiyorsa None."""
    x, y = siralar(x), siralar(y)
    mx, my = mean(x), mean(y)
    payda = (sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y)) ** 0.5
    return sum((a - mx) * (b - my) for a, b in zip(x, y, strict=True)) / payda if payda else None


def olc(veri, arama):
    """Düzgün yazımda bulunan her soru için (belgeyle ortak oran, 11 bozulmada ortalama kayıp)."""
    lab = Lab(veri, lambda _: arama, "kesif", seed=0)
    kayip = {soru.text: 0 for soru in lab.found}
    for ad in COMPONENTS:
        for seed in VERIFY_SEEDS:
            for metin, _ in lab.lost_examples((ad,), seed):
                kayip[metin] += 1
    sonuc = []
    for soru in lab.found:
        parcalar = [veri.corpus[p] for p in veri.qrels[soru.id]]
        oran = max(ortak_oran(soru.text, f"{p.title} {p.text}") for p in parcalar)
        sonuc.append((oran, kayip[soru.text] / (len(COMPONENTS) * len(VERIFY_SEEDS))))
    return sonuc


def karar(iliskiler):
    if len(iliskiler) < EN_AZ_PROJE:
        return "SINANAMADI: yeterli proje yok"
    p, ortalama = signed_rank_p([round(r, 6) for r in iliskiler]), mean(iliskiler)
    sonuc = f"ortalama ilişki {ortalama:+.2f}, p = {p:.4f}"
    if p < SINIR and ortalama < 0:
        return f"GEÇTİ: belgeye benzeyen soru daha az kaybediyor ({sonuc})"
    return f"KANITLANMADI ({sonuc})"


def main():
    iliskiler = []
    for klasor, (ad, arama_adi) in SISTEMLER.items():
        veri = load_dataset(Path("data") / ad)
        with open_search(load_project(Path("projeler") / klasor), arama_adi, veri.corpus) as arama:
            noktalar = olc(veri, arama)
        iliski = sira_korelasyonu(*zip(*noktalar, strict=True))
        gruplar = [[k for o, k in noktalar if (o < AYRIM) == uzak] for uzak in (True, False)]
        uzak, yakin = (f"%{100 * mean(g):.1f} ({len(g)})" if g else "-" for g in gruplar)
        yeterli = len(noktalar) >= EN_AZ_SORU and iliski is not None
        if yeterli:
            iliskiler.append(iliski)
        print(
            f"{ad:32} bulunan {len(noktalar):4}  uzak soruda kayıp {uzak:12} yakında {yakin:12}"
            f" ilişki {'-' if iliski is None else f'{iliski:+.2f}'}"
            f"{'' if yeterli else ' (sayılmaz)'}",
            flush=True,
        )
    print(karar(iliskiler))


if __name__ == "__main__":
    main()
