"""Projenin prospektüslerini ve bu proje için yazdığımız soruları bizim düzenimize çevirir.

Projenin değerlendirme soruları doğru bölümü belirtmiyor; sorular bu yüzden `sorular.jsonl`
içinde ayrıca yazıldı. Parça = ilacın bir bölümü (`Parol/Uyarılar`). `dayanak`, cevabı veren
bölümleri ve her birinde cevabın geçtiği ifadeyi tutar.
"""

import json
import re
from pathlib import Path

from rag_dedektifi.dataset import write_dataset
from rag_dedektifi.text import fold

# Projenin tanıdığı başlıklar (lib/parse.ts, SECTION_MAP).
BOLUMLER = (
    "Endikasyon",
    "Kullanım Şekli ve Dozu",
    "Yan Etkiler",
    "Diğer İlaçlarla Etkileşim",
    "Uyarılar",
)


def _oku(yol):
    """Dosyaların bir kısmı UTF-16; projenin kuralı (decodeBuffer)."""
    ham = yol.read_bytes()
    if ham.startswith((b"\xff\xfe", b"\xfe\xff")):
        return ham.decode("utf-16")
    bas = ham[:1000]
    return ham.decode("utf-16-le" if bas.count(0) > 0.2 * len(bas) else "utf-8-sig")


def _bolumler(metin):
    adlar = {fold(ad): ad for ad in BOLUMLER}
    sonuc, simdiki = {}, None
    for satir in re.sub(r"\[cite:[^\]]*\]", "", metin).splitlines():
        satir = " ".join(satir.split())
        if ad := adlar.get(fold(satir)):
            simdiki = sonuc.setdefault(ad, [])
        elif simdiki is not None and satir:
            simdiki.append(satir)
    return {ad: "\n".join(satirlar) for ad, satirlar in sonuc.items() if satirlar}


def yaz(kaynak, hedef):
    parcalar = {
        f"{yol.stem.capitalize()}/{bolum}": metin
        for yol in sorted((kaynak / "data" / "prospektus").glob("*.txt"))
        for bolum, metin in _bolumler(_oku(yol)).items()
    }
    satirlar = (Path(__file__).parent / "sorular.jsonl").read_text(encoding="utf-8").split("\n")
    sorular = [json.loads(satir) for satir in satirlar if satir.strip()]
    for s in sorular:
        for parca, ifade in s["dayanak"].items():
            if ifade not in parcalar[parca]:
                raise ValueError(f"{s['_id']}: {ifade!r} ifadesi {parca} bölümünde yok")
    write_dataset(
        hedef,
        {
            "corpus.jsonl": [
                {"_id": k, "title": k.replace("/", " "), "text": m} for k, m in parcalar.items()
            ],
            # Her üçüncü soru son ölçüme ayrılır.
            "queries.jsonl": [
                {
                    "_id": s["_id"],
                    "text": s["soru"],
                    "split": "test" if n % 3 == 0 else "kesif",
                    "status": s["durum"],
                }
                for n, s in enumerate(sorular)
            ],
            "qrels/test.jsonl": [
                {"query-id": s["_id"], "corpus-id": parca, "score": 1}
                for s in sorular
                for parca in s["dayanak"]
            ],
        },
    )
