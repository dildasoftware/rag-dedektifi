"""Sınavın 2. bölümü: hiç görülmemiş projeler. Kurallar: docs/son-sinav.md

    ayir <proje>            soruları ikiye böler; `test` kısmı aracın okuduğu dosyadan çıkar
    olc <proje> <çıktı>     ayrılmış soruların her bozulma ve düzeltmedeki etkisi
    karar <klasör> <sayı>   bütün ölçümler tamamsa kararı yazar

Arada kullanıcının komutu çalışır: rag-dedektifi inspect <proje> --seed N
"""

import csv
import hashlib
import json
import sys
from pathlib import Path
from statistics import mean

from rag_dedektifi.compare import signed_rank_p
from rag_dedektifi.fixes import QUERY_FIXES, with_query_fixes
from rag_dedektifi.lab import Finding, Lab
from rag_dedektifi.local import FOLDER, build_dataset, open_local
from rag_dedektifi.variations import COMPONENTS

SEEDLER = range(611, 616)
SINIR = 0.05
BILDIRILDI = ("DOĞRULANDI", "SINIRDA")
TEST = "sinav-test.csv"


def yaz(yol, satirlar):
    with yol.open("w", encoding="utf-8", newline="") as dosya:
        csv.writer(dosya).writerows([("soru", "dogru"), *satirlar])


def ayir(proje):
    """Soru metninin özetine göre ilk üçte bir `test` olur; sonuca bakmadan ve tekrarlanabilir."""
    if (proje / TEST).exists():
        sys.exit("HATA sorular zaten ayrılmış")
    with (proje / FOLDER / "sorular.csv").open(encoding="utf-8", newline="") as dosya:
        satirlar = [(s["soru"], s["dogru"]) for s in csv.DictReader(dosya)]
    satirlar.sort(key=lambda s: hashlib.md5(s[0].encode()).hexdigest())
    sinir = len(satirlar) // 3
    yaz(proje / TEST, satirlar[:sinir])
    yaz(proje / FOLDER / "sorular.csv", satirlar[sinir:])
    print(f"{len(satirlar) - sinir} keşif, {sinir} test sorusu")


def olc(proje, cikti, duzeltmeler=QUERY_FIXES):
    with open_local(proje) as arama:
        veri = build_dataset(arama.passages(), proje / TEST)
        lab = Lab(
            veri,
            lambda secilen: with_query_fixes(veri.corpus, arama, secilen),
            "kesif",  # build_dataset her soruyu böyle işaretler; dosyada yalnızca test soruları var
            seed=0,
            fixes=duzeltmeler,
        )
        toplam = len(lab.found)
        kayip = {ad: lab.verify(Finding((ad,))).loss / toplam for ad in COMPONENTS}
        net = {
            ad: {d: lab.verify(Finding((ad,), (d,))).fix.net / toplam for d in lab.allowed_fixes}
            for ad in COMPONENTS
        }
    sonuc = {"soru": lab.query_count, "bulunan": toplam, "kayip": kayip, "net": net}
    cikti.write_text(json.dumps(sonuc, ensure_ascii=False, indent=2), encoding="utf-8")


def tekil(bulgular):
    return [b for b in bulgular if len(b["bozulma"]) == 1 and b["karar"] in BILDIRILDI]


def acik_farki(test, bulgular):
    """Bildirilen açıkların ortalama `test` kaybı eksi bildirilmeyenlerinki; bulgu yoksa None."""
    bildirilen = {b["bozulma"][0] for b in tekil(bulgular)}
    diger = [k for ad, k in test["kayip"].items() if ad not in bildirilen]
    if not bildirilen or not diger:
        return None
    return mean(test["kayip"][ad] for ad in bildirilen) - mean(diger)


def duzeltme_etkisi(test, bulgular):
    """Raporda "işe yarıyor" yazan düzeltmelerin ortalama net etkisi; öneri yoksa None."""
    etkiler = [
        test["net"][b["bozulma"][0]][b["duzeltme"][0]]
        for b in tekil(bulgular)
        if b["duzeltme_ise_yariyor"]
    ]
    return mean(etkiler) if etkiler else None


