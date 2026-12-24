"""BM25: sorgudaki kelimeleri paylaşan parçaları puanlayan klasik arama yöntemi.

Üç fikre dayanır: nadir kelime daha değerlidir (idf), bir kelimenin tekrarı giderek daha az
katkı yapar (k1) ve uzun parçalar sırf uzun oldukları için öne geçmez (b).
"""

import math
from collections import Counter
from collections.abc import Callable, Mapping

from rag_dedektifi.dataset import Passage


class BM25:
    def __init__(
        self,
        corpus: Mapping[str, Passage],
        analyze: Callable[[str], list[str]],
        k1: float = 1.5,
        b: float = 0.75,
    ) -> None:
        self._analyze = analyze
        self._k1 = k1
        counts = {p.id: Counter(analyze(f"{p.title} {p.text}")) for p in corpus.values()}
        average = sum(c.total() for c in counts.values()) / len(counts)
        self._length_factor = {
            passage_id: k1 * (1 - b + b * c.total() / average) for passage_id, c in counts.items()
        }
        self._postings: dict[str, dict[str, int]] = {}
        for passage_id, terms in counts.items():
            for term, count in terms.items():
                self._postings.setdefault(term, {})[passage_id] = count

    def search(self, query: str, limit: int = 10) -> list[tuple[str, float]]:
        """En iyi parçaları (kimlik, puan) olarak verir. Eşleşmeyen parçalar hiç dönmez."""
        scores: dict[str, float] = {}
        total = len(self._length_factor)
        for term in self._analyze(query):
            postings = self._postings.get(term, {})
            idf = math.log(1 + (total - len(postings) + 0.5) / (len(postings) + 0.5))
            for passage_id, count in postings.items():
                gain = count * (self._k1 + 1) / (count + self._length_factor[passage_id])
                scores[passage_id] = scores.get(passage_id, 0.0) + idf * gain
        return sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:limit]
