from kap_analyst.agent import guess_ticker
from kap_analyst.retrieval import load_index

arama = load_index()


def sayfa(parca):
    return f"{parca.doc_id}#{parca.page}"


def parcalar():
    return [(sayfa(p), p.text) for p in arama.first_stage.chunks]


def ara(soru, limit):
    sonuclar = arama.search(soru, k=arama.candidates, ticker=guess_ticker(soru))
    return [sayfa(s.chunk) for s in sonuclar]