def oku(klasor):
    """Klasör adları: <aday>-test/test.json ve <aday>-<seed>/rapor.json"""
    testler, raporlar = {}, {}
    for yol in klasor.rglob("test.json"):
        testler[yol.parent.name.removesuffix("-test")] = json.loads(yol.read_text("utf-8"))
    for yol in klasor.rglob("rapor.json"):
        aday, seed = yol.parent.name.rsplit("-", 1)
        raporlar.setdefault(aday, {})[int(seed)] = json.loads(yol.read_text("utf-8"))
    return testler, raporlar


def sina(ad, olcu, raporlar, testler, proje_sayisi):
    """Gözlem birimi proje: seed'lerin ortalaması. Bulgusuz proje sayılmaz, ama yazılır."""
    degerler = {}
    for aday, kosular in raporlar.items():
        bulunan = [olcu(testler[aday], b) for b in kosular.values()]
        if bulunan := [d for d in bulunan if d is not None]:
            degerler[aday] = mean(bulunan)
    print(f"\n{ad}: {len(degerler)} / {proje_sayisi} projede bildirildi")
    for aday, deger in sorted(degerler.items()):
        print(f"  {aday:14} {100 * deger:+6.1f} puan")
    if not degerler:
        return False
    p = signed_rank_p([round(d, 6) for d in degerler.values()])
    ortalama = mean(degerler.values())
    print(f"  ortalama {100 * ortalama:+.1f} puan; p = {p:.4f}")
    return p < SINIR and ortalama > 0


def karar(klasor, proje_sayisi):
    testler, raporlar = oku(klasor)
    eksik = [a for a in testler if sorted(raporlar.get(a, {})) != list(SEEDLER)]
    if eksik or len(testler) != proje_sayisi or set(testler) != set(raporlar):
        sys.exit(f"HATA eksik ölçüm; sonuç yazılmadı. Proje: {len(testler)}, eksik: {eksik}")
    for aday, test in sorted(testler.items()):
        print(f"{aday}: {test['bulunan']} / {test['soru']} test sorusu düzgün yazımda bulundu")
        for ad, kayip in sorted(test["kayip"].items(), key=lambda s: -s[1]):
            sayi = sum(ad in {b["bozulma"][0] for b in tekil(r)} for r in raporlar[aday].values())
            print(f"  {ad:20} kayıp %{100 * kayip:5.1f}   {sayi} / {len(SEEDLER)} koşuda")
    ortak = (raporlar, testler, proje_sayisi)
    acik = sina("Ana ölçü, açıklar", acik_farki, *ortak)
    print(f"  KARAR: {'yeni projelerde de geçerli' if acik else 'kanıtlanmadı'}")
    duzeltme = sina("İkinci ölçü, düzeltmeler", duzeltme_etkisi, *ortak)
    if acik:
        print(f"  KARAR: {'yeni projelerde de geçerli' if duzeltme else 'kanıtlanmadı'}")
    else:
        print("  KARAR: sınanmadı, çünkü ana ölçü geçmedi")
    print("\nEtiketler (karar değil): test kaybı en az %5 olan bulgular")
    for etiket in BILDIRILDI:
        # Aynı bulgu birkaç seed'de çıkabilir; bir kez sayılır.
        bulgular = {
            (aday, b["bozulma"][0])
            for aday, kosular in raporlar.items()
            for r in kosular.values()
            for b in tekil(r)
            if b["karar"] == etiket and not b["duzeltme"]
        }
        tutan = sum(testler[aday]["kayip"][ad] >= SINIR for aday, ad in bulgular)
        print(f"  {etiket}: {tutan} / {len(bulgular)}")


if __name__ == "__main__":
    komut, yol, *kalan = sys.argv[1:]
    if komut == "ayir":
        ayir(Path(yol))
    elif komut == "olc":
        olc(Path(yol), Path(kalan[0]))
    elif komut == "karar":
        karar(Path(yol), int(kalan[0]))
    else:
        sys.exit(__doc__)
