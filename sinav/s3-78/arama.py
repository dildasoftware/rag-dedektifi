# Arama kodu not defterlerinde (notebooks/kaynak/02 ve 03); işlevler ve ayarlar oradan aynen alındı.
import re
import sys
from functools import cache

sys.path.insert(0, ".")

ADAY = 20  # projede N: her aramadan alınan madde sayısı


@cache
def maddeler():
    from src.asistan.bolme import maddeleri_oku

    return {m["id"]: m for m in maddeleri_oku()}


def madde_belgesi(m):
    baslik = f" – {m['baslik']}" if m["baslik"] else ""
    return f"{m['kanun']} md. {m['madde']}{baslik}\n{m['metin']}"


def kelimeler(metin):
    return re.findall(r"\w+", metin.lower().replace("İ", "i").replace("I", "ı"))


@cache
def dizin():
    import numpy as np
    from rank_bm25 import BM25Okapi
    from sentence_transformers import SentenceTransformer

    gomucu = SentenceTransformer("BAAI/bge-m3", device="cpu")
    gomucu.max_seq_length = 1024
    vektorler = gomucu.encode(
        [madde_belgesi(m) for m in maddeler().values()], batch_size=32, normalize_embeddings=True
    )
    bm25 = BM25Okapi([kelimeler(f"{m['baslik']} {m['metin']}") for m in maddeler().values()])
    # Proje vektörleri yarı duyarlıkla saklayıp geri okuyor.
    return gomucu, vektorler.astype(np.float16).astype(np.float32), bm25


def parcalar():
    return {ad: madde_belgesi(m) for ad, m in maddeler().items()}


def ara(soru, limit):
    import numpy as np

    gomucu, vektorler, bm25 = dizin()
    yogun = np.argsort(-(vektorler @ gomucu.encode(soru, normalize_embeddings=True)))[:ADAY]
    kelime = np.argsort(-bm25.get_scores(kelimeler(soru)))[:ADAY]
    puan = {}
    for liste in (yogun, kelime):
        for sira, j in enumerate(liste):
            puan[j] = puan.get(j, 0) + 1 / (60 + sira + 1)
    adlar = list(maddeler())
    sirali = sorted(puan, key=puan.get, reverse=True)[: min(limit, ADAY)]
    return [(adlar[j], puan[j]) for j in sirali]
