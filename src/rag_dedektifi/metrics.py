"""Tek bir sorgunun sıralamasını puanlar. Tanımlar: docs/yontem.md"""

import math
from collections.abc import Collection, Sequence

from rag_dedektifi.failure import first_relevant_rank


def wilson_interval(count: float, total: int) -> tuple[float, float]:
    """Bir oranın %95 güven aralığı (Wilson). Az soruyla ölçülen oranın belirsizliğini gösterir."""
    z = 1.96
    rate = count / total
    centre = rate + z**2 / (2 * total)
    margin = z * math.sqrt(rate * (1 - rate) / total + z**2 / (4 * total**2))
    scale = 1 + z**2 / total
    return max(0.0, (centre - margin) / scale), min(1.0, (centre + margin) / scale)


def hit_at(ranking: Sequence[str], relevant: Collection[str], k: int) -> float:
    return float(first_relevant_rank(ranking[:k], relevant) is not None)


def recall_at(ranking: Sequence[str], relevant: Collection[str], k: int) -> float:
    return len(set(ranking[:k]) & set(relevant)) / len(relevant)


def reciprocal_rank_at(ranking: Sequence[str], relevant: Collection[str], k: int) -> float:
    rank = first_relevant_rank(ranking[:k], relevant)
    return 1 / rank if rank else 0.0


def ndcg_at(ranking: Sequence[str], relevant: Collection[str], k: int) -> float:
    gain = sum(
        1 / math.log2(rank + 1)
        for rank, passage_id in enumerate(ranking[:k], start=1)
        if passage_id in relevant
    )
    ideal = sum(1 / math.log2(rank + 1) for rank in range(1, min(len(relevant), k) + 1))
    return gain / ideal
