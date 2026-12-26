from collections import defaultdict

from kap_analyst.agent import guess_ticker
from kap_analyst.retrieval import load_index, unique_pages

arama = load_index()


def parcalar():
    metinler = defaultdict(list)
    for parca in arama.first_stage.chunks:
        metinler[f"{parca.doc_id}#{parca.page}"].append(parca.text)
    return {kimlik: "\n".join(metin) for kimlik, metin in metinler.items()}


def ara(soru, limit):
    sonuclar = arama.search(soru, k=arama.candidates, ticker=guess_ticker(soru))
    return [f"{belge}#{sayfa}" for belge, sayfa in unique_pages(sonuclar)][:limit]
