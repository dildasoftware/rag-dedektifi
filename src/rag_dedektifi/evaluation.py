"""Bir arama yöntemini veri setinin bir bölümünde ölçer."""

from typing import Protocol

from rag_dedektifi.dataset import Dataset
from rag_dedektifi.failure import first_relevant_rank
from rag_dedektifi.metrics import hit_at, ndcg_at, recall_at, reciprocal_rank_at


class Retriever(Protocol):
    def search(self, query: str, limit: int = 10) -> list[tuple[str, float]]: ...


def evaluate(dataset: Dataset, retriever: Retriever, split: str) -> dict:
    queries = [
        query
        for query in dataset.queries.values()
        if query.split == split and query.status != "reddedildi"
    ]
    if not queries:
        raise ValueError(f"'{split}' bölümünde ölçülecek soru yok")
    details = []
    totals = {"Bulma@5": 0.0, "Recall@5": 0.0, "MRR@10": 0.0, "nDCG@10": 0.0}
    for query in queries:
        relevant = dataset.qrels[query.id]
        ranking = [passage_id for passage_id, _ in retriever.search(query.text, limit=10)]
        totals["Bulma@5"] += hit_at(ranking, relevant, 5)
        totals["Recall@5"] += recall_at(ranking, relevant, 5)
        totals["MRR@10"] += reciprocal_rank_at(ranking, relevant, 10)
        totals["nDCG@10"] += ndcg_at(ranking, relevant, 10)
        details.append(
            {
                "soru_id": query.id,
                "soru": query.text,
                "ilk_dogru_sira": first_relevant_rank(ranking, relevant),
                "ilk_5": ranking[:5],
            }
        )
    return {
        "bolum": split,
        "soru_sayisi": len(queries),
        "gecici": any(query.status != "onayli" for query in queries),
        "metrikler": {name: total / len(queries) for name, total in totals.items()},
        "sorular": details,
    }
