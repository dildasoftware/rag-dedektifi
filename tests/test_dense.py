import numpy as np
import pytest

from rag_dedektifi.dataset import Passage
from rag_dedektifi.dense import DenseSearch, ModelSpec
from rag_dedektifi.hybrid import HybridSearch

CORPUS = {name: Passage(name, "", name) for name in ("a", "b", "c")}
VECTORS = {"P:  a": [2, 0], "P:  b": [3, 4], "P:  c": [0, 1], "S: soru": [5, 0]}


def test_dense_ranks_by_cosine_and_applies_prefixes():
    spec = ModelSpec("sahte", "1", query_prefix="S: ", passage_prefix="P: ")
    engine = DenseSearch(CORPUS, spec, lambda texts: np.array([VECTORS[t] for t in texts]))
    ranking = engine.search("soru")
    assert [passage_id for passage_id, _ in ranking] == ["a", "b", "c"]
    # Vektör uzunluğu değil yönü önemli: cos(a)=1, cos(b)=3/5, cos(c)=0
    assert [score for _, score in ranking] == pytest.approx([1, 0.6, 0])
    assert len(engine.search("soru", limit=1)) == 1


class Fixed:
    def __init__(self, *ids):
        self.ids = ids

    def search(self, query, limit=10):
        return [(passage_id, 99.0) for passage_id in self.ids][:limit]


def test_hybrid_matches_hand_calculation():
    fused = HybridSearch(Fixed("a", "b"), Fixed("b", "c")).search("soru")
    assert [passage_id for passage_id, _ in fused] == ["b", "a", "c"]
    assert [score for _, score in fused] == pytest.approx([1 / 62 + 1 / 61, 1 / 61, 1 / 62])


def test_hybrid_survives_an_empty_engine_and_respects_depth():
    assert [i for i, _ in HybridSearch(Fixed(), Fixed("a")).search("soru")] == ["a"]
    assert [i for i, _ in HybridSearch(Fixed("a", "b"), depth=1).search("soru")] == ["a"]
