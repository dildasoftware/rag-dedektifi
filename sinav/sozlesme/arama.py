import sys
from collections import defaultdict

sys.path.insert(0, "src")
from mevzuat_rag.retrieve import Retriever, to_articles  # noqa: E402

arama = Retriever.build()  # ilk açılışta dizini kurar


def parcalar():
    metinler = defaultdict(list)
    for parca in arama.chunks:
        metinler[parca.article_id].append(parca.text)
    return {kimlik: "\n".join(metin) for kimlik, metin in metinler.items()}


def ara(soru, limit):
    return to_articles(arama.search(soru, k=arama.rerank_top))[:limit]
