import sys
from pathlib import Path

sys.path.insert(0, "src")
from ragtr.config import Settings, build_components  # noqa: E402
from ragtr.data.dataset import load_corpus  # noqa: E402
from ragtr.retrieval import Retriever  # noqa: E402
from ragtr.store.memory import MemoryStore  # noqa: E402

proje = build_components(Settings())
depo = MemoryStore()
PARCALAR = []
for belge in load_corpus(Path("data")):
    parcasi = proje.chunker.chunk(belge)
    vektorler = proje.embedder.embed_documents([p.text for p in parcasi])
    depo.add(belge, parcasi, vektorler, [proje.analyzer.term_counts(p.text) for p in parcasi])
    PARCALAR += parcasi
arama = Retriever(depo, proje.embedder, proje.analyzer, proje.reranker)


def parcalar():
    return {p.id: p.text for p in PARCALAR}


def ara(soru, limit):
    return [s.chunk.id for s in arama.search(soru, proje.retrieval.with_(k=limit))]
