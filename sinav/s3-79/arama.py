# Projenin kendi paketi (trrag) kullanılıyor. Ayarlar: configs/v1_fixed.yaml, "RAG-7 (BM25 Only)".
import sys
from functools import cache

sys.path.insert(0, "src")

PARCALAMA = {"type": "sentence", "size": 1024, "overlap": 200}


@cache
def bolunmus():
    from trrag.chunking import chunk_corpus
    from trrag.data import load_corpus

    return chunk_corpus(load_corpus("data/processed/stage2_cleaned"), PARCALAMA)


@cache
def arama():
    from trrag.retrievers import BM25Retriever

    return BM25Retriever(bolunmus(), tokenizer="tr_snowball")


def parcalar():
    return {p.chunk_id: p.text for p in bolunmus()}


def ara(soru, limit):
    return [(bolunmus()[sira].chunk_id, puan) for sira, puan in arama().retrieve([soru], limit)[0]]
