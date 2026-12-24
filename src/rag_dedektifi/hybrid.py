"""Hibrit arama: farklı aramaların sıralamalarını tek listede birleştirir."""

from rag_dedektifi.evaluation import Retriever


class HybridSearch:
    """Reciprocal Rank Fusion: her listede r. sıradaki parça 1 / (60 + r) puan alır.

    Puanlar değil sıralar toplanır, çünkü BM25 puanı ile kosinüs benzerliği aynı ölçekte değildir.
    """

    def __init__(self, *engines: Retriever, depth: int = 50, constant: int = 60) -> None:
        self._engines = engines
        self._depth = depth
        self._constant = constant

    def search(self, query: str, limit: int = 10) -> list[tuple[str, float]]:
        scores: dict[str, float] = {}
        for engine in self._engines:
            for rank, (passage_id, _) in enumerate(engine.search(query, self._depth), start=1):
                scores[passage_id] = scores.get(passage_id, 0.0) + 1 / (self._constant + rank)
        return sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:limit]
