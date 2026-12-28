"""Uzayan harf, ayrı yazılan kelime, kısa kelime ve iki harf hatası. Kural: docs/yeni-hatalar.md

uv run python betikler/yeni_hatalar.py
"""

import random
import re
from collections import Counter
from pathlib import Path
from statistics import mean

from soru_yakinligi import SISTEMLER

from rag_dedektifi.compare import signed_rank_p
from rag_dedektifi.dataset import load_dataset
from rag_dedektifi.fixes import _LETTERS, _SMALL_WORDS, SpellingRepair
from rag_dedektifi.local import build_dataset, open_local
from rag_dedektifi.projects import load_project, open_search
from rag_dedektifi.text import fold, lower_tr
from rag_dedektifi.variations import _editable_words, _plain_words, combine, known_words

SEEDLER = range(3001, 3006)
YENI_PROJELER = ("79", "95")  # 3. sınavın kelime aramaları; sınav bitti
SINIR, EN_COK_ZARAR, ILK = 0.05 / 4, 0.02, 5
BIRLESIK = ("harf_eksik", "gundelik", "noktalamasiz", "kucuk_harf", "ascii")
_KELIME = re.compile(r"[^\W\d_]+")


# --- Bozulmalar ---------------------------------------------------------------------------------
def _bir_kelimede(metin, rng, uygun, degistir):
    kelimeler = [k for k in _editable_words(metin, 3) if uygun(k.group())]
    if not kelimeler:
        return metin
    k = rng.choice(kelimeler)
    return metin[: k.start()] + degistir(k.group(), rng) + metin[k.end() :]


def _uzat(kelime, rng):
    i = rng.choice([i for i, h in enumerate(kelime) if lower_tr(h) in "aeıioöuü"])
    return kelime[:i] + kelime[i] * rng.choice((3, 4, 5)) + kelime[i + 1 :]


def _ayir(kelime, rng):
    i = rng.randrange(2, len(kelime) - 1)
    return f"{kelime[:i]} {kelime[i:]}"


def _harf_boz(kelime, rng):
    """İlk harfe dokunmadan bir harfi siler ya da iki komşu harfin yerini değiştirir."""
    if len(kelime) > 3 and rng.random() < 0.5:
        i = rng.randrange(1, len(kelime))
        return kelime[:i] + kelime[i + 1 :]
    i = rng.randrange(1, len(kelime) - 1)
    return kelime[:i] + kelime[i + 1] + kelime[i] + kelime[i + 2 :]


BOZULMALAR = {
    "uzayan_harf": (lambda k: any(h in "aeıioöuü" for h in lower_tr(k)), _uzat),
    "ayri_yazma": (lambda k: len(k) >= 5, _ayir),
    "kisa_kelime": (lambda k: len(k) in (3, 4), _harf_boz),
    "iki_harf": (lambda k: len(k) >= 6, lambda k, r: _harf_boz(_harf_boz(k, r), r)),
}


def boz(soru, ad, bilinen, seed):
    """Harf hatası bilinen başka bir kelime oluşturursa yeniden çekilir; olmazsa soru değişmez."""
    for deneme in range(20):
        metin = _bir_kelimede(
            soru.text, random.Random(f"{seed}:{soru.id}:{ad}:{deneme}"), *BOZULMALAR[ad]
        )
        yeni = _plain_words(metin) - _plain_words(soru.text)
        if ad in ("uzayan_harf", "ayri_yazma") or yeni.isdisjoint(bilinen):
            return metin
    return soru.text


# --- Düzeltmeler: hepsi yazım düzeltmenin önüne ya da içine eklenir ------------------------------
class Uzayan:
    """Üç ve daha çok yinelenen ünlüyü kısaltır; ikilisi belgelerde geçiyorsa ikiye (saaat → saat).

    Belgelerde geçen kelimeye ve Roma rakamına (III, VIII) dokunmaz.
    """

    def __init__(self, metinler):
        self._bilinen = {fold(k) for m in metinler for k in _KELIME.findall(m)}

    def _kisalt(self, eslesme):
        kelime = eslesme.group()
        if fold(kelime) in self._bilinen or re.fullmatch("[IVXLCDM]+", kelime):
            return kelime
        iki, tek = (
            re.sub(r"([aeıioöuüAEIİOÖUÜ])\1{2,}", yerine, kelime) for yerine in (r"\1\1", r"\1")
        )
        return iki if fold(iki) in self._bilinen else tek

    def __call__(self, metin):
        return _KELIME.sub(self._kisalt, metin)


class Birlestirme:
    """Yan yana iki kelimeyi, birleşiği belgelerde geçiyor ve en az biri geçmiyorsa birleştirir."""

    def __init__(self, metinler):
        self._bilinen = {fold(k) for m in metinler for k in _KELIME.findall(m)}
        self._kisa = {fold(k) for k in _SMALL_WORDS}

    def _tanidik(self, kelime):
        return fold(kelime) in self._bilinen or fold(kelime) in self._kisa

    def __call__(self, metin):
        parcalar, i = re.split(r"([^\W\d_]+)", metin), 1
        while i + 2 < len(parcalar):
            a, ara, b = parcalar[i : i + 3]
            if (
                ara == " "
                and fold(a + b) in self._bilinen
                and not (self._tanidik(a) and self._tanidik(b))
            ):
                parcalar[i : i + 3] = [a + b]
            else:
                i += 2
        return "".join(parcalar)


