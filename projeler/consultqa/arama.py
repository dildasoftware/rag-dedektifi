import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from kopru import calistir  # noqa: E402

sys.path.insert(0, str(Path.cwd() / "src"))
from consultqa.eval.datasets import load_corpus_jsonl  # noqa: E402  (projenin kendi modülleri)
from consultqa.retrieve.sparse import SparseChannel  # noqa: E402

parcalar = load_corpus_jsonl(Path("data/sample/corpus.jsonl"))
kelime = SparseChannel(parcalar)


def hibrit():
    """Projenin değerlendirmede kurduğu L2 boru hattı (eval/cli.py, _Components)."""
    from consultqa.config import PRESETS
    from consultqa.retrieve.dense import (
        ENCODER_SPECS,
        DenseChannel,
        NumpyDenseBackend,
        SentenceEncoder,
    )
    from consultqa.retrieve.pipeline import Retriever

    model, depo = SentenceEncoder(ENCODER_SPECS["bge-m3"]), NumpyDenseBackend()
    depo.upsert([p.chunk_id for p in parcalar], model.encode_passages([p.text for p in parcalar]))
    anlam = DenseChannel({p.chunk_id: p for p in parcalar}, model, depo)
    hat = Retriever(PRESETS["L2"], parcalar, dense=anlam, sparse=kelime)
    return lambda soru, limit: hat.retrieve(soru).hits[:limit]


arama = hibrit() if sys.argv[1] == "hibrit" else kelime.search
calistir(lambda soru, limit: [(s.chunk.chunk_id, s.score) for s in arama(soru, limit)])
