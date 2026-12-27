import sys
from functools import cache

sys.path.insert(0, "src")

from mevzuat_rag.corpus import load_corpus  # noqa: E402

PARCALAR = load_corpus()


@cache
def arama():
    from mevzuat_rag.retrieval import Retriever

    return Retriever(PARCALAR)


def parcalar():
    return {p.chunk_id: f"{p.title}. {p.text}" if p.title else p.text for p in PARCALAR}


def ara(soru, limit):
    return [(h.chunk.chunk_id, h.score) for h in arama().search(soru, k=limit)]
