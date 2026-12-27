# Projenin kendi paketi (trrag) kullanılıyor. scripts/run_m2.py: "struct-256" ve "bm25-lemma".
import json
import sys
from functools import cache
from pathlib import Path

sys.path.insert(0, "src")

KOKLER = Path(
    "data/cache/kokler.json"
)  # kokler.py: aynı kök bulucunun önceden hesaplanmış sonuçları


@cache
def parcalar():
    from trrag.chunking import struct_chunks
    from trrag.data.corpus import load_ragturk
    from trrag.eval.tokens import qwen_token_offsets

    belgeler, _, _ = load_ragturk()
    konumlar = qwen_token_offsets()
    hepsi = {}
    for ad in sorted(belgeler):
        metin = belgeler[ad].text
        for sira, p in enumerate(struct_chunks(ad, metin, konumlar(metin), 256), 1):
            hepsi[f"{ad}#{sira}"] = metin[p.start : p.end]
    return hepsi


@cache
def cozumleyici():
    from trrag.text import make_analyzer

    kok_bulucu = make_analyzer("lemma")
    if KOKLER.exists():
        kok_bulucu._cache.update(json.loads(KOKLER.read_text(encoding="utf-8")))
    return kok_bulucu


@cache
def dizin():
    from trrag.retrieval.bm25 import BM25Index

    return BM25Index(list(parcalar().values()), cozumleyici())


def ara(soru, limit):
    adlar = list(parcalar())
    siralar, puanlar = dizin().search([soru], limit)
    return [(adlar[i], float(p)) for i, p in zip(siralar[0], puanlar[0], strict=True)]
