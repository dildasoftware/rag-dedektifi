import re
import shutil
import sys
import tempfile
from functools import cache
from pathlib import Path

sys.path.insert(0, "src")

from frag.config import RunConfig  # noqa: E402
from frag.index.store import HybridStore  # noqa: E402


@cache
def depo():
    # Açılış veritabanına yazıyor; projenin dosyası değişmesin diye kopyası açılır.
    kopya = Path(tempfile.mkdtemp()) / "dizin.db"
    shutil.copy("data/index/bogazici.db", kopya)
    return HybridStore(kopya)


@cache
def arama():
    from frag.retrieve.retriever import Retriever
    from frag.runtime.foundry import FoundryRuntime

    ayar = RunConfig()
    return Retriever(ayar.retrieval, FoundryRuntime(ayar.runtime), depo())


def parcalar():
    satirlar = depo().conn.execute("SELECT chunk_id, text FROM chunks ORDER BY rowid")
    return {s["chunk_id"]: re.sub(r"\[\[page:\d+\]\]\s*", "", s["text"]).strip() for s in satirlar}


def ara(soru, limit):
    arama().cfg.top_k = limit
    return [(h.chunk_id, h.fused_score) for h in arama().retrieve(soru).hits]
