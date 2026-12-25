import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from kopru import calistir  # noqa: E402

sys.path.insert(0, str(Path.cwd() / "src"))
from consultqa.eval.datasets import load_corpus_jsonl  # noqa: E402  (projenin kendi modülleri)
from consultqa.retrieve.sparse import SparseChannel  # noqa: E402

arama = SparseChannel(load_corpus_jsonl(Path("data/sample/corpus.jsonl")))
calistir(lambda soru, limit: [(s.chunk.chunk_id, s.score) for s in arama.search(soru, limit)])
