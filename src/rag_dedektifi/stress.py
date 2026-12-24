"""Bir aramanın yazım bozulmalarına ne kadar dayandığını ölçer."""

from collections import defaultdict
from dataclasses import asdict

from rag_dedektifi.dataset import Dataset
from rag_dedektifi.evaluation import Retriever
from rag_dedektifi.failure import DEFAULT_K, first_relevant_rank, is_failure
from rag_dedektifi.text import tokens_folded
from rag_dedektifi.variations import CATEGORIES, make_variations


def stress(
    dataset: Dataset, retriever: Retriever, split: str, seed: int, per_category: int = 3
) -> dict:
    def rank(query_id: str, text: str) -> int | None:
        ranking = [passage_id for passage_id, _ in retriever.search(text, limit=10)]
        return first_relevant_rank(ranking, dataset.qrels[query_id])

    queries = [
        query
        for query in dataset.queries.values()
        if query.split == split and query.status != "reddedildi"
    ]
    if not queries:
        raise ValueError(f"'{split}' bölümünde ölçülecek soru yok")
    clean = {query.id: rank(query.id, query.text) for query in queries}
    found = [query for query in queries if (clean[query.id] or DEFAULT_K + 1) <= DEFAULT_K]
    texts = [f"{p.title} {p.text}" for p in dataset.corpus.values()]
    texts += [query.text for query in dataset.queries.values()]
    vocabulary = {word for text in texts for word in tokens_folded(text)}

    tried: dict[str, set[str]] = defaultdict(set)
    failed: dict[str, set[str]] = defaultdict(set)
    failures, waiting, count = [], 0, 0
    for query in found:
        for variation in make_variations(query, vocabulary, seed, per_category):
            if variation.status != "kural":
                waiting += 1
                continue
            count += 1
            tried[variation.category].add(query.id)
            variant_rank = rank(query.id, variation.text)
            if is_failure(clean[query.id], variant_rank):
                failed[variation.category].add(query.id)
                failures.append(
                    {
                        "soru": query.text,
                        "temiz_sira": clean[query.id],
                        "bozuk_sira": variant_rank,
                        **asdict(variation),
                    }
                )
    return {
        "bolum": split,
        "seed": seed,
        "gecici": any(query.status != "onayli" for query in queries),
        "soru_sayisi": len(queries),
        "temizde_bulunan": len(found),
        "denenen_varyasyon": count,
        "inceleme_bekleyen": waiting,
        "farkli_hata": sum(len(ids) for ids in failed.values()),
        "kategoriler": {
            name: {"denenen_soru": len(tried[name]), "hatali_soru": len(failed[name])}
            for name in CATEGORIES
        },
        "hatalar": failures,
    }
