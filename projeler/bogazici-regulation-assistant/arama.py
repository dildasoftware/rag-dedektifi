import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from kopru import calistir  # noqa: E402

os.environ["ROUTER_BACKEND"] = "heuristic"  # sorular Gemini'ye gitmesin
from src.rag.pipeline import RagPipeline  # noqa: E402  (projenin kendi araması)
from src.rag.retriever import HybridRetriever  # noqa: E402

boru_hatti = RagPipeline(HybridRetriever(mode=sys.argv[1]))


def ara(soru, limit):
    parcalar, _ = boru_hatti.retrieve(soru, limit)
    # Proje puan döndürmüyor; sıra korunur.
    return [(p["chunk_id"], 1 / sira) for sira, p in enumerate(parcalar, start=1)]


calistir(ara)
