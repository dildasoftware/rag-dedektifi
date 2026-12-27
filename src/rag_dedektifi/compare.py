"""İki yöntemi, kaydedilmiş koşulardan karşılaştırır.

Bağımsız gözlem projedir, koşu değil: aynı projede yüz seed denemek o projeyi daha iyi ölçer ama
başka projelerde ne olacağını söylemez. Bu yüzden önce proje içinde ortalama alınır, sonra
projelerin farkları işaretli sıra testiyle (Wilcoxon) sınanır.
"""

import json
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from statistics import mean

RUNS = Path("results/kosular.jsonl")

# (deney bütçesi, sistem, yöntem) → seed → doğrulanan bulgu
Scores = Mapping[tuple[int, str, str], Mapping[int, float]]


def record_run(row: Mapping[str, object], path: Path = RUNS) -> None:
    """Bir koşunun sonucunu dosyanın sonuna ekler."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_scores(paths: Iterable[Path]) -> Scores:
    """Koşuları okur. Aynı koşu yinelendiyse sonuncusu geçerlidir."""
    scores: dict[tuple[int, str, str], dict[int, float]] = defaultdict(dict)
    for path in paths:
        for line in path.read_text(encoding="utf-8").split("\n"):
            if line.strip():
                row = json.loads(line)
                system = f"{row['veri_seti']}/{row['arama']}"
                scores[row["deneyler"], system, row["yontem"]][row["seed"]] = row["dogrulanan"]
    return dict(scores)


def signed_rank_p(differences: Sequence[float]) -> float:
    """İki yönlü Wilcoxon işaretli sıra testinin kesin p değeri. Sıfır farklar dışarıda kalır."""
    values = sorted((d for d in differences if d), key=abs)
    if not values:
        return 1.0
    sizes = [abs(d) for d in values]
    # Eşit büyüklükteki farklar sıralarının ortalamasını paylaşır.
    ranks = [mean(i for i, other in enumerate(sizes, 1) if other == size) for size in sizes]
    positive = sum(rank for rank, d in zip(ranks, values, strict=True) if d > 0)
    extreme = min(positive, sum(ranks) - positive)
    # Her sıra toplamını kaç işaret dizilişinin verdiği adım adım sayılır; 2^n dizilişi tek tek
    # denemek 20 projede dakikalar sürerdi. Ortalama sıralar .5 olabildiği için iki katı alınır.
    counts = {0: 1}
    for rank in ranks:
        step, wider = round(2 * rank), dict(counts)
        for total, ways in counts.items():
            wider[total + step] = wider.get(total + step, 0) + ways
        counts = wider
    tail = sum(ways for total, ways in counts.items() if total <= round(2 * extreme))
    return min(1.0, 2 * tail / 2 ** len(ranks))


def compare(scores: Scores, first: str, second: str, budget: int) -> dict[str, float]:
    """Her sistemde, iki yöntemin de koştuğu seed'lerdeki ortalama fark (first - second)."""
    differences = {}
    for experiments, system, method in sorted(scores):
        if experiments != budget or method != first:
            continue
        mine, other = scores[budget, system, first], scores.get((budget, system, second), {})
        if shared := mine.keys() & other.keys():
            differences[system] = mean(mine[seed] - other[seed] for seed in shared)
    return differences