def _ekle_ya_da_degistir(kelime):
    """Kısa kelime için: bir harf ekleme ya da komşu iki harfin yer değiştirmesi; ilk harf sabit."""
    ekleme = {kelime[:i] + h + kelime[i:] for i in range(1, len(kelime) + 1) for h in _LETTERS}
    degisme = {
        kelime[:i] + kelime[i + 1] + kelime[i] + kelime[i + 2 :] for i in range(1, len(kelime) - 1)
    }
    return ekleme | degisme


class KisaKelime(SpellingRepair):
    """Üç harfli, tanınmayan kelimeyi yalnızca tek aday varsa düzeltir (kza → kaza)."""

    _kisa = {fold(k) for k in _SMALL_WORDS}

    def _repair_word(self, match):
        kelime = super()._repair_word(match)
        sade = fold(kelime)
        if kelime != match.group() or len(sade) != 3 or sade in self._spelling:
            return kelime
        if sade in self._kisa:
            return kelime
        adaylar = _ekle_ya_da_degistir(sade) & self._spelling.keys()
        return self._spelling[adaylar.pop()] if len(adaylar) == 1 else kelime


def uzaklik(a, b):
    """Ekleme, silme, değiştirme ve komşu harflerin yer değiştirmesi birer adım sayılır."""
    onceki2, onceki = [], list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        simdi = [i]
        for j, y in enumerate(b, 1):
            en_az = min(onceki[j] + 1, simdi[-1] + 1, onceki[j - 1] + (x != y))
            if i > 1 and j > 1 and x == b[j - 2] and a[i - 2] == y:
                en_az = min(en_az, onceki2[j - 2] + 1)
            simdi.append(en_az)
        onceki2, onceki = onceki, simdi
    return onceki[-1]


class IkiHarf(SpellingRepair):
    """Tek hatayla açıklanamayan, en az 5 harfli kelimeyi iki adım uzaktaki tek adaya çevirir.

    Adaylar yalnızca ekleriyle ayrılıyorsa (ilk 5 harfleri aynı) en sık geçeni seçilir.
    """

    def __init__(self, metinler):
        super().__init__(metinler)
        self._bellek = {}  # büyük sözlükte tek kelime için binlerce aday karşılaştırılıyor

    def _repair_word(self, match):
        kelime = match.group()
        if kelime not in self._bellek:
            self._bellek[kelime] = self._bul(match)
        return self._bellek[kelime]

    def _bul(self, match):
        kelime = super()._repair_word(match)
        sade = fold(kelime)
        if kelime != match.group() or len(sade) < 5 or sade in self._spelling:
            return kelime
        adaylar = [
            k
            for k in self._spelling
            if k[0] == sade[0] and abs(len(k) - len(sade)) <= 2 and uzaklik(k, sade) == 2
        ]
        if len({k[:5] for k in adaylar}) != 1:
            return kelime
        return self._spelling[min(adaylar, key=lambda k: (-self._frequency[k], k))]


def adimlar(ad, metinler):
    """Düzeltilen soru hangi adımlardan geçer? Karşılaştırılan yol: yalnızca yazım düzeltme."""
    if ad == "iki_harf":
        return [IkiHarf(metinler)]
    if ad == "kisa_kelime":
        return [KisaKelime(metinler)]
    on = {"uzayan_harf": [Uzayan], "ayri_yazma": [Birlestirme], None: []}[ad]
    return [*(sinif(metinler) for sinif in on), SpellingRepair(metinler)]


# --- Ölçüm --------------------------------------------------------------------------------------
def olc(veri, arama):
    metinler = [f"{p.title} {p.text}" for p in veri.corpus.values()]
    bilinen, bellek = known_words(veri), {}
    sorular = [q for q in veri.queries.values() if q.split == "kesif" and q.status != "reddedildi"]
    yollar = {ad: adimlar(ad, metinler) for ad in (None, *BOZULMALAR)}

    def bulundu(soru, metin, yol=()):
        for adim in yol:
            metin = adim(metin)
        if (soru.id, metin) not in bellek:
            ilk = [i for i, _ in arama.search(metin, limit=10)][:ILK]
            bellek[soru.id, metin] = not veri.qrels[soru.id].isdisjoint(ilk)
        return bellek[soru.id, metin]

    bulunan = [q for q in sorular if bulundu(q, q.text)]
    n, sonuc = len(bulunan), {}
    for ad in BOZULMALAR:
        say = Counter()
        for seed in SEEDLER:
            for q in bulunan:
                metin = boz(q, ad, bilinen, seed)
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
    for bozulma in BOZULMALAR:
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
