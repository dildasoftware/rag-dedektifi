import json
import sys
from functools import cache
from pathlib import Path

sys.path.insert(0, "src")


def parcalar():
    dosyalar = [d for d in sorted(Path("data/chunks").glob("*.jsonl")) if d.stem.isdecimal()]
    satirlar = [s for d in dosyalar for s in d.read_text(encoding="utf-8").splitlines() if s]
    return {p["id"]: p["text"] for p in map(json.loads, satirlar)}


@cache
def arama():
    from mevzuat_rag.chat.clients import OllamaClient
    from mevzuat_rag.chat.retriever import ChunkRetriever
    from mevzuat_rag.indexing.build import get_collection

    return ChunkRetriever(OllamaClient(), get_collection(Path("data/index")))


def ara(soru, limit):
    return [(p.id, -p.distance) for p in arama().retrieve(soru, top_k=limit)]
