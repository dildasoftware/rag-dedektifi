import sys

sys.path.insert(0, "src")
from mevzuat_rag.retrieve import Retriever  # noqa: E402

arama = Retriever.build()  # ilk açılışta dizini kurar


def parcalar():
    return [(p.article_id, p.text) for p in arama.chunks]


def ara(soru, limit):
    return [s.chunk.article_id for s in arama.search(soru, k=arama.rerank_top)]
