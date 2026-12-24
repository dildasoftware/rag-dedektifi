"""Projenin 'hata' tanımı. Gerekçesi: docs/yontem.md"""

from collections.abc import Collection, Sequence

DEFAULT_K = 5


def first_relevant_rank(ranking: Sequence[str], relevant: Collection[str]) -> int | None:
    """Doğru parçalardan en üsttekinin 1'den başlayan sırası; hiçbiri yoksa None."""
    for rank, passage_id in enumerate(ranking, start=1):
        if passage_id in relevant:
            return rank
    return None


def is_failure(clean_rank: int | None, variant_rank: int | None, k: int = DEFAULT_K) -> bool:
    """Temiz soru ilk k'de buluyor, aynı anlamdaki varyasyon bulamıyorsa hatadır."""
    clean_found = clean_rank is not None and clean_rank <= k
    variant_found = variant_rank is not None and variant_rank <= k
    return clean_found and not variant_found
