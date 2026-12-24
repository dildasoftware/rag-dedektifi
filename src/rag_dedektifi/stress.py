"""Bir aramanın yazım bozulmalarına ne kadar dayandığını ölçer."""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import asdict
from statistics import mean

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
    found = {i for i, position in clean.items() if (position or DEFAULT_K + 1) <= DEFAULT_K}
    texts = [f"{p.title} {p.text}" for p in dataset.corpus.values()]
    texts += [query.text for query in dataset.queries.values()]
    vocabulary = {word for text in texts for word in tokens_folded(text)}

    tried: dict[str, set[str]] = defaultdict(set)
    failed: dict[str, set[str]] = defaultdict(set)
    hits: dict[str, list[bool]] = defaultdict(list)
    failures, waiting = [], 0
    for query in queries:
        for variation in make_variations(query, vocabulary, seed, per_category):
            if variation.status != "kural":
                waiting += 1
                continue
            variant_rank = rank(query.id, variation.text)
            hits[variation.category].append(variant_rank is not None and variant_rank <= DEFAULT_K)
            if query.id in found:
                tried[variation.category].add(query.id)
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
        "denenen_varyasyon": sum(len(row) for row in hits.values()),
        "inceleme_bekleyen": waiting,
        "farkli_hata": sum(len(ids) for ids in failed.values()),
        "bozuk_bulma": mean(hit for row in hits.values() for hit in row),
        "kategoriler": {
            name: {
                "denenen_soru": len(tried[name]),
                "hatali_soru": len(failed[name]),
                "bozuk_bulma": mean(hits[name]) if hits[name] else None,
            }
            for name in CATEGORIES
        },
        "hatalar": failures,
    }


def stress_repeated(
    dataset: Dataset, retriever: Retriever, split: str, seeds: Sequence[int]
) -> dict:
    """Deneyi her seed ile tekrarlar; tek seed'in şansına bağlı kalmamak için ortalama verir."""
    runs = [stress(dataset, retriever, split, seed) for seed in seeds]
    first = runs[0]

    def average(name: str, field: str) -> float | None:
        values = [run["kategoriler"][name][field] for run in runs]
        known = [value for value in values if value is not None]
        return mean(known) if known else None

    return {
        **{key: first[key] for key in ("bolum", "gecici", "soru_sayisi", "temizde_bulunan")},
        "tekrar": len(runs),
        "farkli_hata": mean(run["farkli_hata"] for run in runs),
        "farkli_hata_araligi": [f([run["farkli_hata"] for run in runs]) for f in (min, max)],
        "bozuk_bulma": mean(run["bozuk_bulma"] for run in runs),
        "kategoriler": {
            name: {field: average(name, field) for field in first["kategoriler"][name]}
            for name in CATEGORIES
        },
        "tekrarlar": runs,
    }
