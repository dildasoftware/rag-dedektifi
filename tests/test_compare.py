import pytest

from rag_dedektifi.compare import compare, load_scores, record_run, signed_rank_p


@pytest.mark.parametrize(
    ("differences", "expected"),
    [
        ([], 1),
        ([0, 0], 1),
        ([1, 2, 3], 2 / 8),  # üç projede en iyi durum bile anlamlı olamaz
        ([1, 2, 3, 4, 5, 6], 2 / 64),
        ([-1, 2, 3, 4, 5, 6], 4 / 64),
        ([1, -1], 1),
        ([0, 1, 2, 3, 4, 5, 6], 2 / 64),
    ],
)
def test_signed_rank_p_is_exact(differences, expected):
    assert signed_rank_p(differences) == pytest.approx(expected)
    assert signed_rank_p([-d for d in differences]) == pytest.approx(expected)


def test_each_system_counts_once_and_only_shared_seeds_are_used(tmp_path):
    path = tmp_path / "yeni" / "kosular.jsonl"

    def add(system, method, seed, value, budget=15):
        row = {"veri_seti": system, "arama": "bm25", "deneyler": budget, "yontem": method}
        record_run({**row, "seed": seed, "dogrulanan": value}, path)

    for seed, value in ((1, 0), (1, 3), (2, 5), (3, 9)):  # seed 1 yinelendi: sonuncusu geçerli
        add("a", "ucb", seed, value)
    add("a", "adimli", 1, 1)
    add("a", "adimli", 2, 2)
    add("b", "ucb", 1, 1)
    add("b", "adimli", 1, 2)
    add("c", "ucb", 1, 1)  # karşılığı yok
    add("a", "adimli", 3, 0, budget=5)
    scores = load_scores([path])
    assert compare(scores, "ucb", "adimli", 15) == {"a/bm25": 2.5, "b/bm25": -1}
    assert compare(scores, "ucb", "adimli", 5) == {}
