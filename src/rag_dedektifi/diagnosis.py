"""Düzgün yazıldığı halde bulunamayan sorular: doğru parça nerede kaldı?

Yalnızca ölçülebileni söyler. Sıra kesindir; "komşu parça" ve "ortak kelime" birer gözlemdir,
kaybın nedeni oldukları kanıtlanmadı. Hiçbiri uymuyorsa neden belirlenemedi denir.
"""

import re
from collections.abc import Collection, Sequence
from dataclasses import dataclass

from rag_dedektifi.dataset import Dataset, Query
from rag_dedektifi.evaluation import Retriever
from rag_dedektifi.failure import DEFAULT_K, first_relevant_rank
from rag_dedektifi.text import fold

DEPTH = 20
FEW_SHARED = 1 / 3
_WORD = re.compile(r"[^\W\d_]{3,}")

BELOW, NEIGHBOUR, WORDS, UNKNOWN = "asagida", "komsu", "kelime", "belirsiz"


@dataclass(frozen=True)
class Miss:
    query: Query
    reason: str
    rank: int | None  # doğru parçanın ilk 20 içindeki sırası
    returned: int  # aramanın döndürdüğü sonuç sayısı


def _stems(text: str) -> set[str]:
    """Kelimelerin ilk 5 harfi: Türkçede ekler sonda olduğu için kök yerine geçer."""
    return {word[:5] for word in _WORD.findall(fold(text))}


def shared_words(question: str, passages: Collection[str]) -> float:
    """Sorudaki kelimelerin, en iyi doğru parçada da geçen oranı."""
    asked = _stems(question)
    return max(len(asked & _stems(text)) for text in passages) / len(asked) if asked else 1.0


def diagnose(dataset: Dataset, search: Retriever, missed: Sequence[Query]) -> list[Miss]:
    """Her soru için en çok bir ek arama yapar."""
    ids = list(dataset.corpus)
    place = {passage_id: n for n, passage_id in enumerate(ids)}
    result = []
    for query in missed:
        correct = dataset.qrels[query.id]
        ranking = [passage_id for passage_id, _ in search.search(query.text, limit=DEPTH)]
        rank = first_relevant_rank(ranking, correct)
        beside = {
            ids[n]
            for passage_id in correct
            for n in (place[passage_id] - 1, place[passage_id] + 1)
            if 0 <= n < len(ids)
        }
        texts = [f"{dataset.corpus[i].title} {dataset.corpus[i].text}" for i in correct]
        if rank is not None:
            reason = BELOW
        elif beside & set(ranking[:DEFAULT_K]):
            reason = NEIGHBOUR
        elif shared_words(query.text, texts) < FEW_SHARED:
            reason = WORDS
        else:
            reason = UNKNOWN
        result.append(Miss(query, reason, rank, len(ranking)))
    return result


_ROWS = {
    BELOW: (
        f"Doğru parça bulundu ama {DEFAULT_K + 1}-{DEPTH}. sırada kaldı",
        "Yeniden sıralama (reranker) deneyin ya da daha çok sonuç kullanın",
    ),
    NEIGHBOUR: (
        f"Doğru parça ilk {DEPTH}'de yok, ama hemen yanındaki parça ilk 5'te",
        "Belgeleri bölme biçiminize bakın; parçaları biraz örtüştürmeyi deneyin",
    ),
    WORDS: (
        f"Doğru parça ilk {DEPTH}'de yok; sorudaki kelimelerin üçte birinden azı onda geçiyor",
        "Anlamsal arama ya da eş anlamlı kelimeler deneyin",
    ),
    UNKNOWN: (f"Doğru parça ilk {DEPTH}'de yok; neden belirlenemedi", "Örneklere kendiniz bakın"),
}
REASONS = _ROWS  # rapor özeti de aynı açıklamaları kullanır


def diagnosis_section(misses: Sequence[Miss], total: int) -> list[str]:
    if not misses:
        return []
    lines = [
        "## Düzgün yazıldığı halde bulunamayan sorular",
        "",
        f"{total} sorunun {len(misses)} tanesinde doğru parça ilk {DEFAULT_K}'te değil. "
        "Yazım düzeltmek bunlara yetmez.",
        "",
        "| Ne görüldü? | Soru | Ne denenebilir? |",
        "|---|---:|---|",
    ]
    groups = {reason: [m for m in misses if m.reason == reason] for reason in _ROWS}
    lines += [
        f"| {_ROWS[reason][0]} | {len(group)} | {_ROWS[reason][1]} |"
        for reason, group in groups.items()
        if group
    ]
    lines += ["", "Örnekler:", ""]
    for reason, group in groups.items():
        for miss in group[:2]:
            where = (
                f"{miss.rank}. sırada"
                if miss.rank
                else _ROWS[reason][0][0].lower() + _ROWS[reason][0][1:]
            )
            lines.append(f"  - “{miss.query.text}”: {where}")
    lines += [
        "",
        "İlk satır ölçümdür. Komşu parça ve ortak kelime ise birer gözlemdir; nedenin kesin o "
        "olduğunu göstermez. Öneriler bu projede denenmedi. Birini uygulamadan önce ve sonra "
        "`rag-dedektifi diff` çalıştırın; ne kazandırdığını görürsünüz.",
    ]
    if max(miss.returned for miss in misses) <= DEFAULT_K:
        lines += [
            "",
            f"Aramanız en çok {max(miss.returned for miss in misses)} sonuç döndürüyor; doğru "
            f"parçanın daha aşağıda olup olmadığı görülemedi. `ara()` işlevinin `limit` değerini "
            "kullandığından emin olun.",
        ]
    return [*lines, ""]
