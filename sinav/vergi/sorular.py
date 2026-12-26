import json

from rag.chunking import Chunk
from rag.config import get_settings
from rag.evaluate import in_scope, is_relevant, load_testset


def sorular():
    ayar = get_settings()
    satirlar = (ayar.index_dir / "chunks.jsonl").read_text(encoding="utf-8").split("\n")
    parcalar = [Chunk(**json.loads(satir)) for satir in satirlar if satir.strip()]
    for s in in_scope(load_testset(ayar.testset_path)):
        yield s["question"], [c.id for c in parcalar if is_relevant(c, s)]
