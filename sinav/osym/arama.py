import sys
from collections import defaultdict

sys.path.insert(0, "src")
from rag_assistant.pipeline import PipelineConfig, build_retriever_from_config, load_chunks  # noqa: E402

AYAR = PipelineConfig("configs/bm25_snowball.yaml")
arama = build_retriever_from_config(AYAR)


def sayfa(parca):
    return f"{parca.source}#{parca.page}"


def parcalar():
    metinler = defaultdict(list)
    for parca in load_chunks(AYAR.chunks_path):
        metinler[sayfa(parca)].append(parca.text)
    return {kimlik: "\n".join(metin) for kimlik, metin in metinler.items()}


def ara(soru, limit):
    return list(dict.fromkeys(sayfa(s.chunk) for s in arama.retrieve(soru, 10 * limit)))[:limit]
