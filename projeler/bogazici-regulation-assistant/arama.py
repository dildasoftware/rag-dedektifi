import os
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from kopru import calistir  # noqa: E402

os.environ["ROUTER_BACKEND"] = "heuristic"  # sorular Gemini'ye gitmesin
os.environ["RERANK_BACKEND"] = "none"
os.environ["ANONYMIZED_TELEMETRY"] = "False"  # chromadb kullanım verisi göndermesin
from src.rag.pipeline import RagPipeline  # noqa: E402  (projenin kendi araması)
from src.rag.retriever import HybridRetriever  # noqa: E402

arama = HybridRetriever(mode=sys.argv[1])
if arama.mode != "lexical":
    from src.rag.vectorstore import VectorStore

    # Yarım kalmış bir dizin sessizce eksik sonuç verirdi; sayı tutmuyorsa baştan kurulur.
    if VectorStore().count() != len(arama.chunks):
        sys.argv = ["03_build_index.py", "--backend", "local"]
        runpy.run_path("scripts/03_build_index.py", run_name="__main__")
boru_hatti = RagPipeline(arama)


def ara(soru, limit):
    parcalar, _ = boru_hatti.retrieve(soru, limit)
    # Proje puan döndürmüyor; sıra korunur.
    return [(p["chunk_id"], 1 / sira) for sira, p in enumerate(parcalar, start=1)]


calistir(ara)
