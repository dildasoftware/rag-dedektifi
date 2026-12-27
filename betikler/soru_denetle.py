"""Yazılan soruları kurallara göre denetler: docs/soru-yazma.md

    uv run python betikler/soru_denetle.py <proje> <taslak.txt> [soru sayısı]
    uv run python betikler/soru_denetle.py <proje> <taslak.txt> iki-uslup

Taslağın her satırı: parça|soru|kanıt; atlanan parçada soru "-", kanıt yerine neden yazılır. Kurala
uyan ilk N soruyu `<taslak klasörü>/sorular.csv` dosyasına yazar.
"""

import csv
import hashlib
import re
import sys
from pathlib import Path

from rag_dedektifi.local import open_local

EN_UZUN_ORTAK = 3
EN_COK_ORTAK_ORAN = 0.60
# Üslup -> içerik kelimelerinin parçada geçebilecek en az ve en çok kısmı.
USLUPLAR = {"terim": (0.40, 0.60), "gunluk": (0.01, 0.39)}
KOK_HARFI = 5
EN_KISA_KOK = 4
# İçerik taşımayan kelimeler oranı şişirmesin.
BOS = set(
    "ve ile bir bu şu o da de için mi mı mu mü ne nasıl kim kimden nerede neresi nereden hangi kaç "
    "kadar çok en daha hep ben beni bana var yok ya veya olur olmalı gerekir gerekiyor".split()
)


def kokler(metin):
    """Kelimelerin ilk harfleri; ekler ortaklığı gizlemesin diye."""
    kucuk = metin.replace("İ", "i").replace("I", "ı").lower()
    return [k[:KOK_HARFI] for k in re.findall(r"\w+", kucuk)]


def uslup(kimlik):
    """Parçanın üslubunu seçer; yazan karışamasın diye yalnızca parçanın kimliğine bağlıdır."""
    return sorted(USLUPLAR)[hashlib.sha256(f"703:{kimlik}".encode()).digest()[0] % 2]


def ayni(x, y):
    """Kökler aynı mı? Kısa kökün ekli hâli de sayılır: iade - iadesi."""
    kisa, uzun = sorted((x, y), key=len)
    return x == y or (len(kisa) >= EN_KISA_KOK and uzun.startswith(kisa))


def en_uzun_ortak(soru, parca):
    """Soruda ve parçada art arda geçen en uzun ortak kelime dizisi."""
    a, b, en_uzun = kokler(soru), kokler(parca), 0
    onceki = [0] * (len(b) + 1)
    for x in a:
        simdi = [0] * (len(b) + 1)
        for j, y in enumerate(b, 1):
            if ayni(x, y):
                simdi[j] = onceki[j - 1] + 1
                en_uzun = max(en_uzun, simdi[j])
        onceki = simdi
    return en_uzun


def ortak_oran(soru, parca):
    bos = {k[:KOK_HARFI] for k in BOS}
    icerik = [k for k in kokler(soru) if k not in bos]
    parcada = set(kokler(parca))
    return sum(any(ayni(k, p) for p in parcada) for k in icerik) / len(icerik) if icerik else 1.0


def sorunlar(soru, kanit, parca, secilen=None):
    en_az, en_cok = USLUPLAR.get(secilen, (0, EN_COK_ORTAK_ORAN))
    bulunan = []
    if " ".join(kanit.split()) not in " ".join(parca.split()):
        bulunan.append("kanıt parçada yok")
    if (uzun := en_uzun_ortak(soru, parca)) > EN_UZUN_ORTAK:
        bulunan.append(f"art arda {uzun} ortak kelime")
    oran = ortak_oran(soru, parca)
    if not en_az <= oran <= en_cok:
        zorluk = "kolay" if oran > en_cok else "zor"
        bulunan.append(f"fazla {zorluk}: içerik kelimelerinin %{100 * oran:.0f}'i parçada")
    if re.search(r"\bmadde|bu metne|bu kanuna göre", soru.lower()):
        bulunan.append("maddeye ya da metne gönderme")
    if not soru.endswith("?"):
        bulunan.append("soru işareti yok")
    return bulunan


def oku(yol):
    for satir in yol.read_text(encoding="utf-8").splitlines():
        if satir.strip():
            parca, soru, kanit = satir.split("|")
            yield parca, soru, kanit


def main(proje, taslak, sayi=None, iki_uslup=False):
    with open_local(proje) as arama:
        parcalar = arama.passages()
    kimlik = {k.rsplit("_", 1)[-1]: k for k in parcalar} | {k: k for k in parcalar}
    uyan, gorulen, atlanan = [], set(), 0
    for parca, soru, kanit in oku(taslak):
        if soru == "-":
            atlanan += 1
            continue
        secilen = uslup(kimlik[parca]) if iki_uslup else None
        hatalar = sorunlar(soru, kanit, parcalar[kimlik[parca]], secilen)
        if soru in gorulen:
            hatalar.append("aynı soru iki kez")
        gorulen.add(soru)
        if hatalar:
            print(f"[{parca}] {soru}\n    -> {'; '.join(hatalar)}")
        else:
            uyan.append((soru, kimlik[parca]))
    print(f"{len(uyan)} soru kurallara uyuyor, {atlanan} parça atlandı")
    with (taslak.parent / "sorular.csv").open("w", encoding="utf-8", newline="") as dosya:
        csv.writer(dosya).writerows([("soru", "dogru"), *uyan[:sayi]])


if __name__ == "__main__":
    ek = sys.argv[3] if len(sys.argv) > 3 else None
    iki = ek == "iki-uslup"
    main(Path(sys.argv[1]), Path(sys.argv[2]), int(ek) if ek and not iki else None, iki)
